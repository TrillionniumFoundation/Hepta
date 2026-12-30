"""Compile and execute only the reviewed Linux x86-64 test cases."""
import argparse
from collections import Counter
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import signal
import struct
import subprocess
import sys
import tempfile
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import vectors

COMPILER = '801f1099dc08ff2b0aa14096f44d7746830742720cd109782bf20c1bd176376e'
INVENTORY = 'f0829d5cbc20382ce5e8597b04e1d25438cfc44092940a5ce4fd6210713f38f1'
PREVIOUS = 'ad271110884485a37929a1b17b777d8c7330727b5b23fbf8b4cb3c03754d1cd1'
PAIRS = '271a1cdb2d21929b7ec883e59285c04a31fcaa6445ad9e3e4e2ac4227a848681'
TOOLS = {
    'hia-views':'b505a815f4d80bb73336b9e7a3f82abd2790719204ed912b00fff703687a14d3',
    'hia-alloc':'3a9ec7f2207d52741af3c463020f53c5e9f4edf9d14d9f1568b5f7630aa8bc00',
    'hia-borrowed':'34586bd3fae773d8d34f07384692745b40832f967373d8b92f6b24738c61b4bd',
    'size.o':'a303460630f168e3e8b0262457864486f212f303e4644b8b90a8696c21b239e8',
    'alloc.o':'6eed00d4fa4a41a37824d4d862dfaf37a43b2ccee60a81aa479f17a55add8463',
    'link.raw':'86b554f693c3d04092b5940529d2be2bd3d2f2b24e30b8085ac96476955d7dca',
    'packer':'ac0cc0aa458216801a5f3832f5da18d55352e25c4fb9c74e7ca9a84af07d9518',
    'hia-link':'9de2acc3a30306bc7f359893ef42d880ff569bce70130129b5db1eab640eaff4'
}


def require(ok, why):
    if not ok:
        raise ValueError(why)


def digest(data):
    return sha256(data).hexdigest()


def pinned(path, expected):
    data = path.read_bytes()
    require(digest(data) == expected, 'unexpected input '+str(path))
    return data


def build(args, scratch, h):
    """Recompile every executable dependency directly with hia-complete."""
    from hepta.hia_agent_assembly import assemble_program
    compiler = h.save(scratch / 'hia-complete', pinned(args.compiler, COMPILER))
    root = args.root / 'examples/hia_bootstrap'
    emit = h.pinned((args.allocator / 'emit.hepta').read_bytes(),'emit.hepta')
    size = h.pinned((args.allocator / 'size.hepta').read_bytes(),'size.hepta')
    linker = h.pinned((root / 'elf_static_linker.hepta').read_bytes(),'elf_static_linker.hepta')
    pack = h.pinned((root / 'native_filter_packer.hepta').read_bytes(),'native_filter_packer.hepta')
    pack = pack.replace(b' native_filter_packer\n', b' selfhost_exec\n', 1)
    source_patch = pinned(args.selfhost / 'borrowed.patch',
                          '43eb2329f1707afbb5c23d493a4c523b6fb0bfb2af797cc04232c98c27435a0b')
    (scratch / 'emit.hepta').write_bytes(emit)
    subprocess.run(['/usr/bin/patch','--batch','--fuzz=0','-s','-o','borrowed.hepta','emit.hepta'],
                   input=source_patch, cwd=scratch, timeout=4, check=True, capture_output=True)
    borrowed = pinned(scratch / 'borrowed.hepta',
                      'b8146fecfb6b3c68751bad03de02569ce4207f08551971f19ae21fa0a789a080')

    def produce(name, tool, body):
        data = h.tool(tool, body)
        require(digest(data) == TOOLS[name], 'different tool '+name)
        h.save(scratch / name, data)
        return data

    views = pinned(HERE / 'buffers.hepta', '0d7d7b2e51ecdc539468c440a38df81b2afe4dc65469286a6ec63da7167e2734')
    for name,source in [('hia-views',views),('hia-alloc',emit),('hia-borrowed',borrowed),('size.o',size),
                        ('link.raw',linker),('packer',pack)]:
        assemble_program(source)
        produce(name, compiler, source)
    core = (scratch / 'link.raw').read_bytes()
    produce('hia-link', scratch / 'packer', b'HIAFLT01'+h.words(len(core))+core)
    alloc = produce('alloc.o', scratch / 'hia-alloc', b'HIAALC01'+h.words(1))
    size = (scratch / 'size.o').read_bytes()
    require(set(h.parts(alloc)[1]) == {'calloc','free'} and not h.parts(size)[2] and
            set(h.parts(size)[1]) == {'hia_alloc_size','hia_alloc_check'} and
            [p for _,p in h.parts(alloc)[2]] == ['hia_alloc_size','hia_alloc_check'], 'allocator ABI')
    return compiler, [alloc,size]


