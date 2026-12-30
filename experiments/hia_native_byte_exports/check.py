"""Compare the 13 frozen inputs to the hosted direct emitter. No live service."""
import ast
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import resource
import subprocess
import sys
import tempfile

if not __debug__:
    raise RuntimeError("assertions required")
HERE = Path(__file__).resolve().parent
ROOT = Path(sys.argv[1]).resolve(strict=True)
BUILD = Path(sys.argv[2]).resolve(strict=True)
COMBINED = (BUILD/'bin/hia-x64').exists()
BACKEND = BUILD/'bin/emit' if COMBINED else BUILD/'b3'
ASSEMBLER = [BUILD/'bin/hia-x64','exports'] if COMBINED else [BUILD/'bin/hia-byte-assemble']
sys.path[:0] = [str(HERE), str(ROOT)]
from hepta.hia_agent_assembly import _BLOCK, _FUNCTION, assemble_program
from hepta.hia_program_native import emit_program_machine
from guards import verify
import z3


def digest(data):
    return sha256(data).hexdigest()


def load_shorten():
    p = Path(sys.argv[3]) if len(sys.argv)>3 else HERE.parent/'hia_v2_corpus/replay.py'
    text = p.read_bytes()
    assert digest(text)=='1261e161d6e3305abfa89d9eeb09c32110b08fedce10c0dcbac6f3c1e5002910'
    nodes = [n for n in ast.parse(text).body if isinstance(n,ast.FunctionDef) and n.name=='shorten']
    assert len(nodes)==1
    env = dict(Counter=Counter, re=re, _BLOCK=_BLOCK, _FUNCTION=_FUNCTION)
    exec(compile(ast.Module(body=nodes,type_ignores=[]),str(p),'exec'),env)
    return env['shorten']


def run(command, data, ok=True):
    r = subprocess.run(command,input=data,capture_output=True,timeout=60,env={"PATH":"/usr/bin:/bin","LC_ALL":"C"})
    if ok:
        assert r.returncode == 0 and r.stdout and not r.stderr,(command,r.returncode,r.stderr[:128])
    else:
        assert r.returncode in (2,3,64) and not r.stdout, (command,r.returncode,r.stderr[:128])
    return r.stdout


def frame(raw, limit, names):
    return b'HBE1'+limit.to_bytes(4,'little')+b'exports('+names.encode()+b')\n'+raw


def link(data, work, name):
    obj, lib = work/(name+'.o'),work/(name+'.so')
    obj.write_bytes(data)
    cmd = ['ld','-shared','-z','noexecstack','--no-undefined','-o',lib,obj]
    if name == 'host':
        cmd.append('-lc')  # The reference emits an abort relocation.
    subprocess.run(cmd, check=True,timeout=20)
    return lib


def compare(key, plan, work, shorten):
    raw = (ROOT/key).read_bytes()
    assert digest(raw) == plan['source_sha256']
    short, _ = shorten(raw)
    checked = assemble_program(raw)
    assert checked.canonical_bytes == assemble_program(short).canonical_bytes
    names = ','.join(plan['exports'])
    extent = plan['limit']
    # Classify pre-existing refusal without treating it as a language error.
    run([BUILD/'wide'],raw,False)
    cmd = [*ASSEMBLER,str(extent),names]
    one, two = [run(cmd,x) for x in (raw,short)]
    assert one==two==run([BACKEND],frame(raw,extent,names))
    assert digest(one) == plan['object_sha256']
    proofs = verify(checked,one,plan)
    manifest = tuple((n,extent) for n in plan['foreign'])
    baseline = emit_program_machine(checked,foreign_buffer_exports=manifest)
    assert list(baseline.exports)==plan['exports']
    calls = subprocess.run([sys.executable,'-IB',HERE/'cases.py',ROOT,key,
                            link(one,work,'native'),link(baseline.object_bytes,work,'host')],
                           capture_output=True,timeout=45)
    assert calls.returncode==0 and not calls.stderr,(key,calls.returncode,calls.stderr[-300:])
    return dict(path=key,source=digest(raw),short=digest(short),core=checked.sha256,
                sha256=digest(one),size=len(one),reference_object=digest(baseline.object_bytes),
                **proofs,**json.loads(calls.stdout))


def fixture(kinds):
    args = ','.join([f'p{i}:{k}' for i,k in enumerate(kinds)] + ['last:u32'])
    return (f'hia-asm.v1 hepta.hia.program.v8 bridge\n'
            f'fn probe({args}) -> (u32) effects() entry(start)\nblock start({args})\n'
            '  ret(last)\nend\n').encode()


