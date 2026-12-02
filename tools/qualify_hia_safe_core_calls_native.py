"""Qualify native call proof components without promoting an installed release.

The compiler comes from the complete unchanged native cold admission in its
own exact source checkout. The new checker sources remain a separate reviewed
development input. No source authority, service proof wire or adoption policy
is changed by this observer.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import re
import subprocess
import sys
import time
import traceback
import unittest

ROOT = Path(__file__).resolve().parents[1]
SCHEMA = "hepta.hia.native-call-component-qualification.v1"
COMPONENTS = (
    ("binder", "safe_core_call_binder", "safe-core-call-binder",
     "HEPTA_HIA_SAFE_CORE_CALL_BINDER_MANIFEST"),
    ("projector", "safe_core_call_projector", "safe-core-call-projector",
     "HEPTA_HIA_SAFE_CORE_CALL_PROJECTOR_MANIFEST"),
    ("decoder", "safe_core_x64_decode", "safe-core-x64-decode",
     "HEPTA_HIA_SAFE_CORE_X64_DECODE_MANIFEST"),
    ("cnf", "cnf", "cnf", "HEPTA_HIA_CNF_MANIFEST"),
)
SOURCE_FILES = (
    "tools/generate_hia_safe_core_call_binder.py",
    "examples/hia_bootstrap/safe_core_call_binder.hepta",
    "hepta/hia_safe_core_call_binder_native.py",
    "tests/test_hia_safe_core_call_binder_native.py",
    "tools/qualify_hia_safe_core_calls_native.py",
    "tools/generate_hia_safe_core_call_projector.py",
    "examples/hia_bootstrap/safe_core_call_projector.hepta",
    "examples/hia_bootstrap/safe_core_x64_decode.hepta",
    "examples/hia_bootstrap/cnf.hepta",
    "hepta/hia_safe_core_call_projector_native.py",
    "hepta/hia_safe_core_calls_native.py",
    "hepta/hia_safe_core_calls_loaded.py",
    "hepta/hia_safe_core_calls.py",
    "hepta/hia_safe_core_calls_elf.py",
    "tests/test_hia_safe_core_calls_native.py",
    "tests/test_hia_safe_core_calls.py",
)
ADMIT = r"""
import json,sys
from pathlib import Path
from hashlib import sha256
root,report,expected=Path(sys.argv[1]),Path(sys.argv[2]),sys.argv[3]
sys.path.insert(0,str(root))
from tools.hia_cold_compiler import read_cold_build_inputs
inputs=read_cold_build_inputs(report)
if not inputs.native or inputs.source_head!=expected:
    raise ValueError("complete native cold and its exact compiler source are required")
captured={name:(root/name).read_bytes() for name in (
    "tools/hia_cold_compiler.py", "tools/build_hia_json_preflight.py",
    "examples/hia_bootstrap/selfhost.hepta")}
custody=inputs.capture_custody(captured,root=root)
inputs.unchanged()
print(json.dumps({"compiler":str(inputs.compiler),
    "compiler_sha256":sha256(inputs.compiler_bytes).hexdigest(),
    "cold_report_sha256":sha256(inputs.report_bytes).hexdigest(),
    "location_index_sha256":sha256(inputs.location_bytes).hexdigest(),
    "cold_source_head":inputs.source_head,"compiler_source_custody":custody},
    sort_keys=True,separators=(",",":")))