def frame(command):
    if command == ['elf']:
        return b''
    if command == ['v6-elf']:
        return b'HBV1'
    if command[0] == 'exports' and len(command) == 3:
        return b'HBE1'+struct.pack('<I',int(command[1]))+b'exports('+command[2].encode('ascii')+b')\n'
    raise ValueError(command)


def compile_pinned(h, tool, root, row):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    raw = pinned(root / row['path'],row['source_sha256'])
    source, *mode = row['command']
    if source == 'hia-x64':
        prefix = b''
        ref = assemble_program(raw)
        require(digest(raw) == row['payload_sha256'] and ref.sha256 == row['core_sha256'], 'text digest')
    else:
        require(source == 'hia-json-core', 'unknown source type')
        prefix = b'HBJ1'
        if row['profile'].startswith('hepta.hia.composite.'):
            require(mode == ['elf'], 'wrong composite route')
            prefix = b'HBC1'
            core = h.tool(tool,b'HBC0'+raw)
            require(digest(core) == row['payload_sha256'], 'unexpected nominal Core')
        else:
            require(digest(raw) == row['payload_sha256'], 'unexpected primitive input')
        ref = verify_program(json.loads(raw))
        if prefix == b'HBC1':
            require(core == ref.canonical_bytes, 'nominal lowering disagreement')
        doc = ref.as_dict()
        if not doc['schema'].endswith('.v9'):
            doc['schema'] = 'hepta.hia.program.v8'
        require(verify_program(doc).sha256 == row['core_sha256'], 'unexpected promotion')
    obj = h.tool(tool, prefix+frame(mode)+raw)
    require(digest(obj) == row['sha256'] and len(obj) == row['bytes'], 'wrong object '+row['path'])
    _,defs,relocs = h.parts(obj)
    require(set(defs) == set(row['exports']) and {n for _,n in relocs} == set(row['imports']),
            'unexpected symbols '+row['path'])
    return ref, obj, raw


def scalar_probe(h, obj, name, args, expected, times):
    """Read back the entire SysV test caller including its full-width check."""
    body, names, calls = h.parts(obj)
    require(names == {'hia_probe':0} and calls == [(62,name)],'caller ABI mismatch')
    regs = [*args]+[0]*(5-len(args))
    expected_body = b'\x53\x48\xbb'+h.words(times)
    for ins,value in zip(('48bf','48be','48ba','48b9','49b8'),regs,strict=True):
        expected_body += bytes.fromhex(ins)+h.words(value)
    expected_body += bytes.fromhex('e80000000048ba') + h.words(expected)
    expected_body += bytes.fromhex('4839d0 0f850d000000 48ffcb 0f85adffffff 31c05bc3 48b80100000000000000 5bc3')
    require(body == expected_body, 'unexpected scalar probe')


