"""Real predecessor execution and strict consumption/physical-custody controls."""
from __future__ import annotations

from contextlib import contextmanager
import copy
import io
import json
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest import mock

from tools import hia_bootstrap_carrier_predecessor as carrier
from tools import qualify_hia_behavior_imports as gate

ROOT = Path(__file__).resolve().parents[1]


@contextmanager
def isolated():
    _, admitted = carrier.prepare(ROOT)
    with tempfile.TemporaryDirectory(prefix="hia-original-import-entry-") as temporary:
        root = Path(temporary) / "source"
        root.mkdir()
        for name in (*admitted["captures"], gate.SELF):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(ROOT / name, path)
        carrier.verify_unchanged(admitted)
        yield root, Path(temporary)


def suite_with(mode="pass"):
    methods = {"__module__": gate.MODULE}
    for index, name in enumerate(gate.METHODS):
        def method(self, index=index):
            if index == 0:
                if mode == "skip":
                    self.skipTest("actual unittest skip")
                if mode in ("failure", "expected_failure"):
                    self.fail("actual unittest assertion")
                if mode == "error":
                    raise RuntimeError("actual unittest error")
            for item in range((7, 14, 308)[index]):
                with self.subTest(item=item):
                    if mode == "subtest_failure" and index == 2 and item == 307:
                        self.fail("last original fault control")
        method.__name__ = name
        if index == 0 and mode in ("expected_failure", "unexpected_success"):
            method = unittest.expectedFailure(method)
        methods[name] = method
    case = type(gate.CLASS, (unittest.TestCase,), methods)
    return unittest.defaultTestLoader.loadTestsFromTestCase(case)


