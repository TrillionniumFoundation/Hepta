"""Produce all original finite A64 objects using the selected native HIA compiler.

This x86-hosted stage does not execute A64 and cannot report native target PASS.
The target consumer must receive the explicit resulting MANIFEST.json digest.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.object_symbols import inspect_object_symbols
from hepta.hia_program_selfhost import _Selection, AARCH64_TARGET
from tools.qualify_hia_aarch64_direct_linux import Gate, expect, read_file, host_identity
from tools.hia_aarch64_native_finite_inputs import (
    PROFILE, DENOMINATORS, TRAP, COMPILER_PROFILE, canonical, current_sources,
    original_scenarios, scenario_payloads, expected_payload_names, payload_pin,
    strict_json, validate_prepared,
)

NATIVE_CHILD = r'''
import importlib.abc,json,pathlib,sys
sys.path.insert(0,sys.argv[1])
class RejectHostEmitter(importlib.abc.MetaPathFinder):
    def find_spec(self,name,path=None,target=None):
        if name in {'tools','tests'} or name.startswith(('tools.','tests.')) or name in {
            'hepta.hia_program_native','hepta.hia_machine_x64','hepta.hia_machine_elf',
            'hepta.hia_program_aarch64_direct','hepta.hia_machine_aarch64_direct',
            'hepta.hia_machine_aarch64_elf'}:
            raise AssertionError('host machine emitter or authoring import: '+name)
sys.meta_path.insert(0,RejectHostEmitter())
from hepta.hia_program_selfhost import build_program_selfhost
raw=pathlib.Path(sys.argv[2]).read_bytes()
report=build_program_selfhost(raw,sys.argv[5],manifest=sys.argv[3],manifest_sha256=sys.argv[4],
    target='aarch64-unknown-linux-gnu',timeout_seconds=30)
print(json.dumps(report,sort_keys=True,separators=(',',':'),ensure_ascii=False,allow_nan=False))
'''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--compiler-manifest", type=Path, required=True)
    parser.add_argument("--compiler-manifest-sha256", required=True)
    args = parser.parse_args()
    gate = Gate(args.output, prepare_only=True)
    started = time.monotonic_ns()
    gate.report.update(schema=PROFILE, status="native-object-preparation-started",
                       compiler_host_target="x86_64-unknown-linux-gnu",
                       core_codegen="selected-native-HIA", trap_profile=TRAP,
                       ordinary_installed_package_qualified=False)
    gate.save()
    try:
        host = host_identity()
        expect(host["system"] == "Linux" and host["machine"] in ("x86_64", "amd64")
               and host["python_elf_machine"] == 62, "producer requires the actual x86-64 Linux compiler host")
        sources = current_sources()
        specs = original_scenarios()
        manifest_raw, manifest_physical = read_file(args.compiler_manifest, 1 << 20)
        expect(sha256(manifest_raw).hexdigest() == args.compiler_manifest_sha256,
               "explicit native compiler manifest pin differs")
        selection = _Selection(args.compiler_manifest, args.compiler_manifest_sha256,
                               target=AARCH64_TARGET)
        selected = strict_json(manifest_raw)
        expect(selected["profile"] == COMPILER_PROFILE, "selected compiler is not the native A64 profile")
        executable_path = args.compiler_manifest.parent / selected["executable_path"]
        executable, executable_physical = read_file(executable_path, 16 << 20)
        expect(sha256(executable).hexdigest() == selected["executable_sha256"],
               "selected compiler executable differs")
        for name, raw in {"SCENARIOS.json": canonical(specs),
                          "source-inputs.json": canonical(sources),
                          "compiler-manifest.json": manifest_raw,
                          "compiler-host-x86.elf": executable}.items():
            (gate.output / name).write_bytes(raw)
        gate.report.update(host_before=host, denominators=DENOMINATORS,
                           source_inputs_sha256=sha256(canonical(sources)).hexdigest(),
                           original_scenarios_sha256=sha256(canonical(specs)).hexdigest())
        gate.save()
        for spec in specs:
            folder = gate.output / spec["name"]
            folder.mkdir()
            for name, raw in scenario_payloads(spec).items():
                (folder / name).write_bytes(raw)
            result = gate.run("native-" + spec["name"], [sys.executable, "-I", "-S", "-B", "-c",
                NATIVE_CHILD, str(ROOT), str(folder / "projected-core.json"),
                str(args.compiler_manifest.resolve()), args.compiler_manifest_sha256,
                str(folder / "core.o")], timeout=30)
            expect(result.returncode == 0 and not result.raw_stderr,
                   "selected native HIA compiler failed: " + spec["name"])
            receipt = strict_json(result.raw_stdout)
            artifact, _ = read_file(folder / "core.o", 1 << 20)
            inventory = inspect_object_symbols(artifact, "ELF64", 183)
            exports = sorted({row["name"] for row in spec["rows"]})
            expect(inventory["defined"] == frozenset(exports)
                   and inventory["undefined"] <= {"calloc", "free"},
                   "native object ABI inventory differs: " + spec["name"])
            expect(receipt["artifact_sha256"] == sha256(artifact).hexdigest(),
                   "native object and receipt differ")
            (folder / "native-build.json").write_bytes(canonical(receipt))
            gate.report["results"].append({"name": spec["name"], "native_compiler_executed": True,
                "native_target_executed": False, "object": payload_pin(artifact),
                "original_returncode": spec["expected_returncode"]})
            gate.save()
        expect(current_sources() == sources and host_identity() == host,
               "producer source or host identity changed")
        expect(read_file(args.compiler_manifest, 1 << 20)[1] == manifest_physical
               and read_file(executable_path, 16 << 20)[1] == executable_physical,
               "producer compiler input changed")
        selection.check()
        payloads = {name: payload_pin(read_file(gate.output / name, 64 << 20)[0])
                    for name in sorted(expected_payload_names(specs))}
        manifest = {"schema": PROFILE, "denominators": DENOMINATORS, "trap_profile": TRAP,
                    "source_inputs_sha256": sha256(canonical(sources)).hexdigest(),
                    "original_scenarios_sha256": sha256(canonical(specs)).hexdigest(),
                    "compiler_manifest_sha256": args.compiler_manifest_sha256,
                    "compiler_manifest_input_path": str(args.compiler_manifest.resolve()),
                    "payloads": payloads}
        raw = canonical(manifest)
        manifest_sha = sha256(raw).hexdigest()
        validate_prepared(gate.output, raw, manifest_sha, sources, specs)
        (gate.output / "MANIFEST.json").write_bytes(raw)
        gate.report.update(status="native-HIA-objects-prepared", passed=False,
                           preparation_controls_passed=True, native_linux_execution=False,
                           prepared_manifest_sha256=manifest_sha, source_inventory_equal=True,
                           host_after=host, elapsed_ns=time.monotonic_ns() - started)
        gate.save()
        print(json.dumps({"status": gate.report["status"], "passed": False,
                          "preparation_controls_passed": True,
                          "manifest_sha256": manifest_sha,
                          "denominators": DENOMINATORS, "output": str(gate.output)}))
        return 0
    except BaseException as error:
        gate.report.update(status="failed", passed=False, error=repr(error),
                           traceback=traceback.format_exc(), elapsed_ns=time.monotonic_ns() - started)
        gate.save()
        print(json.dumps({"status": "failed", "error": repr(error), "output": str(gate.output)}))
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