class Runner:
    def __init__(self, helper, scratch, support):
        self.h = helper
        self.scratch = scratch
        self.support = support
        self.counts = Counter()

    def run(self, obj, name, args, expected, status=0, times=1, caller='hia-alloc', failure=None):
        h = self.h
        packet = h.probe(name,args,expected,times)
        probe = h.tool(self.scratch / caller,packet)
        if caller == 'hia-alloc':
            scalar_probe(h, probe, name, args, expected, times)
        elif caller == 'hia-views':
            from paired import read_caller
            read_caller(h, probe, name, args, expected, times)
        else:
            require(caller == 'hia-borrowed','unexpected caller')
        inputs = [probe,obj]
        if h.parts(obj)[2]:
            inputs.extend(self.support)
        elf = h.tool(self.scratch / 'hia-link', h.frame(inputs))
        verified = h.verify(inputs,elf)
        path = h.save(self.scratch / 'test',elf)
        pinned(path,digest(elf))
        if failure is None:
            result = h.limited(path)
        else:
            from refusal import run_with_refusal
            result = run_with_refusal(path,failure)
        path.unlink()
        require(result.returncode == status and result.stdout == result.stderr == b'',
                (name,args,expected,result.returncode,status))
        self.counts['runs'] += 1
        self.counts['relocations_checked'] += verified
        return dict(bytes=len(elf),caller_sha256=digest(probe),elf_sha256=digest(elf),
                    exit=status,relocations_checked=verified)


def simple_oracle(ref,name,args,fail_at=None):
    from hepta.hia_program_runtime import execute_program
    report = execute_program(ref,name,args,max_steps=1_000_000,allocation_fail_at=fail_at)
    observed = report['result']
    resources = report['resources']
    require(type(observed) in (bool,int) and all(resources.get(k,0) == 0 for k in
            ('live_owners','live_bytes','live_local_loans','live_chains','live_chain_nodes')),
            'not a complete scalar result')
    return observed,resources


def borrowed_case(run,obj,ref,fn,name,args):
    from hepta.hia_program_runtime import _Machine, _Owner, _View
    data = bytes.fromhex('31af3200fef70266') if name in ('read_byte','update_byte') else b'foo bar\n'
    machine = _Machine(ref,10000,1<<20,None,32)
    owner = _Owner(-1,bytearray(data))
    values = machine.invoke(fn,[_View(owner,name == 'update_byte'),*args])
    require(owner.active and len(values) == 1 and len(owner.data) == 8,'bad VM buffer')
    expected = bytes(owner.data)
    abi = [int.from_bytes(data,'little'), int.from_bytes(expected,'little'),*args,*([0]*(3-len(args)))]
    return dict(input=data.hex(),output=expected.hex(),arguments=args,expected=values[0],
                **run(obj,name,abi,values[0],caller='hia-borrowed'))


def baseline(run,obj,ref,fn,prior):
    from hepta.hia_program_runtime import HIAProgramTrap
    name = fn['name']
    args = prior['arguments']
    if name in ('read_byte','update_byte'):
        case = dict(name=name,**borrowed_case(run,obj,ref,fn,name,args))
    else:
        try:
            value,_ = simple_oracle(ref,name,args)
        except HIAProgramTrap as exc:
            require(name == 'chain_empty_head' and exc.code == 'bounds','unexpected trap')
            case = dict(name=name,arguments=args,vm_trap=exc.code,
                        **run(obj,name,args,0,-signal.SIGILL))
        else:
            require(value == prior['expected'],'different reference result')
            case = dict(name=name,arguments=args,expected=value,**run(obj,name,args,value))
    require(case == prior,'prior static caller, executable or outcome changed for '+name)
    return case['elf_sha256']


def sweep(runner,name,obj,ref):
    cases = []
    for args in vectors.composites(name):
        expected,resources = simple_oracle(ref,name,args)
        require(expected == vectors.independent(name,args),(name,args,expected))
        receipt = runner.run(obj,name,args,expected)
        cases.append([args,expected,receipt['elf_sha256'],resources['allocation_attempts']])
    require(len({tuple(c[0]) for c in cases}) == len(cases),'duplicate arguments')
    runner.counts['nominal_field_cases'] += len(cases)
    return dict(name=name, matched=len(cases), cases=cases)


