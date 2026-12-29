# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check native suggestions independently against assembly maps, typed Core and exact exchanges."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from qualify_bindings import EMPTY, PAIR
from qualify_rename import FLOW, LOAN
from recent import IMAGE, inspect
from rename import digest, require, wire
from size_batches import compose
from commute import IMAGE as CHECKER, RULES

COMPUTE = """hia-asm.v2 hepta.hia.program.v9 arithmetic
exports(combine)
fn combine(a:u32,long_operand:u32) -> (bool) effects() entry(start)
block start(*)
  previous : u32 = int.sub.wrap(a,long_operand)
  # fake:u32 = int.mul.wrap(a,previous)  标签
  k:u32 = const 7
  l:u32 = const() {"value":9}

  add:u32 = int.add.wrap(a,previous)  # spelling
  mul:u32 = int.mul.wrap(k,add)
  and0:u32 = bit.and(l,mul)
  or0:u32 = bit.or(a,and0)
  z:u32 = bit.xor(a,or0)
  twice:u32 = int.add.wrap(z,z)
  active:bool = compare.eq(a,twice)
  flag:bool = compare.ne(a,twice)
  first:bool = bool.and(active,flag)
  last:bool = bool.or(flag,first)
  second:bool = compare.ne(active,last)
  ret(second)
end
"""
CALL = """hia-asm.v2 hepta.hia.program.v9 unambiguous
exports(step)
fn echo(a:u32) -> (u32) effects() entry(start)
block start(*)
  ret(a)
end
fn step(a:u32,b:u32) -> (u32) effects() entry(start)
block start(*)
  x:u32 = call echo(a)
  y:u32 = int.add.wrap(b,x)
  z:u32 = call(a) {"function":"echo"}
  sum:u32 = int.add.wrap(y,z)
  ret(sum)
end
"""
BARRIER = """hia-asm.v2 hepta.hia.program.v9 zero_output
fn f(a:u8,b:u8,out:mutbuf) -> (u8) effects(write,trap) entry(start)
block start(*)
  index:usize = const 0
  value:u8 = int.add.wrap(a,b)
  _ = buffer.store(out,index,value)
  changed:u8 = bit.or(a,value)
  ret(changed)
end
"""


def run(root,reader,checker):
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    reports = []
    operations = Counter()
    total = 0
    plans = [
        ("branches",FLOW,0),("borrow",LOAN,0),("empty",EMPTY,0),("calls",CALL,2),
        ("no_output",BARRIER,0),
        ("pair",PAIR.replace("  ret(q)","  extra:u8 = int.add.wrap(a,q)\n  ret(extra)"),0),
        ("tuple_resets",PAIR.replace("  p:u8,", "  initial:u8 = int.sub.wrap(a,b)\n  p:u8,")
                            .replace("  ret(q)","  extra:u8 = int.add.wrap(a,initial)\n  ret(extra)"),0),
        ("example",(HERE/"batch-example.hia.inc").read_text(),20),
        ("loop",(HERE/"whole-example.hia.inc").read_text(),0),
    ]
    for version in range(6,10):
        module = COMPUTE.replace("v9", "v"+str(version))
        plans.append(("compute-"+str(version),module,9))
        plans.append(("comments-"+str(version),module.replace("  ","\t").replace("\n","\r\n").rstrip(),9))
    for label,text,expected in plans:
        old = None
        for version,raw in ((2,text.encode()),(1,render_assembly(assemble_program(text)).encode())):
            result = inspect(reader,raw,digest(raw))
            require(result["count"]==expected and result["native_bytes"]==8+expected*56,label)
            summary = [result["core_sha256"],result["sites"]]
            if label=="example" and version==2:
                require(result == json.loads((HERE/"recent-example.json").read_bytes()),"example")
            operations.update(result["operations"])
            total += expected
            if expected:
                candidate,proof = compose(checker,raw,digest(raw),result["sites"])
                require(proof["checked_sites"]==expected and proof["exact_source_inverse"],"composition")
                summary.append(proof["candidate_core_sha256"])
                revised = inspect(reader,candidate,digest(candidate))
                require(revised["count"]==0,"remaining native suggestions")
            if old is not None:
                require(old==summary,"surface mismatch "+label)
            old = summary
            reports.append([label,version,digest(wire(result)),digest(wire(summary))])
    require(set(operations)==set(RULES),"operation coverage")
    try:
        inspect(reader,COMPUTE.encode(),"0"*64)
    except ValueError as exc:
        require(str(exc)=="source_identity","stale refusal")
    else:
        raise ValueError("stale accepted")
    return dict(schema="hepta.experimental.hia.recent-controls.v1",native_reader=IMAGE,native_checker=CHECKER,
                modules=len(reports),checked_sites=total,checked_offsets=7*total,
                checked_operations=operations,stale_refused=True,ordered_checks=digest(wire(reports)),
                inputs_executed=False,writes_sources=False,products_loaded=False,
                drivers={n:digest((HERE/n).read_bytes()) for n in
                         ("recent.py","recent.sh","recent.hia.inc","recent-example.json","qualify_recent.py",
                          "qualify_rename.py","qualify_bindings.py","whole-example.hia.inc","batch-example.hia.inc",
                          "size_batches.py","commute.py","commute.hepta","commute_rules.py","rename.py","bridge.py")})


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for arg in ("root","reader","checker"):
        cli.add_argument(arg,type=Path)
    opts = cli.parse_args()
    print(json.dumps(run(*(p.resolve(strict=True) for p in vars(opts).values())),indent=2,sort_keys=True))
