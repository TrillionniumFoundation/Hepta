# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check size selection, exact proof paths, unchanged originals, multi-product ties and refusal behavior."""
import argparse
from collections import Counter
from itertools import product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from commute import certify
from commute_size import decide, winner
from rename import digest, require, wire
from size_preview import GOAL, preview


def combinations():
    # Every tested product can improve, tie or regress. If a first proposal
    # wins, the second must improve each product over that choice as well.
    counts = Counter()
    for n in (1,2,3):
        original = [100]*n
        for pair in product((98,99,100,101),repeat=2*n):
            a,b = list(pair[:n]),list(pair[n:])
            left = all(x < 100 for x in a)
            current = a if left else original
            right = all(x < y for x,y in zip(b,current,strict=True))
            key,actual = winner(original,[("a",a),("b",b)])
            require(key == ("b" if right else "a" if left else "original") and
                    actual == (b if right else current), "strict product policy")
            counts[str(n)] += 1
    require(decide([100,100],[10,101]) == decide([100,100],[10,100]) == "mixed", "total is insufficient")
    for left,right in (([],[]),([1],[0]),([1],[1,1]),([1],[False])):
        try:
            decide(left,right)
        except ValueError as exc:
            require(str(exc) == "product lengths", "invalid shape")
        else:
            raise ValueError("invalid product accepted")
    return counts


def run(root, compiler, checker, meter, extractor):
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    costs, checks, refused = Counter(), [], []
    sample = (HERE/"size-example.hia.inc").read_bytes()
    groups = json.loads((HERE/"size-example.groups.json").read_bytes())
    toolset = compiler,checker,meter,extractor

    def test(name, raw, expected, proposals=None):
        result = preview(*toolset, raw, digest(raw), GOAL, proposals)
        require(result["selected"] == expected and result["goal"] == GOAL and
                result["three_inputs_identical_per_choice"] and
                not result["products_loaded"] and not result["products_written"] and
                result["original"]["product_bytes"]-result["saved_bytes"] == result["selected_product_bytes"] and
                result["cost"]["compiler_calls"] == 3*(1+len(result["trials"])), "preview " + name)
        if expected == "original":
            require(raw.decode() == result["source"] and result["saved_bytes"] == 0, "unchanged " + name)
        else:
            choice, = (t for t in result["trials"] if t["key"] == expected)
            require(choice["verdict"] == "smaller" and result["saved_bytes"] > 0, "improvement " + name)
            _, proof = certify(checker,raw,digest(raw),choice["sites"],result["source"].encode())
            require(choice["proof"] == proof and proof["candidate_core_sha256"] == result["core_sha256"],
                    "selected law " + name)
        costs.update(result["cost"])
        checks.append([name,digest(wire(result))])
        return result

    for version in range(6,10):
        raw = sample.replace(b"v9",("v"+str(version)).encode())
        v1 = render_assembly(assemble_program(raw)).encode()
        results = []
        for spelling,text in (("v1",v1),("v2",raw)):
            automatic = test(spelling+"-"+str(version),text,"right")
            agent = test("agent-"+spelling+"-"+str(version),text,"agent1",groups)
            require([t["delta"] for t in automatic["trials"]] == [8,-8] and
                    [t["delta"] for t in agent["trials"]] == [8,-8] and
                    agent["source"] == automatic["source"] and agent["original"] == automatic["original"]
                    and agent["selected_product_bytes"] == 864, "sizes")
            if spelling == "v2" and version == 9:
                for filename,report in (("size-example.json",automatic),("size-agent-example.json",agent)):
                    require(json.loads((HERE/filename).read_bytes()) == report,filename)
            results.append(agent)
        for key in ("selected_product_bytes","selected_product_sha256","core_sha256"):
            require(results[0][key] == results[1][key],key)
    test("only_larger",sample,"original",groups[:1])
    test("best_first",sample,"agent0",groups[::-1])
    tie = [[dict(groups[0][0],output="sum")]]
    result = test("tie",sample,"original",tie)
    require(result["trials"][0]["verdict"] == "tie" and
            result["original"]["product_sha256"] != result["trials"][0]["result"]["product_sha256"],"equal sizes")
    result = test("no_swap",sample.replace(b"int.add.wrap",b"int.sub.wrap").replace(b"bit.and",b"int.sub.wrap")
                  .replace(b"int.mul.wrap",b"int.sub.wrap"),"original")
    require(not result["trials"] and result["cost"]["compiler_calls"] == 3,"no eligible sites")
    plain = (HERE/"payload-example.hia.inc").read_bytes()
    direct = test("plain",plain,"original")
    improved = test("plain_reversed",plain.replace(b"pair,one",b"one,pair"),"first")
    require(improved["saved_bytes"] == 7 and
            improved["selected_product_sha256"] == direct["original"]["product_sha256"], "direct product")

    for label, candidate, pin, target, reason in [
            ("stale",groups,"0"*64,GOAL,"stale_source"),("wrong_goal",groups,digest(sample),"speed","unsupported_goal"),
            ("empty",[],digest(sample),GOAL,"group_count"),("many",groups*2,digest(sample),GOAL,"group_count"),
            ("same",[sum(groups,[]),sum(groups[::-1],[])],digest(sample),GOAL,"repeated_group"),
            ("missing",[[]],digest(sample),GOAL,"site_count"),("over",[groups[0]*17],digest(sample),GOAL,"site_count"),
            ("duplicate",[groups[1]*2],digest(sample),GOAL,"repeated_site"),
            ("unknown",[[dict(groups[1][0],output="absent")]],digest(sample),GOAL,"unknown_result")]:
        try:
            preview(*toolset,sample,pin,target,candidate)
        except ValueError as exc:
            require(str(exc)==reason,label)
            refused.append([label,reason])
        else:
            raise ValueError("unexpected acceptance "+label)
    return dict(schema="hepta.experimental.hia.size-controls.v1", checked=len(checks),
                checked_request_cost=costs, refused=refused, policy_checks_by_product_count=combinations(),
                ordered_checks=digest(wire(checks)), inputs_executed=False, products_loaded=False,
                replay_of_winning_proofs_outside_request_cost=True,
                drivers={n:digest((HERE/n).read_bytes()) for n in
                         ("size_preview.py","qualify_size.py","size-example.groups.json","size-example.hia.inc",
                          "size-example.json","size-agent-example.json","payload-example.hia.inc",
                          "commute_size.py","commute_corpus.py","commute.py","commute_rules.py",
                          "order_compare.py","payload_compare.py","payload_extended.py","rename.py","bridge.py")})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("root","compiler","checker","meter","extractor"):
        parser.add_argument(key,type=Path)
    opts = parser.parse_args()
    print(json.dumps(run(*(p.resolve(strict=True) for p in vars(opts).values())),sort_keys=True,indent=2))
