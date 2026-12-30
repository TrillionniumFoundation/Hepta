"""Verify entry behavior for the 420 fixed three-buffer inputs. No arbitrary sources."""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import argparse
import json
import os
import platform
import resource
import signal
import struct
import subprocess
import sys
import tempfile

LEDGER = '271a1cdb2d21929b7ec883e59285c04a31fcaa6445ad9e3e4e2ac4227a848681'
COMPILER = '801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e'
PACKER = 'ac0cc0aa458216801a5f3832f5da18d55352e25c4fb9c74e7ca9a84af07d9518'
PREFIX = 'b035c71c3b1f3acaed41386336fbb6d2554c052db77403d355dd228af2bd7d52'
PROLOGUE = bytes.fromhex('554889e54883ec404889bdc0ffffff4889b5c8ffffff488995d0ffffff48898dd8ffffff'
                        '4c8985e0ffffff4c898de8ffffff488dbdc0ffffff488db5f8ffffffe809000000488b85f8ffffffc9c3')
MIB = 1 << 20
OBSERVER = '7ff378da4a92152759e62549b6141b09b0d3feb67a06781bb3bf64fe1c634dd8'
SOURCE = '7be8ab82a6682ce0a22bfa30f3b00de295fc7369320a888b77a5ab16a2159e24'
HERE = Path(__file__).resolve().parent


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(blob):
    return sha256(blob).hexdigest()


def pin(path, expected):
    data = path.read_bytes()
    require(digest(data) == expected, 'changed binding '+str(path))
    return data


def private(path, raw):
    with path.open('xb') as f:
        f.write(raw)
    path.chmod(0o500)
    return path


def limited_entry(path, data, wide):
    # Same CPU, memory, stack, file size and wall limits as the scalar tests.
    # Filter startup additionally needs stdin/stdout and (for wide ELF) prctl.
    from limits import lib
    ctx = lib.seccomp_init(0x80000000)
    require(ctx, 'cannot allocate filter')
    try:
        allow = ['execve','read','write','mmap','munmap','exit','exit_group']
        if wide:
            allow.append('prctl')
        for name in allow:
            num = lib.seccomp_syscall_resolve_name(name.encode())
            require(num >= 0 and lib.seccomp_rule_add(ctx,0x7fff0000,num,0) == 0,'cannot restrict '+name)

        def restrict():
            for key,n in [(resource.RLIMIT_CORE,0), (resource.RLIMIT_CPU,2),
                          (resource.RLIMIT_AS,48*MIB), (resource.RLIMIT_STACK,8*MIB),
                          (resource.RLIMIT_NOFILE,16), (resource.RLIMIT_FSIZE,0)]:
                resource.setrlimit(key,(n,n))
            if lib.seccomp_load(ctx):
                os._exit(126)

        return subprocess.run([path],input=data,cwd=path.parent,env={'LC_ALL':'C','PATH':''},
                              capture_output=True,timeout=4,preexec_fn=restrict,close_fds=False)
    finally:
        lib.seccomp_release(ctx)


def build(tool, raw):
    from limits import limited
    child = limited(tool,raw,build=True,mib=128)
    require(child.returncode == 0 and not child.stderr and child.stdout, (tool.name,child.returncode))
    return child.stdout


def admit(raw,wide):
    from hepta.hia_agent_assembly import assemble_program
    ref = assemble_program(raw)
    doc = ref.as_dict()
    fn = doc['functions'][0]
    require(doc['schema'] in ('hepta.hia.program.v8','hepta.hia.program.v9') and
            'exports' not in doc and (doc['module'] == 'selfhost_exec') == wide and
            [p['type'] for p in fn['params']] == ['readbuf','mutbuf','mutbuf'] and
            fn['returns'] == ['u32'] and set(fn['effects']) == {'read','write','trap'},'unsupported entry')
    return ref


