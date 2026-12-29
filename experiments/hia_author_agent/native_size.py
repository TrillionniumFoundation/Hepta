# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Run a native HIA source proposal, FRAMES product measurements and strict all-product selection."""
import argparse
from collections import Counter
import json
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from bridge import decode
from commute_size import compile_bytes
from rename import COMPILER, LIMIT, digest, invoke, pinned, require, wire
from size_batches import IMAGE as CHECKER, compose, recent_results

IMAGE = "a766e955b2ba4ada12b662364ea4977fb66335bcf9bccdfaafca6e0134c13a74"
SOURCE = "8459f15b2113005cfe60a985aefe907cd6d0d083b7a8cc096c42a0a2f8cc6361"
GOAL = "whole_product_bytes"


def command(tool,packet,cost,key):
    require(0 < len(packet) <= LIMIT,"native_packet_bytes")
    out = invoke(tool,packet)
    cost.update(native_calls=1,native_input_bytes=len(packet),native_output_bytes=len(out))
    cost[key] += 1
    return out


def proposal(tool,checker,raw,pin,indexes,cost):
    from hepta.hia_agent_assembly import assemble_program
    require(0 < len(raw) <= LIMIT-16 and digest(raw) == pin,"source_identity")
    program = assemble_program(raw)
    available = recent_results(program.as_dict())
    if indexes is None:
        mask = b"*"
        selected = available
    else:
        require(type(indexes) is list and 1 <= len(indexes) <= len(available) and
                all(type(i) is int and 0 <= i < len(available) for i in indexes),"site_index")
        chosen = set(indexes)
        require(len(chosen) == len(indexes),"repeated_index")
        mask = bytes(43 if i in chosen else 45 for i in range(len(available)))
        selected = [available[i] for i in sorted(chosen)]
    result = command(tool,b"#"+mask+b"\n"+raw,cost,"proposal_calls")
    require(len(result) == 16+len(raw) and
            struct.unpack("<QQ",result[:16]) == (len(available),len(selected)),"native site counts")
    candidate = result[16:]
    proof = None
    if selected:
        projected,proof = compose(checker,raw,pin,selected)
        require(candidate == projected and proof["exact_source_inverse"] and
                proof["all_other_core_fields_unchanged"] and proof["core_sha256"] == program.sha256,
                "native proposal differs")
        for name,value in proof["cost"].items():
            cost["verification_"+name] += value
    else:
        require(raw == candidate,"unexpected empty change")
    return candidate,selected,len(available),program.sha256,proof


def product_size(tool,product,cost):
    require(0 < len(product) < LIMIT,"product_bytes")
    measured = command(tool,b"B"+product,cost,"length_calls")
    require(measured == struct.pack("<Q",len(product)),"native whole size")
    return measured


def select(tool,pairs,cost):
    require(1 <= len(pairs) <= 256 and all(len(a)==len(b)==8 for a,b in pairs),"product_count")
    packet = b"G"+struct.pack("<Q",len(pairs))+b"".join(a+b for a,b in pairs)
    result = command(tool,packet,cost,"decision_calls")
    sizes = [struct.unpack("<QQ",a+b) for a,b in pairs]
    actual = sum(b<a for a,b in sizes)
    expected = (int(actual==len(sizes)),actual,sum(a for a,b in sizes),sum(b for a,b in sizes))
    require(result == struct.pack("<4Q",*expected),"native size decision differs")
    take,successes,old,new = struct.unpack("<4Q",result)
    return dict(take_candidate=bool(take),products=len(pairs),strictly_smaller=successes,
                original_bytes=old,candidate_bytes=new,saved_bytes=old-new if take else 0,
                decision_sha256=digest(packet+result))


def preview(tool,checker,compiler,raw,pin,goal,indexes=None,*,frozen=None):
    require(goal==GOAL,"unsupported_goal")
    pins = ((tool,IMAGE),(checker,CHECKER),(compiler,COMPILER))
    for path,expected in pins:
        pinned(path,expected)
    cost = Counter()
    changed,sites,available,core,proof = proposal(tool,checker,raw,pin,indexes,cost)
    # Only the offline corpus harness can supply the existing pinned routes.
    status,route,products = frozen if frozen is not None else (0,"direct",[["",None]])

    def emit(data):
        code,body = compile_bytes(compiler,data)
        cost.update(compiler_calls=1,compiler_input_bytes=len(data),compiler_output_bytes=len(body))
        return code,body

    def measure(text):
        if status:
            require(emit(text)==(status,b""),"raw_refusal_drift")
            cost["raw_refusals"] += 1
        reports,words = [],[]
        for prefix,expected,*suffix in products:
            packet = prefix.encode()+text+"".join(suffix).encode()
            code,image = emit(packet)
            require(code==0,"backend_refused")
            pin = digest(image)
            if expected is not None and text==raw:
                require(pin==expected,"original_product")
            size = product_size(tool,image,cost)
            words.append(size)
            reports.append(dict(bytes=struct.unpack("<Q",size)[0],sha256=pin))
        return reports,words

    originals,a = measure(raw)
    proposed,b = measure(changed) if sites else (originals,a)
    decision = select(tool,list(zip(a,b,strict=True)),cost)
    take = decision["take_candidate"]
    require(not take or (proof is not None and changed!=raw),"unverified size winner")
    result = changed if take else raw
    for path,expected in pins:
        pinned(path,expected)
    return dict(schema="hepta.experimental.hia.native-size.v1",scope="native_size",goal=goal,route=route,
                operator=IMAGE,checker=CHECKER,compiler=COMPILER,source=result.decode(),source_sha256=digest(result),
                original_sha256=pin,original_core_sha256=core,core_sha256=proof["candidate_core_sha256"] if take else core,
                selected="candidate" if take else "original",available=available,sites=sites,proof=proof,
                proposal_source="all_recent_right" if indexes is None else "agent_indexes",
                original_products=originals,candidate_products=proposed,decision=decision,cost=cost,
                requires_review=True,inputs_executed=False,products_written=False,products_loaded=False,
                writes_sources=False,speedup_claimed=False,backend_equivalence_proved=False)


if __name__=="__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root","tool","checker","compiler"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--goal",choices=[GOAL],required=True)
    parser.add_argument("--source-sha256")
    parser.add_argument("--indexes",type=Path,help="JSON list of zero-based indices in the native recent table")
    arg = parser.parse_args()
    sys.path.insert(0,str(arg.root.resolve(strict=True)))
    raw = sys.stdin.buffer.read(LIMIT+1)
    try:
        indexes = decode(arg.indexes.read_bytes()) if arg.indexes is not None else None
        require(arg.indexes is None or type(indexes) is list,"site_index")
        tools = arg.tool,arg.checker,arg.compiler
        result = preview(*(p.resolve(strict=True) for p in tools),raw,
                         digest(raw) if arg.source_sha256 is None else arg.source_sha256,arg.goal,indexes)
        print(json.dumps(result,sort_keys=True,indent=2,ensure_ascii=False))
    except ValueError as exc:
        raise SystemExit(str(exc))
