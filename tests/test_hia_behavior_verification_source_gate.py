"""Fixed Source3 domain, real misrouted-child and imported-source custody controls."""
from __future__ import annotations

import copy
import io
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from tests.test_hia_behavior_import_gate import isolated
from tools import hia_bootstrap_carrier_predecessor as carrier
from tools import qualify_hia_behavior_imports as gate

ROOT = Path(__file__).resolve().parents[1]
DOMAIN = "verification-source"


def source_suite(mode="pass"):
    methods = {"__module__": gate.VERIFICATION_MODULE}
    for index, name in enumerate(gate.VERIFICATION_METHODS):
        def method(self, index=index):
            if index == 0:
                if mode == "skip":
                    self.skipTest("actual skip is not Source qualification")
                if mode in ("failure", "expected_failure"):
                    self.fail("actual original-method anomaly")
                if mode == "error":
                    raise RuntimeError("actual original-method error")
                if mode == "unexpected_subtest":
                    with self.subTest(unreviewed=True):
                        pass
        method.__name__ = name
        if index == 0 and mode in ("expected_failure", "unexpected_success"):
            method = unittest.expectedFailure(method)
        methods[name] = method
    case = type(gate.VERIFICATION_CLASS, (unittest.TestCase,), methods)
    return unittest.defaultTestLoader.loadTestsFromTestCase(case)


