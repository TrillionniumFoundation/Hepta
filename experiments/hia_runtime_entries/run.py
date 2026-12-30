"""Fixed offline replay of arithmetic and bounded in-memory Runtime examples."""
from argparse import ArgumentParser
from contextlib import contextmanager
from collections import Counter
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
import json
import re
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
DISPATCH='157b4221e22b411d0df81b7f4ab3eddfadf8fad10c9379257bdabfd001b5493e'
LEDGER='ee45475ba5236fea7641c7daa1f5730abb009d1708a1927a2c2556afaebc201a'
SOURCES='d547257cbf30a0320fb557f81177295ff2636edac62df4e50a08b5a7a517856b'
ENTRY='2d2fd35bf5b782822ce50e2b83f7e266ff5f441a1f8c0a1f51c9b9f28a0e229b'
SPECIAL={
 5:('wsp_bounded_select_v1','35848b697414833f8fb107b796d75aae793edf15d4074ca638541328ed5a015d'),
 11:('HBW1','243add10a0b9841c1bb1f75a46139c30d0465fce18b0b0341419b1e8e5ae9453'),
 12:('HBW1','e75f0c0510c6dca1a29de96b5fccb77b3f7a06c5f55edb750aaa180f553587f5'),
 13:('HBF1','22dde01c209fd59a41ec9eca5b2686caba75d10935fcb3dee03ae21177fccedd'),
 24:('wsp_readout_preflight_v1','828d6d239c18f3587da7aded1e2109262687cb63a1e4de264e403e71abbe314c'),
}


def need(ok,detail):
    if not ok:
        raise ValueError(detail)


def parse():
    cli=ArgumentParser(description=__doc__)
    for k in ('root','runtime','ledger','compiler','dispatch','scratch'):
        cli.add_argument('--'+k,type=lambda x:Path(x).resolve(strict=True),required=True)
    return cli.parse_args()


def meta(i,row):
    h=row['route']
    output=row.get('output')
    if i in SPECIAL:
        h,output=SPECIAL[i]
        if not h.startswith('HB'):
            header=b'HBE1'+e.u(1<<20)+b'exports('+h.encode()+b')\n'
        else:
            header=h.encode()
    elif h.startswith('exports('):
        header=b'HBE1'+e.u(65535)+h.encode()+b'\n'
    else:
        header=b'HBR1' if h=='bounded' else b''
    return dict(path=row['path'],source=row['source'],output=output,header=header.hex(),
                output_bytes=row.get('bytes',{5:82768,11:30584,12:6512,13:18608,24:25912}.get(i)),core=row.get('core'),route=row['route'])


def manifest(args):
    raw=e.pin(args.ledger,LEDGER)
    rows=list(map(json.loads,raw.splitlines()))
    src=e.pin(args.root/'experiments/hia_runtime_corpus/sources.jsonl',SOURCES)
    need(len(rows)==791 and [[r['path'],r['source'],r['route']] for r in rows]==
         list(map(json.loads,src.splitlines())),'source correspondence')
    names=sorted(p.relative_to(args.runtime).as_posix() for p in args.runtime.rglob('*.hepta'))
    need(names==[r['path'] for r in rows],'Runtime revision')
    for row in rows:
        e.pin(args.runtime/row['path'],row['source'])
    return [meta(i,row) for i,row in enumerate(rows)]


def source(i):
    row=e.rows[i]
    return e.pin(batch/row['path'],row['source'])


@contextmanager
def setup(args):
    global e,batch,tool
    batch=args.runtime
    helper=args.root/'experiments/hia_extension_entries'
    need(sha256((helper/'extension.py').read_bytes()).hexdigest()==ENTRY,'observer source')
    sys.path.insert(0,str(helper))
    import extension as base
    e=base
    current=manifest(args)
    with patch.object(e,'inventory',lambda root:current),e.setup(args):
        tool=e.entry.private(e.entry.SCRATCH/'hia-dispatch',e.pin(args.dispatch,DISPATCH))
        with patch.object(e,'source',source):
            yield


