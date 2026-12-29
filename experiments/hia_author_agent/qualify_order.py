# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check the native measurement on fixed fixtures and cross-check against prior ELF receipts."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hoist import IMAGE, PURE, Refused, checked
from order_compare import COMPILER, METRICS, SOURCE, compare
from qualify_hoist import CROSS, DAG, EXAMPLE, WIDTHS
from rename import digest, pinned, require, wire


def run(root, compiler, meter, mover):
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program_with_map, canonicalize_assembly
    pinned(compiler, COMPILER)
    pinned(meter, METRICS)
    pinned(mover, IMAGE)
    pinned(HERE/"order_metrics.hepta", SOURCE)
    previous = json.loads(pinned(HERE/"hoist-products.json",
                                "b33b93476a40d736953dfd04871dbb668820fdec4e30b13b47b916d611349454"))
    results = []
    def trial(text, fn, name, anchor):
        raw = text.encode()
        new, preview = checked(mover, raw, *assemble_program_with_map(raw), fn, name, anchor)
        report = compare(compiler, meter, raw, new, preview)
        body = {k: v for k, v in report.items() if k != "comparison_sha256"}
        require(report["comparison_sha256"] == digest(wire(body)), "comparison identity")
        results.append(report)
        return report

    def pair(text, fn, name, anchor):
        v2 = trial(text, fn, name, anchor)
        v1 = trial(canonicalize_assembly(text)["source"], fn, name, anchor)
        for side in ("original", "candidate"):
            require(v2[side]["measurement_sha256"] == v1[side]["measurement_sha256"] and
                    v2[side]["elf_sha256"] == v1[side]["elf_sha256"], "canonical pair")
        return v2

    for v in range(6, 10):
        report = pair(EXAMPLE.replace("program.v9", f"program.v{v}"), "mix", "independent", "sum")
        require(report["candidate_minus_original"] == dict(
                    elf_bytes=0, text_bytes=-7, private_prefix_bytes=-7, wrapper_bytes=0), "mix sizes")
    for side, key in (("original", "before"), ("candidate", "after")):
        prior = previous["example_v9"]
        require([report[side][field] for field in prior["fields"]] == prior[key], "known v9 product")
    multi = EXAMPLE.replace("exports(mix)", "exports(mix,second)") + EXAMPLE[
        EXAMPLE.index("fn mix"):].replace("fn mix", "fn second").replace("bit.xor(x,y)", "call mix(x,y)")
    double = pair(multi, "mix", "independent", "sum")
    require([e["name"] for e in double["candidate"]["wrappers"]] == ["mix", "second"] and
            double["original"]["wrapper_bytes"] == double["candidate"]["wrapper_bytes"] == 130,
            "two public wrappers")
    pair(CROSS.replace("\nfn run", "\nexports(run)\nfn run"), "run", "c", "b")
    pair(DAG.replace("\nfn run", "\nexports(run)\nfn run"), "run", "e", "a")
    for name in "abcdefghijklmnorst":
        pair(WIDTHS.replace("\nfn run", "\nexports(run)\nfn run"), "run", name, "base")
    try:
        trial(EXAMPLE.replace("exports(mix)\n", ""), "mix", "independent", "sum")
    except Refused as refusal:
        require(str(refusal) == "explicit_exports", "explicit export refusal")
    else:
        raise ValueError("missing export accepted")
    operations = {r["evidence"]["moving_opcode"] for r in results}
    require(operations == PURE, "allowlist coverage")
    return dict(schema="hepta.experimental.hia.order-controls.v1", comparisons=len(results),
                compiler_invocations=6*len(results), measured_objects=2*len(results),
                opcodes=len(operations), explicit_export_refusals=1, two_public_exports=True,
                text_byte_deltas=Counter(str(r["candidate_minus_original"]["text_bytes"]) for r in results),
                changed_text=sum(r["text_changed"] for r in results),
                compiler=COMPILER, meter=METRICS, mover=IMAGE,
                drivers={n: digest((HERE/n).read_bytes()) for n in
                         ("order_metrics.hepta", "order_metrics.sh", "order_compare.py", "qualify_order.py",
                          "qualify_hoist.py", "hoist.py", "hoist-example.hia.inc", "hoist-products.json")},
                ordered_checks=digest(wire(results)), inputs_executed=False, objects_loaded=False,
                speedup_claimed=False)


if __name__ == "__main__":
    print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),
                     indent=2, sort_keys=True))