def package(item,raw,wide):
    data = build(COMPILER_PATH,(b'HBR1' if item['command'] == ['bounded-flat'] else b'')+raw)
    require(len(data) == item['bytes'] and digest(data) == item['sha256'], 'unexpected image')
    if wide:
        require(digest(data[:96]+bytes(16)+data[112:542]) == PREFIX and
                struct.unpack_from('<QQ',data,96) == (len(data),len(data)) and
                data[542:].startswith(PROLOGUE), 'unexpected wide executable')
        return data,data[542:]
    # HBR1 adds mov edx, 4 MiB - 96 ahead of the call to seed recursion fuel.
    prologue = PROLOGUE
    if item['command'] == ['bounded-flat']:
        prologue = PROLOGUE.replace(bytes.fromhex('e809000000'), bytes.fromhex('baa0ff3f00e809000000'))
    require(data.startswith(prologue), 'unexpected flat ABI')
    return filtered(data),data


def filtered(data):
    from tools.generate_hia_native_filter import template
    image = build(PACKER_PATH,b'HIAFLT01'+struct.pack('<Q',len(data))+data)
    start, hole = template()
    head = bytearray(start)
    size = len(head)+len(data)
    struct.pack_into('<QQ',head,96,size,size)
    struct.pack_into('<I',head,hole,len(head)-hole-4)
    require(head+data == image,'complete filter readback mismatch')
    return image


def wrap(data,mode):
    # ABI adapter readback. Only the code bound to the selected ledger item
    # can reach this point. Preserve the complete original payload bytes.
    count = bytes.fromhex('b900001000 41b900003000')
    status = bytes.fromhex('52 e809000000 5a 8902 b804000000 c3')
    limits = bytes.fromhex('49c7403000200000 49c7403840000000')
    sdk = bytes.fromhex('b9a0000000 41b900800000')
    expected = {1:status,2:count+status,3:limits,4:count,5:sdk}[mode]
    image = build(SCRATCH / 'observer',struct.pack('<Q',mode)+data)
    require(image == expected+data,'observer disagrees with ABI readback')
    return image


def oracle(ref,data,wide,mode):
    from hepta.hia_program_runtime import _Machine,_View,_Owner,HIAProgramTrap,HIAProgramBudgetExceeded
    out,work = (1,3) if wide or mode == 4 else (8,16)
    capacity,scratch = (160,32768) if mode == 5 else (out*MIB,work*MIB)
    machine = _Machine(ref,1500000 if mode else 250000,MIB,None,128)
    src = _Owner(-1,bytearray(data))
    dst = _Owner(-2,bytearray(capacity))
    aux = _Owner(-3,bytearray(scratch))
    if mode == 3:
        struct.pack_into('<QQ',aux.data,48,8192,64)
    try:
        result, = machine.invoke(next(iter(machine.functions.values())),
                                 [_View(src,False),_View(dst,True),_View(aux,True)])
    except HIAProgramTrap as exc:
        return dict(trap=exc.code,ticks=machine.steps),-signal.SIGILL,b''
    except HIAProgramBudgetExceeded as exc:
        return dict(budget=exc.code,ticks=machine.steps),None,None
    require(src.data == data and 0 <= result < 1 << 32,'VM ABI changed')
    if mode == 4:
        require(result <= out*MIB or result > 8*MIB,'unsuitable length for narrow output')
    if mode == 5:
        require(result <= 160,'invalid SDK result')
    if result <= capacity:
        status, output = 0,bytes(dst.data[:result])
    elif wide:
        status, output = (2 if result == 0xffffffff else 3),b''
    else:
        status, output = (3 if result == 0xfffffffe else 2),b''
    return dict(return_u32=result,ticks=machine.steps),status,output


