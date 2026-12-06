"""Check and observe one Agent's supplied machine artifact, without rebuilding it.

The original D2 independent model, original 15,000 ms semantic budget and
profile-1 limits remain unchanged. This observes a new owned child mapping;
it does not inspect the MCP Worker's private mapping or prove all of x86.
"""
from __future__ import annotations

import argparse
import ctypes
import _ctypes
from hashlib import sha256
import importlib.abc
import os
from pathlib import Path
import resource
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from loaded_agent_artifacts import pin, require, same, strict, validate_build_links, workload_cases
from loaded_agent_io import Capture, HEPTA, RUNTIME, HELPERS, absolute, source_modules, write_json

INPUT_SCHEMA = "hepta.runtime.loaded-agent-child-input.v1"
OBLIGATIONS = (("caller_contract_nonvacuous", "sat"),
               ("machine_memory_access_bounds", "unsat"),
               ("sysv_stack_alignment_and_preservation", "unsat"),
               ("all_inputs_reach_a_terminal_model_outcome", "unsat"),
               ("core_to_final_image_return_abort_and_caller_bytes", "unsat"))
FORBIDDEN = ("hepta.hia_program_native", "hepta.hia_program_llvm", "hepta.hia_program_aarch64",
             "hepta.hia_machine_x64", "tools.build_", "tools.generate_")