def pressure(runner,name,obj,ref):
    # Repeated checks in one address space. For these traces, each successful
    # non-zero chain allocation maps one page and the large buffers touch at
    # least their payload capacity in virtual address space.
    cases = {'choose':[[True,1<<20],[False,1<<20]],'replace':[[1<<20]],
             'chain_task':[[128,m] for m in (0,1,2)],'chain_stored_loan':[[128]]}
    for args in cases.get(name,[]):
        expected,counters = simple_oracle(ref,name,args)
        require(expected == vectors.independent(name,args),'pressure formula')
        allocations = counters['allocations']
        size_floor = 4096 if name.startswith('chain_') else 1<<20
        require(allocations == counters['frees'],'VM failed to release memory')
        times = 64
        minimum = times*size_floor*allocations
        require(minimum > 48<<20,'insufficient pressure')
        receipt = runner.run(obj,name,args,expected,times=times)
        runner.counts['pressure_runs'] += 1
        yield dict(name=name,args=args,expected=expected,iterations=times,
                   minimum_cumulative_bytes_if_successful=minimum,**receipt)


def transition_errors(runner, compiler, original):
    from hepta.hia_program import verify_program
    from hepta.hia_program_runtime import execute_program, HIAProgramTrap
    results = []
    for key,args,raw in vectors.task_refusal(original):
        sha,core_sha,obj_sha = vectors.REFUSAL_PINS[key]
        require(digest(raw) == sha,'unexpected transition case')
        ref = verify_program(json.loads(raw))
        require(digest(ref.canonical_bytes) == core_sha,'wrong transition reference')
        try:
            execute_program(ref,'task_case',args)
        except HIAProgramTrap as err:
            require(err.code == 'user','unexpected reference trap')
        else:
            raise ValueError('reference did not trap')
        core = runner.h.tool(compiler,b'HBC0'+raw)
        obj = runner.h.tool(compiler,b'HBC1'+raw)
        require(core == ref.canonical_bytes and digest(obj) == obj_sha and
                digest(runner.h.tool(compiler,b'HBJ1'+ref.canonical_bytes)) == obj_sha,
                'transition object disagreement')
        require(set(runner.h.parts(obj)[1]) == {'task_case'} and
                {n for _,n in runner.h.parts(obj)[2]} == {'calloc','free'}, 'unexpected transition symbols')
        receipt = runner.run(obj,'task_case',args,0,-signal.SIGILL)
        results.append(dict(name=key,args=args,vm_trap='user',source=sha,core=core_sha,object=obj_sha,**receipt))
    require(len(results) == 4,'transition counter')
    runner.counts['transition_errors'] = len(results)
    return results


def refusal_cases(runner,obj,ref,name):
    from hepta.hia_program_runtime import HIAProgramTrap
    out = []
    for args,index,size,expected in vectors.allocation_failures(name):
        try:
            result,resources = simple_oracle(ref,name,args,index)
        except HIAProgramTrap as err:
            require(expected == err.code == 'allocation','unexpected refusal trap')
            resources = err.report['resources']
            detail = dict(vm_trap=err.code)
            receipt = runner.run(obj,name,args,0,-signal.SIGILL,failure=size)
        else:
            require(result == expected, 'unexpected allocation result')
            receipt = runner.run(obj,name,args,result,failure=size)
            detail = dict(expected=result)
        require(resources['allocation_attempts'] == index,'allocation attempts after error')
        out.append(dict(name=name,args=args,fail_at=index,payload_bytes=size,**detail,**receipt))
        runner.counts['allocation_failures'] += 1
    return out


