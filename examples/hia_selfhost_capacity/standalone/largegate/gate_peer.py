# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Rebuild the qualifier with the dual-startup compiler, then verify that compiler's full source."""

import argparse
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
import json
import os
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from gate_build import DUAL, digest, need, source
from gate_report import split
from gate_test import IMAGES, canonical, run, validate

EXPECTED = dict(both="986982eda17cef23296746c3d85f0b8a240de74cea97a1e77a9e7c014795270f",
                ordered="d7b0610b3ad1a1cca87a87a3723da903feefd68338e36decd0d8c1cb028d24de",
                sorted="4a3f88fe511d5bea07f9571ba22119da1db24f2843b3677f0f3437d5e18c5dad")


def test(dual, ref_path, work):
    need(not any(k.startswith("HEPTA_") for k in os.environ), "use a clean reference environment")
    sys.path[:0] = [str(Path.cwd()), str(ref_path.resolve().parent)]
    import full_self_check as host
    from hepta import hia_agent_assembly as asm
    from hepta import hia_program as core

    evidence = ref_path.read_bytes()
    ref = json.loads(evidence)
    original = host.limits(asm, core)
    need(ref["schema"] == "hepta.full_self_check.v1" and ref["published_limits_unchanged"]
         and original == ref["public_limits"], "reference settings")
    wide = ref["research"]["wide"]
    files = {**EXPECTED, "both.hepta": DUAL, "wide.hepta": wide["source"]["sha256"],
             "seed": ref["tools_sha256"]["seed"]}
    for item, value in files.items():
        need(digest((dual/item).read_bytes()) == value, item)
    hia = source(dual/"both.hepta")
    text = (dual/"both.hepta").read_bytes()
    checked = asm.assemble_program(hia)
    with ThreadPoolExecutor(max_workers=2) as pool:
        first = pool.submit(run, dual/"seed", hia, work)
        second = pool.submit(run, dual/"both", hia, work)
        gate = second.result()
        need(digest(gate) == IMAGES["gate"] and first.result() == gate, "qualifier images")
    image = work/"gate"
    image.write_bytes(gate)
    image.chmod(0o500)
    response = run(image, text, work)
    report, wire = split(response)
    validate(report, wire, text, 0, 0, asm)
    need(report["public"] == 63 and report["study"] == 0, "profile bitmaps")
    need(wire == (dual/"ordered").read_bytes(), "reader bytes")
    raw = json.loads(wire)
    packed = canonical(raw)
    need(packed == (dual/"sorted").read_bytes(), "HIA canonical bytes")
    rejected_text = host.refusal(asm.assemble_program, text, asm.HIAAssemblyRejected, "E_HIA_ASSEMBLY_LIMIT")
    rejected_wire = host.refusal(core.verify_program, wire, core.HIAProgramRejected, "E_HIA_LIMIT")
    refused_doc = host.refusal(core.verify_program, raw, core.HIAProgramRejected, "E_HIA_LIMIT")
    study, private_core = host.study()
    need(host.limits(study, private_core) == wide["study_limits"], "study settings")
    need(study.assemble_program(text).canonical_bytes == packed
         and private_core.verify_program(wire).canonical_bytes == packed, "host Core bytes")
    shape = Counter()
    host.compare_nodes(study._parse_assembly_document(text), raw, shape)
    sorted_shape = Counter()
    host.compare_nodes(raw, json.loads(packed), sorted_shape)
    need(shape == sorted_shape and shape["nodes"] == report["nodes"], "tree measurements")
    need(study._render_assembly_document(raw).encode() == text, "source round trip")
    prior = study._parse_assembly_document((dual/"wide.hepta").read_bytes())
    need(digest(canonical(prior)) == wide["canonical_core"]["sha256"], "wide Core")
    changed = []
    for index, (old, new) in enumerate(zip(prior["functions"], raw["functions"], strict=True)):
        before, after = digest(canonical(old)), digest(canonical(new))
        if before != after:
            changed.append(dict(index=index, name=new["name"], wide=before, both=after))
    need([(c["index"], c["name"]) for c in changed] == [(374, "f107")], "startup comparison")
    prior["functions"][374] = raw["functions"][374]
    need(canonical(prior) == packed, "whole program after startup substitution")
    need(host.limits(asm, core) == original, "changed public limits")
    return dict(schema="hepta.qualifier.dual.v1", reference_sha256=digest(evidence), inputs_sha256=files,
                gate=dict(source_sha256=digest(hia), public_core_sha256=checked.sha256,
                          native_sha256=digest(gate), seed_and_both_equal=True),
                response_sha256=digest(response), report=report,
                study=dict(source_and_ordered_core_verified=True, ordered_bytes_equal=True,
                           canonical_bytes_equal=True, source_round_trip=True, tree=shape),
                public_refusals=dict(source=rejected_text, json=rejected_wire, object=refused_doc),
                published_limits_unchanged=True, changed_functions_from_wide=changed)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--dual", type=Path, required=True, help="completed dual.sh build directory")
    parser.add_argument("--reference", type=Path, required=True, help="full-self-check.json next to full_self_check.py")
    parser.add_argument("--scratch", type=Path, help="executable temporary directory parent")
    args = parser.parse_args()
    with TemporaryDirectory(prefix="hia_dual_gate_", dir=args.scratch) as directory:
        report = test(args.dual.resolve(), args.reference, Path(directory).resolve())
    print(json.dumps(report, sort_keys=True, indent=2))
