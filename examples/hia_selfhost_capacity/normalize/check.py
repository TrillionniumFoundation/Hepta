"""Exercise explicit normalizations against original and rechecked Core on bounded inputs."""
from collections import Counter
import ctypes as ct
from itertools import product
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE),str(HERE.parent/'residual')]
from normalize import prepare
from corpus import NEW, OLD, ROOT, asm, authoring, need, digest
from exercise import trap
from hepta.hia_program import execute_program, HIAProgramRejected, verify_program
from hepta.hia_program_runtime import HIAProgramTrap
from hepta.hia_program_native import IMPORTS, inspect_object_symbols

TYPES = dict(bool=ct.c_bool,usize=ct.c_size_t,u8=ct.c_uint8,u32=ct.c_uint32,i32=ct.c_int32,
             u64=ct.c_uint64,i64=ct.c_int64)
U = (0,1,127,2**31,2**32-1)


def arguments(name):
    if name in ('calculate','add_with_dead_literal'):
        return product(U,(1,3,17,2**32-1))
    if name in ('task_case','increment'):
        return product((0,1,2,255) if name=='task_case' else U)
    if name in ('stored','c_bool_to_int'):
        return product((True,False))
    if name in ('replace','chain_stored_loan'):
        return product((0,1,2,17))
    if name in ('full_lifecycle','packet_xor'):
        return product((0,1,7,17),U)
    if name in ('copy_offset','move_bytes'):
        return [(5,0,0,1,0),(5,1,0,4,2),(5,0,1,4,1),(5,5,5,0,4)]
    if name=='choose':
        return product((True,False),(0,1,7))
    if name=='chain_task':
        return product((0,1,17),(0,1,2))
    if name in ('c_view_index_unsigned','c_view_index_signed'):
        return [(0,0,1),(1,2,5),(7,0,8)]+([(7,-7,8)] if name.endswith('_signed') else [])
    if name=='c_checksum_byte':
        return product((0,2**32-1),(0,127,255),(1,0xedb88320))
    if name=='legacy_checksum_chunk':
        return product((0,1,3,7,8,9),(0,0x8070605040302010),(0,2**32-1),(0xedb88320,))
    raise ValueError('missing workload '+name)


def interpret(core,key,args):
    try:
        result = execute_program(core,key,args)
    except HIAProgramTrap as exc:
        need(key=='increment' and args==(2**32-1,) and exc.code=='overflow','unexpected trap')
        return ('overflow',)
    r = result['resources']
    need(r['live_bytes']==r['live_owners']==r['live_local_loans']==0 and
         r['owners_created']==r['owners_dropped'] and r['allocations']==r['frees'],'Core lifetime')
    need(result['status']=='returned' and len(result['values'])==1,'scalar return')
    return (result['result'],result['steps'],r)


def execute(image,source,selected):
    lib = ct.CDLL(str(image))
    rows = []
    functions = {f['name']:f for f in selected.as_dict()['functions']}
    for key in sorted(selected.scalar_entrypoints):
        fn = functions[key]
        machine = getattr(lib,key)
        machine.argtypes = [TYPES[v['type']] for v in fn['params']]
        machine.restype = TYPES[fn['returns'][0]]
        for args in arguments(key):
            expected = interpret(source,key,args)
            need(expected==interpret(selected,key,args),'changed behavior '+key)
            if expected==('overflow',):
                trap(machine,args)
            else:
                need(machine(*args)==expected[0],'machine result '+key+' '+str(args))
            rows.append((key,args,expected))
    return dict(cases=len(rows),traps=sum(x[-1]==('overflow',) for x in rows),
                results_sha256=digest(json.dumps(rows,sort_keys=True,separators=(',',':')).encode()))


