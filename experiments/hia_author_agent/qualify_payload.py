# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Check direct compiler envelopes, spelling agreement and explicit mode boundaries."""
from collections import Counter
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hoist import IMAGE, Refused, checked
from payload_compare import COMPILER, METER, SOURCE, compare
from payload_pair import compare_pair
from rename import digest, pinned, require, wire


def run(root, compiler, meter, mover):
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program_with_map, canonicalize_assembly
    pinned(compiler, COMPILER)
    pinned(meter, METER)
    pinned(mover, IMAGE)
    pinned(HERE/"order_payload.hepta", SOURCE)
    text = pinned(HERE/"payload-example.hia.inc",
                  "417e8718c86b8a3a858e7a0564f676436bafa52c1a24e01917e8da26c57bf730").decode()
    rows, refused = [], Counter()
    for version in range(6, 10):
        for module, envelope, header in (("counter", "unframed", 0),
                                         ("selfhost_exec", "sectionless_elf64_exec", 176)):
            source = text.replace("program.v9", f"program.v{version}").replace("selfhost_exec", module)
            baseline = None
            for spelling in (source, canonicalize_assembly(source)["source"]):
                raw = spelling.encode()
                candidate, preview = checked(mover, raw, *assemble_program_with_map(raw),
                                             "count", "pair", "one")
                report = compare(compiler, meter, raw, candidate, preview)
                pair = compare_pair(compiler, meter, raw, candidate, preview)
                require(report["format"] == pair["format"] == envelope and
                        report["three_inputs_identical_per_order"] and
                        not pair["backend_core_submitted"] and pair["hosted_core_checked"],
                        "direct envelope")
                observed = []
                for side in ("original", "candidate"):
                    a, b = report[side], pair[side]
                    require(a["header_bytes"] == b["header_bytes"] == header and
                            a["payload_bytes"]+header == a["product_bytes"] and
                            a["payload_sha256"] == b["payload_sha256"] and
                            a["product_sha256"] == b["product_sha256"], "mode equality")
                    observed.append(a["product_sha256"])
                if baseline is None:
                    baseline = observed
                require(observed == baseline, "canonical result")
                rows.append([report["format"], report["payload_changed"], report["comparison_sha256"],
                             pair["comparison_sha256"]])
    exported = (HERE/"hoist-example.hia.inc").read_bytes()
    implicit = exported.replace(b"exports(mix)\n", b"")
    for raw, reason in ((exported, "use_hia_compare_order"), (implicit, "direct_backend_refusal_hia-asm.v1")):
        candidate, preview = checked(mover, raw, *assemble_program_with_map(raw), "mix", "independent", "sum")
        try:
            compare(compiler, meter, raw, candidate, preview)
        except Refused as exc:
            require(str(exc) == reason, "refusal identity")
            refused[reason] += 1
        else:
            raise ValueError("unsupported shape")
    return dict(schema="hepta.experimental.hia.payload-controls.v1", compiler=COMPILER,
                meter=METER, mover=IMAGE, source=SOURCE, programs=Counter(r[0] for r in rows),
                comparisons=2*len(rows), changes=sum(r[1] for r in rows), refusals=refused,
                checked_mode_pairs=len(rows), core_versions=[6, 7, 8, 9],
                drivers={n: digest((HERE/n).read_bytes()) for n in
                         ("order_payload.hepta", "order_payload.sh", "payload-example.hia.inc",
                          "payload_compare.py", "payload_pair.py", "qualify_payload.py", "order_compare.py",
                          "hoist.py", "hoist-example.hia.inc")},
                ordered_checks=digest(wire(rows)), inputs_executed=False, products_loaded=False,
                speedup_claimed=False)


if __name__ == "__main__":
    print(json.dumps(run(*(Path(p).resolve(strict=True) for p in sys.argv[1:])),
                     indent=2, sort_keys=True))