def trial(i):
    with patch.object(e.entry,'COMPILER_PATH',tool):
        if i not in (5,11,12,24):
            return e.Trial(i)
    # These routes have a different buffer limit or permit the first symbol at byte zero.
    from check_link import parts
    t=object.__new__(e.Trial)
    t.idx=i
    t.row=e.rows[i]
    t.path=t.row['path']
    t.raw=source(i)
    with patch.object(e.entry,'COMPILER_PATH',tool):
        t.program,obj=e.compile_only(t.row,t.raw)
    t.body,t.symbols,relocs=parts(obj)
    need(not relocs and t.symbols and all(0<=x<len(t.body) for x in t.symbols.values()),'ELF symbols')
    t.kind='relocatable'
    t.checks=[]
    t.abi={f['name']:[p['type'] for p in f['params']]+f['returns']
           for f in t.program.as_dict()['functions'] if f['name'] in t.symbols}
    need(t.abi.keys()==t.symbols.keys(),'ABI')
    return t


def memory_cases():
    q=e.q
    return {
      4:(b'HPF32PG1'+q(1,1,0,32,0,0,0)+bytes.fromhex('0000803f')*2,4),
      5:(q(5274080499261789015,1,1,0,0,1,0,0,0,15,0,0,0,0,0,0,1,15,0,0,0,0,0,0),80),
      6:(b'WSPCVR01'+q(1,1,1,1,1,1<<20,0,5,1),128),
     15:(b'HSTEP001'+q(1,1,0,0,0,0,0,0,3,0,1,1,1,0,0),80),
     16:(b'HPWORD49'+q(1,1,0,64,0,0,0,0x3ff0000000000000,0x3ff0000000000000),8),
     17:(b'NDUREC01'+q(1,1,0,10,4,0,0,1,6,2147483648),80),
     18:(b'HIAASWI1'+q(1,1,72,64,6,0,0,0,0,0,0,0,0,0,49,0),128),
     19:(b'HWSPRCH1'+q(1,1,0,0,24,8,0,0,0,0),72),
     24:(q(3544416750144804680,1,1,1,104,1,0,0,3,1,0,1,0,0,7,0,0,0,0,0,0),160),
    }

def returned(offset=0,stack=0):
    # Return the caller's snapshots followed by the full scalar register.
    hx,u=bytes.fromhex,e.u
    restore=hx('48 81 c4')+u(stack) if stack else b''
    return restore+hx('5a 48 89 82')+u(offset)+hx('b8')+u(offset+8)+hx('c3')


def scalar(t,name,args,label):
    hx,q,u=bytes.fromhex,e.q,e.u
    need(0<=len(args)<=128 and len(args)+1==len(t.abi[name]),'arity')
    expected,_,ticks=t.reference(name,args,3_000_000)
    spill=args[6:]
    odd=len(spill)%2
    code=hx('52')+(hx('48 83 ec 08') if odd else b'')
    for v in reversed(spill):
        code+=hx('48 b8')+q(v)+hx('50')
    for reg,v in zip(['48 bf','48 be','48 ba','48 b9','49 b8','49 b9'],args):
        code+=hx(reg)+q(v)
    tail=returned(stack=(len(spill)+odd)*8)
    code+=hx('e8')+u(len(tail)+t.symbols[name])+tail
    wire=q(*args) if args else b''
    row=t.compare(code,wire,q(expected),label,name,ticks,3_000_000,False)
    row.update(result=expected,words=len(args))
    return expected