def execute(args, scratch):
    pinned(args.allocator / 'limits.py','f44e1ad2bca8dc41041061dc075e94f9d4421b20d329438b5b9df031eb6d0c26')
    pinned(args.allocator / 'check_link.py','c496a036697d98c9a258ac78171a2997eb2edb58a146ed08fd6dfa7d2884f74e')
    pinned(args.allocator / 'replay.py','466f061d74b975d8164448a51738cb7e9b4092ecf39c71fe890f2009d31de000')
    import replay as h
    rows = json.loads(pinned(args.inventory,INVENTORY))['products']
    history = json.loads(pinned(args.selfhost / 'report.json',PREVIOUS))
    previous = {(r['source'], c['name']): c for r in history['cases'] for c in r['cases']}
    compiler,support = build(args,scratch,h)
    runner = Runner(h,scratch,support)
    report = dict(compiler=COMPILER,inventory=INVENTORY,prior=PREVIOUS,rebuilt=TOOLS,
                  baseline=[],nominal=[],controls=[],allocation_failures=[],pressure=[])
    for row in rows:
        key = row['path']
        ref,obj,source = compile_pinned(h,compiler,args.root,row)
        names = {f['name']:f for f in ref.as_dict()['functions']}
        entry = dict(source=key,object=row['sha256'],executables={})
        for name in row['exports']:
            old = previous.pop((key,name))
            entry['executables'][name] = baseline(runner.run,obj,ref,names[name],old)
            runner.counts['prior_export_matches'] += 1
            if row['profile'].startswith('hepta.hia.composite.'):
                report['pressure'].extend(pressure(runner,name,obj,ref))
                report['allocation_failures'].extend(refusal_cases(runner,obj,ref,name))
                sweep_result = sweep(runner,name,obj,ref)
                report['nominal'].append(dict(path=key,source=row['source_sha256'],
                                               core=row['payload_sha256'],object=row['sha256'],**sweep_result))
                # A result differing only above the low eight bits must be rejected.
                inputs = sweep_result['cases'][0]
                wrong = inputs[1] ^ 256
                report['controls'].append(dict(name=name,args=inputs[0],wrong=wrong,
                    **runner.run(obj,name,inputs[0],wrong,1)))
        if key == vectors.TASK:
            report['transition_errors'] = transition_errors(runner,compiler,source)
        report['baseline'].append(entry)
        if len(report['baseline']) % 10 == 0:
            print(f"rechecked {len(report['baseline'])} auxiliary objects", file=sys.stderr, flush=True)
    require(not previous and len(rows) == 61 and len(report['nominal']) == 6 and
            runner.counts['prior_export_matches'] == 93 and runner.counts['transition_errors'] == 4 and
            runner.counts['allocation_failures'] == 18,
            'wrong execution coverage')
    from paired import paired
    report['paired'] = paired(runner,args.root,pinned(args.ledger,PAIRS),compiler,
                              (frame,pinned,digest,simple_oracle,borrowed_case))
    report['ledger'] = PAIRS
    require(runner.counts['pressure_runs'] == 7 and runner.counts['nominal_field_cases'] == 586
            and runner.counts['runs'] == 763, 'wrong test count')
    objects = rows + report['paired']['selected']
    require(len({r['path'] for r in objects}) == len(objects) == 82,'wrong number of static sources')
    report['counts'] = dict(runner.counts, object_source_paths=len(objects),
                            distinct_object_digests=len({r.get('object',r.get('sha256')) for r in objects}),
                            export_pairs=93+sum(len(r['cases']) for r in report['paired']['selected']))
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ('root','allocator','selfhost','compiler','inventory','ledger','scratch'):
        cli.add_argument('--'+name,required=True,type=lambda x:Path(x).resolve(strict=True))
    args = cli.parse_args()
    require(sys.platform == 'linux' and platform.machine() == 'x86_64' and os.sysconf('SC_PAGESIZE') == 4096,
            'Linux x86-64 with 4 KiB pages required')
    sys.path[1:1] = [str(args.allocator),str(args.root)]
    with tempfile.TemporaryDirectory(dir=args.scratch) as tmp, patch.dict(os.environ, {}, clear=True):
        report = execute(args,Path(tmp))
    print(json.dumps(report,indent=2,sort_keys=True))


if __name__ == '__main__':
    main()
