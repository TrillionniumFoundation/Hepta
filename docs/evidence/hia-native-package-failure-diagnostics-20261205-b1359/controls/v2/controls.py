"""Bounded owned diagnostic fixture controls, never native package qualification."""
import hashlib
import importlib.util
import json
from pathlib import Path
import sys
import time
import unittest

ROOT = Path(__file__).resolve().parent

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

started = time.monotonic_ns()
outcomes = []
for label, source, names in (
    ("candidate-v1", ROOT / "previous/hia_native_package_imports.py",
     ("test_growing_diagnostic_does_not_read_beyond_initial_size",
      "test_symlink_loop_diagnostic_does_not_replace_original_exit")),
    ("candidate-v2", ROOT / "candidate/tools/hia_native_package_imports.py", None),
):
    path = ROOT / "candidate/tests/test_hia_native_package_failure_diagnostics.py"
    spec = importlib.util.spec_from_file_location("_diagnostic_controls_" + label, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.IMPORT_SOURCE = source
    suite = (unittest.TestSuite(module.NativePackageFailureDiagnosticsTests(name) for name in names)
             if names is not None else unittest.defaultTestLoader.loadTestsFromTestCase(
                 module.NativePackageFailureDiagnosticsTests))
    begin = time.monotonic_ns()
    with (ROOT / (label + ".stderr")).open("x", encoding="utf-8") as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    outcomes.append({
        "label": label, "source": pin(source.read_bytes()), "tests": result.testsRun,
        "failures": len(result.failures), "errors": len(result.errors),
        "successful": result.wasSuccessful(), "wall_ns": time.monotonic_ns() - begin,
        "test_log": pin((ROOT / (label + ".stderr")).read_bytes()),
        "observations": module.CONTROLS,
    })
old, new = outcomes
expected = (old["tests"] == 2 and old["failures"] == 2 and old["errors"] == 0
            and len(old["observations"]) == 2
            and all(item["returncode"] == 37 for item in old["observations"])
            and sum(item["returned"] for item in old["observations"][0]["reads"])
                > old["observations"][0]["original_size"]
            and "HIA_NATIVE_PACKAGE_SOURCE_ENTRY_FAILURE_JSON=" not in old["observations"][1]["failure"]
            and new["tests"] == 7 and new["failures"] == 0 and new["errors"] == 0
            and len(new["observations"]) == 7)
report = {"schema": "hepta.hia.source-entry-failure-relay-controls.v1",
          "status": "PASS" if expected else "FAIL", "wall_ns": time.monotonic_ns() - started,
          "scope": "real subprocess failure relay controls only",
          "native_build_qualified": False, "wheel_qualified": False, "git_commands_executed": False,
          "outcomes": outcomes}
raw = (json.dumps(report, sort_keys=True, indent=2) + "\n").encode()
(ROOT / "control-result.json").write_bytes(raw)
print(json.dumps({"status": report["status"], "result": pin(raw),
                  "outcomes": [{k: v for k, v in item.items() if k != "observations"}
                               for item in outcomes]}, sort_keys=True), flush=True)
raise SystemExit(0 if expected else 1)
