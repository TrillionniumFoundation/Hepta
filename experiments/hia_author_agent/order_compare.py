# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Measure the machine output of a checked SSA move without loading either object."""
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from hoist import Refused, checked, permit, verify_core
from rename import COMPILER, LIMIT, digest, invoke, pinned, require, wire

METRICS = "adc848acfd8c67e514b8e44b8dd7e8539bdd8011dbe309d75ba37692e6b9f034"
SOURCE = "df8b1e0737f7da57ced88ff38a0290a7c62fb025665d84ae8de188b27a9a1d91"
MAGIC = b"HIAELF1\n"


def inspect(meter, image, exports):
    """Compare independent section parsing with a HIA reader of this fixed layout."""
    from hepta.hia_safe_core_elf import _ELF
    obj = _ELF(image, 1)
    section = obj.section(".text")
    text = section["data"]
    symbols = obj.symbols(".symtab")[2:]
    require(section["type"] == 1 and section["flags"] == 6 and
            obj.section(".rela.text")["size"] == 0 and len(symbols) == len(exports) and
            sorted(s["name"] for s in symbols) == sorted(exports), "scalar ELF layout")
    prefix = symbols[0]["value"]
    require(0 < prefix < len(text), "private prefix")
    header = MAGIC + struct.pack("<5Q", len(image), section["offset"], len(text), prefix, len(symbols))
    entries = bytearray()
    wrappers = []
    cursor = prefix
    for sym in symbols:
        start, size = sym["value"], sym["size"]
        require(sym["info"] == 18 and sym["other"] == 0 and sym["shndx"] == section["index"]
                and start == cursor and 0 < size <= len(text)-start, "public wrapper range")
        cursor += size
        wrappers.append(dict(name=sym["name"], offset=start, bytes=size, sha256=digest(text[start:cursor])))
        entries.extend(struct.pack("<QQ", start, size))
    require(cursor == len(text), "wrapper partition")
    native = invoke(meter, image)
    require(native == header + entries + text, "native ELF measurement mismatch")
    return dict(elf_bytes=len(image), elf_sha256=digest(image), text_offset=section["offset"],
                text_bytes=len(text), text_sha256=digest(text), private_prefix_bytes=prefix,
                private_prefix_sha256=digest(text[:prefix]), wrappers=wrappers,
                wrapper_bytes=len(text)-prefix, measurement_sha256=digest(native))


def representations(raw, program):
    """Keep the caller's original spelling as one of the two assembly inputs."""
    from hepta.hia_agent_assembly import assemble_program, declared_assembly_header, render_assembly
    v1 = render_assembly(program).encode()
    v2 = v1.replace(b"hia-asm.v1 ", b"hia-asm.v2 ", 1)
    inputs = {"hia-asm.v1": v1, "hia-asm.v2": v2}
    original = declared_assembly_header(raw)
    require(original in inputs, "assembly surface")
    inputs[original] = raw
    for key, text in inputs.items():
        require(declared_assembly_header(text) == key and
                assemble_program(text).canonical_bytes == program.canonical_bytes, "assembly identity")
    inputs["core"] = program.canonical_bytes
    permit(all(0 < len(data) <= LIMIT for data in inputs.values()), "backend_packet_bytes")
    return inputs


def profile(program):
    from hepta.hia_opcodes import SCALARS
    doc = program.as_dict()
    exports = doc.get("exports", [])
    permit(bool(exports), "explicit_exports")
    functions = {fn["name"]: fn for fn in doc["functions"]}
    for name in exports:
        fn = functions[name]
        permit(all(p["type"] in SCALARS for p in fn["params"]) and
               all(t in SCALARS for t in fn["returns"]), "scalar_exports")
    return exports


def measure(compiler, meter, raw, program):
    exports = profile(program)
    inputs = representations(raw, program)
    objects = {}
    for key, payload in inputs.items():
        try:
            objects[key] = invoke(compiler, payload)
        except ValueError as exc:
            raise Refused("backend_refusal_" + key) from exc
    obj = objects["core"]
    permit(all(image == obj for image in objects.values()), "backend_object_disagreement")
    result = inspect(meter, obj, exports)
    result["wire_sha256"] = {name: digest(payload) for name, payload in inputs.items()}
    result["core_sha256"] = program.sha256
    return result


def compare(compiler, meter, raw, candidate, preview):
    """Bind the measured bytes to a locally checked move and the exact Core permutation."""
    from hepta.hia_agent_assembly import assemble_program
    pinned(compiler, COMPILER)
    pinned(meter, METRICS)
    before, after = assemble_program(raw), assemble_program(candidate)
    require(preview["original_sha256"] == digest(raw) and preview["source_sha256"] == digest(candidate)
            and before.sha256 == preview["original_core_sha256"] and after.sha256 == preview["core_sha256"],
            "preview identity")
    verify_core(before, after, preview["evidence"])
    original = measure(compiler, meter, raw, before)
    updated = measure(compiler, meter, candidate, after)
    pinned(compiler, COMPILER)
    pinned(meter, METRICS)
    fields = ["elf_bytes", "text_bytes", "private_prefix_bytes", "wrapper_bytes"]
    deltas = {key: updated[key]-original[key] for key in fields}
    require(deltas["text_bytes"] == deltas["private_prefix_bytes"] + deltas["wrapper_bytes"],
            "partition delta")
    report = dict(schema="hepta.experimental.hia.compare-order.v1", target="x86_64-unknown-linux-gnu",
                  format="ELF64 ET_REL", compiler_sha256=COMPILER, meter_sha256=METRICS,
                  assembly_original_sha256=digest(raw), assembly_candidate_sha256=digest(candidate),
                  evidence=preview["evidence"], original=original, candidate=updated,
                  candidate_minus_original=deltas,
                  text_changed=original["text_sha256"] != updated["text_sha256"],
                  three_inputs_identical_per_order=True, inputs_executed=False,
                  objects_loaded=False, objects_written=False, speedup_claimed=False,
                  attribution="Private prefix includes all function bodies. Named public symbols are wrappers.")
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
        output = compare(args.compiler.resolve(strict=True), args.meter.resolve(strict=True),
                         raw, candidate, preview)
        print(json.dumps(output, sort_keys=True, indent=2))
    except Refused as exc:
        raise SystemExit(str(exc))
