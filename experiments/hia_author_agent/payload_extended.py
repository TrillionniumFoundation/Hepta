# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Retain the pinned ordinary FRAMES compiler for generated canonical packets above 1 MiB."""
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hoist import Refused, checked, permit, verify_core
from payload_compare import COMPILER, METER, compare as small_compare, inspect, profile
from rename import LIMIT, digest, invoke, pinned, require, wire

MAX_GENERATED_CORE = 8 * LIMIT


def measure(compiler, meter, raw, program):
    from hepta.hia_agent_assembly import assemble_program, declared_assembly_header, render_assembly
    profile(program)
    core = program.canonical_bytes
    permit(0 < len(core) <= MAX_GENERATED_CORE, "generated_core_bytes")
    first = render_assembly(program).encode()
    inputs = {"hia-asm.v1": first, "hia-asm.v2": first.replace(b"hia-asm.v1 ", b"hia-asm.v2 ", 1)}
    original = declared_assembly_header(raw)
    require(original in inputs, "source spelling")
    inputs[original] = raw
    for key, data in inputs.items():
        permit(0 < len(data) <= LIMIT, "assembly_packet_bytes")
        require(declared_assembly_header(data) == key and assemble_program(data).canonical_bytes == core,
                "different assembly")
    inputs["core"] = core
    images = {}
    for key, packet in inputs.items():
        try:
            images[key] = invoke(compiler, packet)
        except ValueError as exc:
            raise Refused("direct_backend_refusal_" + key) from exc
    product = images["core"]
    permit(all(image == product for image in images.values()), "direct_product_disagreement")
    data = inspect(meter, product)
    data.update(core_sha256=program.sha256, core_bytes=len(core),
                   wire_sha256={k: digest(v) for k, v in inputs.items()})
    return data


def compare(compiler, meter, raw, candidate, preview):
    from hepta.hia_agent_assembly import assemble_program
    pinned(compiler, COMPILER)
    pinned(meter, METER)
    before, after = assemble_program(raw), assemble_program(candidate)
    if max(len(before.canonical_bytes), len(after.canonical_bytes)) <= LIMIT:
        return small_compare(compiler, meter, raw, candidate, preview)
    require(preview["original_sha256"] == digest(raw) and preview["source_sha256"] == digest(candidate)
            and before.sha256 == preview["original_core_sha256"] and after.sha256 == preview["core_sha256"],
            "preview identity")
    verify_core(before, after, preview["evidence"])
    original = measure(compiler, meter, raw, before)
    updated = measure(compiler, meter, candidate, after)
    pinned(compiler, COMPILER)
    pinned(meter, METER)
    require(original["format"] == updated["format"], "product format changed")
    deltas = {key: updated[key]-original[key] for key in ("header_bytes", "payload_bytes", "product_bytes")}
    require(deltas["header_bytes"] == 0 and deltas["payload_bytes"] == deltas["product_bytes"],
            "unexpected header")
    result = dict(schema="hepta.experimental.hia.payload-extended.v1",
                  target="x86_64-unknown-linux-gnu", format=original["format"],
                  compiler_sha256=COMPILER, meter_sha256=METER, evidence=preview["evidence"],
                  assembly_original_sha256=digest(raw), assembly_candidate_sha256=digest(candidate),
                  original=original, candidate=updated, candidate_minus_original=deltas,
                  payload_changed=original["payload_sha256"] != updated["payload_sha256"],
                  three_inputs_identical_per_order=True, backend_core_submitted=True,
                  generated_core_limit=MAX_GENERATED_CORE, assembly_limit=LIMIT,
                  inputs_executed=False, products_loaded=False, products_written=False,
                  speedup_claimed=False,
                  attribution="Full direct payload including any runtime support and data.")
    result["comparison_sha256"] = digest(wire(result))
    return result


if __name__ == "__main__":
    import argparse
    import json
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "compiler", "meter", "mover"):
        cli.add_argument(name, type=Path)
    for name in ("function", "moving", "before"):
        cli.add_argument(name)
    args = cli.parse_args()
    sys.path.insert(0, str(args.root.resolve(strict=True)))
    from hepta.hia_agent_assembly import assemble_program_with_map
    raw = sys.stdin.buffer.read(LIMIT+1)
    try:
        permit(0 < len(raw) <= LIMIT, "assembly_packet_bytes")
        candidate, preview = checked(args.mover.resolve(strict=True), raw, *assemble_program_with_map(raw),
                                     args.function, args.moving, args.before)
        result = compare(args.compiler.resolve(strict=True), args.meter.resolve(strict=True), raw, candidate, preview)
        print(json.dumps(result, sort_keys=True, indent=2))
    except Refused as exc:
        raise SystemExit(str(exc))
