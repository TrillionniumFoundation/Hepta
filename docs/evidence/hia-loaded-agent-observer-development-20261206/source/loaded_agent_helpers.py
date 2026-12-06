"""Derive only the independent decoder/CNF helpers from this common cold run.

The Agent's Core/object/final candidate is not an input to this builder. The
original D2 build_hia_json_preflight.build and cold admission remain intact.
This new helper cost is counted by the outer loaded-candidate owner.
"""
from __future__ import annotations

import argparse
from pathlib import Path
import resource
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from loaded_agent_artifacts import pin, require, same, strict
from loaded_agent_io import Capture, HEPTA, HELPERS, absolute, source_modules, write_json


def main(argv=None):
    started = time.monotonic_ns()
    cpu_before = resource.getrusage(resource.RUSAGE_SELF)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", required=True)
    parser.add_argument("--input-sha256", required=True)
    parser.add_argument("--output", required=True)
    args = parser.parse_args(argv)
    output = absolute(args.output)
    output.mkdir(mode=0o700)
    capture = Capture()
    report = {"schema": "hepta.runtime.loaded-agent-checker-build.v1", "status": "HOLD",
              "started_unix_ns": time.time_ns(), "helpers": {}, "candidate_recompiled": False,
              "candidate_bytes_are_builder_inputs": False, "installation_changed": False}
    try:
        raw = capture.keep(absolute(args.input))
        require(pin(raw)["sha256"] == args.input_sha256, "checker builder request changed")
        config = strict(raw)
        require(type(config) is dict and set(config) == {"schema", "source", "runtime", "observer",
                "sources", "compiler", "cold", "parent_bindings"}
                and config["schema"] == "hepta.runtime.loaded-agent-checker-build-input.v1",
                "unregistered checker builder input")
        for path in (Path(__file__), HERE / "loaded_agent_io.py", HERE / "loaded_agent_artifacts.py"):
            capture.keep(path)
        observer, common, source, runtime, imports = source_modules(config, output, capture)
        report["sources"] = config["sources"]
        report["source_imports_before"] = imports
        report["parent_bindings"] = config["parent_bindings"]
        from tools.hia_cold_compiler import read_cold_build_inputs
        from tools.build_hia_json_preflight import build
        compiler, cold_path = absolute(config["compiler"]["path"]), absolute(config["cold"]["path"])
        for key, path in (("compiler", compiler), ("cold", cold_path)):
            capture.keep(path, 64 << 20, expected={field: config[key][field] for field in ("bytes", "sha256")})
        cold = read_cold_build_inputs(cold_path)
        require(cold.source_head == HEPTA and cold.compiler == compiler,
                "checker builder selected another cold generation or source")
        for path, raw in cold.files:
            require(capture.keep(path, 64 << 20) == raw, "original cold companion changed")
        bundle = {"schema": "hepta.hia.native-helpers.v1", "target": "linux-x86_64-lp64",
                  "abi": "hia-byte-six-argument-v1", "helpers": []}
        for selector, candidate in HELPERS.items():
            phase_started = time.monotonic_ns()
            manifest_path = build(output / candidate, compiler, cold_path, candidate=candidate)
            manifest_raw = capture.keep(manifest_path, 16384, mode=0o600)
            manifest = strict(manifest_raw)
            require(set(manifest) == {"schema", "source_sha256", "image_path", "image_sha256", "compiler_sha256"}
                    and manifest["compiler_sha256"] == config["compiler"]["sha256"],
                    "original helper manifest changed compiler identity or shape")
            image_path = manifest_path.parent / manifest["image_path"]
            require(image_path.parent == manifest_path.parent and image_path.name == manifest["image_path"],
                    "original helper image path escaped its output")
            image_raw = capture.keep(image_path, 1 << 20, mode=0o600)
            require(pin(image_raw)["sha256"] == manifest["image_sha256"], "actual helper image changed")
            source_name = "safe_core_x64_decode" if candidate == "safe-core-x64-decode" else "cnf"
            source_path = source / "examples/hia_bootstrap" / (source_name + ".hepta")
            source_raw = capture.keep(source_path, 8 << 20)
            require(pin(source_raw)["sha256"] == manifest["source_sha256"], "helper was built from another HIA source")
            build_raw = capture.keep(manifest_path.parent / "build.json", 16 << 20)
            built = strict(build_raw)
            require(built.get("status") == "NATIVE_CANDIDATE_BUILT"
                    and same(built["manifest"], manifest)
                    and built["cold_report_sha256"] == config["cold"]["sha256"]
                    and built.get("production_activated") is False,
                    "original helper build receipt does not bind the actual cold input")
            row = {"selector": selector, "manifest_path": str(manifest_path),
                   "manifest_sha256": pin(manifest_raw)["sha256"]}
            bundle["helpers"].append(row)
            report["helpers"][selector] = {"candidate": candidate, "manifest": {"path": str(manifest_path), **pin(manifest_raw)},
                "source": {"path": str(source_path), **pin(source_raw)},
                "image": {"path": str(image_path), **pin(image_raw)},
                "build": {"path": str(manifest_path.parent / "build.json"), **pin(build_raw)},
                "original_native_compile_receipt": built["native_compile_receipt"],
                "wall_ns": time.monotonic_ns() - phase_started}
            cold.unchanged()
        report["bundle"] = write_json(output / "native-checker-helpers.json", bundle)
        capture.keep(output / "native-checker-helpers.json", 65536)
        cold.unchanged()
        capture.unchanged()
        after_imports = [common.source_import_inventory(root) for root in (source, runtime)]
        require(same(imports, after_imports), "admitted helper authoring imports changed")
        report["source_imports_after"] = after_imports
        report["status"] = "PASS"
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
    finally:
        report["captured_inputs"] = capture.rows
        cpu_after = resource.getrusage(resource.RUSAGE_SELF)
        report["costs"] = {"wall_ns_before_report_write": time.monotonic_ns() - started,
            "self_cpu_ns_before_report_write": round((cpu_after.ru_utime + cpu_after.ru_stime - cpu_before.ru_utime - cpu_before.ru_stime) * 1e9),
            "scope": "checker-only derivation; outer owner also records compile children, final write, and cleanup",
            "candidate_compile_calls": 0, "model_calls": 0, "vendor_cost": None}
        write_json(output / "REPORT.json", report)
    print(__import__("json").dumps({"status": report["status"], "helpers": len(report["helpers"]),
                                  "report": str(output / "REPORT.json")}))
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
