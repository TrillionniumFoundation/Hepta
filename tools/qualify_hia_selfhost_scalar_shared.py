"""Qualify one frozen selfhost scalar shared slice with its matching cold B3.

Every output is newly built through the actual public API. The independent
checker runs before any generated function is loaded. This is a finite native
campaign, not a compiler-soundness theorem or MCP/deployment qualification.
"""
from __future__ import annotations

import argparse
import ctypes
import _ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

WHOLE_SECONDS = 180
HIGH_WORDS = (0, 0xffffffffffffff00, 0x8000000000000000, 0x123456789abcde00)


def require(condition, message):
    if not condition:
        raise ValueError(message)


def file_hash(path):
    return sha256(Path(path).read_bytes()).hexdigest()


def fixtures():
    """Small independent modular references; no producer-derived expected data."""
    operations = {
        "identity": (None, lambda x: x),
        "const": ("const", lambda x: 169),
        "add": ("int.add.wrap", lambda x: (x + 169) & 255),
        "sub": ("int.sub.wrap", lambda x: (x - 169) & 255),
        "mul": ("int.mul.wrap", lambda x: (x * 169) & 255),
        "and": ("bit.and", lambda x: x & 169),
        "or": ("bit.or", lambda x: x | 169),
        "xor": ("bit.xor", lambda x: x ^ 169),
        "not": ("bit.not", lambda x: (~x) & 255),
    }
    for name, (operation, reference) in operations.items():
        params = [{"name": "x", "type": "u8"}]
        ops, result = [], "x"
        if operation == "const":
            ops = [{"op": "const", "args": [], "attrs": {"value": 169},
                    "out": [{"name": "answer", "type": "u8"}]}]
            result = "answer"
        elif operation == "bit.not":
            ops = [{"op": operation, "args": ["x"], "attrs": {},
                    "out": [{"name": "answer", "type": "u8"}]}]
            result = "answer"
        elif operation is not None:
            ops = [{"op": "const", "args": [], "attrs": {"value": 169},
                    "out": [{"name": "factor", "type": "u8"}]},
                   {"op": operation, "args": ["x", "factor"], "attrs": {},
                    "out": [{"name": "answer", "type": "u8"}]}]
            result = "answer"
        core = {"schema": "hepta.hia.program.v8", "module": "selfhost_scalar_shared_qualification",
                "functions": [{"name": "qualified_" + name, "params": params, "returns": ["u8"],
                    "effects": [], "entry": "entry",
                    "blocks": [{"id": "entry", "params": params, "ops": ops,
                                "term": {"op": "ret", "values": [result]}}]}]}
        yield name, core, [reference(x) for x in range(256)]


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler-manifest", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--bootstrap-compiler", type=Path, required=True)
    parser.add_argument("--cold-report", type=Path, required=True)
    parser.add_argument("--expected-tree", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    started = time.monotonic()
    deadline = started + WHOLE_SECONDS
    args.output = args.output.absolute()
    require(ROOT not in args.output.parents and args.output != ROOT,
            "qualification output must be outside the source tree")
    require(not args.output.exists() and not args.output.is_symlink(), "new output directory required")
    args.output.mkdir(parents=True, exist_ok=False)
    report = {"schema": "hepta.hia.selfhost-scalar-shared-native-qualification.v1",
              "status": "STARTED", "whole_budget_seconds": WHOLE_SECONDS,
              "expected_tree": args.expected_tree, "programs": [],
              "native_calls": 0, "completed_verified_builds": 0, "cleanup_errors": [],
              "scope": {"primitive_v8": True, "one_u8_parameter_and_result": True,
                        "independent_conditional_model_validation": True,
                        "whole_language_or_isa_soundness_proved": False,
                        "mcp_or_production_activated": False}}

    def save():
        temporary = args.output / "summary.json.writing"
        temporary.write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
        temporary.replace(args.output / "summary.json")

    def remaining():
        value = deadline - time.monotonic()
        require(value > 0, "original whole qualification deadline exhausted")
        return value

    def git(*arguments):
        tool = Path(shutil.which("git") or "")
        require(tool.is_absolute() and tool.is_file(), "existing absolute git required")
        result = subprocess.run([str(tool.resolve()), *arguments], cwd=ROOT,
                                capture_output=True, timeout=min(10, remaining()), check=False)
        require(result.returncode == 0, "Git source inspection failed")
        return result.stdout

    def snapshot():
        require(git("status", "--porcelain", "--untracked-files=all") == b"",
                "qualification requires the complete clean frozen source tree")
        actual_tree = git("rev-parse", "HEAD^{tree}").decode().strip()
        require(actual_tree == args.expected_tree, "actual source tree differs from the declared tree")
        paths = [part.decode() for part in git("ls-files", "-z").split(b"\0") if part]
        require(paths and len(paths) == len(set(paths)), "complete unique tracked source inventory")
        result = {}
        for name in paths:
            remaining()
            path = ROOT / name
            require(path.is_file() and not path.is_symlink(), "ordinary frozen source files required")
            result[name] = file_hash(path)
        return {"head": git("rev-parse", "HEAD").decode().strip(), "tree": actual_tree, "files": result}

    save()
    try:
        from hepta.hia_compiler_producer import SelfhostProducer
        from hepta.hia_native_differential import _pin_native_artifact
        from hepta.hia_program import execute_program, verify_program
        from hepta.hia_safe_core import SELFHOST_SCALAR_ARTIFACT_PROFILE
        from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact
        from hepta.hia_safe_core_selfhost_elf import SELFHOST_SCALAR_LAYOUT
        from hepta.hia_selfhost_scalar_shared import build_verified_selfhost_scalar_shared
        from tools.build_hia_json_preflight import admit_cold_build
        source_before = snapshot()
        report["source_before"] = source_before
        pinned_inputs = {str(p.absolute()): file_hash(p) for p in
                         (args.compiler_manifest, args.bootstrap_compiler, args.cold_report)}
        cold_bytes = args.cold_report.read_bytes()
        bootstrap_bytes = args.bootstrap_compiler.read_bytes()
        admitted = admit_cold_build(bootstrap_bytes, cold_bytes)
        selected = SelfhostProducer(args.compiler_manifest, args.manifest_sha256)
        producer = selected.description()
        require(producer["compiler_cold_report_sha256"] == sha256(cold_bytes).hexdigest()
                and producer["compiler_provenance"]["compiler_sha256"] == sha256(bootstrap_bytes).hexdigest(),
                "compiler must come from this exact completed cold B3")
        report.update(compiler_producer=producer, cold_source_entries=len(admitted),
                      input_hashes_before=pinned_inputs)
        save()
        for name, core, expected in fixtures():
            remaining()
            subject = args.output / name
            subject.mkdir()
            raw = json.dumps(core, sort_keys=True, separators=(",", ":")).encode()
            (subject / "program.core.json").write_bytes(raw)
            (subject / "expected.json").write_text(json.dumps(expected) + "\n")
            checked = verify_program(raw)
            export = core["functions"][0]["name"]
            for value, answer in enumerate(expected):
                observed = execute_program(checked, export, [value], max_steps=128)
                require(observed["status"] == "returned" and observed["values"] == [answer],
                        "independent modular reference differs from current Core")
            row = {"name": name, "core_sha256": checked.sha256, "core_reference_cases": 256,
                   "status": "BUILDING", "native_calls": 0}
            report["programs"].append(row)
            save()
            result = build_verified_selfhost_scalar_shared(raw, subject / "program.so",
                manifest=args.compiler_manifest, manifest_sha256=args.manifest_sha256,
                timeout_seconds=min(60, remaining() - 3), query_directory=subject / "queries")
            report["completed_verified_builds"] += 1
            (subject / "build.json").write_text(json.dumps(result, indent=2, sort_keys=True) + "\n")
            object_bytes = bytes.fromhex(result["object_bytes_hex"])
            (subject / "program.o").write_bytes(object_bytes)
            final = (subject / "program.so").read_bytes()
            validation = result["validation"]
            require(validation["ok"] and validation["profile"] == SELFHOST_SCALAR_ARTIFACT_PROFILE
                    and [item["result"] for item in validation["obligations"]] == ["sat"] + ["unsat"] * 4,
                    "fresh complete independent semantic proof required before loading")
            require(sha256(object_bytes).hexdigest() == result["object_sha256"]
                    and sha256(final).hexdigest() == result["artifact_sha256"],
                    "retained actual object/final bytes differ from build")
            remaining()
            original, _, descriptor = _pin_native_artifact(subject / "program.so")
            library = None
            try:
                require(original == final, "sealed file differs from the proved image")
                library = ctypes.CDLL("/proc/self/fd/" + str(descriptor),
                                      mode=os.RTLD_LOCAL | os.RTLD_NOW)
                function = getattr(library, export)
                function.argtypes, function.restype = [ctypes.c_uint64], ctypes.c_uint64
                before = bind_loaded_safe_core_artifact(object_bytes, final, export, descriptor,
                    function, artifact_layout=SELFHOST_SCALAR_LAYOUT)
                require(before["image_binding"] == validation["image_binding"],
                        "whole live executable range differs from the proof subject")
                (subject / "loaded-before.json").write_text(json.dumps(before, indent=2, sort_keys=True) + "\n")
                with (subject / "observations.jsonl").open("x") as stream:
                    for high in HIGH_WORDS:
                        for low, answer in enumerate(expected):
                            remaining()
                            actual = function(high | low)
                            observation = {"argument_u64": high | low, "expected_u64": answer,
                                           "actual_rax_u64": actual}
                            stream.write(json.dumps(observation, sort_keys=True) + "\n")
                            row["native_calls"] += 1
                            report["native_calls"] += 1
                            require(actual == answer, "actual complete RAX differs from modular reference")
                after = bind_loaded_safe_core_artifact(object_bytes, final, export, descriptor,
                    function, artifact_layout=SELFHOST_SCALAR_LAYOUT)
                require(before == after, "live bytes or mapping changed during finite calls")
                (subject / "loaded-after.json").write_text(json.dumps(after, indent=2, sort_keys=True) + "\n")
            finally:
                try:
                    if library is not None:
                        _ctypes.dlclose(library._handle)
                finally:
                    os.close(descriptor)
            row.update(status="PASS", object_sha256=result["object_sha256"],
                       final_sha256=result["artifact_sha256"], actual_loaded_bytes_stable=True,
                       full_rax_observations=1024, original_smt_queries=5, descriptor_closed=True)
            save()
        selected.selection.check()
        report["source_after"] = snapshot()
        require(report["source_after"] == source_before, "complete source changed during qualification")
        require(all(file_hash(path) == digest for path, digest in pinned_inputs.items()),
                "pinned compiler/cold inputs changed")
        require(admit_cold_build(bootstrap_bytes, cold_bytes) == admitted, "cold source binding changed")
        require(len(report["programs"]) == 9 and report["native_calls"] == 9216
                and report["completed_verified_builds"] == 9, "exact finite denominator required")
        remaining()
        report.update(status="PASS", full_source_stable=True, original_smt_queries=45,
                      actual_loaded_bytes_observed=True, native_function_calls=9216)
    except BaseException as error:
        report.update(status="FAIL", error_type=type(error).__name__, error=str(error))
        raise
    finally:
        report["wall_seconds"] = time.monotonic() - started
        save()
        print(json.dumps({"status": report["status"], "programs": len(report["programs"]),
                          "native_calls": report["native_calls"], "wall_seconds": report["wall_seconds"]},
                         sort_keys=True), flush=True)
    return report


if __name__ == "__main__":
    main()
