"""Version, tuple, owner, edge and tail-call controls for the isolated new ABI."""
from collections import Counter
import ctypes as ct
import json
from pathlib import Path
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from corpus import NEW, OLD, asm, digest, need
from hepta.hia_program import execute_program
from hepta.hia_program_native import inspect_object_symbols, IMPORTS
from tools.hia_selfhost_cases import HEADER
from tools.hia_selfhost_returned_loans import cases as loan_cases
from tools.hia_selfhost_multi_results import cases as tuple_cases
sys.path.insert(0,str(Path.cwd()/'examples/hia_block_arguments'))
from workloads import triple


def tuple_source(n,version=6):
    outs = ','.join(f'y{i}:u64' for i in range(n))
    values = ','.join(f'z{i}' for i in range(n))
    types = ','.join(['u64']*n)
    body = ''.join(f'  z{i}:u64 = int.add.wrap(x,x)\n' for i in range(n-1))
    return f'''hia-asm.v1 hepta.hia.program.v{version} tuple_case
exports(run)
fn run(x:u64) -> (u64) effects() entry(start)
block start(x:u64)
  {outs} = call(x) {{"function":"fan"}}
  sum:u64 = int.add.wrap(y0,y{n-1})
  ret(sum)
end
fn fan(x:u64) -> ({types}) effects() entry(start)
block start(x:u64)
{body}  z{n-1}:u64 = int.add.wrap(z0,x)
  ret({values})
end
'''


def tail():
    base = tuple_source(5)
    first = 'block start(x:u64)\n  z0:u64'
    instead = '''block start(x:u64)
  zero:u64 = const() {"value":0}
  done:bool = compare.eq(x,zero)
  branch done finish(x) loop(x)
block loop(step:u64)
  one:u64 = const() {"value":1}
  next:u64 = int.sub.wrap(step,one)
  a:u64,b:u64,c:u64,d:u64,e:u64 = call(next) {"function":"fan"}
  ret(a,b,c,d,e)
block finish(start_value:u64)
  xsum:u64 = const() {"value":1}
  final:u64 = int.add.wrap(start_value,xsum)
  z0:u64'''
    before,after = base.split(first)
    return before+instead+after.replace('(x,x)','(final,final)').replace('(z0,x)','(z0,final)')


def owner():
    return '''hia-asm.v1 hepta.hia.program.v6 transfer
exports(run)
fn run(x:usize) -> (usize) effects(alloc,trap) entry(start)
block start(x:usize)
  a:usize,b:usize,c:usize,d:usize,owned:buffer = call(x) {"function":"make"}
  n:usize = buffer.len(owned)
  _ = owner.drop(owned)
  ret(n)
end
fn make(x:usize) -> (usize,usize,usize,usize,buffer) effects(alloc,trap) entry(start)
block start(x:usize)
  data:buffer = buffer.new(x)
  ret(x,x,x,x,data)
end
'''


def edge(n,kind='usize',revision=6):
    args = ','.join(['x']*n)
    fields = ','.join(f'p{i}:{kind}' for i in range(n))
    return f'''hia-asm.v1 hepta.hia.program.v{revision} edge_case
exports(run)
fn run(x:{kind}) -> ({kind}) effects() entry(start)
block start(x:{kind})
  jump next({args})
block next({fields})
  ret(p{n-1})
end
'''


def cases():
    for i in (6,7,8,9):
        for size in (3,4,5,6):
            yield f'v{i}_results_{size}',tuple_source(size,i),size==3,size<=5 and (size==3 or i<=7)
    yield 'owner_last',owner(),False,True
    yield 'missing_drop',owner().replace('  _ = owner.drop(owned)\n',''),False,False
    yield 'tail',tail(),False,True
    yield 'tail_mismatch',tail().replace('ret(a,b,c,d,e)','ret(a,b,c,e,d)'),False,False
    yield 'type_mismatch',tuple_source(5).replace('y4:u64','y4:u32'),False,False
    yield 'count_mismatch',tuple_source(5).replace(',y3:u64',''),False,False
    yield 'missing_result',tuple_source(5).replace(',z4)',')'),False,False
    yield 'export_tuple',tuple_source(5).replace('exports(run)','exports(fan)'),False,False
    bare = HEADER.replace('program.v8','program.v6')+'  v3:u32 = const() {"value":0}\n  ret(v3)\nend\n'
    yield 'flat_private',bare+'fn fan('+tuple_source(5).split('fn fan(')[1],False,False
    for t in ('usize','u32','u8','bool','i32'):
        yield 'v6_edge_'+t,edge(25,t),False,True
    yield 'edge26',edge(26),False,False
    yield 'v6_unlisted_type',edge(25,'u64'),False,False
    yield 'v7_edge25',edge(25,'usize',7),False,False
    yield 'v8_edge25',edge(25,'usize',8),False,False
    yield 'v9_edge18',edge(18,'u64',9),True,True
    yield 'v9_edge19',edge(19,'u64',9),False,False
    yield 'v6_edge_type',edge(25).replace('p24:usize','p24:u32'),False,False