def memory(t,label,raw,extent,denied):
    hx,q,u,G=bytes.fromhex,e.q,e.u,e.GUARD
    name,=t.symbols
    need(t.abi[name]==['readbuf','mutbuf','u32'] and 0<len(raw)<=65535 and 0<extent<=65535,'memory ABI')
    old=b'I'*extent
    status,(_,out),ticks=t.reference(name,[raw,old],3_000_000)
    before=G+raw+G+old+G
    after=G+raw+G+bytes(out)+G
    code=hx('52 48 89 fe 48 89 d7 b9')+u(len(before))+hx('f3 a4 48 8d 7a 10 be')+u(len(raw))
    code+=hx('48 8d 92')+u(len(raw)+32)+hx('b9')+u(extent)
    tail=returned(len(before))
    code+=hx('e8')+u(len(tail)+t.symbols[name])+tail
    row=t.compare(code,before,after+q(status),label,name,ticks,3_000_000,denied)
    row.update(request=e.digest(raw),output=e.digest(out),status=status,extent=extent,
               changed=sum(a!=b for a,b in zip(old,out,strict=True)))
    return status,bytes(out)


def exercise_memory(t,i):
    raw,extent=memory_cases()[i]
    ok,after=memory(t,'typed-record',raw,extent,False)
    error,unchanged=memory(t,'wrong-tag',bytes([raw[0]^1])+raw[1:],extent,True)
    prefix={
       4:bytes.fromhex('0000803f'), 5:b'WSPSEL1O'+e.q(-1,-1), 6:b'WSPCVO01',
       15:b'HSTEPRES',16:e.q(0x3ff0000000000000),17:b'NDURSO01',
       18:b'HIAASWO1',19:b'HWSPRCO1',24:b'HWSPAO01',
    }[i]
    need(ok==int(i==5) and after.startswith(prefix),'typed response')
    need(error==2 and unchanged==b'I'*extent,'early refusal')
    return 'selection-empty' if i==5 else 'memory'


def exercise_scalar(t):
    k=t.idx
    if k==789:
        seed=scalar(t,'ndu_eprocess_initial',[4,1,8,3],'initial')
        grown=scalar(t,'ndu_eprocess_step',[seed,8,4,1,8,3],'grow')
        zero=scalar(t,'ndu_eprocess_step',[seed,0,4,1,8,3],'zero')
        status=[scalar(t,'ndu_eprocess_status',[x,4,1,8,3],'status-'+str(x)) for x in (grown,2048)]
        need((seed,grown,zero,status)==(256,409,0,[0,1]),'integer update')
        return 'transition'
    if k==11:
        for name,sig in t.abi.items():
            n=len(sig)-1
            for j,values in enumerate([[0]*n,[1]*n,list(range(n))]):
                scalar(t,name,values,name+'-'+str(j))
        return 'wide-abi'
    name,=t.symbols
    cases={
        0:[([x],(x+1)%256) for x in (0,11,255)],
        2:[([x],(x*3+7)%256) for x in (0,11,255)],
        9:[([12,1,2,2,3,31],1),([12,1,2,2,3,30],0)],
       10:[([1,1,1,1,1,1],5),([1,1,1,2,1,1],7)],
       12:[([0]*14+[49,0,0,0],0),([0]*14+[63,0,1,0],2559)],
       22:[([32,32,0,0,1,1],1),([32,0,24,0,1,1],0)],
    }[k]
    for i,(args,expected) in enumerate(cases):
        need(scalar(t,name,args,'vector-'+str(i))==expected,'integer reference')
    return 'scalar'