def cases(key):
    yield 'empty',b''
    if key == 'examples/hia_bootstrap/sha256.hepta':
        yield 'abc',b'abc'
    elif key == 'examples/hia_bootstrap/bytesum.hepta':
        yield 'single-byte',b'a'
    elif key == 'experiments/hia_v9_arm64/word.hepta':
        yield 'unaligned-word',word_case()
    elif key == 'experiments/hia_partition_next/swap.hepta':
        yield 'unaligned-swap', bytes(range(9))
    elif key == 'examples/hia_bootstrap/mcp_sdk_request.hepta':
        yield 'sdk-ping', b'{"jsonrpc":"2.0","id":7,"method":"ping"}'
        yield 'sdk-list', b'{"jsonrpc":"2.0","id":"x","method":"tools/list","params":{}}'
        yield 'sdk-notification', b'{"jsonrpc":"2.0","method":"notifications/initialized"}'
        yield 'sdk-resource', b'{"jsonrpc":"2.0","id":-21,"method":"resources/list"}'
        yield 'sdk-wrong-id', b'{"jsonrpc":"2.0","id":true,"method":"ping"}'
    elif key == 'examples/hia_bootstrap/assembly_v2_frontend.hepta':
        yield 'assembly',b'hia-asm.v1 hepta.hia.program.v8 sample\nfn take(a:u8) -> (u8) effects() entry(start)\nblock start(a:u8)\n  ret(a)\nend\n'
        yield 'assembly-short',b'hia-asm.v2 hepta.hia.program.v8 sample\nfn take(a:u8) -> (u8) effects() entry(start)\nblock start(*)\n  ret(a)\nend\n'
    elif key == 'examples/hia_bootstrap/selfhost.hepta':
        yield 'compile',b'hia-asm.v1 hepta.hia.program.v8 fixture\nfn size(src:readbuf,out:mutbuf,tmp:mutbuf) -> (u32) effects(read,write,trap) entry(start)\nblock start(src:readbuf,out:mutbuf,tmp:mutbuf)\n  n:usize = buffer.len(src)\n  r:u32 = int.cast(n) {"mode":"wrap"}\n  ret(r)\nend\n'
    elif key in ('examples/hia_bootstrap/json_decode.hepta','examples/hia_bootstrap/json_canonical.hepta',
                 'examples/hia_bootstrap/json_preflight.hepta'):
        yield 'json-ready', b'{"b":[1,2,3],"a":true}'
        yield 'duplicate-key', b'{"a":1,"a":2}'
    elif key == 'examples/hia_bootstrap/core_json_frontend.hepta':
        doc = dict(schema='hepta.hia.program.v8',module='sample',functions=[dict(name='zero',params=[],
                  returns=['u8'],effects=[],entry='s',blocks=[dict(id='s',params=[],ops=[
                  dict(op='const',args=[],out=[dict(name='v',type='u8')],attrs={'value':7})],
                  term=dict(op='ret',values=['v']))])])
        raw = json.dumps(doc,sort_keys=True,separators=(',',':')).encode()
        yield 'core-unconfigured',raw
        yield 'core-ready',raw


def word_case():
    return struct.pack('<Q',17)+struct.pack('>Q',1)+b'!'+struct.pack('>Q',0x1234567800000009)


def observe(path,ref,key,wide,code):
    matches = []
    for label,data in cases(key):
        mode = (5 if label.startswith('sdk-') else 4 if label == 'compile' else
                3 if label in ('json-ready','duplicate-key','core-ready') else 0)
        meta,status,output = oracle(ref,data,wide,mode)
        if status is None:
            matches.append(dict(case=label,vm=meta,ran=False))
            continue
        app = path
        body = code
        if mode:
            require(not wide,'unexpected auxiliary wrapper')
            body = wrap(body,mode)
            setup = filtered(body)
            app = private(path.parent / (label+'.setup'),setup)
            pin(app,digest(setup))
        child = limited_entry(app,data,wide)
        require(not child.stderr,'unexpected stderr')
        detail = dict(case=label,vm=meta,ran=True,input_sha256=digest(data),status=child.returncode,
                      size=len(child.stdout),sha256=digest(child.stdout),setup=mode,
                      match=child.returncode == status and child.stdout == output)
        if label == 'compile':
            # Only compare the generated bytes. The emitted fixture is never executed.
            direct = build(COMPILER_PATH,data)
            detail.update(direct=digest(direct),match=detail['match'] and child.stdout == direct)
        if 'return_u32' in meta:
            probe = filtered(wrap(body,2 if wide else 1))
            exe = private(path.parent / (label+'.observe'),probe)
            pin(exe,digest(probe))
            measured = limited_entry(exe,data,False)
            require(not measured.stderr and measured.returncode == 0 and len(measured.stdout) == 4,
                    'observer did not return')
            result, = struct.unpack('<I',measured.stdout)
            detail.update(native_u32=result,match=detail['match'] and result == meta['return_u32'])
        matches.append(detail)
    return matches


