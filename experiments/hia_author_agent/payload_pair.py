# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Compare the two assembly inputs with independent hosted Core checks and no JSON backend packet."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hoist import Refused, checked, permit, verify_core
from payload_compare import COMPILER, METER, inspect, profile
from rename import LIMIT, digest, invoke, pinned, require, wire


def measure_pair(compiler, meter, raw, program):
    from hepta.hia_agent_assembly import assemble_program, declared_assembly_header, render_assembly
    profile(program)
    original = declared_assembly_header(raw)
    canonical = render_assembly(program).encode()
    inputs = {"hia-asm.v1": canonical, "hia-asm.v2": canonical.replace(b"hia-asm.v1 ", b"hia-asm.v2 ", 1)}
    require(original in inputs, "assembly spelling")
    inputs[original] = raw
    images = {}
    for key, data in inputs.items():
        permit(0 < len(data) <= LIMIT, "assembly_packet_bytes")
        require(declared_assembly_header(data) == key and
                assemble_program(data).canonical_bytes == program.canonical_bytes, "different assembly")
        try:
            images[key] = invoke(compiler, data)
        except ValueError as exc:
            raise Refused("assembly_refused_" + key) from exc
    permit(images["hia-asm.v1"] == images["hia-asm.v2"], "assembly_product_disagreement")
    info = inspect(meter, images[original])
    info.update(core_sha256=program.sha256, core_bytes=len(program.canonical_bytes),
                wire_sha256={key: digest(data) for key, data in inputs.items()})
    return info


def compare_pair(compiler, meter, raw, candidate, preview):
    from hepta.hia_agent_assembly import assemble_program
    pinned(compiler, COMPILER)
    pinned(meter, METER)
    before, after = assemble_program(raw), assemble_program(candidate)
    require(preview["original_sha256"] == digest(raw) and preview["source_sha256"] == digest(candidate)
            and before.sha256 == preview["original_core_sha256"] and after.sha256 == preview["core_sha256"],
            "preview identity")
    verify_core(before, after, preview["evidence"])
    original = measure_pair(compiler, meter, raw, before)
    updated = measure_pair(compiler, meter, candidate, after)
    pinned(compiler, COMPILER)
    pinned(meter, METER)
    require(original["format"] == updated["format"], "product format changed")
    deltas = {field: updated[field] - original[field] for field in
              ("product_bytes", "header_bytes", "payload_bytes")}
    require(deltas["product_bytes"] == deltas["payload_bytes"] and deltas["header_bytes"] == 0,
            "header length changed")
    report = dict(schema="hepta.experimental.hia.payload-assembly-pair.v1",
                  target="x86_64-unknown-linux-gnu", format=original["format"],
                  compiler_sha256=COMPILER, meter_sha256=METER, evidence=preview["evidence"],
                  assembly_original_sha256=digest(raw), assembly_candidate_sha256=digest(candidate),
                  original=original, candidate=updated, candidate_minus_original=deltas,
                  payload_changed=original["payload_sha256"] != updated["payload_sha256"],
                  assembly_pair_identical_per_order=True, hosted_core_checked=True,
                  backend_core_submitted=False, inputs_executed=False, products_loaded=False,
                  products_written=False, speedup_claimed=False,
                  attribution="Full direct payload including any runtime support and data.")
    report["comparison_sha256"] = digest(wire(report))
    return report


if __name__ == "__main__":
    import argparse
    import json
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "compiler", "meter", "mover"):
        cli.add_argument(name, type=Path)
    cli.add_argument("function")
    cli.add_argument("moving")
    cli.add_argument("before")
    args = cli.parse_args()
    sys.path.insert(0, str(args.root.resolve(strict=True)))
    from hepta.hia_agent_assembly import assemble_program_with_map
    raw = sys.stdin.buffer.read(LIMIT+1)
    try:
        candidate, preview = checked(args.mover.resolve(strict=True), raw, *assemble_program_with_map(raw),
                                     args.function, args.moving, args.before)
        output = compare_pair(args.compiler.resolve(strict=True), args.meter.resolve(strict=True),
                              raw, candidate, preview)
        print(json.dumps(output, sort_keys=True, indent=2))
    except Refused as exc:
        raise SystemExit(str(exc))
