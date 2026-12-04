"""Run targeted source-state negative controls; never execute a native image."""
import hashlib
import importlib.util
import io
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
TEST = ROOT / "candidate/tests/test_hia_cold_archive_forward_read.py"
SOURCE = ROOT / "candidate/tools/generate_hia_cold_master_archive.py"
spec = importlib.util.spec_from_file_location("archive_forward_controls", TEST)
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
original_machine = module.Machine
raw = SOURCE.read_text()
CASES = (
    ("removed_original_chunk_deadline", "return deadline(s,o,w,501)", "return resume(s,o,w,501)",
     "test_each_original_chunk_deadline_remains_in_force"),
    ("published_before_complete_fill", "        put(w,2296,0)\n        put(w,2288,position)",
     "        put(w,2296,minimum(65536,get(w,10024)-position))\n        put(w,2288,position)",
     "test_partial_fill_eof_never_publishes_valid_window"),
    ("removed_original_backref_physical_header_read", "return reading(o,w,get(w,2008),800000,32,prior,506)",
     "return forward_read(s,o,w,800000,32,prior,506)",
     "test_back_reference_keeps_both_original_physical_reads"),
    ("removed_original_complete_hash_gate", "    if p == 24:\n        if same(w,4096,10032,32) == 0:",
     "    if p == 24:\n        if 0:",
     "test_full_hash_gate_precedes_window_initialization"),
    ("window_one_byte_over_original_scratch", "amount = minimum(65536,get(w,10024)-position)",
     "amount = minimum(65537,get(w,10024)-position)",
     "test_scan_window_and_coded_destinations_stay_disjoint"),
    ("returned_before_cross_window_copy_finished", "            put(w,2320,remaining-amount)\n            return resume(s,o,w,510)",
     "            put(w,2320,remaining-amount)\n            return resume(s,o,w,get(w,2328))",
     "test_header_straddles_forward_window_boundary"),
)
report = {"schema": "hia.archive-forward.source-negative-controls.v1", "scope": "Data-only source mutations; original production/native artifacts are never executed or modified.", "cases": []}
for name, before, after, test in CASES:
    assert raw.count(before) == 1, (name, raw.count(before))
    changed = raw.replace(before, after, 1).encode()
    def machine(*args, **kwargs):
        if not kwargs.get("old", False):
            kwargs["source_override"] = changed
        return original_machine(*args, **kwargs)
    module.Machine = machine
    output = io.StringIO()
    result = unittest.TextTestRunner(stream=output, verbosity=2).run(
        unittest.TestSuite([module.ArchiveForwardReadTests(test)]))
    stream = output.getvalue()
    (ROOT / "evidence" / (name + ".stderr")).write_text(stream)
    row = {"name": name, "test": test, "source_sha256": hashlib.sha256(changed).hexdigest(),
           "before": before, "after": after, "tests_run": result.testsRun,
           "failures": len(result.failures), "errors": len(result.errors),
           "expected_assertion_refusal": len(result.failures) >= 1 and not result.errors}
    report["cases"].append(row)
    print(json.dumps(row), flush=True)
    assert row["expected_assertion_refusal"], name
module.Machine = original_machine
report["all_six_refused_by_assertions"] = all(c["expected_assertion_refusal"] for c in report["cases"])
(ROOT / "evidence/refusal-controls.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