"""


def require(value, message):
    if not value:
        raise ValueError(message)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def git(root, *arguments):
    return subprocess.check_output(
        ["git", "--no-replace-objects", "-C", str(root), *arguments],
        stderr=subprocess.PIPE, timeout=30)


def snapshot(root, expected):
    require(re.fullmatch("[0-9a-f]{40}", expected) is not None, "exact source commit required")
    require(root.resolve(strict=True) == root and root.is_dir(), "canonical source directory required")
    head = git(root, "rev-parse", "HEAD").decode().strip()
    require(head == expected and not git(root, "status", "--porcelain", "--untracked-files=all"),
            "complete source checkout is not the clean selected commit")
    return {"commit": head, "tree": git(root, "rev-parse", "HEAD^{tree}").decode().strip()}


def compiler_admission(root, cold, expected):
    result = subprocess.run([sys.executable, "-I", "-S", "-B", "-c", ADMIT,
                             str(root), str(cold), expected],
                            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                            stderr=subprocess.PIPE, timeout=60, check=False,
                            env={key: value for key, value in os.environ.items()
                                 if not key.startswith("HEPTA_HIA_")})
    require(result.returncode == 0 and not result.stderr,
            "original native cold admission failed: " + result.stderr.decode(errors="replace"))
    record = json.loads(result.stdout)
    require(record["cold_source_head"] == expected,
            "compiler source custody differs from its selected cold")
    return record


def qualify(args):
    require(sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
            and not sys.flags.optimize, "run with -I -S -B and assertions enabled")
    require(sys.platform == "linux" and platform.machine() == "x86_64",
            "actual Linux x86-64 component execution required")
    source = ROOT.absolute()
    compiler_source = args.compiler_source.absolute()
    cold = args.cold_report.absolute()
    output = args.output.absolute()
    require(not output.exists() and not output.is_symlink()
            and output.parent.resolve(strict=True) == output.parent
            and not output.is_relative_to(source)
            and not output.is_relative_to(compiler_source),
            "fresh independent output required")
    output.mkdir(mode=0o700)
    began = time.monotonic_ns()
    record = {"schema": SCHEMA, "status": "HOLD",
              "whole_backend_native": False, "current_release_qualified": False,
              "installed_native_MCP_qualified": False,
              "execution_authority_granted": False,
              "hosted_fixture_producer": "DIRECT_REFERENCE_EMITTER_AND_ACTUAL_HIA_LINKER_VM",
              "compiler_source_is_separate_from_checker_source": True,
              "host": platform.uname()._asdict(), "python": sys.version}
    def save():
        record["elapsed_ns"] = time.monotonic_ns() - began
        (output / "qualification.json").write_text(json.dumps(record, sort_keys=True, indent=2) + "\n")
    try:
        save()
        require(not any(key.startswith("HEPTA_HIA_") for key in os.environ),
                "ambient native component selectors are not admitted")
        before = snapshot(source, args.expected_source)
        compiler_before = snapshot(compiler_source, args.expected_compiler_source)
        record["source"], record["compiler_source"] = before, compiler_before
        captured = {name: (source / name).read_bytes() for name in SOURCE_FILES}
        require(all(git(source, "show", args.expected_source + ":" + name) == raw
                    for name, raw in captured.items()), "tracked component source bytes differ")
        record["source_files"] = {name: pin(raw) for name, raw in captured.items()}
        admitted = compiler_admission(compiler_source, cold, args.expected_compiler_source)
        compiler = Path(admitted["compiler"])
        compiler_raw = compiler.read_bytes()
        require(sha256(compiler_raw).hexdigest() == admitted["compiler_sha256"],
                "admitted compiler bytes changed")
        record["complete_native_cold_admission"] = admitted
        save()
        sys.path.insert(0, str(source))
        from tools.qualify_hia_selfhost import compile_stage
        from tools.build_hia_json_preflight import _image_manifest
        record["components"] = {}
        for label, name, protocol, selector in COMPONENTS:
            directory = output / label
            directory.mkdir(mode=0o700)
            raw = captured["examples/hia_bootstrap/" + name + ".hepta"]
            # Original compile_stage retains its original native runner, 20s
            # component deadline, compiler bound and one-MiB work envelope.
            image, receipt = compile_stage(directory, label, compiler, raw)
            image_raw = image.read_bytes()
            manifest = _image_manifest(protocol, protocol, raw, image_raw, image.name,
                                       admitted["compiler_sha256"])
            manifest_path = directory / "manifest.json"
            manifest_path.write_text(json.dumps(manifest, sort_keys=True, indent=2) + "\n")
            os.environ[selector] = str(manifest_path)
            record["components"][label] = {
                "source": pin(raw), "image": pin(image_raw),
                "manifest": {"path": str(manifest_path), **pin(manifest_path.read_bytes())},
                "native_compile_receipt": {"path": str(directory / (label + ".receipt.json")),
                    **pin((directory / (label + ".receipt.json")).read_bytes())}}
            save()
        controls = output / "controls"
        os.environ["HEPTA_NATIVE_CALL_TEST_OUTPUT"] = str(controls)
        with (output / "tests.log").open("x") as log:
            suite = unittest.TestSuite(unittest.defaultTestLoader.loadTestsFromName(name) for name in (
                "tests.test_hia_safe_core_call_binder_native", "tests.test_hia_safe_core_calls_native"))
            result = unittest.TextTestRunner(stream=log, verbosity=2).run(suite)
        record["controls"] = {"tests": result.testsRun, "failures": len(result.failures),
                              "errors": len(result.errors), "skips": len(result.skipped),
                              "passed": result.wasSuccessful(),
                              "z3_modules_loaded": [name for name in sys.modules
                                  if name == "z3" or name.startswith("z3.")]}
        save()
        require(result.wasSuccessful() and result.testsRun == 19 and not result.skipped
                and not record["controls"]["z3_modules_loaded"],
                "complete native controls did not pass without hosted solver imports")
        observed_raw = (controls / "observations.json").read_bytes()
        observed = json.loads(observed_raw)
        require(observed.get("installed_native_MCP_qualified") is False
                and all(not row["report"].get("disabled_hosted_entries")
                        for row in observed["observations"]),
                "native controls entered a disabled hosted implementation")
        record["observations"] = pin(observed_raw)
        record["queries"] = {str(path.relative_to(controls)): pin(path.read_bytes())
                             for path in sorted(controls.rglob("*.smt2"))}
        require(record["queries"], "native semantic query evidence is missing")
        require(all((source / name).read_bytes() == raw for name, raw in captured.items())
                and snapshot(source, args.expected_source) == before
                and snapshot(compiler_source, args.expected_compiler_source) == compiler_before
                and compiler.read_bytes() == compiler_raw
                and compiler_admission(compiler_source, cold, args.expected_compiler_source) == admitted,
                "complete source/compiler/cold inputs changed across native proof qualification")
        record["native_component_controls_qualified"] = True
        record["status"] = "NATIVE_CALL_COMPONENT_CONTROLS_PASS"
    except BaseException:
        record["error"] = traceback.format_exc()
    finally:
        save()
    print(json.dumps({"status": record["status"], "report": str(output / "qualification.json"),
                      "installed_native_MCP_qualified": False}, sort_keys=True), flush=True)
    return 0 if record["status"] == "NATIVE_CALL_COMPONENT_CONTROLS_PASS" else 1


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--expected-source", required=True)
    parser.add_argument("--expected-compiler-source", required=True)
    for name in ("compiler-source", "cold-report", "output"):
        parser.add_argument("--" + name, required=True, type=Path)
    return qualify(parser.parse_args())


if __name__ == "__main__":
    raise SystemExit(main())
