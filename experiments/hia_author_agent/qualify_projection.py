# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare the native operator with generated valid assembly and independently spelled expected changes."""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from native_size import CHECKER, IMAGE, proposal
from rename import digest,pinned,require,wire
from recent import IMAGE as READER, inspect

WIDTHS = (1,2,7,8,15,16,31,32,63,64,127,128)


def example(lengths,ending,selected):
    # Spell every exchanged argument directly from its generated name.
    # This oracle has neither source offsets nor access to any scanner.
    header = "hia-asm.v2 hepta.hia.program.v9 projection\n"
    body = []
    gaps = (",", " ,", ",\t", "  ,   ", "\t, ", " "*15+",\t"+" "*9)
    operations = ("bit.or","int.add.wrap","int.mul.wrap","bit.xor","bit.and")
    for i,(w,v) in enumerate(lengths):
        argument,previous = "x"*w,"p"*v
        first,second = (previous,argument) if i in selected else (argument,previous)
        gap = gaps[i%len(gaps)]
        op = operations[i%len(operations)]
        body.append(f"fn f{i}({argument}:u32,y:u32) -> (u32) effects() entry(start)\n"
                    f"block start(*)\n"
                    f"  {previous}:u32 = int.sub.wrap({argument},y)\n"
                    f"  c:u32 = const 1\n"
                    f"  # 标签 {i}: {argument},{previous}\n"
                    f"  z:u32 = {op}( {first}{gap}{second} )  # {previous},{argument}\n"
                    f"  ret(z)\nend\n")
    return (header+"".join(body)).rstrip().replace("\n",ending).encode()


def run(root,operator,checker,reader):
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program
    pinned(operator,IMAGE)
    pinned(checker,CHECKER)
    pinned(reader,READER)
    operations = Counter()
    cost = Counter()
    reports = []
    widths = list(product(WIDTHS,repeat=2))
    for ending in ("\n","\r\n"):
        source=example(widths,ending,set())
        initial=inspect(reader,source,digest(source))
        require(initial["count"]==len(widths),"every generated site")
        for position,(a,b) in zip(initial["positions"],widths,strict=True):
            l,r=position["left"],position["right"]
            require(l[1]-l[0]==a and r[1]-r[0]==b,"name lengths")
        for label,selection in (
                ("all",None),("explicit",list(reversed(range(len(widths))))),
                ("evens",list(range(0,len(widths),2))),("odds",list(range(1,len(widths),2))),
                ("edges",[0,15,16,31,32,63,64,127,128,143]),
                ("first",[0]),("last",[len(widths)-1])):
            indexes = list(range(len(widths))) if selection is None else selection
            expected=example(widths,ending,set(indexes))
            candidate,sites,available,original,proof=proposal(operator,checker,source,digest(source),selection,cost)
            require(candidate==expected and len(candidate)==len(source) and available==len(widths) and
                    sites==[initial["sites"][i] for i in sorted(indexes)] and
                    proof["exact_source_inverse"] and proof["all_other_core_fields_unchanged"] and
                    proof["candidate_core_sha256"]==assemble_program(expected).sha256,"projection "+label)
            revised=inspect(reader,candidate,digest(candidate))
            require(revised["sites"]==[s for i,s in enumerate(initial["sites"]) if i not in indexes],
                    "only unselected sites remain")
            operations.update(proof["laws"])
            reports.append([ending,label,original,digest(candidate),digest(wire(proof)),revised["native_sha256"]])
    return dict(schema="hepta.experimental.hia.projection-controls.v1",native_operator=IMAGE,checker=CHECKER,
                reader=READER,name_lengths=WIDTHS,ordered_length_pairs=len(widths),requests=len(reports),
                verified_sites=sum(operations.values()),operations=operations,projection_cost=cost,
                ordered_checks=digest(wire(reports)),discovery_calls=len(reports)+2,
                drivers={n:digest((HERE/n).read_bytes()) for n in
                         ("native_projection.py","native_decision.py","native-projection.json",
                          "native-projection.smt2","qualify_projection.py","native_size.py","recent.py",
                          "commute.py","rename.py","size_batches.py")},
                inputs_executed=False,products_loaded=False,writes_sources=False)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("root","operator","checker","reader"):
        parser.add_argument(name,type=Path)
    opts=parser.parse_args()
    print(json.dumps(run(*(p.resolve(strict=True) for p in vars(opts).values())),indent=2,sort_keys=True))