def controls(work):
    import ctypes as ct
    q = BACKEND
    pair = fixture(['readbuf','mutbuf'])
    small = fixture(['readbuf'])
    invalid = {
        'no_manifest':b'HBE1'+(8).to_bytes(4,'little')+pair,
        'bad_extent0':frame(pair,0,'probe'),
        'bad_extent1':frame(pair,1048577,'probe'),
        'truncated':b'HBE1',
        'wrong_tag':b'HBE0'+frame(pair,8,'probe')[4:],
        'unknown':frame(pair,8,'other'),
        'duplicate':frame(pair,8,'probe,probe'),
        'reserved':frame(pair.replace(b'probe',b'abort'),8,'abort'),
        'empty_list':frame(pair,8,''),
        'double_manifest':frame(pair.replace(b'\nfn ',b'\nexports(probe)\nfn '),8,'probe'),
        'exec':frame(pair.replace(b' bridge\n',b' selfhost_exec\n'),8,'probe'),
        'returns64':frame(small.replace(b'u32',b'u64'),8,'probe'),
        'too_many':frame(fixture(['readbuf']*9),8,'probe'),
        'missing_type':frame(small.replace(b'last:u32',b'last:unknown'),8,'probe'),
        'without_tag':pair.replace(b'\nfn ',b'\nexports(probe)\nfn '),
        'malformed_v1':frame(small[:-5],8,'probe')}
    for item in invalid.values():
        run([q],item,False)
    opts = [('0','probe'), ('1048577','probe'), ('8','probe,probe'), ('8','probe\n'), ('8','probe()'), ('8','probe,')]
    for extent,names in opts:
        run([*ASSEMBLER,extent,names],pair,False)
    sample = (ROOT/'experiments/hia_portable_assembly/example.hepta').read_bytes()
    pure = run([BUILD/'normalize'],sample)
    assert run([q],pure)==run([BUILD/'wide'],pure)
    assert run([q],(ROOT/'examples/hia_bootstrap/selfhost.hepta').read_bytes()) == run(
        [BUILD/'wide'],(ROOT/'examples/hia_bootstrap/selfhost.hepta').read_bytes())

    plan = dict(exports=['probe'],foreign=['probe'],limit=16)
    shapes = [['readbuf','mutbuf'],['readbuf','readbuf'],['mutbuf']*8]
    guard_calls = 0
    extra_proofs = []
    for i,kinds in enumerate(shapes):
        payload = fixture(kinds)
        checked = assemble_program(payload)
        obj = run([q],frame(payload,16,'probe'))
        extra_proofs.append(verify(checked,obj,plan))
        fn = ct.CDLL(str(link(obj,work,'control'+str(i)))).probe
        fn.argtypes = [ct.c_uint64]*(2*len(kinds)+1)
        fn.restype = ct.c_uint64
        block = ct.create_string_buffer(bytes(range(192)),192)
        addr = ct.addressof(block)
        def invoke(changes, expected):
            nonlocal guard_calls
            args = []
            for j in range(len(kinds)):
                args.extend(changes.get(j,(addr+16*j,16)))
            assert fn(*args,0x7bcd3456)==expected
            assert block.raw == bytes(range(192))
            guard_calls+=1
        invoke({},0x7bcd3456)
        for j in range(len(kinds)):
            invoke({j:(0,0)},0x7bcd3456)
            invoke({j:(0,1)},2<<32)
            invoke({j:(addr+16*j,17)},1<<32)
            invoke({j:(0,17)},1<<32)
            for k in range(j):
                expected = 0x7bcd3456 if kinds[j]==kinds[k]=='readbuf' else 4<<32
                invoke({j:(addr+16*k,16)},expected)
                invoke({j:(addr+16*k+15,1)},expected)
        invoke({0:(0,1),1:(addr,17)},2<<32)
    # These modified wrappers are checked as bytes only.
    image = run([q],frame(pair,16,'probe'))
    tested = assemble_program(pair)
    mutations = [
        ('extent','4881f910000000','4881f911000000'),
        ('null','4885c0750c','4885c0740c'),
        ('carry','4801c8730c','4801c8740c'),
        ('touching','4839c8761b','4839c8761a'),
        ('status','48b80000000004000000c9c3','48b80000000002000000c9c3'),
        ('argument','4889f8488985','4889f0488985'),
    ]
    for tag, old, new in mutations:
        before = bytes.fromhex(old)
        assert before in image
        altered = image.replace(before,bytes.fromhex(new),1)
        try:
            verify(tested,altered,plan)
        except AssertionError:
            continue
        raise ValueError('undetected control '+tag)
    return dict(compiler_refusals=len(invalid),cli_refusals=len(opts),unchanged_legacy_outputs=2,
                synthetic_calls=guard_calls,proofs=extra_proofs,
                rejected_mutations=[t[0] for t in mutations])


def main():
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    spec = json.loads((HERE/'exports.json').read_text())
    assert len(spec)==13
    shorten = load_shorten()
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        rows = [compare(k,v,work,shorten) for k,v in sorted(spec.items())]
        extra = controls(work)
    totals = {k:sum(r[k] for r in rows) for k in ('paired_cases','wrappers','range_proofs','alias_proofs','size')}
    result = dict(schema='hia.native.byte.exports.v1',z3=z3.get_version_string(),programs=rows,
                  totals=totals,controls=extra,compiler=digest(BACKEND.read_bytes()))
    print(json.dumps(result,indent=2,sort_keys=True))


if __name__ == '__main__':
    main()
