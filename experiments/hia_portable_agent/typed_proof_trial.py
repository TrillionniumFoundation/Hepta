"""Replay the opt-in product checker on native_typed.py's fixed product directory."""
from __future__ import annotations

import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parents[1])]
from hepta.hia_agent_assembly import assemble_program
import typed_proof as proof
from typed_proof import digest, need


def source(plan, w):
    typ = "u" + str(w)
    names = "abcdef"[:(len(plan)+1)//2]
    signature = ",".join(c+":"+typ for c in names)
    lines = ["hia-asm.v2 hepta.hia.program.v8 typed_claim", "exports(combine)",
             f"fn combine({signature}) -> ({typ}) effects() entry(start)", "block start(*)"]
    last = "a"
    for i, op in enumerate(plan[1::2], 1):
        step = "add" if op == "+" else "sub"
        lines.append(f"  t{i}:{typ} = int.{step}.wrap({last},{names[i]})")
        last = "t" + str(i)
    return "\n".join(lines + [f"  ret({last})", "end", ""]).encode("ascii")


def flip(raw, at, mask=1):
    return raw[:at] + bytes([raw[at] ^ mask]) + raw[at+1:]


def trial(root):
    index = (root / "index.json").read_bytes()
    need(digest(index) == proof.INDEX_SHA256, "wrong reference index")
    negatives, checks = Counter(), Counter()
    observations = []
    def refuse(key, func, *args, message=None):
        try:
            func(*args)
        except ValueError as error:
            need(message is None or str(error).startswith(message), (key, str(error)))
            negatives[key] += 1
            return
        raise ValueError("missed rejection " + key)

    for i, plan in enumerate(proof.PLANS):
        for w in (32,64):
            core = assemble_program(source(plan,w))
            fn = proof.profile(core,w,plan)
            expected = proof.locked(index,plan,w)
            products = {k:(root / f"{i}-{w}-{k}").read_bytes() for k in sorted(proof.KEYS)}
            result = proof.verify_products(core,w,plan,products,index)
            need(set(result["products"]) == proof.KEYS and
                 set(result["proofs"]) == {"arm64","jni","sysv","win64"}, "all ABI groups")
            need(result["core_sha256"] == core.sha256, "Core identity")
            for abi, record in result["proofs"].items():
                for query in record["queries"]:
                    need(query["result"] == "unsat", query["name"])
                    checks[abi+"/"+query["name"]] += 1
            if i == 0:
                need(result == proof.verify_products(core,w,plan,products,index), "repeat identity")
                for k, raw in products.items():
                    single = proof.verify_products(core,w,plan,{k:raw},index)
                    abi = result["products"][k]["abi"]
                    need(single["proofs"] == {abi:result["proofs"][abi]} and
                         single["products"] == {k:result["products"][k]}, "singleton "+k)
                refuse("index", proof.verify_products,core,w,plan,products,flip(index,10))
                refuse("empty", proof.verify_products,core,w,plan,{},index)
                refuse("unknown", proof.verify_products,core,w,plan,{"unknown":b""},index)
            observations.append(dict(plan=plan,width=w,core=core.sha256,receipt=result["receipt_sha256"]))

            # Bypass only the outer content lock in these internal controls so
            # every format reader and the semantic checks are tested directly.
            for k, raw in products.items():
                off = 0
                if k == "jni":
                    off = 561
                elif k.removesuffix("Lib") in proof.APPLE:
                    off = 192 + (184 if k.endswith("Lib") else 0)
                elif k.endswith("Lib"):
                    off = 74
                refuse("structure/"+k, proof.unpack_product, k, flip(raw,off), expected)
            for k in ("arm","jni","winX64","xlink"):
                abi, code, wrapper = proof.unpack_product(k,products[k],expected)
                wrong = flip(code,3,0x40) if abi in ("arm64","jni") else flip(code,2 if w==32 else 4,0x28)
                refuse("arithmetic/"+abi,proof.prove_body,fn,w,abi,wrong,wrapper,
                       message="counterexample full_return_matches_core")
                if k == "jni":
                    refuse("jni_move",proof.prove_body,fn,w,abi,code,flip(wrapper,2),message="JNI argument")
                    # The wrapper always reads X7 on the sixth move, even when
                    # the selected fold consumes only two argument registers.
                    refuse("jni_last_move",proof.prove_body,fn,w,abi,code,flip(wrapper,22),
                           message="JNI argument")
                    refuse("jni_short_wrapper",proof.prove_body,fn,w,abi,code,wrapper[:-4],
                           message="JNI requires")
                    refuse("jni_short_frame",proof.jni_registers,wrapper,w,(0,)*7,
                           message="JNI requires")
            other = plan[0]+("-" if plan[1]=="+" else "+")+plan[2:]
            refuse("plan",proof.verify_products,core,w,other,products,index,message="ordered fold")
            refuse("width",proof.verify_products,core,96-w,plan,products,index,message="typed ABI")
            refuse("content",proof.verify_products,core,w,plan,{"arm":flip(products["arm"],64)},index,
                   message="product size")
            refuse("target",proof.verify_products,core,w,plan,{"iosLib":products["simulatorLib"]},index,
                   message="product size")
    need(len(observations) == 124 and sum(checks.values()) == 1088, "proof count")
    need(sum(negatives.values()) == 124*(14+4+8)+6, "control count")
    return dict(schema="hepta.hia.typed-product-proof-trial.v1", status="PASS",
                verifier_sha256=digest(Path(proof.__file__).read_bytes()),
                driver_sha256=digest(Path(__file__).read_bytes()),
                index_sha256=proof.INDEX_SHA256, solver="Z3 "+proof.z.get_version_string(),
                supplied_products=124*len(proof.KEYS), verified_cores=124, singleton_checks=28,
                obligations=dict(checks), unsat=sum(checks.values()),
                arithmetic_counterexamples=4*124, refusals=dict(negatives),
                negative_controls=sum(negatives.values()), machine_code_executed=False,
                deployment_authorized=False, rows=observations)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--products", required=True, type=Path)
    args = cli.parse_args()
    print(json.dumps(trial(args.products),sort_keys=True,indent=2))
