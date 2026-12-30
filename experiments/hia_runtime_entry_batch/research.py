"""Separate fp64 experiment. The standard verifier/VM does not accept this dialect."""
from pathlib import Path
from struct import pack,unpack
import json
import runpy
import sys

sys.path.insert(0,str(Path(__file__).resolve().parent))
import batch
from batch import need

NAME='hia_residual85_f64_alpha1_v1'
INPUT='fb1ebf6b20c72edef76240dd5058cc603719b0d653cb19fff1688af1e0e720aa'
OBJECT='22dde01c209fd59a41ec9eca5b2686caba75d10935fcb3dee03ae21177fccedd'
CASES='40d4ade87fb88e8bb5f87c4f0e6f203c90e0f11c68d9e3758448ef3393ad00ce'
SHAPE='131ddbdfb8718ca9a9a15afdb6378862ac82321839c4c8f4edd0ce8b6f5f06e1'


def prepare():
    from check_link import parts
    from hepta.hia_agent_assembly import assemble_program
    raw=batch.rt.source(13)
    need(e.digest(raw)==INPUT,'fixed research fixture')
    obj=e.entry.build(batch.rt.tool,b'HBF1'+raw)
    need(e.digest(obj)==OBJECT and len(obj)==18608,'fixed emitted object')
    t=object.__new__(e.Trial)
    t.idx=13
    t.row=e.rows[13]
    t.path=t.row['path']
    t.abi={NAME:['readbuf','mutbuf','u32']}
    t.kind='fp64-research'
    t.body,t.symbols,fixes=parts(obj)
    t.checks=[]
    need(t.symbols=={NAME:17619} and not fixes and len(t.body)==17921,'fp64 export')
    # Only the reference decoder uses v9 structural placeholders. The native
    # path above always receives the complete unchanged HBF1 research source.
    shape=raw.replace(b'fp64_words_research.v1',b'v9')
    for stem,count in [(b'add',3),(b'mul',2)]:
        opcode=b'f64.bits.'+stem+b'.rne'
        proxy=b'int.'+stem+b'.wrap'
        need(proxy not in raw and raw.count(opcode)==count,'unambiguous placeholder')
        shape=shape.replace(opcode,proxy)
    t.program=assemble_program(shape)
    need(e.digest(t.program.canonical_bytes)==SHAPE,'reference layout')
    return t


def evaluate(t,packet,old,budget):
    from hepta.hia_program_runtime import _Machine,_Owner,_View
    class WithBinary64(_Machine):
        def operation(self,ins,env,depth):
            op=ins['op']
            if op not in ('int.add.wrap','int.mul.wrap'):
                return super().operation(ins,env,depth)
            x,y=unpack('<dd',pack('<QQ',*(env[k] for k in ins['args'])))
            value=x+y if op=='int.add.wrap' else x*y
            out,=ins['out']
            need(out['type']=='u64','binary64 destination')
            env[out['name']]=int.from_bytes(pack('<d',value),'little')
    machine=WithBinary64(t.program,budget,1<<20,None,128)
    a,b=bytearray(packet),bytearray(old)
    n,=machine.invoke(machine.functions[NAME],[_View(_Owner(-1,a),False),_View(_Owner(-2,b),True)])
    facts=machine.resources()
    need(not any(facts.values()) and a==packet,'VM effects')
    return n,bytes(b),machine.steps


def check(t,label,packet,expected,status):
    u,q,hx,G=e.u,e.q,bytes.fromhex,e.GUARD
    old=b'\xa5'*len(expected)
    before=G+packet+G+old+G
    need(0<len(packet)<=377592 and 0<len(old)<=737344 and len(before)+8<8<<20,'bounded packet')
    rows=max(0,(len(packet)-760)//736)
    budget=3_000_000+128*85*min(rows,512)
    n,out,steps=evaluate(t,packet,old,budget)
    need((n,out)==(status,expected),('independent arithmetic',label,n,status))
    after=G+packet+G+expected+G
    # Observe the original read slice, three canaries, all mutable bytes and
    # the full integer return register under the existing filtered adapter.
    code=hx('52 48 89 fe 48 89 d7 b9')+u(len(before))+hx('f3 a4 48 8d 7a 10 be')+u(len(packet))
    code+=hx('48 8d 92')+u(len(packet)+32)+hx('b9')+u(len(old))
    tail=batch.rt.returned(len(before))
    code+=hx('e8')+u(len(tail)+t.symbols[NAME])+tail
    row=t.compare(code,before,after+q(status),label,NAME,steps,budget,bool(status))
    row.update(request=e.digest(packet),output=e.digest(expected),status=status,extent=len(expected),
               changed=sum(a!=b for a,b in zip(old,expected,strict=True)))
    (e.entry.SCRATCH/('case-13-'+str(len(t.checks)-1))).unlink()


def main():
    global e
    args=batch.parse()
    need(args.part==0 and args.of==1,'single entry')
    with batch.setup(args):
        e=batch.e
        t=prepare()
        fixtures=e.exp/'hia_fp64_words/cases.py'
        e.pin(fixtures,CASES)
        items=runpy.run_path(str(fixtures))['cases']()
        for name,(packet,expected,status) in items:
            check(t,name,packet,expected,status)
        result=t.report()
        need(len(t.checks)==20,'all fixtures')
        result.update(category='experimental-fp64',reference_shape=SHAPE,fixture_source=CASES)
        print(json.dumps(result,sort_keys=True,separators=(',',':')),flush=True)


if __name__=='__main__':
    main()