class BehaviorVerificationSourceGateTests(unittest.TestCase):
    def test_explicit_domain_keeps_original_source_three_and_default_capsule_inventory(self):
        spec = gate._domain(DOMAIN)
        self.assertEqual(spec[:2], (
            "tests/test_hia_service_verification_native.py",
            {"bytes": 18622, "sha256": "8b665a4d65ddfc11ff52a50882e6f54d08428d1be3b91e2bebee716da3a0a8e8"}))
        self.assertEqual(spec[4], (
            "test_01_original_full_methods_public_binding_and_complete_generated_profile",
            "test_02_all_fixed_base_originals_twice_then_public_independent_VM",
            "test_03_full_original_unselected_public_domain_lazy_and_empty_selector"))
        self.assertEqual(spec[-1], {})
        self.assertEqual(gate._domain("imports")[-2], gate.IDS)
        self.assertEqual(tuple(gate.SUBTEST_COUNTS.values()), (7, 14, 308))
        for name in ("", None, "all", "verification", True):
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "unlisted"):
                gate._domain(name)

    def test_partial_duplicate_reordered_and_other_domain_methods_never_begin(self):
        for transform in (
                lambda rows: rows[:-1],
                lambda rows: rows + rows[:1],
                lambda rows: list(reversed(rows)),
                lambda rows: rows + [unittest.FunctionTestCase(lambda: None)]):
            with self.subTest(transform=transform), mock.patch.object(gate._Events, "startTest") as start:
                with self.assertRaisesRegex(ValueError, "exactly its three"):
                    gate._run_suite(unittest.TestSuite(transform(list(source_suite()))),
                                    stream=io.StringIO(), domain=DOMAIN)
                start.assert_not_called()
        with mock.patch.object(gate._Events, "startTest") as start:
            with self.assertRaises(ValueError):
                gate._run_suite(source_suite(), stream=io.StringIO())
            start.assert_not_called()

    def test_actual_unittest_anomalies_and_extra_subtest_are_not_source_qualification(self):
        for mode in ("skip", "expected_failure", "unexpected_success", "failure", "error",
                     "unexpected_subtest"):
            with self.subTest(mode=mode):
                result = gate._run_suite(source_suite(mode), stream=io.StringIO(), domain=DOMAIN)
                self.assertEqual(result["started"], list(gate.VERIFICATION_IDS))
                self.assertEqual(result["finished"], list(gate.VERIFICATION_IDS))
                self.assertFalse(result["complete_pass"])
                self.assertFalse(gate._complete(result, domain=DOMAIN))

    def test_receipt_domain_missing_method_and_boolean_count_do_not_become_a_pass(self):
        full = gate._run_suite(source_suite(), stream=io.StringIO(), domain=DOMAIN)
        self.assertTrue(gate._complete(full, domain=DOMAIN))
        self.assertFalse(gate._complete(full))
        for key in ("planned", "started", "finished", "successes"):
            changed = copy.deepcopy(full)
            changed[key].pop()
            with self.subTest(key=key):
                self.assertFalse(gate._complete(changed, domain=DOMAIN))
        for key, value in (("domain", "imports"), ("tests_run", True),
                           ("subtests", [{"test_id": gate.VERIFICATION_IDS[0], "status": "success"}])):
            changed = copy.deepcopy(full)
            changed[key] = value
            with self.subTest(key=key):
                self.assertFalse(gate._complete(changed, domain=DOMAIN))

    def test_import_receipt_requires_every_original_module_complete_pin_and_confined_path(self):
        view, history = carrier.prepare(ROOT)
        try:
            with tempfile.TemporaryDirectory(prefix="hia-source-module-receipt-") as temporary:
                source = Path(temporary) / "view"
                rows = {}
                for name in gate.VERIFICATION_REQUIRED:
                    relative = name.replace(".", "/") + ".py"
                    if relative not in view:
                        relative = name.replace(".", "/") + "/__init__.py"
                    self.assertIn(relative, view)
                    rows[name] = {"path": str(source / relative), "source": gate._pin(view[relative])}
                full = {"business_modules": rows, "all_business_modules_from_admitted_view": True}
                self.assertTrue(gate._source_consumption(full, source, view))
                for name in gate.VERIFICATION_REQUIRED:
                    changed = copy.deepcopy(full)
                    del changed["business_modules"][name]
                    with self.subTest(missing=name):
                        self.assertFalse(gate._source_consumption(changed, source, view))
                name = "hepta.hia_agent_service"
                for action in ("current_root", "relative_path", "sibling", "traversal", "bytes",
                               "pin", "unknown_module", "boolean_only"):
                    changed = copy.deepcopy(full)
                    row = changed["business_modules"][name]
                    if action == "current_root":
                        row["path"] = str(ROOT / "hepta/hia_agent_service.py")
                    elif action == "relative_path":
                        row["path"] = "hepta/hia_agent_service.py"
                    elif action == "sibling":
                        row["path"] = str(source / "hepta/hia_program_runtime.py")
                    elif action == "traversal":
                        row["path"] = str(source / "../view/hepta/hia_agent_service.py")
                    elif action == "bytes":
                        row["source"]["bytes"] -= 1
                    elif action == "pin":
                        row["source"]["sha256"] = "0" * 64
                    elif action == "unknown_module":
                        changed["business_modules"]["outside"] = copy.deepcopy(row)
                    else:
                        changed.pop("business_modules")
                    with self.subTest(action=action):
                        self.assertFalse(gate._source_consumption(changed, source, view))
        finally:
            carrier.verify_unchanged(history)

    def test_original_source_module_unknown_truncated_or_missing_refuses_before_output(self):
        with isolated() as (root, folder):
            path = root / gate.VERIFICATION_SOURCE
            raw = path.read_bytes()
            for index, replacement in enumerate((raw + b"\n", raw[:-1], None)):
                output = folder / ("source-refused-" + str(index))
                try:
                    if replacement is None:
                        path.unlink()
                    else:
                        path.write_bytes(replacement)
                    with self.subTest(index=index), self.assertRaises((ValueError, FileNotFoundError)):
                        gate.qualify(root, output, domain=DOMAIN)
                    self.assertFalse(output.exists())
                finally:
                    path.write_bytes(raw)

    def test_real_original_import_child_cannot_satisfy_verification_source_domain(self):
        real_run = gate.subprocess.run
        reached = []
        def misroute(command, **kwargs):
            changed = list(command)
            self.assertEqual(changed[changed.index("--domain") + 1], DOMAIN)
            changed[changed.index("--domain") + 1] = "imports"
            result = real_run(changed, **kwargs)
            self.assertEqual(result.returncode, 0)
            reached.append(result.returncode)
            return result
        with tempfile.TemporaryDirectory(prefix="hia-source-child-domain-") as temporary:
            with mock.patch.object(gate.subprocess, "run", misroute):
                report = gate.qualify(ROOT, Path(temporary) / "output", domain=DOMAIN)
            self.assertEqual(reached, [0])
            self.assertEqual(report["status"], "FAIL")
            self.assertEqual(report["consumption"]["planned"], list(gate.IDS))
            self.assertEqual(len(report["consumption"]["subtests"]), 329)
            self.assertTrue(report["physical_and_projected_unchanged"])
            self.assertFalse(report["current_graph_qualified"])
            self.assertFalse(report["whole_native_stack_qualified"])


from tests.hia_behavior_discovery_control_entry import bind_fixed_controls
bind_fixed_controls(globals(), 'BehaviorVerificationSourceGateTests')

if __name__ == "__main__":
    unittest.main()