class NoCandidateProducer(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        require(not any(fullname == value or fullname.startswith(value + ".")
                        or value.endswith("_") and fullname.startswith(value) for value in FORBIDDEN),
                "independent supplied-byte child cannot import a candidate producer: " + fullname)
        return None


def verify_validation(value, links, helpers):
    require(value.get("ok") is True and value.get("status") == "smt_validated"
            and value.get("complete") is True
            and value.get("validation_mode") == "independent_supplied_bytes"
            and value.get("profile") == "hia.safe-core.unsigned-acyclic-single-borrow.supplied-elf.x86_64.v1"
            and value.get("checker", {}).get("producer_reemission_used") is False,
            "fresh independent supplied-byte proof did not complete")
    expected = {"core_sha256": links["core_sha256"], "input_sha256": links["input_sha256"],
                "object_sha256": links["object"]["sha256"],
                "final_image_sha256": links["final"]["sha256"],
                "entry_symbol": "transform", "foreign_buffer_exports": []}
    require(same(value["subject"], expected), "fresh proof selected different candidate bytes")
    require(value["solver"]["version"] == "machine-word-circuit-cnf.v1",
            "explicit native HIA checker pair did not discharge the original model")
    rows = value.get("obligations")
    require(type(rows) is list and len(rows) == len(OBLIGATIONS), "incomplete original obligations")
    for row, (name, expected_result) in zip(rows, OBLIGATIONS, strict=True):
        require(row.get("name") == name and row.get("expected") == expected_result
                and row.get("result") == expected_result and type(row.get("native_cnf")) is dict,
                "an original native proof obligation did not complete")
    identity = value["checker"]["source_identity"]
    for role, selector in (("x64_decoder", "HEPTA_HIA_SAFE_CORE_X64_DECODE_MANIFEST"),
                           ("cnf", "HEPTA_HIA_CNF_MANIFEST")):
        manifest = helpers[selector]
        require(identity["native_" + role + "_source_sha256"] == manifest["source_sha256"]
                and identity["native_" + role + "_image_sha256"] == manifest["image_sha256"],
                "semantic checker substituted another native helper")


def main(argv=None):
    started = time.monotonic_ns()
    cpu = resource.getrusage(resource.RUSAGE_SELF)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--input-sha256", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    output = absolute(args.output)
    output.mkdir(mode=0o700)
    capture = Capture()
    report = {"schema": "hepta.runtime.loaded-agent-child.v1", "status": "HOLD",
              "checks": {}, "cleanup_errors": [], "native_calls": [], "commands": [],
              "semantic_timeout_ms": 15000, "profile_version": 1,
              "candidate_recompiled": False, "mcp_worker_mapping_observed": False,
              "whole_language_soundness_proved": False, "complete_isa_soundness_proved": False,
              "observed_process": {"pid": os.getpid(), "ppid": os.getppid(), "pgid": os.getpgrp()},
              "started_unix_ns": time.time_ns()}
    descriptor, library, function = None, None, None
    try:
        raw = capture.keep(absolute(args.input))
        require(pin(raw)["sha256"] == args.input_sha256, "child request bytes differ")
        config = strict(raw)
        require(type(config) is dict and set(config) == {"schema", "source", "runtime", "observer",
                "sources", "task", "scenario", "task_binding", "installation", "artifacts",
                "artifact_directory", "helper_bundle", "helper_manifests", "parent_bindings"}
                and config["schema"] == INPUT_SCHEMA, "unregistered child input")
        require(sys.platform == "linux" and ctypes.sizeof(ctypes.c_void_p) == 8,
                "original loaded-byte observer requires Linux LP64")
        for path in (Path(__file__), HERE / "loaded_agent_io.py", HERE / "loaded_agent_artifacts.py"):
            capture.keep(path)
        observer, common, source, runtime, imports = source_modules(config, output, capture)
        report["source_imports_before"] = imports
        report["sources"] = config["sources"]
        report["parent_bindings"] = config["parent_bindings"]
        require(not any(key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST") and value
                        for key, value in os.environ.items()), "ambient native helper selection")
        require(not any(any(name == prefix or name.startswith(prefix + ".") for prefix in FORBIDDEN)
                        for name in sys.modules), "candidate producer was already imported")
        sys.meta_path.insert(0, NoCandidateProducer())
        active_model = [False]
        def audit(event, values):
            if event == "subprocess.Popen":
                row = {"event": event, "argv": values[1], "phase": "model" if active_model[0] else "source-check"}
                report["commands"].append(row)
                require(not active_model[0], "candidate checking/loading cannot launch another program")
            elif event in ("os.system", "os.exec", "os.posix_spawn", "os.fork", "os.forkpty"):
                raise ValueError("independent child cannot execute or fork a candidate producer")
        sys.addaudithook(audit)
        from hepta.hia_program import verify_program
        from hepta.hia_native_helpers import native_helpers_scope
        from hepta.hia_safe_core import validate_safe_core_artifact
        from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact
        from hepta.hia_native_differential import _pin_native_artifact
        cases = workload_cases(config["task"])
        directory = absolute(config["artifact_directory"])
        extraction = config["artifacts"]
        require(extraction.get("only_hia_read_used") is True and extraction.get("candidate_recompiled") is False
                and set(extraction["files"]) == {"candidate.core.json", "candidate.o", "candidate.so", "build-receipt.json"},
                "original four extracted artifacts are required")
        inputs = {name: capture.keep(directory / name, expected=expected)
                  for name, expected in extraction["files"].items()}
        receipt = strict(inputs["build-receipt.json"])
        require(same(receipt["installation"], config["installation"]),
                "original candidate receipt selected another actual installed Worker")
        checked = verify_program(inputs["candidate.core.json"])
        links = validate_build_links(config["scenario"], config["task_binding"], receipt,
            inputs["candidate.core.json"], inputs["candidate.o"], inputs["candidate.so"], checked,
            installation=config["installation"])
        require(same(extraction["refs"]["candidate.core.json"], links["candidate"])
                and same(extraction["refs"]["candidate.o"], links["object_artifact"])
                and same(extraction["refs"]["candidate.so"], links["native_artifact"])
                and same(extraction["refs"]["build-receipt.json"], links["build_receipt"]),
                "extraction receipt does not name these original four issued references")
        report["input_binding"] = links
        bundle_ref = config["helper_bundle"]
        bundle = strict(capture.keep(absolute(bundle_ref["path"]), 65536,
                    expected={key: bundle_ref[key] for key in ("bytes", "sha256")}))
        require(type(bundle.get("helpers")) is list and len(bundle["helpers"]) == 2
                and {row["selector"] for row in bundle["helpers"]} == set(HELPERS),
                "only the two explicit independent checker helpers are admitted")
        helpers = {}
        for entry in bundle["helpers"]:
            manifest = strict(capture.keep(absolute(entry["manifest_path"]), 16384,
                expected=config["helper_manifests"][entry["selector"]]))
            require(pin(capture.keep(entry["manifest_path"], 16384))["sha256"] == entry["manifest_sha256"],
                    "helper manifest digest changed")
            helpers[entry["selector"]] = manifest
        active_model[0] = True
        with native_helpers_scope(bundle_ref["path"], bundle_ref["sha256"]) as helper_binding:
            require(helper_binding is not None, "explicit checker native scope is missing")
            validation = validate_safe_core_artifact(checked, inputs["candidate.o"], inputs["candidate.so"],
                foreign_buffer_exports=(), timeout_ms=15000, query_directory=output / "queries", profile_version=1)
            report["validation"] = validation
            verify_validation(validation, links, helpers)
            report["checks"]["fresh_all_input_model_for_original_supplied_bytes"] = True
            pinned, file_identity, descriptor = _pin_native_artifact(directory / "candidate.so")
            require(pinned == inputs["candidate.so"], "candidate changed between proof and sealing")
            report["sealed_source_identity"] = list(file_identity)
            library = ctypes.CDLL("/proc/self/fd/" + str(descriptor), mode=os.RTLD_LOCAL | os.RTLD_NOW)
            function = library.transform
            function.argtypes, function.restype = [ctypes.c_uint8], ctypes.c_uint8
            before = bind_loaded_safe_core_artifact(inputs["candidate.o"], inputs["candidate.so"],
                                                    "transform", descriptor, function)
            report["loaded_before"] = before
            require(same(before["image_binding"], validation["image_binding"]),
                    "independent proof and actual loaded mapping refer to different bytes")
            for row in cases:
                value = function(row["arguments"][0])
                observed = {"arguments": row["arguments"], "expected": row["expected"]["values"][0],
                            "actual": value}
                report["native_calls"].append(observed)
                require(type(value) is int and value == observed["expected"], "actual native u8 result differs")
            after = bind_loaded_safe_core_artifact(inputs["candidate.o"], inputs["candidate.so"],
                                                   "transform", descriptor, function)
            report["loaded_after"] = after
            require(same(before, after), "live RX/file/entry binding changed across original 256 calls")
            helper_binding.check()
        active_model[0] = False
        function = None
        _ctypes.dlclose(library._handle)
        library = None
        os.close(descriptor)
        descriptor = None
        report["checks"]["original_candidate_live_rx_and_sealed_file_before_after_256_calls"] = True
        capture.unchanged()
        after_imports = [common.source_import_inventory(root) for root in (source, runtime)]
        require(same(imports, after_imports), "admitted source imports changed")
        report["source_imports_after"] = after_imports
        require(not any(name.startswith(FORBIDDEN) for name in sys.modules), "candidate producer was loaded")
        report["checks"]["no_candidate_recompilation_or_subprocess_during_model_or_calls"] = True
        report["status"] = "PASS"
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
    finally:
        function = None
        if library is not None:
            try:
                _ctypes.dlclose(library._handle)
            except BaseException as error:
                report["cleanup_errors"].append("dlclose: " + str(error))
        if descriptor is not None:
            try:
                os.close(descriptor)
            except BaseException as error:
                report["cleanup_errors"].append("sealed descriptor: " + str(error))
        if report["cleanup_errors"]:
            report["status"] = "HOLD"
        report["captured_inputs"] = capture.rows
        after_cpu = resource.getrusage(resource.RUSAGE_SELF)
        report["costs"] = {"wall_ns_before_report_write": time.monotonic_ns() - started,
            "cpu_ns_before_report_write": round((after_cpu.ru_utime + after_cpu.ru_stime - cpu.ru_utime - cpu.ru_stime) * 1e9),
            "scope": "owned child start through this sample; owner includes final persistence and child cleanup",
            "candidate_build_calls": 0, "candidate_model_calls": 0, "vendor_cost": None}
        write_json(output / "REPORT.json", report)
    print(__import__("json").dumps({"status": report["status"], "native_calls": len(report["native_calls"]),
                                  "report": str(output / "REPORT.json")}))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
