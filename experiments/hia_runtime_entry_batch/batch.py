"""Offline bounded memory control tests for the remaining fixed Runtime entries."""
from argparse import ArgumentParser
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import json
import re
import sys

HERE=Path(__file__).resolve().parent
FIRST='83832c1aaf2d758cd7ec8bf5b20644c045422797851b01e544c68e546a8ea754'
PATHS='6c1ae05e952817c0d81b43931a9ff13400b64e560da94bf10cb63cba067f2983'
ABI=['readbuf','mutbuf','mutbuf','u32']
MIB=1<<20


def parse():
    cli=ArgumentParser(description=__doc__)
    for k in ('root','runtime','ledger','compiler','dispatch','scratch','first'):
        cli.add_argument('--'+k,type=lambda x:Path(x).resolve(strict=True),required=True)
    cli.add_argument('--part',type=int,default=0)
    cli.add_argument('--of',type=int,default=1)
    return cli.parse_args()


def need(ok,msg):
    if not ok:
        raise ValueError(msg)


@contextmanager
def setup(args):
    global e,rt,tools
    tools=None
    need(0<=args.part<args.of<=64,'part')
    need(sha256((args.first/'run.py').read_bytes()).hexdigest()==FIRST,'support')
    sys.path.insert(0,str(args.first))
    import run
    rt=run
    with rt.setup(args):
        e=rt.e
        old=e.pin(args.first/'paths.jsonl',PATHS)
        pending={r['index']:r for r in map(json.loads,old.splitlines())
                 if r['group'] in ('no-fixture','different-source')}
        need(len(pending)==630,'selection')
        for i,r in pending.items():
            need(r['path']==e.rows[i]['path'] and r['form'] in ('flat','elf-object') and
                 r['abi']=={('f16' if i==397 else 'f0'):ABI},'reviewed ABI')
        yield pending


PURE=set(('int.add.wrap int.cast int.shr.checked int.shl.checked int.mul.wrap int.sub.wrap '
          'int.div.checked int.rem.checked compare.lt compare.gt compare.ge compare.le '
          'compare.eq compare.ne bit.or bit.xor bit.and bool.or bool.and select call const '
          'buffer.len buffer.load buffer.store buffer.fill_range buffer.copy_range '
          'buffer.move_within buffer.copy buffer.load.u64.le buffer.store.u64.le '
          'borrow.read loan.end').split())
ALLOC={'borrow.mut','buffer.try_new','owner.drop'}


def allocator_tools():
    q=e.q
    def trusted(name,origin,src,output):
        data=e.entry.build(rt.tool,e.pin(origin/name,src))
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
    return allocator,linker,support,size


def bind_object(t,obj):
    from check_link import verify,parts
    from struct import unpack_from
    q=e.q
    code,exports,imports=parts(obj)
    need(exports=={'f0':0} and {n for _,n in imports}=={'calloc','free'},'allocator ABI')
    global tools
    if tools is None:
        tools=allocator_tools()
    allocator,linker,support,size=tools
    # The scalar dummy symbol supplies the required entry for structural verification only.
    # Neither that dummy nor the resulting stand-alone ELF is run.
    caller=e.entry.build(allocator,b'HIAALC01'+q(2,1,0,2,0,0,0,0,0)+b'f0')
    objects=[caller,obj,support,size]
    payload=b'HIALNK01'+q(4,9,0)+b'hia_probe'+b''.join(q(len(x))+x for x in objects)
    image=e.entry.build(linker,payload)
    fixes=verify(objects,image)
    start=(256+len(parts(caller)[0])+15)&~15
    end=unpack_from('<Q',image,96)[0]
    need(start+len(code)<end and image[start:start+16]==code[:16],'linked text')
    t.body=image[start:end]
    t.linked=dict(sha256=e.digest(image),begin=start,end=end,relocations=fixes,imports=len(imports))


def prepare(i,description):
    t=object.__new__(e.Trial)
    t.idx=i
    t.row=e.rows[i]
    t.path=t.row['path']
    t.raw=rt.source(i)
    from unittest.mock import patch
    with patch.object(e.entry,'COMPILER_PATH',rt.tool):
        t.program,obj=e.compile_only(t.row,t.raw)
    doc=t.program.as_dict()
    is_object=i in (238,242,247,564)
    allowed=PURE|ALLOC if is_object else PURE
    seen={step['op'] for fn in doc['functions'] for b in fn['blocks'] for step in b['ops']}
    need(seen<=allowed,('unreviewed operations',seen-allowed))
    fn=doc['functions'][0]
    name=fn['name']
    t.abi={name:[p['type'] for p in fn['params']]+fn['returns']}
    need(t.abi==description['abi'] and 'exports' not in doc,'canonical ABI')
    t.symbols={name:0}
    t.checks=[]
    t.kind='flat'
    t.body=obj
    t.image=e.digest(obj)
    if is_object:
        bind_object(t,obj)
        return t
    prefix=e.entry.PROLOGUE
    if t.row['header']:
        need(t.row['header']==b'HBR1'.hex(),'protocol')
        prefix=prefix.replace(bytes.fromhex('e809000000'),bytes.fromhex('baa0ff3f00e809000000'))
    need(t.body.startswith(prefix),'entry prologue')
    return t


