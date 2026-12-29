# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check the native HIA proposer, complete product byte meter and strict all-product decision."""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from native_size import CHECKER, COMPILER, GOAL, IMAGE, preview, product_size, select
from rename import EXAMPLE, digest, pinned, require, wire
from batch_preview import preview as independent


def run(root,tool,checker,compiler,meter,extractor):
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program,render_assembly
    pinned(tool,IMAGE)
    source=(HERE/"batch-example.hia.inc").read_bytes()
    subset=json.loads((HERE/"native-size-indexes.json").read_bytes())
    checks,denied=[],[]
    cost,control_cost=Counter(),Counter()
    policy=Counter()
    for n in (1,2,3,4):
        expected=struct.pack("<Q",107)
        for sizes in product((1,106,107,108),repeat=n):
            words=[(expected,struct.pack("<Q",m)) for m in sizes]
            answer=select(tool,words,control_cost)
            require(answer["take_candidate"]==all(m<107 for m in sizes) and
                    answer["strictly_smaller"]==sum(m<107 for m in sizes),"all-product policy")
            policy[str(n)]+=1
    for n in (1,7,8,9,255,256,65535,65536,524288,1048575):
        require(product_size(tool,b"x"*n,control_cost)==struct.pack("<Q",n),"native product meter")
    for label,raw,goal,pin,indexes,reason in [
            ("wrong_goal",source,"speed",digest(source),None,"unsupported_goal"),
            ("stale",source,GOAL,"0"*64,None,"source_identity"),
            ("repeat",source,GOAL,digest(source),[1,1],"repeated_index"),
            ("negative",source,GOAL,digest(source),[-1],"site_index"),
            ("empty",source,GOAL,digest(source),[],"site_index"),
            ("past_end",source,GOAL,digest(source),[20],"site_index"),
            ("boolean",source,GOAL,digest(source),[True],"site_index")]:
        try:
            preview(tool,checker,compiler,raw,pin,goal,indexes)
        except ValueError as exc:
            require(str(exc)==reason,label)
            denied.append([label,reason])
        else:
            raise ValueError("unexpected "+label)
    def test(label,raw,indexes,expected):
        result=preview(tool,checker,compiler,raw,digest(raw),GOAL,indexes)
        cost.update(result["cost"])
        require(result["decision"]["saved_bytes"]==expected and
                result["decision"]["take_candidate"]==(expected>0) and
                result["selected"]==("candidate" if expected else "original"),label)
        if result["sites"]:
            other=independent(compiler,checker,meter,extractor,raw,digest(raw),GOAL,result["sites"])
            require(result["source"]==other["source"] and result["proof"]==other["proof"] and
                    result["core_sha256"]==other["core_sha256"] and
                    result["decision"]["original_bytes"]==other["original_bytes"] and
                    result["decision"]["candidate_bytes"]==other["candidate_bytes"] and
                    result["candidate_products"][0]["sha256"]==other["selected_product_sha256"],"three forms "+label)
        else:
            require(result["proof"] is None and result["original_products"]==result["candidate_products"]
                    and result["source"].encode()==raw and result["cost"]["compiler_calls"]==1,"empty selection")
        checks.append([label,digest(wire(result))])
        return result

    for version in range(6,10):
        author=source.replace(b"v9",("v"+str(version)).encode())
        canonical=render_assembly(assemble_program(author)).encode()
        for kind,raw in (("v1",canonical),("v2",author)):
            tag=kind+"-"+str(version)
            all_sites=test(tag+"-all",raw,None,144)
            sparse=test(tag+"-subset",raw,subset,72)
            test(tag+"-prefix",raw,list(range(16)),112)
            if version==9 and kind=="v2":
                require(all_sites==json.loads((HERE/"native-size-example.json").read_bytes()) and
                        sparse==json.loads((HERE/"native-size-subset.json").read_bytes()),"CLI samples")
    test("all-selected",source,list(reversed(range(20))),144)
    test("empty-after",all_sites["source"].encode(),None,0)
    test("no-sites",EXAMPLE.encode(),None,0)
    plain=(HERE/"payload-example.hia.inc").read_bytes().replace(b"pair,one",b"one,pair")
    test("unexported",plain,None,7)
    return dict(schema="hepta.experimental.hia.native-size-controls.v1",operator=IMAGE,checker=CHECKER,
                compiler=COMPILER,complete_requests=len(checks),policy_checks_by_count=policy,
                product_lengths=10,refusals=denied,ordered_checks=digest(wire(checks)),request_cost=cost,
                separate_controls=control_cost,three_form_recheck_cost_separate=True,
                drivers={n:digest((HERE/n).read_bytes()) for n in
                         ("native_size.py","native_size.hia.inc","native_size.sh","native_size_sample.sh",
                          "native-size-sample.tsv","native-size-example.json","native-size-subset.json",
                          "native-size-indexes.json","qualify_native_size.py","batch_preview.py",
                          "batch-example.hia.inc","payload-example.hia.inc","recent.hia.inc","commute.hepta",
                          "commute.py","size_batches.py","rename.py","bridge.py")},
                inputs_executed=False,products_loaded=False,writes_sources=False)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("root","tool","checker","compiler","meter","extractor"):
        parser.add_argument(name,type=Path)
    opts=parser.parse_args()
    print(json.dumps(run(*(p.resolve(strict=True) for p in vars(opts).values())),sort_keys=True,indent=2))
