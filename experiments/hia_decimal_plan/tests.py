"""Adversarial register motion, graph and checked byte access cases."""
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys
import tempfile

sys.path.insert(0,str(Path(__file__).resolve().parent))
from paths import env,body,require

SWAP=b"""hia-asm.v1 hepta.hia.program.v8 register_cases
fn swap(a:u32,b:u32) -> (u32,u32) effects() entry(e)
block e(a:u32,b:u32)
  ret(b,a)
end
fn test(p:readbuf) -> (u32) effects(read,trap) entry(e)
block e(p:readbuf)
  size:usize = buffer.len(p)
  n:u32 = int.cast(size) {"mode":"wrap"}
  a:u32 = const() {"value":11}
  b:u32 = const() {"value":23}
  jump loop(a,b,n)
block loop(x:u32,y:u32,k:u32)
  zero:u32 = const() {"value":0}
  more:bool = compare.gt(k,zero)
  branch more step(y,x,k) finish(x,y)
block step(i:u32,j:u32,c:u32)
  one:u32 = const() {"value":1}
  d:u32 = int.sub.wrap(c,one)
  jump loop(i,j,d)
block finish(u:u32,v:u32)
  m:u32,l:u32 = call(u,v) {"function":"swap"}
  total:u32 = int.add.wrap(u,l)
  result:u32 = int.sub.wrap(total,m)
  ret(result)
end
"""
TRAP=b"""hia-asm.v1 hepta.hia.program.v8 load_cases
fn test(p:readbuf) -> (u32) effects(read,trap) entry(e)
block e(p:readbuf)
  offset:usize = const() {"value":1}
  byte:u8 = buffer.load(p,offset)
  value:u32 = int.cast(byte) {"mode":"wrap"}
  ret(value)
end
"""


def cases(tmp):
    env.snapshot(tmp)
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program import verify_program
    from register_core import Literal,Plan,shuffle
    from emulate import Machine,A,U,CODE
    total=0
    registers=(0,1,2,13,20,28)
    for mapping in product((*registers,Literal(100)),repeat=len(registers)):
        state={x:x for x in registers}
        moves=list(shuffle(dict(zip(registers,mapping,strict=True))))
        for d,s in moves:
            state[d]=s if isinstance(s,Literal) else state[s]
        require(tuple(state[i] for i in registers)==mapping and len(moves)<=9,"nonparallel edge")
        total+=1
    def plan(src):
        p=verify_program(assemble_program(src))
        obj,info=Plan(p,"test").build("subject")
        return Machine(body(obj,"subject")),info
    swap,_=plan(SWAP)
    for i in range(257):
        want=(2*23-11 if i%2 else 2*11-23)&0xffffffff
        require(swap.call(bytes(i),i%2)==want,"edge or multi-return")
        swap.preserved()
    trap,meta=plan(TRAP)
    require(trap.call(b"ab",False)==98,"wrong read")
    trap.preserved()
    try:
        trap.call(b"a",False)
    except U.UcError as e:
        require(e.errno==U.UC_ERR_EXCEPTION and trap.m.reg_read(A.UC_ARM64_REG_PC)==CODE+meta["trap"],
                "unexpected fault")
    else:
        raise ValueError("unchecked byte")
    # Exceed the register cap while preserving a valid verified Core.
    prefix=TRAP[:TRAP.index(b"  byte:u8")]
    lines=[f'  v{i}:u8 = buffer.load(p,offset)' for i in range(24)]
    acc="v0"
    for i in range(1,24):
        lines.append(f'  s{i}:u8 = int.add.wrap({acc},v{i})')
        acc=f"s{i}"
    pressure=prefix+("\n".join(lines)+"\n").encode()+TRAP[TRAP.index(b"  value:u32"):].replace(b"(byte)",b"(s23)")
    reject=0
    for case,reason in ((pressure,"insufficient live registers"),(TRAP.replace(b'"wrap"',b'"checked"'),"checked cast")):
        p=verify_program(assemble_program(case))
        try:
            Plan(p,"test").build("bad")
        except ValueError as e:
            require(reason in str(e),"wrong rejection")
            reject+=1
        else:
            raise ValueError("unsupported graph admitted")
    return dict(parallel_assignments=total,swap_lengths=257,out_of_bounds_traps=1,unsupported_verified_graphs=reject)


if __name__=="__main__":
    with tempfile.TemporaryDirectory() as tmp:
        print(json.dumps(cases(Path(tmp)),indent=2,sort_keys=True))