def loans():
    from check_link import verify,parts
    from limits import limited
    q=e.q
    # The original fixture has a nullary entry and imports calloc and free.
    with patch.object(e.entry,'COMPILER_PATH',tool):
        program,obj=e.compile_only(e.rows[1],source(1))
    t=object.__new__(e.Trial)
    t.program=program
    t.body,t.symbols,imports=parts(obj)
    need(imports==[(58,'calloc'),(177,'calloc'),(377,'free'),(398,'free')],'ownership fixture')
    t.abi={'work':['u8']}
    from hepta.hia_program_runtime import _Machine
    machine=_Machine(program,3_000_000,1<<20,None,128)
    expected,=machine.invoke(machine.functions['work'],[])
    steps=machine.steps
    facts=machine.resources()
    need(expected==0 and facts['allocations']==facts['frees']==2 and
         facts['owners_created']==facts['owners_dropped']==2 and
         facts['loans_started']==facts['loans_ended']==2 and
         not any(facts[k] for k in ('live_bytes','live_owners','live_local_loans')),'zeroed allocation')
    def trusted(name,origin,src,output):
        data=e.entry.build(tool,e.pin(origin/name,src))
        need(e.digest(data)==output,name)
        return data
    d=e.exp/'hia_x64_allocator'
    alloc=trusted('emit.hepta',d,'2736edbffba8b1b4a92ecdc9217492e165cc447e585112ac28dbffdabbfb1494',
                  '3a9ec7f2207d52741af3c463020f53c5e9f4edf9d14d9f1568b5f7630aa8bc00')
    size=trusted('size.hepta',d,'3b54236e10b9fd5fda442a870fe8973e441c611f7b22f1d3531836a69123398d',
                 'a303460630f168e3e8b0262457864486f212f303e4644b8b90a8696c21b239e8')
    link=trusted('elf_static_linker.hepta',e.root/'examples/hia_bootstrap',
                 '39ce26a2f3e0e1c00f7cd1ffb99bb86c874ea58ea56ae58c8a779258b9ce905f',
                 '86b554f693c3d04092b5940529d2be2bd3d2f2b24e30b8085ac96476955d7dca')
    scratch=e.entry.SCRATCH
    linker=e.entry.private(scratch/'linker',e.entry.filtered(link))
    allocator=e.entry.private(scratch/'allocator',alloc)
    support=e.entry.build(allocator,b'HIAALC01'+q(1))
    need(e.digest(support)=='6eed00d4fa4a41a37824d4d862dfaf37a43b2ccee60a81aa479f17a55add8463','allocator')
    checks=[]
    for i,want in enumerate((expected,expected+1)):
        caller=e.entry.build(allocator,b'HIAALC01'+q(2,1,want,4,0,0,0,0,0)+b'work')
        code,symbols,calls=parts(caller)
        hx=bytes.fromhex
        ref=hx('53 48bb')+q(1)
        for ins in ('48bf','48be','48ba','48b9','49b8'):
            ref+=hx(ins)+q(0)
        ref+=hx('e800000000 48ba')+q(want)+hx('4839d0 0f850d000000 48ffcb 0f85adffffff 31c05bc3 48b80100000000000000 5bc3')
        need(symbols=={'hia_probe':0} and calls==[(62,'work')] and code==ref,'caller')
        objects=[caller,obj,support,size]
        payload=b'HIALNK01'+q(4,9,0)+b'hia_probe'+b''.join(q(len(x))+x for x in objects)
        image=e.entry.build(linker,payload)
        verify(objects,image)
        path=e.entry.private(scratch/('alloc-call'+str(i)),image)
        p=limited(path)
        need(p.returncode==i and not p.stdout and not p.stderr,'allocation result')
        checks.append(dict(case='full-register-'+str(want),target=want,result=expected,steps=steps,
                           match=i==0,control=i!=0,exit_status=i,linked=e.digest(image)))
    return dict(index=1,path=e.rows[1]['path'],source=e.rows[1]['source'],image=e.digest(obj),abi=t.abi,
                core=e.rows[1]['core'],checks=checks,kind='nullary-allocation',vm_resources=facts)