def check_item(item):
    key = item['path']
    wide = item['command'] == ['exec-wide']
    try:
        raw = pin(ROOT / key,item['v1_sha256'])
        ref = admit(raw,wide)
        image,code = package(item,raw,wide)
        with tempfile.TemporaryDirectory(dir=SCRATCH) as tmp:
            path = private(Path(tmp) / 'probe',image)
            pin(path,digest(image))
            matches = observe(path,ref,key,wide,code)
        return dict(path=key,profile=item['command'][0],elf=digest(image),checks=matches)
    except Exception as exc:
        return dict(path=key,error=repr(exc)[:300])


def init(root,allocator,scratch):
    global ROOT, SCRATCH, COMPILER_PATH, PACKER_PATH
    ROOT, SCRATCH = root,scratch
    sys.path[:0] = [str(root),str(allocator)]
    COMPILER_PATH = scratch / 'compiler'
    PACKER_PATH = scratch / 'packer'
    pin(COMPILER_PATH,COMPILER)
    pin(PACKER_PATH,PACKER)
    pin(scratch / "observer",OBSERVER)


def main():
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('root','allocator','ledger','compiler','scratch'):
        p.add_argument('--'+name,type=lambda s:Path(s).resolve(strict=True),required=True)
    p.add_argument('--jobs',type=int,choices=(1,2,3),default=2)
    args = p.parse_args()
    require(sys.platform == 'linux' and platform.machine()=='x86_64' and os.sysconf('SC_PAGESIZE') == 4096,
            'Linux x86-64 required')
    ledger = [json.loads(line) for line in pin(args.ledger,LEDGER).splitlines()]
    selected = [item for item in ledger if item['command'] in (['flat'],['exec-wide'],['bounded-flat'])]
    require(len(ledger) == 441 and len(selected) == len({r['path'] for r in selected}) == 420,'wrong inventory')
    pin(args.allocator / 'limits.py','f44e1ad2bca8dc41041061dc075e94f9d4421b20d329438b5b9df031eb6d0c26')
    pin(args.root / 'tools/generate_hia_native_filter.py','28ab8964f5ff1531cdf035abdc1eae1466b7297a563931f2925b602ca0aec480')
    pin(args.root / 'hepta/hia_agent_assembly.py','2c7c2a62ec3a118f7118bc586adc6dd53ce38c9a51f7997548a0f887c9b6f2a7')
    pin(args.root / 'hepta/hia_program_runtime.py','db118314608168799a0d2c1210cec04ba38981a329e8da6cf4debcd07b267aa0')
    sys.path.insert(0,str(args.allocator))
    with tempfile.TemporaryDirectory(dir=args.scratch) as tmp, patch.dict(os.environ,{},clear=True):
        scratch = Path(tmp)
        compiler = private(scratch / 'compiler',pin(args.compiler,COMPILER))
        src = pin(args.root / 'examples/hia_bootstrap/native_filter_packer.hepta',
                  '63ec799f8b427e089c2a66bc345c1ca1ed6b022c12e6af5bfebd6953d66b4c2d')
        packer = build(compiler,src.replace(b' native_filter_packer\n',b' selfhost_exec\n',1))
        require(digest(packer)==PACKER,'changed packer')
        private(scratch / 'packer',packer)
        observer = build(compiler,pin(HERE / 'observe.hepta',SOURCE))
        require(digest(observer) == OBSERVER,'changed observer')
        private(scratch / 'observer',observer)
        with ProcessPoolExecutor(max_workers=args.jobs,initializer=init,
                                 initargs=(args.root,args.allocator,scratch)) as workers:
            failed = []
            for idx,result in enumerate(workers.map(check_item,selected),1):
                if "error" in result or not all(c.get("match") for c in result["checks"]):
                    failed.append(result["path"])
                print(json.dumps(result,sort_keys=True,separators=(',',':')),flush=True)
                if idx%25 == 0:
                    print(idx,file=sys.stderr,flush=True)
            require(not failed,failed)


if __name__ == '__main__':
    main()
