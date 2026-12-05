"""Actual owned synthetic controls for final wrapper accounting, no model."""
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys
import time
import types
import unittest

ROOT = Path(__file__).resolve().parent
STUDY = ROOT / "study"
sys.path[:0] = [str(STUDY), str(STUDY / "tests")]
from tools import hia_maintenance_app_server_provider as current
import test_hia_maintenance_app_server_provider as controls

paths = [STUDY / "tools" / name for name in (
    "hia_maintenance_app_server_provider.py", "hia_maintenance_app_server_driver.py",
    "hia_maintenance_app_server_protocol.py", "hia_maintenance_client_configuration.py",
    "hia_selfhost_process_owner.py", "hia_maintenance_provider.py", "hia_macro_codex_provider.py")]
paths += [STUDY / "tests" / name for name in (
    "test_hia_maintenance_app_server_provider.py", "test_hia_maintenance_app_server_driver.py",
    "test_hia_maintenance_app_server_protocol.py")]
paths += [ROOT / "provider_before_final_deadline.py", Path(__file__).resolve()]
def capture(path):
    raw = path.read_bytes()
    stat = path.stat()
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
            "physical": [stat.st_dev, stat.st_ino, stat.st_size, str(stat.st_mtime_ns), str(stat.st_ctime_ns)]}
before = {str(p): capture(p) for p in paths}
old = types.ModuleType("_historical_provider_before_final_deadline")
old.__file__ = current.__file__
sys.modules[old.__name__] = old
raw = (ROOT / "provider_before_final_deadline.py").read_bytes()
assert sha256(raw).hexdigest() == "df20bff0d4d149c24d90e247134b69fb077aded3ad8fd824fabe78678131c0c3"
exec(compile(raw, old.__file__, "exec"), old.__dict__)
report = {"schema": "hepta.maintenance-final-wrapper-deadline-controls.v1",
          "official_client_launches": 0, "model_requests": 0, "sources_before": before}
start = time.monotonic_ns()
for label, module in (("old", old), ("current", current)):
    controls.provider = module
    os.environ["HIA_APP_PROVIDER_CONTROL_OUTPUT"] = str(ROOT / ("provider-final-deadline-" + label))
    if label == "old":
        suite = unittest.TestSuite([controls.ProviderControls("test_final_wrapper_accounting_overrun_preserves_settled_usage_as_failure")])
    else:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(controls.ProviderControls)
    observed = time.monotonic_ns()
    with (ROOT / ("provider-final-deadline-" + label + ".stderr")).open("x") as stream:
        result = unittest.TextTestRunner(stream=stream, verbosity=2).run(suite)
    report[label] = {"tests": result.testsRun, "failures": len(result.failures), "errors": len(result.errors),
                     "skipped": len(result.skipped), "passed": result.wasSuccessful(),
                     "observed_wall_ns": str(time.monotonic_ns() - observed)}
report["sources_after"] = {str(p): capture(p) for p in paths}
report["fixed_sources_before_after_equal"] = before == report["sources_after"]
report["elapsed_ns"] = str(time.monotonic_ns() - start)
report["passed"] = (report["fixed_sources_before_after_equal"] and report["old"]["tests"] == 1
    and report["old"]["failures"] == 1 and report["old"]["errors"] == 0
    and report["current"]["tests"] == 9 and report["current"]["passed"] and report["current"]["skipped"] == 0)
raw = json.dumps(report, sort_keys=True, indent=2) + "\n"
(ROOT / "provider-final-deadline-RESULT.json").write_text(raw)
print(raw, end="")
raise SystemExit(0 if report["passed"] else 1)