class BehaviorImportGateTests(unittest.TestCase):
    def test_actual_original_three_methods_keep_complete_faults_and_all_physical_inputs(self):
        fixed = (carrier.BEHAVIOR_READER, carrier.BEHAVIOR_FIXTURE,
                 "tests/hia_behavior_original_preparation.py", gate.TEST_SOURCE)
        before = {name: (ROOT / name).read_bytes() for name in fixed}
        with tempfile.TemporaryDirectory(prefix="hia-original-import-pass-") as temporary:
            report = gate.qualify(ROOT, Path(temporary) / "output")
            self.assertEqual(report["status"], "PASS")
            actual = report["consumption"]
            for key in ("planned", "started", "finished", "successes"):
                self.assertEqual(actual[key], list(gate.IDS))
            self.assertEqual(len(actual["subtests"]), 329)
            self.assertEqual(sum(row["test_id"] == gate.IDS[2] for row in actual["subtests"]), 308)
            self.assertTrue(report["physical_and_projected_unchanged"])
            self.assertEqual(report["physical_before"], report["physical_after"])
            self.assertEqual(report["entry_before"], report["entry_after"])
            self.assertEqual(len(report["physical_before"]), 502)
            self.assertFalse(report["current_graph_qualified"])
            self.assertFalse(report["whole_native_stack_qualified"])
            for name, pin in report["raw_results"].items():
                raw = (Path(temporary) / "output" / name).read_bytes()
                self.assertEqual(pin, gate._pin(raw))
        self.assertEqual({name: (ROOT / name).read_bytes() for name in fixed}, before)

    def test_missing_duplicate_reordered_or_extra_methods_never_start(self):
        for transform in (
                lambda values: values[:-1],
                lambda values: values + values[:1],
                lambda values: list(reversed(values)),
                lambda values: values + [unittest.FunctionTestCase(lambda: None)]):
            values = list(suite_with())
            with self.subTest(transform=transform), mock.patch.object(gate._Events, "startTest") as start:
                with self.assertRaisesRegex(ValueError, "exactly its three"):
                    gate._run_suite(unittest.TestSuite(transform(values)), stream=io.StringIO())
                start.assert_not_called()

    def test_skips_expected_failures_errors_and_last_subtest_failure_are_not_qualification(self):
        for mode in ("skip", "expected_failure", "unexpected_success", "failure", "error", "subtest_failure"):
            with self.subTest(mode=mode):
                record = gate._run_suite(suite_with(mode), stream=io.StringIO())
                self.assertFalse(record["complete_pass"])
                self.assertFalse(gate._complete(record))
                self.assertEqual(record["started"], list(gate.IDS))
                self.assertEqual(record["finished"], list(gate.IDS))

    def test_incomplete_receipt_cannot_turn_clean_method_count_into_a_pass(self):
        full = gate._run_suite(suite_with(), stream=io.StringIO())
        self.assertTrue(gate._complete(full))
        for key in ("planned", "started", "finished", "successes", "subtests"):
            changed = copy.deepcopy(full)
            changed[key].pop()
            with self.subTest(key=key):
                self.assertFalse(gate._complete(changed))
        changed = copy.deepcopy(full)
        changed["subtests"][-1]["status"] = "failed"
        self.assertFalse(gate._complete(changed))

    def test_unknown_truncated_sources_missing_authorities_and_entry_drift_fail_before_output(self):
        with isolated() as (root, folder):
            for name in (carrier.RUNTIME, carrier.SOURCE, carrier.FIXTURE,
                         carrier.BEHAVIOR_READER, carrier.BEHAVIOR_FIXTURE, gate.SELF):
                path = root / name
                raw = path.read_bytes()
                for index, replacement in enumerate((raw + b"\n", raw[:-1], None)):
                    output = folder / ("refused-" + name.replace("/", "_") + str(index))
                    try:
                        if replacement is None:
                            path.unlink()
                        else:
                            path.write_bytes(replacement)
                        with self.subTest(name=name, index=index), self.assertRaises((ValueError, FileNotFoundError)):
                            gate.qualify(root, output)
                        self.assertFalse(output.exists())
                    finally:
                        path.write_bytes(raw)

    def test_every_new_entry_authority_and_both_actual_successors_are_reread_after_real_child(self):
        real_run = gate.subprocess.run
        with isolated() as (root, folder):
            for index, name in enumerate((carrier.RUNTIME, carrier.SOURCE, carrier.SELF,
                                          carrier.FIXTURE, carrier.BEHAVIOR_FIXTURE, gate.SELF)):
                path, output = root / name, folder / ("late-" + str(index))
                raw = path.read_bytes()
                reached = []
                def mutate(*args, **kwargs):
                    result = real_run(*args, **kwargs)
                    self.assertEqual(result.returncode, 0)
                    reached.append(result.returncode)
                    path.write_bytes(raw + b"\n")
                    return result
                try:
                    with self.subTest(name=name), mock.patch.object(gate.subprocess, "run", mutate):
                        with self.assertRaises(ValueError):
                            gate.qualify(root, output)
                    self.assertEqual(reached, [0])
                    report = json.loads((output / "result.json").read_bytes())
                    self.assertEqual(report["status"], "FAIL")
                    self.assertIn("terminal_error", report)
                    self.assertNotIn("physical_and_projected_unchanged", report)
                finally:
                    path.write_bytes(raw)

    def test_materialized_source_mode_inventory_and_receipt_drift_are_rejected(self):
        real_run = gate.subprocess.run
        with isolated() as (root, folder):
            for action in ("source", "mode", "extra", "receipt"):
                output = folder / ("view-" + action)
                def mutate(*args, **kwargs):
                    result = real_run(*args, **kwargs)
                    self.assertEqual(result.returncode, 0)
                    path = output / "source" / gate.TEST_SOURCE
                    if action == "source":
                        path.write_bytes(path.read_bytes() + b"\n")
                    elif action == "mode":
                        path.chmod(path.stat().st_mode ^ 0o100)
                    elif action == "extra":
                        path.with_name("unreviewed.py").write_text("extra\n")
                    else:
                        receipt = output / "consumption.json"
                        record = json.loads(receipt.read_bytes())
                        record["finished"].pop()
                        receipt.write_text(json.dumps(record))
                    return result
                with self.subTest(action=action), mock.patch.object(gate.subprocess, "run", mutate):
                    if action == "receipt":
                        self.assertEqual(gate.qualify(root, output)["status"], "FAIL")
                    else:
                        with self.assertRaises(ValueError):
                            gate.qualify(root, output)
                self.assertEqual(json.loads((output / "result.json").read_bytes())["status"], "FAIL")


from tests.hia_behavior_discovery_control_entry import bind_fixed_controls
bind_fixed_controls(globals(), 'BehaviorImportGateTests')

if __name__ == "__main__":
    unittest.main()