def transform(t,i):
    q=e.q
    mib=1<<20

    def exact(name,raw,expected,cap=131072):
        n,o,_,c=t.buffers(name,raw,cap,cap)
        need(n==len(expected) and o[:n]==expected,('memory transform',i,name,n))
        c['used']=e.digest(o[:n])
        return bytes(o[:n])

    def reject(name,raw):
        n,_,_,_=t.buffers(name,raw,131072,131072,denied=True)
        need(n==0xffffffff,'refusal '+name)

    if i==225:
        for name,data in [('two-lf',b'ABC\nxyz\n'),('no-lf',b'no LF')]:
            lines=data.count(b'\n')+1
            raw=b'HSMC0001'+q(1,len(data),0,0,0,0,0)+data
            n,o,w,_=t.buffers(name,raw)
            need(n==0 and o[:40]==b'HSMI0001'+q(1,lines,len(data),lines) and
                 w[:24]==q(len(raw),lines,len(data)),'source-map line count')
    elif i==273:
        for v,want in [(0,b'0.0'),(0x3fc00000,b'1.5'),(0x7fc00000,b'null')]:
            exact('f32-'+hex(v),b'HJF32001'+q(v),want)
    elif i==275:
        base=b'HRCODEC1'
        encoded=exact('encode',base+q(7,0)+b'abc',b'YWJj')
        exact('decode',base+q(8,0)+encoded,b'abc')
        reject('unknown-codec',base+q(11,0)+b'abc')
    elif i==421:
        exact('decode-response',b'HRCODEC1'+q(4,0)+b'YWJj',b'HBRDS001'+bytes(48)+q(3)+b'abc')
    elif i==497:
        raw=b'HRGAST01'+q(1,3)+b'abc'
        n,_,_,_=t.buffers('small-work',raw,131072,131072,denied=True)
        need(n==0xfffffffe,'small scratch')
        n,_,w,_=t.buffers('memory-request',raw,2*mib,2*mib)
        need(n==0xffffffe0 and w[:16]==b'HRGOWN01'+q(1),'first handoff')
        return 'handoff-only'
    elif i==500:
        from hepta.hia_program_runtime import HIAProgramBudgetExceeded
        raw=b'HRGDAT01'
        for limit in (3_000_000,14_000_000):
            try:
                t.reference('f0',[raw,bytes(2*mib),bytes(2*mib)],limit)
            except HIAProgramBudgetExceeded as x:
                need('E_HIA_BUDGET_STEPS' in str(x),'budget cause')
            else:
                raise ValueError('old budgets')
        n,o,_,c=t.buffers('table',raw,2*mib,2*mib,budget=40_000_000)
        need(n==171683 and o[:16]==b'HRGSET01'+q(n) and
             e.digest(o[:n])=='2f88dcfcd1f679869d98b1ef9aa6569da5a351505905d3e2cd2d805d36182ff0','table shape')
        c.update(used=e.digest(o[:n]),exhausted=[3_000_000,14_000_000])
    elif i in (544,545):
        data=b' { "n" : 2 } '
        exact('normalize',b'HSJVAL01'+q(1,len(data))+data,b'{"n":2}')
        reject('inconsistent-size',b'HSJVAL01'+q(1,0)+data)
        if i==545:
            exact('length-receipt',b'HJSVS002'+q(1,len(data))+data,b'HJSVR002'+q(0,7,0))
    elif i==587:
        base=b'HSTVER01'+q(1,2,3,4,5,6,7)
        exact('decimal-fields',base+q(8),b'2:3:4:5000000006:7000000008')
        reject('over-billion',base+q(1_000_000_000))
    else:
        raise ValueError('no fixture')
    return 'transform'


def selected():
    # All input and image hashes come from the immutable ledger, not caller flags.
    ids=[0,1,2,4,5,6,9,10,11,12,15,16,17,18,19,22,24,789,
         225,273,275,421,497,500,544,545,587]
    rows=e.rows
    def identity(r):
        return r['source'],r['header'],r['output'],r['core']
    chosen={identity(rows[i]):i for i in ids}
    need(len(chosen)==len(ids),'redundant test')
    return {i:chosen[identity(row)] for i,row in enumerate(rows) if identity(row) in chosen}


def run(i,j):
    if i==j==1:
        return loans()
    t=trial(i)
    if j in memory_cases():
        kind=exercise_memory(t,j)
    elif j in (0,2,9,10,11,12,22,789):
        kind=exercise_scalar(t)
    else:
        kind=transform(t,j)
    result=t.report()
    result.update(kind=kind,fixture=j)
    return result


def main():
    with setup(parse()):
        for index,fixture in selected().items():
            record=run(index,fixture)
            print(json.dumps(record,sort_keys=True,separators=(',',':')),flush=True)


if __name__=='__main__':
    main()
