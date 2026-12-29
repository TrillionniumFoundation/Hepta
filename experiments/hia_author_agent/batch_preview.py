# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Measure one bounded agent proposal or a complete recent-result proposal as a single atomic change."""
import argparse
import json
from pathlib import Path
import sys

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from bridge import decode
from commute_size import decide
from rename import COMPILER,LIMIT,digest,pinned,require
from size_batches import IMAGE,compose,recent_results
from size_preview import GOAL,plain,scalar

MAX_SITES=1024


def preview(compiler,checker,meter,extractor,raw,pin,goal,sites=None):
    from hepta.hia_agent_assembly import assemble_program, render_assembly
    require(goal == GOAL,"unsupported_goal")
    require(0 < len(raw) <= LIMIT,"source_bytes")
    require(digest(raw) == pin,"stale_source")
    pins=[(compiler,COMPILER),(checker,IMAGE),(meter,scalar.METRICS),(extractor,plain.METER)]
    for path,expected in pins:
        pinned(path,expected)
    before=assemble_program(raw)
    doc=before.as_dict()
    proposal=recent_results(doc) if sites is None else sites
    require(type(proposal) is list and 1 <= len(proposal) <= MAX_SITES,"batch_count")
    candidate,proof=compose(checker,raw,pin,proposal)
    after=assemble_program(candidate)
    require(before.sha256 == proof["core_sha256"] and after.sha256 == proof["candidate_core_sha256"] and
            proof["exact_source_inverse"] and proof["all_other_core_fields_unchanged"],"proof")
    if doc.get("exports"):
        reader,reader_pin=meter,scalar.METRICS
        measure=scalar.measure
        field,identity="elf_bytes","elf_sha256"
    else:
        reader,reader_pin=extractor,plain.METER
        measure=plain.measure
        field,identity="product_bytes","product_sha256"
    original=measure(compiler,reader,raw,before)
    measured=measure(compiler,reader,candidate,after)
    require(original.get("format")==measured.get("format") and original["core_sha256"]==before.sha256 and
            measured["core_sha256"]==after.sha256 and pin in original["wire_sha256"].values() and
            digest(candidate) in measured["wire_sha256"].values(),"measured identity")
    verdict=decide([original[field]],[measured[field]])
    accepted=verdict=="smaller"
    selected=measured if accepted else original
    output=candidate if accepted else raw
    input_bytes=sum(len(text)+len(render_assembly(core).encode())+len(core.canonical_bytes)
                    for text,core in ((raw,before),(candidate,after)))
    cost=dict(proof["cost"],compiler_input_bytes=input_bytes,compiler_calls=6,reader_calls=2,reader_input_bytes=original[field]+measured[field],
              compiler_output_bytes=3*(original[field]+measured[field]))
    for path,expected in pins:
        pinned(path,expected)
    return dict(schema="hepta.experimental.hia.batch-preview.v1",goal=goal,scope="direct_product_batch",
                original=original,candidate=measured,verdict=verdict,selected="candidate" if accepted else "original",
                selected_product_bytes=selected[field],selected_product_sha256=selected[identity],
                source=output.decode(),source_sha256=digest(output),core_sha256=selected["core_sha256"],
                original_bytes=original[field],candidate_bytes=measured[field],saved_bytes=original[field]-selected[field],
                proposal_source="agent" if sites is not None else "all_recent_right",sites=proposal,
                proof=proof,cost=cost,compiler=COMPILER,reader=reader_pin,requires_review=True,
                three_inputs_identical_per_choice=True,inputs_executed=False,products_loaded=False,
                products_written=False,writes_sources=False,backend_equivalence_proved=False,speedup_claimed=False)


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    for name in ("root","compiler","checker","meter","extractor"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--goal",choices=[GOAL],required=True)
    parser.add_argument("--source-sha256")
    parser.add_argument("--sites",type=Path,help="JSON array of up to 1024 exact swaps, in any order")
    arg=parser.parse_args()
    sys.path.insert(0,str(arg.root.resolve(strict=True)))
    raw=sys.stdin.buffer.read(LIMIT+1)
    try:
        sites=decode(arg.sites.read_bytes()) if arg.sites is not None else None
        require(arg.sites is None or type(sites) is list,"batch_count")
        tools=(arg.compiler,arg.checker,arg.meter,arg.extractor)
        result=preview(*(p.resolve(strict=True) for p in tools),raw,
                       digest(raw) if arg.source_sha256 is None else arg.source_sha256,arg.goal,sites)
        print(json.dumps(result,sort_keys=True,indent=2,ensure_ascii=False))
    except ValueError as exc:
        raise SystemExit(str(exc))