def pair(t,label,raw,o=65536,w=65536,budget=3_000_000):
    case=t.buffers(label,raw,o,w,budget=budget)
    n,a,b,trace=case
    trace.update(output_changed=len(a)-a.count(0),work_changed=len(b)-b.count(0))
    if 0<n<=len(a):
        trace['prefix']=e.digest(a[:n])
    path=e.entry.SCRATCH/('case-'+str(t.idx)+'-'+str(len(t.checks)-1))
    path.unlink()
    return case


def prior_state(t,label,raw,out,work,budget=3_000_000):
    o,w=len(out),len(work)
    need(o>0 and w>0 and o+w+max(4,len(raw))<=8*MIB,'state capacity')
    u,q,hx=e.u,e.q,bytes.fromhex
    name,=t.symbols
    status,(_,a,b),steps=t.reference(name,[raw,out,work],budget)
    # Input layout is packet, prior output, prior workspace. Copy those two
    # tails to the caller buffers and expose only the packet length to HIA.
    init=(hx('57 48 89 fe 48 81 c6')+u(len(raw))+hx('48 89 d7 b9')+u(o)+
          hx('f3 a4 4c 89 c7 b9')+u(w)+hx('f3 a4 5f be')+u(len(raw)))
    end=hx('48 83 c4 08 5e 5f 48 81 c7')+u(o)+hx('b9')+u(w)+hx('f3 a4 ab b8')+u(o+w+4)+hx('c3')
    code=init+hx('b9')+u(o)+hx('41 b9')+u(w)+hx('52 41 50 48 83 ec 08 e8')+u(len(end))+end
    c=t.compare(code,raw+out+work,bytes(a)+bytes(b)+u(status),label,name,steps,budget,False)
    c.update(capacity=[o,w],result=status,output=e.digest(a),state=e.digest(b),
             packet_bytes=len(raw),prior_output=e.digest(out),prior_state=e.digest(work),
             output_changed=sum(x!=y for x,y in zip(a,out)),work_changed=sum(x!=y for x,y in zip(b,work)))
    (e.entry.SCRATCH/('case-'+str(t.idx)+'-'+str(len(t.checks)-1))).unlink()
    return status,a,b,c


def inherited(t):
    i,q=t.idx,e.q
    if i in (111,435):
        for k,ident in enumerate((None,'d'*64)):
            state=bytearray(524288)
            state[:16]=q(12,0)
            if k:
                state[33024:33040]=q(35000,64)
                state[35000:35064]=ident.encode()
            raw=json.dumps(dict(native_helpers_sha256=ident,schema='hepta.hia.agent.proof-native-selection.v1'),
                           separators=(',',':')).encode()
            n,a,b,c=prior_state(t,'selection-'+str(k),b'',bytes(128),state)
            need(n==3 and a[:8]==q(len(raw)+1) and b[:8]==q(13) and
                 b[131072:131073+len(raw)]==b'\1'+raw,('provider',i,n,a[:8],b[131072:131148]))
            c.update(phase=13,selection=e.digest(raw))
            n,a,b,c=prior_state(t,'finalize-'+str(k),b'',a,b)
            need(n==3 and a[:8]==q(1) and b[:8]==q(14) and b[131072]==2,('finalize',i,n))
            c.update(phase=14)
    elif i in (145,438):
        for k,mode in enumerate((6,3)):
            state=bytearray(131072)
            state[:16]=q(mode,4294967265 if k else 0)
            if k:
                state[264:272]=q(10)
            n,a,b,c=prior_state(t,'notice' if k else 'observed',b'',bytes(128),state)
            phase,target=(100,5) if k else (7,3)
            need(n==6 and b[:24]==q(phase,0,target) and (not k or b[288:296]==q(2)),
                 ('dispatch',i,n,b[:24],b[288:296]))
            c.update(phase=phase,target=target)
    else:
        need(i in (150,442),'response')
        for k,size in enumerate((len(b'{"id":1,"jsonrpc":"2.0","result":{}}\n'),8389121)):
            state=bytearray(131072)
            state[:16]=q(1,size)
            n,a,b,c=prior_state(t,'too-long' if k else 'encoded',b'',bytes(128),state)
            good=n==6 and b[:24]==q(19,0,2) and b[232:256]==q(48*MIB,size,0)
            need(n==0 if k else good,('response',i,n,b[:24],b[232:256]))
            c.update(length=size)


def controls(i,description):
    t=prepare(i,description)
    state=i in (111,145,150,435,438,442)
    if state:
        inherited(t)
    else:
        for label,raw in [('empty',b''),('json-object',b'{}')]:
            pair(t,label,raw)
    r=t.report()
    for c in r['checks']:
        c.pop('denied')
    r['category']='state' if state else 'control'
    if hasattr(t,'linked'):
        r.update(linked=t.linked,format='elf-object')
    return r


def main():
    args=parse()
    failed=[]
    with setup(args) as rows:
        for i,r in rows.items():
            if i%args.of!=args.part:
                continue
            try:
                item=controls(i,r)
            except Exception as exc:
                failed.append(i)
                item=dict(index=i,path=r['path'],error=repr(exc)[:180])
            print(json.dumps(item,sort_keys=True,separators=(',',':')),flush=True)
    need(not failed,failed)


if __name__=='__main__':
    main()