def run(build):
    old,new = build/'legacy',build/'tuples'
    plans = HERE/'plans.json'
    snapshot = HERE.parent/'json.json'
    pins = {
        old:OLD,new:NEW,
        snapshot:'7dbac030ec6bf508fc6830992b2cf0b3512596b35c731d33dafe3cf61662af8b',
        plans:'1b5f74ab816935fda7e62045564f3d1c127cbf68fe9eb17b7dccb619fab37191',
        HERE/'normalize.py':'e18c5c95eb476d37d7770b4102eeaa3a25358352d60c1fca0defcc6f370a9da9',
        HERE.parent/'residual/exercise.py':'4a45ef1bb7414093fdf670afae84d896f3a42cf54c1a4f2bc703d7a6f9dabfd0',
    }
    prior = json.loads(snapshot.read_bytes())
    head = prior['head']

    def verify():
        def git(*args):
            return subprocess.check_output(['git',*args], env={**os.environ,'GIT_OPTIONAL_LOCKS':'0'}).decode()
        need(git('rev-parse','HEAD').strip()==head and not git('status','--porcelain'),'clean snapshot')
        for path,pin in pins.items():
            need(digest(path.read_bytes())==pin,'input changed '+path.name)

    verify()
    candidates = json.loads(plans.read_bytes())
    need([p['name'] for p in candidates]==prior['outside_profile'],'complete renderer refusals')
    rows,counts = [],Counter()
    with tempfile.TemporaryDirectory() as cwd:
        def call(app,data,expected):
            result = subprocess.run([app],cwd=cwd,input=data,env={'PATH':''},capture_output=True,timeout=30)
            need(result.returncode==expected and not result.stderr and bool(result.stdout)==(expected==0),
                 'native command')
            return result.stdout

        for i,p in enumerate(candidates):
            name,mode,entries = p['name'],p['mode'],p['entries']
            print(name,flush=True,file=sys.stderr)
            raw = (ROOT/name).read_bytes()
            need(digest(raw)==p['source'],'fixture changed')
            source,core,selected,header,wire = prepare(raw,mode,entries)
            try:
                asm.render_assembly(source)
            except asm.HIAAssemblyRejected as exc:
                need(exc.code=='E_HIA_ASSEMBLY_PROFILE','source rejection code')
            else:
                raise ValueError('original renderer unexpectedly accepted the input')
            for other,args in [('upgrade-v6' if mode=='elaborated-core' else 'elaborated-core',entries),
                               (mode,[] if entries else sorted(source.scalar_entrypoints))]:
                try:
                    prepare(raw,other,args)
                except (ValueError,HIAProgramRejected):
                    counts['wrong_mode_or_selection'] += 1
                else:
                    raise ValueError('silent mode change')
            functions = core.as_dict()['functions']
            arity = max(len(f['returns']) for f in functions)
            width = max(len(b['params']) for f in functions for b in f['blocks'])
            needs_extra = arity>3 or width>16
            request = header+wire
            product = call(new,request,0)
            need(digest(product)==p['sha256'],'object')
            previous = call(old,request,2 if needs_extra else 0)
            if not needs_extra:
                need(previous==product,'unchanged product')
            short = header+authoring(core,asm)[1].encode()
            need(call(new,short,0)==product and call(new,asm.render_assembly(selected).encode(),0)==product,
                 'v2 and explicit metadata')
            table = inspect_object_symbols(product,'ELF64',62)
            need(table['defined']==selected.scalar_entrypoints and table['undefined']<=IMPORTS,'ELF symbols')
            obj = Path(cwd)/(str(i)+'.o')
            obj.write_bytes(product)
            image = obj.with_suffix('.so')
            subprocess.run(['/usr/bin/ld','-shared','-z','noexecstack','-z','now','-o',image,obj],
                           env={'PATH':'/usr/bin:/bin'},cwd=cwd,check=True,timeout=20)
            result = execute(image,source,selected)
            counts[mode] += 1
            counts['new_tuple_products' if needs_extra else 'same_object'] += 1
            counts['calls'] += result['cases']
            counts['traps'] += result['traps']
            counts['entrypoints'] += len(selected.scalar_entrypoints)
            rows.append(dict(name=name,mode=mode,origin=source.normalization_report['input_schema'],
                             original_input=source.input_sha256,source_core=source.sha256,
                             target=core.as_dict()['schema'],target_core=core.sha256,selected=selected.sha256,
                             request_sha256=digest(request),old_exit=2 if needs_extra else 0,
                             max_returns=arity,max_parameters=width,bytes=len(product),sha256=p['sha256'],**result))
    verify()
    need(len(rows)==14 and counts['new_tuple_products']==3 and counts['traps']==1,'coverage')
    return dict(schema='hepta.hia.selfhost-capacity.normalize.v1',head=head,counts=counts,rows=rows,
                previous_sha256=OLD,compiler_sha256=NEW,plans_sha256=pins[plans],host_reverification=True,
                original_rendering_still_refused=True,default_changed=False,driver_sha256=digest(Path(__file__).read_bytes()))


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
