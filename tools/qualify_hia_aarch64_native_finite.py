"""Execute the same pinned native-HIA A64 objects with the original finite callers.

The input manifest is an explicit producer artifact pin, not a correctness proof.
All 34 original scenarios are reconstructed from this checkout before submission;
the consumer has no Core emitter or object reconstruction fallback.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.object_symbols import inspect_object_symbols
from hepta.hia_aarch64_elf import inspect_synthetic_aarch64_elf
from tools.qualify_hia_aarch64_direct_linux import Gate, RUNTIME_EXPORTS, expect, host_identity, read_file
from tools.hia_aarch64_native_finite_inputs import (
    PROFILE, DENOMINATORS, TRAP, canonical, current_sources, original_scenarios,
    payload_pin, validate_prepared,
)


def execute(gate, spec, payloads, compiler, linker):
    name = spec["name"]
    folder = gate.output / name
    folder.mkdir()
    for leaf in ("core.o", "runtime.c", "link.ld"):
        (folder / leaf).write_bytes(payloads[name + "/" + leaf])
    obj = payloads[name + "/core.o"]
    exports = sorted({row["name"] for row in spec["rows"]})
    symbols = inspect_object_symbols(obj, "ELF64", 183)
    expect(symbols["defined"] == frozenset(exports)
           and symbols["undefined"] <= {"calloc", "free"}, "prepared native Core object ABI differs")
    inputs = {leaf: read_file(folder / leaf, 64 << 20)[1] for leaf in ("core.o", "runtime.c", "link.ld")}
    runtime_object, binary = folder / "runtime.o", folder / "program.elf"
    argv = [compiler, "-x", "c", "-std=c11", "-ffreestanding", "-nostdinc", "-fno-builtin",
            "-fno-stack-protector", "-fno-pie", "-fno-asynchronous-unwind-tables",
            "-fno-unwind-tables", "-O2", "-Wall", "-Wextra", "-Werror",
            "-c", str(folder / "runtime.c"), "-o", str(runtime_object)]
    result = gate.run("compile-" + name, argv, timeout=35)
    expect(result.returncode == 0, "original finite C caller compilation failed: " + name)
    runtime, runtime_pin = read_file(runtime_object, 1 << 20)
    abi = inspect_object_symbols(runtime, "ELF64", 183)
    expect(abi["defined"] == RUNTIME_EXPORTS and abi["undefined"] == frozenset(exports),
           "original finite caller ABI differs")
    result = gate.run("link-" + name, [linker, "-m", "aarch64linux", "-static", "-z", "noexecstack",
        "-T", str(folder / "link.ld"), str(folder / "core.o"), str(runtime_object), "-o", str(binary)], timeout=45)
    expect(result.returncode == 0, "target static ELF link failed: " + name)
    elf, elf_pin = read_file(binary, 16 << 20)
    structure = inspect_synthetic_aarch64_elf(elf, tuple(exports) + ("calloc",))
    expect(os.access(binary, os.X_OK), "native target ELF is not executable")
    result = gate.run("execute-" + name, [str(binary)], timeout=25)
    original_status = spec["expected_returncode"]
    expected_status = TRAP["linux_direct_returncode"] if original_status == 134 else original_status
    expect(type(result.returncode) is int and result.returncode == expected_status,
           "native-HIA target exit differs: " + name)
    expect(not result.raw_stderr, "native-HIA finite target wrote unexpected stderr")
    cases, counters = [], []
    for line in result.stdout.splitlines():
        if line.startswith("HIA_DIRECT_AARCH64 case "):
            fields = line.split()
            expect(len(fields) == 4, "bad case frame")
            cases.append((int(fields[2]), int(fields[3])))
        elif line.startswith("HIA_AARCH64 resources "):
            fields = line.split()
            expect(len(fields) == 6, "bad resource frame")
            counters.append([int(v) for v in fields[2:]])
        else:
            raise ValueError("unrecognized native target output")
    expected = [(i, int(row["expected"]) & ((1 << 64) - 1))
                for i, row in enumerate(spec["rows"]) if "expected" in row]
    if original_status == 0:
        expect(cases == expected and counters == [spec["counters"]],
               "original positive rows or resource effects differ")
    elif spec["leak_control"]:
        expect(cases == expected and counters == [[4, 0, 4, 1]],
               "original leak control failed for another reason")
    elif name == "wrong-sum-rejected":
        expect(cases == [(0, 113)] and counters == [], "original wrong-sum control failed for another reason")
    else:
        expect(original_status == 134 and not cases and not counters,
               "declared native trap returned values or failed for another reason")
    expect(all(read_file(folder / leaf, 64 << 20)[1] == pin for leaf, pin in inputs.items())
           and read_file(runtime_object, 1 << 20)[1] == runtime_pin
           and read_file(binary, 16 << 20)[1] == elf_pin,
           "native target inputs or executable changed")
    row = {"name": name, "native_observed": True, "core_object": payload_pin(obj),
           "original_reference_returncode": original_status, "expected_native_returncode": expected_status,
           "returncode": result.returncode, "observed_cases": cases, "observed_counters": counters,
           "runtime_object": runtime_pin, "final_elf": elf_pin, "elf_inventory": structure}
    (folder / "RESULT.json").write_bytes(canonical(row))
    gate.report["results"].append(row)
    gate.save()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--prepared", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--cc", default="gcc")
    parser.add_argument("--ld", default="ld")
    args = parser.parse_args()
    gate = Gate(args.output, prepare_only=False)
    started = time.monotonic_ns()
    gate.report.update(schema=PROFILE, status="native-HIA-target-started", core_codegen="prepared-native-HIA",
                       trap_profile=TRAP, ordinary_installed_package_qualified=False,
                       hardware_attestation_claim=False, physical_board_claim=False)
    gate.save()
    try:
        sources, specs, host = current_sources(), original_scenarios(), host_identity()
        expect(host["system"] == "Linux" and host["machine"].lower() in ("aarch64", "arm64")
               and host["byteorder"] == "little" and host["pointer_bytes"] == 8
               and host["python_elf_machine"] == 183,
               "actual Linux AArch64 ELF interpreter and host required")
        manifest_path = args.prepared / "MANIFEST.json"
        manifest_raw, manifest_physical = read_file(manifest_path, 1 << 20)
        manifest, payloads, physical = validate_prepared(args.prepared, manifest_raw,
                                                        args.manifest_sha256, sources, specs)
        gate.report.update(denominators=DENOMINATORS, host_before=host,
                           prepared_manifest_sha256=args.manifest_sha256,
                           source_inputs_sha256=manifest["source_inputs_sha256"])
        (gate.output / "admitted-prepared-manifest.json").write_bytes(manifest_raw)
        (gate.output / "source-inputs.json").write_bytes(canonical(sources))
        gate.save()
        compiler, linker = gate.tool(args.cc), gate.tool(args.ld)
        target = gate.run("compiler-target", [compiler, "-dumpmachine"], timeout=10)
        expect(target.returncode == 0 and target.stdout.strip().startswith("aarch64")
               and "linux" in target.stdout, "native GNU AArch64 Linux compiler required")
        version = gate.run("linker-version", [linker, "--version"], timeout=10)
        expect(version.returncode == 0 and "GNU ld" in version.stdout, "native GNU linker required")
        for name in ("cc1", "as"):
            result = gate.run("compiler-" + name, [compiler, "-print-prog-name=" + name], timeout=10)
            expect(result.returncode == 0, "compiler subtool identity unavailable")
            gate.tool(result.stdout.strip())
        for spec in specs:
            execute(gate, spec, payloads, compiler, linker)
        expect(len(gate.report["results"]) == 34 and current_sources() == sources and host_identity() == host,
               "consumer source, host or complete scenario denominator changed")
        expect(read_file(manifest_path, 1 << 20)[1] == manifest_physical
               and all(read_file(args.prepared / name, 64 << 20)[1] == pin for name, pin in physical.items()),
               "producer inputs changed during native target execution")
        expect(all(read_file(path, 128 << 20)[1] == pin for path, pin in gate.tools.items()),
               "target compiler or linker changed")
        gate.report.update(status="finite-native-HIA-aarch64-pass", passed=True,
                           native_linux_execution=True, host_after=host, tools=list(gate.tools.values()),
                           source_inventory_equal=True, elapsed_ns=time.monotonic_ns() - started)
        gate.save()
        print(json.dumps({"status": gate.report["status"], "passed": True,
                          "denominators": DENOMINATORS, "report": str(gate.output / "REPORT.json")}))
        return 0
    except BaseException as error:
        gate.report.update(status="failed", passed=False, error=repr(error),
                           traceback=traceback.format_exc(), elapsed_ns=time.monotonic_ns() - started)
        gate.save()
        print(json.dumps({"status": "failed", "error": repr(error), "report": str(gate.output / "REPORT.json")}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
