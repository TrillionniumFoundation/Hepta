"""Build a separate Store from unmodified HIA bodies with the current native ABI.

The historical v95 plan, filtered images and byte pins are never rewritten.
This version uses all 25 complete, unfiltered native compiler outputs. Only
the syscall adapter's unit locations and the HIA packer's embedded adapter
literals are rebound to their actual sizes. Native HIA packers emit every
module and the executable; independent host checks compare their full bytes.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import assemble_program, render_assembly
from tools.build_hia_agent_batch_commit import assemble_adapter, verify_placement
from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.hia_native_adapter_binding import bind_adapter, elf_header, read_adapter_binding
from tools.hia_native_store_contract import (
    HISTORICAL_COMMIT, PLAN_SHA256, original_plan,
    require_registered_sources, validate_original_sources,
)
from tools.qualify_hia_selfhost import compile_stage
from tools.qualify_hia_selfhost_cli import inspect_executable

PROFILE = "hepta.hia.native-store-current-abi-unfiltered.v1"
DRIVER = "tools/build_hia_native_store_current.py"
QUALIFIER = "tools/qualify_hia_native_store_current.py"
CONTROL = "tests/test_hia_native_store_current_source.py"
DOCUMENT = "docs/HIA_NATIVE_STORE_CURRENT_ABI.md"
SOURCE_FILES = (DRIVER, QUALIFIER, CONTROL, DOCUMENT)
PROGRAMS = "examples/hia_bootstrap/agent_store/"
ADAPTER = "tools/hia_agent_store_syscalls.S"
CAPACITY = 1 << 20
ROOT_INSTRUCTIONS = (b"\xe8", b"\xe8", b"\x48\x8d\x35", b"\xe8")

# The complete fixed header authored by the unchanged bundle_packer.hepta:f5.
# f0 sets byte 28 and eight rel32 fields; all remaining bytes are invariant.
# This is a checking oracle, never the source of a published module image.
BUNDLE_HEADER = bytes.fromhex(
    "4883fe10725148b8484941554e4954314839077542488b47084883f8007338"
    "4883c7104883ee104883f80074304883f801742f4883f802742e4883f803742d"
    "4883f804742c4883f805742b4883f806742a4883f8077429b810000000c3"
    "e900000000e900000000e900000000e900000000e900000000e900000000"
    "e900000000e900000000"
)


def digest(raw):
    return sha256(raw).hexdigest()


def write_new(path, raw, mode=0o600):
    with Path(path).open("xb") as stream:
        stream.write(raw)
        os.fchmod(stream.fileno(), mode)


def require_current_sources(admitted):
    require_registered_sources(admitted)
    for name in SOURCE_FILES:
        if admitted.get(name) != digest((ROOT / name).read_bytes()):
            raise ValueError("current cold closure omits Store current-ABI input: " + name)


def locations(modules, sizes):
    result = {}
    for expected_role, group in enumerate(modules):
        if group["role"] != expected_role or not 1 <= len(group["units"]) <= 8:
            raise ValueError("Store module role or extent differs")
        at = 136
        for name in group["units"]:
            size = sizes[name]
            if type(size) is not int or not 0 < size <= CAPACITY:
                raise ValueError("Store unit extent exceeds the original limit")
            key = group["role"], at
            if key in result or name in result.values():
                raise ValueError("Store module contains a duplicate unit")
            result[key] = name
            at = (at + size + 7) // 8 * 8
    return result


def expected_bundle(parts):
    if not 1 <= len(parts) <= 8 or any(not 0 < len(p) <= CAPACITY for p in parts):
        raise ValueError("Store bundle parts exceed the original limit")
    if len(BUNDLE_HEADER) != 133:
        raise ValueError("fixed Store bundle header differs")
    expected = bytearray(BUNDLE_HEADER)
    expected[28] = len(parts)
    starts = []
    for part in parts:
        expected.extend(bytes((-len(expected)) % 8))
        starts.append(len(expected))
        expected.extend(part)
    if len(expected) > CAPACITY:
        raise ValueError("Store module exceeds the unchanged native output capacity")
    for index in range(8):
        at = 94 + 5 * index
        target = starts[index] if index < len(starts) else 87
        struct.pack_into("<i", expected, at, target - at - 4)
    return bytes(expected)


def relocate_unit_table(old_plan, current_sizes, source):
    """Retain module roles, workspaces and ordering while rebinding offsets."""
    old_sizes = {name: unit["image_bytes"] for name, unit in old_plan["units"].items()
                 if "id" in unit}
    old = locations(old_plan["modules"], old_sizes)
    new = locations(old_plan["modules"], current_sizes)
    by_name = {name: key for key, name in new.items()}
    before, marker, table = source.decode("ascii").partition("unit_table:\n")
    if not marker or table.count(".quad ") != 25:
        raise ValueError("original Store syscall unit table differs")
    changes = []

    def relocate(match):
        role, at = int(match[1]), int(match[2])
        if at == 0:
            return match[0]
        name = old[(role, at)]
        new_role, new_at = by_name[name]
        if role != new_role:
            raise ValueError("Store unit changed its module role")
        changes.append({"unit": name, "role": role, "old": at, "new": new_at})
        return " .quad " + str(role) + "," + str(new_at) + "," + match[3]

    table, rows = re.subn(r"^ \.quad (\d+),(\d+),([^\n]+)$", relocate, table, flags=re.M)
    if rows != 25 or len(changes) != 23:
        raise ValueError("Store syscall table inventory changed")
    rebound = before + marker + table
    old_producer = next(at for (_, at), name in old.items() if name == "producer")
    new_producer = by_name["producer"][1]
    needle = " add r11," + str(old_producer) + "\n"
    if rebound.count(needle) != 1:
        raise ValueError("Store producer call location differs")
    rebound = rebound.replace(needle, " add r11," + str(new_producer) + "\n", 1).encode("ascii")
    return rebound, changes, old_producer, new_producer


def rebind_adapter(output, old_plan, current_sizes, source, packer):
    """Retain every syscall instruction and workspace; change only unit offsets."""
    rebound, changes, old_producer, new_producer = relocate_unit_table(old_plan, current_sizes, source)
    write_new(output / "hia_agent_store_syscalls.S", rebound)
    original_output, current_output = output / "original-adapter", output / "current-adapter"
    original_output.mkdir(mode=0o700)
    current_output.mkdir(mode=0o700)
    old_stub, old_symbols, _ = assemble_adapter(original_output, "hia_agent_store_syscalls.S", source)
    new_stub, new_symbols, _ = assemble_adapter(current_output, "hia_agent_store_syscalls.S", rebound)
    wanted, size, holes = read_adapter_binding(packer, source, calls=4)
    if (digest(old_stub) != wanted.hex() or size != len(old_stub)
            or len(old_stub) != len(new_stub) or old_symbols != new_symbols):
        raise ValueError("Store adapter layout changed beyond fixed unit addresses")
    old_prefix, new_prefix = elf_header() + old_stub, elf_header() + new_stub
    old_prefix += bytes((-len(old_prefix)) % 8)
    new_prefix += bytes((-len(new_prefix)) % 8)
    document = assemble_program(packer).as_dict()
    seen = bytearray(len(old_prefix))
    changed = 0
    for function in document["functions"]:
        if function["name"] not in {"f" + str(i) for i in range(4, 20)}:
            continue
        if len(function["blocks"]) != 1:
            raise ValueError("original Store packer literal function changed")
        operations = function["blocks"][0]["ops"]
        for index, operation in enumerate(operations):
            if operation["op"] != "call" or operation["attrs"].get("function") not in {"f2", "f3"}:
                continue
            if index < 2:
                raise ValueError("Store packer literal is missing")
            offset, value = operations[index - 2:index]
            if (offset["op"] != "const" or value["op"] != "const"
                    or operation["args"] != ["v0", offset["out"][0]["name"], value["out"][0]["name"]]):
                raise ValueError("Store packer literal call differs")
            at = offset["attrs"]["value"]
            width = 8 if operation["attrs"]["function"] == "f2" else 4
            if (type(at) is not int or not 0 <= at <= len(old_prefix) - width
                    or value["attrs"]["value"] != int.from_bytes(old_prefix[at:at + width], "little")
                    or any(seen[at:at + width])):
                raise ValueError("Store packer does not reproduce the original adapter literal")
            seen[at:at + width] = bytes([1]) * width
            fresh = int.from_bytes(new_prefix[at:at + width], "little")
            changed += fresh != value["attrs"]["value"]
            value["attrs"]["value"] = fresh
    if not all(covered or old_prefix[i] == new_prefix[i] == 0 for i, covered in enumerate(seen)):
        raise ValueError("Store packer has an uncovered nonzero adapter byte")
    document["functions"] = [f for f in document["functions"] if f["name"] != "adapter_binding"]
    bind_adapter(document, rebound, new_stub, holes)
    packer_source = render_assembly(document).encode()
    binding = read_adapter_binding(packer_source, rebound, calls=4)
    write_new(output / "packer.hepta", packer_source)
    write_new(output / "adapter-relocations.json", (json.dumps({
        "unit_table": changes, "producer": {"old": old_producer, "new": new_producer},
        "changed_literal_words": changed, "original_adapter_sha256": digest(old_stub),
        "current_adapter_sha256": digest(new_stub), "instruction_layout_unchanged": True,
    }, sort_keys=True, indent=2) + "\n").encode())
    return packer_source, binding


def build(output, compiler, cold_report):
    output, compiler, cold_report = map(Path, (output, compiler, cold_report))
    compiler_bytes, cold_bytes = compiler.read_bytes(), cold_report.read_bytes()
    admitted = admit_cold_build(compiler_bytes, cold_bytes)
    require_current_sources(admitted)
    validate_original_sources()
    original = original_plan()
    units = {name: spec for name, spec in original["units"].items() if "id" in spec}
    if len(units) != 25 or sorted(spec["id"] for spec in units.values()) != list(range(25)):
        raise ValueError("original Store unit inventory differs")
    paths = (ADAPTER, PROGRAMS + "packer.hepta", PROGRAMS + "bundle_packer.hepta",
             *(PROGRAMS + spec["source"] for spec in units.values()), *SOURCE_FILES)
    sources = {name: (ROOT / name).read_bytes() for name in paths}
    if any(admitted.get(name) != digest(raw) for name, raw in sources.items()):
        raise ValueError("current Store source differs from the admitted cold closure")
    output.mkdir(mode=0o700)
    compiled, receipts = {}, {}

    def compile_one(label, source, producer=compiler, suffix=".image.bin"):
        producer_bytes = producer.read_bytes()
        path, receipt = compile_stage(output, label, producer, source, output_extension=suffix)
        raw = path.read_bytes()
        if (receipt["artifact_sha256"] != digest(producer_bytes)
                or receipt["input_sha256"] != digest(source)
                or receipt["produced_sha256"] != digest(raw)
                or receipt["produced_bytes"] != len(raw)
                or producer.read_bytes() != producer_bytes):
            raise ValueError("current Store native compilation identity changed: " + label)
        compiled[label] = (path, raw)
        receipts[label] = receipt
        return path, raw

    for name, spec in units.items():
        compile_one(name, sources[PROGRAMS + spec["source"]])
    sizes = {name: len(compiled[name][1]) for name in units}
    locations(original["modules"], sizes)
    bundle_packer, _ = compile_one("bundle-packer", sources[PROGRAMS + "bundle_packer.hepta"])
    module_root = output / "module-root"
    module_root.mkdir(mode=0o700)
    modules, records = [], []
    for group in original["modules"]:
        role = group["role"]
        parts = [compiled[name][1] for name in group["units"]]
        expected = expected_bundle(parts)
        counts = [len(part) for part in parts] + [0] * (8 - len(parts))
        payload = struct.pack("<8s11Q", b"HIAUBPK1", 1, len(parts), 0, *counts) + b"".join(parts)
        _, raw = compile_one("module-" + str(role), payload, bundle_packer, ".bundle.bin")
        if raw != expected:
            raise ValueError("native Store module differs from the complete byte-copy/jump oracle")
        name = "module-" + str(role) + ".bin"
        write_new(module_root / name, raw, 0o400)
        modules.append({key: group[key] for key in ("role", "units", "workspace", "output")}
                       | {"sha256": digest(raw), "bytes": len(raw)})
        records.append(name.encode().ljust(64, b"\0") + struct.pack("<Q", len(raw))
                       + sha256(raw).digest() + struct.pack("<3Q", group["workspace"], group["output"], role))
    manifest = struct.pack("<8s3Q", b"HIAMSI01", 1, len(records), 0) + b"".join(records)
    write_new(output / "modules.bin", manifest)
    packer_source, binding = rebind_adapter(output, original, sizes, sources[ADAPTER],
                                           sources[PROGRAMS + "packer.hepta"])
    packer, _ = compile_one("current-packer", packer_source)
    parts = {"loader": compiled["loader"][1], "owner": compiled["owner"][1],
             "manifest": manifest, "json": compiled["JSON_hub"][1]}
    packet = struct.pack("<8s4Q", b"HIA4PK01", *(len(part) for part in parts.values())) + b"".join(parts.values())
    _, binary = compile_one("hia-agent-store-current", packet, packer, ".elf")
    inspection = inspect_executable(binary)
    verify_placement(binary, binding, parts, instructions=ROOT_INSTRUCTIONS)
    if (current_sources() != admitted or compiler.read_bytes() != compiler_bytes
            or cold_report.read_bytes() != cold_bytes
            or any((ROOT / name).read_bytes() != raw for name, raw in sources.items())
            or any(path.read_bytes() != raw for path, raw in compiled.values())):
        raise ValueError("current Store source or native product changed before publication")
    validate_original_sources()
    for group in modules:
        if digest((module_root / ("module-" + str(group["role"]) + ".bin")).read_bytes()) != group["sha256"]:
            raise ValueError("Store module changed before publication")
    executable = output / "hia-agent-store-current"
    write_new(executable, binary, 0o500)
    plan = {
        "schema": PROFILE, "image_kind": "native-compiler-flat-unfiltered.v1",
        "historical_commit": HISTORICAL_COMMIT, "historical_plan_sha256": PLAN_SHA256,
        "compiler_sha256": digest(compiler_bytes), "cold_report_sha256": digest(cold_bytes),
        "units": {name: {"id": spec["id"], "source": spec["source"],
                           "image_bytes": sizes[name], "image_sha256": digest(compiled[name][1])}
                  for name, spec in units.items()},
        "modules": modules, "module_manifest_sha256": digest(manifest),
        "executable_sha256": digest(binary), "executable_bytes": len(binary),
        "generated_adapter_sha256": digest((output / "hia_agent_store_syscalls.S").read_bytes()),
        "generated_packer_sha256": digest(packer_source),
    }
    plan_raw = (json.dumps(plan, sort_keys=True, indent=2) + "\n").encode()
    write_new(output / "current-build-plan.json", plan_raw)
    report = {
        "schema": PROFILE, "status": "CURRENT_NATIVE_STORE_BUILT_REQUIRES_RUNTIME",
        "source_sha256": {name: digest(raw) for name, raw in sources.items()},
        "compiler_sha256": digest(compiler_bytes), "cold_report_sha256": digest(cold_bytes),
        "plan_sha256": digest(plan_raw), "module_root": "module-root",
        "executable_path": executable.name, "executable_sha256": digest(binary),
        "executable": inspection, "compile_receipts": receipts,
        "all_module_bytes_independently_checked": True,
        "all_original_application_source_bytes_retained": True,
        "historical_v95_reproduced": False, "native_store_engine_qualified": False,
        "default_sqlite_replaced": False, "release_promoted": False,
    }
    write_new(output / "build.json", (json.dumps(report, sort_keys=True, indent=2) + "\n").encode())
    return executable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("compiler", "cold-report", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    args = parser.parse_args()
    print(build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve()))


if __name__ == "__main__":
    main()
