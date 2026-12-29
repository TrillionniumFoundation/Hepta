# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Select the smallest whole direct FRAMES product among at most two groups of proven Core swaps."""
import argparse
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from bridge import decode
from commute import IMAGE, RULE_FILE, certify
from commute_size import decide, plans, winner
import order_compare as scalar
import payload_extended as plain
from rename import COMPILER, LIMIT, digest, pinned, require, wire

GOAL = "whole_product_bytes"


def requests(doc, groups):
    if groups is None:
        return plans(doc)
    require(type(groups) is list and 1 <= len(groups) <= 2, "group_count")
    seen = set()
    result = []
    for i, group in enumerate(groups):
        require(type(group) is list and 1 <= len(group) <= 16, "site_count")
        key = tuple(sorted(map(wire, group)))
        require(key not in seen, "repeated_group")
        seen.add(key)
        result.append(("agent"+str(i),group))
    return result


def preview(compiler, checker, meter, extractor, raw, expected, goal, groups=None):
    from hepta.hia_agent_assembly import assemble_program, declared_assembly_header, render_assembly
    require(goal == GOAL, "unsupported_goal")
    require(0 < len(raw) <= LIMIT, "source_bytes")
    require(digest(raw) == expected, "stale_source")
    pins = ((compiler,COMPILER),(checker,IMAGE),(meter,scalar.METRICS),(extractor,plain.METER))
    for path,pin in pins:
        pinned(path,pin)
    program = assemble_program(raw)
    doc = program.as_dict()
    proposals = requests(doc, groups)
    exported = bool(doc.get("exports"))
    cost = Counter()

    def measure(src, core):
        if exported:
            report = scalar.measure(compiler, meter, src, core)
            product, pin = report["elf_bytes"], report["elf_sha256"]
            profile = "scalar_elf64_object"
        else:
            report = plain.measure(compiler, extractor, src, core)
            product, pin = report["product_bytes"], report["product_sha256"]
            profile = report["format"]
        require(report["core_sha256"] == core.sha256 and
                report["wire_sha256"][declared_assembly_header(src)] == digest(src) and
                len(report["wire_sha256"]) == 3, "measurement identity")
        cost.update(compiler_calls=3, reader_calls=1, reader_input_bytes=product,
                    compiler_input_bytes=len(src)+len(render_assembly(core).encode())+len(core.canonical_bytes),
                    compiler_output_bytes=3*product)
        return dict(product_bytes=product, product_sha256=pin, format=profile,
                    source_sha256=digest(src), core_sha256=core.sha256, measurement=report)

    original = measure(raw, program)
    size = [original["product_bytes"]]
    trials, checked = [], []
    candidates = {"original":raw}
    for key, sites in proposals:
        changed, proof = certify(checker, raw, expected, sites)
        core = assemble_program(changed)
        require(proof["core_sha256"] == program.sha256 and proof["candidate_core_sha256"] == core.sha256
                and proof["all_other_core_fields_unchanged"] and proof["exact_source_inverse"], "proof identity")
        cost.update(core_swap_checks=1, swap_sites=len(sites), native_swap_calls=2,
                    native_swap_input_bytes=2*(8+40*len(sites)+len(raw)), native_swap_output_bytes=2*len(raw))
        measured = measure(changed, core)
        require(measured["format"] == original["format"] and
                measured["source_sha256"] == proof["candidate_sha256"], "measured preview")
        after = [measured["product_bytes"]]
        trials.append(dict(key=key, sites=sites, proof=proof, result=measured, verdict=decide(size,after),
                           delta=after[0]-size[0]))
        checked.append((key,after))
        candidates[key] = changed

    chosen, final = winner(size, checked)
    selection = original if chosen == "original" else next(t["result"] for t in trials if t["key"] == chosen)
    result = candidates[chosen]
    require(selection["product_bytes"] == final[0] and selection["source_sha256"] == digest(result)
            and (chosen == "original" or final[0] < size[0]), "selection")
    for path,pin in pins:
        pinned(path,pin)
    return dict(schema="hepta.experimental.hia.size-preview.v1", goal=goal, scope="direct_product",
                original=original, trials=trials, selected=chosen, saved_bytes=size[0]-final[0],
                source=result.decode(), source_sha256=digest(result), core_sha256=selection["core_sha256"],
                selected_product_sha256=selection["product_sha256"], selected_product_bytes=final[0],
                requires_review=True, proposal_source="agent" if groups is not None else "example_policy",
                cost=cost, compiler=COMPILER, checker=IMAGE, rules=RULE_FILE,
                reader=scalar.METRICS if exported else plain.METER, three_inputs_identical_per_choice=True,
                products_loaded=False, products_written=False, inputs_executed=False, writes_sources=False,
                backend_equivalence_proved=False, speedup_claimed=False)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("root","compiler","checker","meter","extractor"):
        parser.add_argument(name,type=Path)
    parser.add_argument("--goal", choices=[GOAL], required=True)
    parser.add_argument("--source-sha256")
    parser.add_argument("--groups",type=Path,help="JSON array of one or two lists of exact swap sites")
    arg = parser.parse_args()
    sys.path.insert(0,str(arg.root.resolve(strict=True)))
    raw = sys.stdin.buffer.read(LIMIT+1)
    tools = (arg.compiler,arg.checker,arg.meter,arg.extractor)
    try:
        groups = decode(arg.groups.read_bytes()) if arg.groups is not None else None
        require(arg.groups is None or type(groups) is list, "group_count")
        output = preview(*(p.resolve(strict=True) for p in tools), raw,
                         digest(raw) if arg.source_sha256 is None else arg.source_sha256, arg.goal, groups)
        print(json.dumps(output,sort_keys=True,indent=2,ensure_ascii=False))
    except (ValueError,scalar.Refused) as exc:
        raise SystemExit(str(exc))
