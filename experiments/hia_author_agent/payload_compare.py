# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Measure FRAMES plain outputs for unexported modules without loading the bytes."""
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hoist import Refused, checked, permit, verify_core
from order_compare import representations
from rename import COMPILER, digest, invoke, pinned, require, wire

METER = "5250effd0a4b54cf2566cb92fd424ebecbd476a01db81e36ee032d40cc4ffd47"
SOURCE = "c62d06c009a7465db1795b1eb971cfab4ca6ed1f6aa50bc136a4e119db7e42b5"


def profile(program):
    permit(not program.as_dict().get("exports"), "use_hia_compare_order")


def inspect(meter, product):
    """Recognize the exact sectionless executable envelope. Keep a flat payload intact."""
    offset = 0
    kind = "unframed"
    if product.startswith(b"\x7fELF"):
        size = len(product)
        header = struct.pack("<16sHHIQQQIHHHHHH", b"\x7fELF\x02\x01\x01", 2, 62, 1, 0x4000b0,
                             64, 0, 0, 64, 56, 2, 0, 0, 0)
        header += struct.pack("<II6Q", 1, 5, 0, 0x400000, 0x400000, size, size, 4096)
        header += struct.pack("<II6Q", 0x6474e551, 6, 0, 0, 0, 0, 0, 16)
        permit(len(header) == 176 and product.startswith(header), "unsupported_envelope")
        kind = "sectionless_elf64_exec"
        offset = len(header)
    payload = invoke(meter, product)
    require(payload == product[offset:] and payload, "native payload mismatch")
    return dict(format=kind, product_bytes=len(product), product_sha256=digest(product),
                header_bytes=offset, payload_bytes=len(payload), payload_sha256=digest(payload))


def measure(compiler, meter, raw, program):
    profile(program)
    inputs = representations(raw, program)
    images = {}
    for key, payload in inputs.items():
        try:
            images[key] = invoke(compiler, payload)
        except ValueError as exc:
            raise Refused("direct_backend_refusal_" + key) from exc
    product = images["core"]
    permit(all(image == product for image in images.values()), "direct_product_disagreement")
    report = inspect(meter, product)
    report.update(core_sha256=program.sha256, wire_sha256={k: digest(data) for k, data in inputs.items()})
    return report


def compare(compiler, meter, raw, candidate, preview):
    from hepta.hia_agent_assembly import assemble_program
    pinned(compiler, COMPILER)
    pinned(meter, METER)
    before, after = assemble_program(raw), assemble_program(candidate)
    require(preview["original_sha256"] == digest(raw) and preview["source_sha256"] == digest(candidate)
            and before.sha256 == preview["original_core_sha256"] and after.sha256 == preview["core_sha256"],
            "preview identity")
    verify_core(before, after, preview["evidence"])
    original = measure(compiler, meter, raw, before)
    updated = measure(compiler, meter, candidate, after)
    pinned(compiler, COMPILER)
    pinned(meter, METER)
    require(original["format"] == updated["format"], "product format changed")
    deltas = {field: updated[field] - original[field] for field in
              ("product_bytes", "header_bytes", "payload_bytes")}
    require(deltas["product_bytes"] == deltas["payload_bytes"] and deltas["header_bytes"] == 0,
            "header length changed")
    report = dict(schema="hepta.experimental.hia.payload-comparison.v1",
                  target="x86_64-unknown-linux-gnu", format=original["format"],
                  compiler_sha256=COMPILER, meter_sha256=METER, evidence=preview["evidence"],
                  assembly_original_sha256=digest(raw), assembly_candidate_sha256=digest(candidate),
                  original=original, candidate=updated, candidate_minus_original=deltas,
                  payload_changed=original["payload_sha256"] != updated["payload_sha256"],
                  three_inputs_identical_per_order=True, inputs_executed=False,
                  products_loaded=False, products_written=False, speedup_claimed=False,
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
    raw = sys.stdin.buffer.read(1 + (1 << 20))
    try:
        candidate, preview = checked(args.mover.resolve(strict=True), raw, *assemble_program_with_map(raw),
                                     args.function, args.moving, args.before)
        output = compare(args.compiler.resolve(strict=True), args.meter.resolve(strict=True),
                         raw, candidate, preview)
        print(json.dumps(output, sort_keys=True, indent=2))
    except Refused as exc:
        raise SystemExit(str(exc))
