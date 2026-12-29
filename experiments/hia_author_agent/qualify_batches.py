# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare simultaneous windows with sequential checked swaps across batch boundaries and source spellings."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from batch_preview import GOAL, MAX_SITES, preview
from commute import certify
from rename import digest, require, wire
from size_batches import compose, recent_results


def run(root,compiler,checker,meter,extractor):
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    tools = compiler,checker,meter,extractor
    text = (HERE/"batch-example.hia.inc").read_bytes()
    expected = json.loads((HERE/"batch-example.json").read_bytes())
    checked, measured, refused = [], [], []
    cost = Counter()

    def test(label, raw, sites):
        changed,proof = compose(checker,raw,digest(raw),sites)
        sequential = raw
        for start in range(0,len(sites),16):
            sequential,_ = certify(checker,sequential,digest(sequential),sites[start:start+16])
        require(changed == sequential and proof["batches"] == (len(sites)+15)//16 and
                proof["candidate_core_sha256"] == assemble_program(sequential).sha256 and
                proof["exact_source_inverse"] and proof["all_other_core_fields_unchanged"] and
                proof["cost"]["native_swap_calls"] == 2*proof["batches"], label)
        inverse,_ = compose(checker,changed,digest(changed),list(reversed(sites)))
        require(inverse == raw, "restoration "+label)
        checked.append([label,digest(wire(proof))])
        return changed

    sites = recent_results(assemble_program(text).as_dict())
    require(len(sites) == 20,"example")
    for version in range(6,10):
        author = text.replace(b"v9",("v"+str(version)).encode())
        canonical = render_assembly(assemble_program(author)).encode()
        results = []
        for kind,raw in (("v1",canonical),("v2",author)):
            result = preview(*tools, raw, digest(raw), GOAL)
            require(result["selected"] == "candidate" and result["saved_bytes"] == 144 and
                    result["proof"]["batches"] == 2, "selection")
            changed = test(kind+"-"+str(version),raw,list(reversed(sites)))
            require(changed == result["source"].encode(),"reversed request order")
            results.append(result)
            measured.append(digest(wire(result)))
            cost.update(result["cost"])
        require(results[0]["selected_product_sha256"] == results[1]["selected_product_sha256"],
                "assembly identity")
        if version == 9:
            require(results[1] == expected,"CLI example")
    qualified = text.replace(b"# end", "# 第一个窗口 end".encode()).replace(b"\n",b"\r\n").rstrip()
    test("comments-CRLF-no-terminating-newline",qualified,sites)
    test("interleaved",text,sites[1::2]+sites[::2])
    test("sparse",text,[s for i,s in enumerate(sites) if i not in (5,10,17)])
    # Duplicate whole functions, preserving identical local names and
    # distinct scopes. A single native window can cross a function boundary.
    doubled = text + text[text.index(b"fn step"):].replace(b"fn step(",b"fn later(")
    both = recent_results(assemble_program(doubled).as_dict())
    require(len(both)==40,"two functions")
    for n in (1,15,16,17,31,32,33,40):
        test("count-"+str(n),doubled,both[:n])
    # The original candidate is legal and larger when exchanged back.
    reverse = expected["source"].encode()
    result = preview(*tools,reverse,digest(reverse),GOAL,sites)
    require(result["selected"]=="original" and result["verdict"]=="larger" and
            result["source"].encode()==reverse and result["candidate"]["core_sha256"]==
            assemble_program(text).sha256, "strict shrinkage")
    cost.update(result["cost"])
    measured.append(digest(wire(result)))
    plain = (HERE/"payload-example.hia.inc").read_bytes().replace(b"pair,one",b"one,pair")
    result = preview(*tools,plain,digest(plain),GOAL)
    require(result["selected"]=="candidate" and result["saved_bytes"]==7,"direct")
    cost.update(result["cost"])
    measured.append(digest(wire(result)))
    for label,pin,objective,selection,reason in [
            ("duplicate_across_windows",digest(text),GOAL,sites+[sites[0]],"repeated_site"),
            ("wrong_function",digest(text),GOAL,sites[:16]+[dict(sites[-1],function="none")],"unknown_result"),
            ("wrong_block",digest(text),GOAL,sites[:16]+[dict(sites[-1],block="none")],"unknown_result"),
            ("unsupported",digest(text),GOAL,sites[:16]+[dict(sites[-1],output="a0")],"unsupported_operation"),
            ("stale","0"*64,GOAL,sites,"stale_source"),("goal",digest(text),"speed",sites,"unsupported_goal"),
            ("empty",digest(text),GOAL,[],"batch_count"),
            ("too_many",digest(text),GOAL,[sites[0]]*(MAX_SITES+1),"batch_count")]:
        try:
            preview(*tools,text,pin,objective,selection)
        except ValueError as exc:
            require(str(exc)==reason,label)
            refused.append([label,reason])
        else:
            raise ValueError("unexpected "+label)
    return dict(schema="hepta.experimental.hia.batch-controls.v1",sequential_matches=len(checked),
                direct_previews=len(measured),direct_request_cost=cost,refused=refused,
                ordered_checks=digest(wire([checked,measured])),inputs_executed=False,products_loaded=False,
                drivers={n:digest((HERE/n).read_bytes()) for n in
                         ("qualify_batches.py","size_batches.py","batch_preview.py","batch-example.json",
                          "batch-example.hia.inc","payload-example.hia.inc","commute.py","commute_rules.py",
                          "size_preview.py","commute_size.py","order_compare.py","payload_extended.py","rename.py")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root","compiler","checker","meter","extractor"):
        parser.add_argument(name,type=Path)
    arg = parser.parse_args()
    print(json.dumps(run(*(p.resolve(strict=True) for p in vars(arg).values())),indent=2,sort_keys=True))