def run(build):
    old,new = build/'legacy',build/'tuples'
    need(digest(old.read_bytes())==OLD and digest(new.read_bytes())==NEW,'images')
    counters,rows = Counter(),[]
    with tempfile.TemporaryDirectory() as cwd:
        def call(tool,src,allowed,key):
            result = subprocess.run([tool],input=src,capture_output=True,cwd=cwd,timeout=30,env={'PATH':''})
            need(not result.stderr and bool(result.stdout)==allowed and result.returncode==(0 if allowed else 2),
                 key+' '+tool.name+' '+str(result.returncode))
            return result.stdout

        for key,text,prior,accepted in cases():
            data = text.encode()
            try:
                core = asm.assemble_program(data)
            except asm.HIAAssemblyRejected as exc:
                need(not accepted,'invalid expected case '+key)
                checked = exc.code
            else:
                checked = core.sha256
            reference = call(old,data,prior,key)
            product = call(new,data,accepted,key)
            if prior:
                need(reference==product,'retained bytes')
            counters['accepted' if accepted else 'refused'] += 1
            rows.append(dict(name=key,source=digest(data),old=prior,new=accepted,core=checked,
                             product=digest(product) if accepted else None))
            if not accepted:
                continue
            table = inspect_object_symbols(product,'ELF64',62)
            need(table['defined']=={'run'} and table['undefined']<=IMPORTS,'object symbols')
            obj = Path(cwd)/(key+'.o')
            image = obj.with_suffix('.so')
            obj.write_bytes(product)
            subprocess.run(['/usr/bin/ld','-shared','-z','noexecstack','-z','now','-o',image,obj],
                           check=True,timeout=20,cwd=cwd,env={'PATH':'/usr/bin:/bin'})
            lib = ct.CDLL(str(image))
            signature = core.as_dict()['functions'][0]['params'][0]['type']
            typ = {'bool':ct.c_bool,'u8':ct.c_uint8,'u32':ct.c_uint32,'i32':ct.c_int32,
                   'u64':ct.c_uint64,'usize':ct.c_size_t}[signature]
            lib.run.argtypes,lib.run.restype = [typ],typ
            inputs = (False,True) if signature=='bool' else (0,1,3,17,127)
            if signature=='i32':
                inputs += (-(2**31),-1,2**31-1)
            elif signature=='u64' and key!='tail':
                inputs += (2**63,2**64-1)
            for x in inputs:
                result = execute_program(core,'run',[x])
                need(result['status']=='returned' and lib.run(x)==result['result'],key+' execution')
                counters['calls'] += 1
        earlier = []
        for group,tests in [('loan',loan_cases()),('tuple',tuple_cases())]:
            programs = {}
            for fixture in tests:
                text = fixture['source']
                if text not in programs:
                    data = text.encode()
                    need(call(old,data,True,group)==call(new,data,True,group),'existing output')
                    elf = data.replace(b' selfhost\n',b' selfhost_elf\n',1)
                    product = call(new,elf,True,group)
                    need(call(old,elf,True,group)==product,'existing ELF')
                    symbols = inspect_object_symbols(product,'ELF64',62)
                    need(symbols['defined']=={'f0'} and symbols['undefined']<=IMPORTS,'legacy symbols')
                    obj = Path(cwd)/(group+str(len(programs))+'.o')
                    image = obj.with_suffix('.so')
                    obj.write_bytes(product)
                    subprocess.run(['/usr/bin/ld','-shared','-z','noexecstack','-z','now','-o',image,obj],
                                   check=True,timeout=20,cwd=cwd,env={'PATH':'/usr/bin:/bin'})
                    programs[text] = (triple(ct.CDLL(str(image))),digest(product))
                    counters[group+'_programs'] += 1
                fn,identity = programs[text]
                code,payload = fn(bytes.fromhex(fixture['source_hex']),bytes.fromhex(fixture['initial_hex']))
                need(code==fixture['expected_result'] and payload.hex()==fixture['expected_hex'],fixture['id'])
                earlier.append((group,fixture['id'],identity,code,payload.hex()))
                counters[group+'_calls'] += 1
    return dict(schema='hepta.hia.selfhost-capacity.tuple-boundaries.v1',counts=counters,rows=rows,
                previous_results_sha256=digest(json.dumps(earlier,separators=(',',':')).encode()),
                previous_sha256=OLD,compiler_sha256=NEW,driver_sha256=digest(Path(__file__).read_bytes()))


if __name__=='__main__':
    print(json.dumps(run(Path(sys.argv[1]).resolve(strict=True)),sort_keys=True,indent=2))
