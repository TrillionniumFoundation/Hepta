"""Run every original independence/dispatch/prepared control and twelve added controls."""
import importlib.util
import json
from pathlib import Path
import sys
import time
import unittest

root, control, evidence = map(Path, sys.argv[1:])
sys.path.insert(0, str(root))
spec = importlib.util.spec_from_file_location("reference_dispatch_controls_v2", control)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
loader = unittest.TestLoader()
groups = [
    ("original_independence", loader.loadTestsFromName("tests.test_hia_slot_vm_oracle_independence")),
    ("original_dispatch", loader.loadTestsFromName("tests.test_hia_program_runtime_dispatch")),
    ("original_prepared", loader.loadTestsFromName("tests.test_hia_program_runtime_prepared")),
    ("added_reference", loader.loadTestsFromModule(module)),
]
def flatten(suite):
    for item in suite:
        if isinstance(item, unittest.TestSuite):
            yield from flatten(item)
        else:
            yield item.id()
ids = {name: list(flatten(suite)) for name, suite in groups}
if loader.errors or {name: len(values) for name, values in ids.items()} != {
        "original_independence": 10, "original_dispatch": 26,
        "original_prepared": 3, "added_reference": 12}:
    raise AssertionError({"loader_errors": loader.errors, "test_ids": ids})
with (evidence / "test-ids.json").open("x") as stream:
    json.dump(ids, stream, indent=2, sort_keys=True)
    stream.write("\n")
start = time.monotonic()
result = unittest.TextTestRunner(verbosity=2).run(unittest.TestSuite(suite for _, suite in groups))
report = {"schema": "hepta.reference-dispatch.source-controls.v2", "test_ids": ids,
          "tests_run": result.testsRun, "successful": result.wasSuccessful(),
          "elapsed_seconds": time.monotonic() - start,
          "failures": [{"id": case.id(), "traceback": detail} for case, detail in result.failures],
          "errors": [{"id": case.id(), "traceback": detail} for case, detail in result.errors],
          "skipped": list(result.skipped), "expected_failures": list(result.expectedFailures),
          "unexpected_successes": [case.id() for case in result.unexpectedSuccesses],
          "original_source49_qualified": False, "native_execution": False,
          "whole_stack_qualified": False}
with (evidence / "test-result.json").open("x") as stream:
    json.dump(report, stream, indent=2, sort_keys=True)
    stream.write("\n")
raise SystemExit(0 if result.wasSuccessful() and result.testsRun == 51
                 and not result.skipped and not result.expectedFailures else 1)
