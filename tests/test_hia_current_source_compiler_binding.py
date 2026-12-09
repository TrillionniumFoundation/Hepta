"""Current-production, historical-input and refusal domains remain distinct."""
from pathlib import Path
import importlib
import json
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import qualify_hia_current_source_compiler_binding as gate

ROOT = Path(__file__).resolve().parents[1]


class CurrentSourceCompilerBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = gate.successor.load_profile(ROOT)
        cls.prior = gate.previous.load_profile(ROOT)
        cls.authority = json.loads((ROOT / gate.AUTHORITY).read_bytes())

    def test_actual_authors_and_strict_successor_reproduce_all_five_current_graphs(self):
        inputs = gate.Inputs(ROOT)
        replacements, current = gate.current_inputs(inputs)
        self.assertTrue(current["passed"])
        self.assertEqual([row["stage"] for row in current["graphs"]], list(gate.STAGES))
        self.assertEqual(len(replacements), 6)
        self.assertFalse(current["native_execution_claimed"])
        self.assertTrue(current["selfhost"]["complete_inverse_and_forward_verified"])
        self.assertEqual(gate.pin(replacements[gate.SELFHOST]),
                         self.profile["previous_toolchain"]["selfhost_source"])
        inputs.verify()

    def test_full_original_method_bytes_and_all_eleven_ids_are_preserved(self):
        raw = (ROOT / gate.ORIGINAL_TEST).read_bytes()
        self.assertEqual(gate.original_bytes(gate.ORIGINAL_TEST, raw), raw)
        suite, identities = gate.load_declared_suite([gate.ORIGINAL_MODULE])
        self.assertEqual(identities, gate.ORIGINAL_IDS)
        self.assertEqual(suite.countTestCases(), 11)

    def test_changed_partial_appended_and_wrong_stage_current_graphs_are_refused(self):
        rows = self.authority["recipes"]
        for index, (stage, row) in enumerate(zip(gate.STAGES, rows, strict=True)):
            raw = (ROOT / row["path"]).read_bytes()
            authored = importlib.import_module(row["author_module"]).build_recipe()[0].binary()
            other = (ROOT / rows[(index + 1) % len(rows)]["path"]).read_bytes()
            for value in (raw[:-1], raw + b"\0", raw[:40] + bytes([raw[40] ^ 1]) + raw[41:], other):
                with self.subTest(stage=stage, value=gate.pin(value)), self.assertRaises(ValueError):
                    gate.current_graph(stage, value, authored, profile=self.profile,
                                       prior_profile=self.prior)
        with self.assertRaisesRegex(ValueError, "unregistered"):
            gate.current_graph("future", raw, authored, profile=self.profile, prior_profile=self.prior)

    def test_current_graph_cannot_mask_a_different_actual_author_output(self):
        for stage, row in zip(gate.STAGES, self.authority["recipes"], strict=True):
            raw = (ROOT / row["path"]).read_bytes()
            authored = importlib.import_module(row["author_module"]).build_recipe()[0].binary()
            for value in (authored[:-1], authored + b"\0", raw):
                with self.subTest(stage=stage), self.assertRaisesRegex(ValueError, "actual current author"):
                    gate.current_graph(stage, raw, value, profile=self.profile, prior_profile=self.prior)

    def test_original_tests_authors_readers_and_old_authority_cannot_be_rewritten(self):
        for name in gate.ORIGINAL_PINS:
            raw = (ROOT / name).read_bytes()
            if name in gate.READER_SUCCESSORS:
                old = gate.reader_predecessor(name, raw)
                self.assertEqual(gate.original_bytes(name, old), old)
                self.assertNotEqual(old, raw)
                with self.assertRaisesRegex(ValueError, "complete retained"):
                    gate.original_bytes(name, raw)
            else:
                self.assertEqual(gate.original_bytes(name, raw), raw)
            self.assertEqual(gate.current_source_bytes(name, raw), raw)
            for changed in (raw[:-1], raw + b"\n"):
                with self.subTest(path=name), self.assertRaisesRegex(ValueError, "complete"):
                    gate.current_source_bytes(name, changed)

    def test_current_reader_successors_cannot_select_old_partial_or_foreign_bytes(self):
        self.assertEqual(set(gate.READER_SUCCESSORS), {
            "tools/hia_borrowed_u64_release_binding.py", "tools/hia_borrowed_u64_ndu.py"})
        for name, relation in gate.READER_SUCCESSORS.items():
            raw = (ROOT / name).read_bytes()
            old = gate.reader_predecessor(name, raw)
            self.assertEqual(gate.pin(old), relation["before"])
            self.assertEqual(gate.pin(raw), relation["after"])
            for changed in (old, raw[:-1], raw + b"\n", b"third reader"):
                with self.subTest(path=name), self.assertRaises(ValueError):
                    gate.reader_predecessor(name, changed)
        with self.assertRaisesRegex(ValueError, "unregistered"):
            gate.reader_predecessor(gate.ORIGINAL_TEST, (ROOT / gate.ORIGINAL_TEST).read_bytes())

    def test_selfhost_relation_requires_complete_current_bytes_and_exact_inverse(self):
        inputs = gate.Inputs(ROOT)
        original, profile = gate.ndu.predecessors(inputs.read)
        raw = inputs.read(gate.SELFHOST)
        relation = profile["source_relations"][gate.SELFHOST]
        self.assertEqual(gate.ndu.source_predecessor(raw, relation), original[gate.SELFHOST])
        for changed in (raw[:-1], raw + b"\n", original[gate.SELFHOST]):
            with self.assertRaises(ValueError):
                gate.ndu.source_predecessor(changed, relation)
        inputs.verify()

    def test_both_scopes_pass_and_restore_the_original_module_binding(self):
        original_module = importlib.import_module(gate.ORIGINAL_MODULE)
        original_root = original_module.ROOT
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "scope"
            report = gate.qualify(ROOT, output)
            self.assertTrue(report["passed"])
            self.assertEqual(report["schema"], "hepta.hia.current-source-compiler-binding-gate.v2")
            self.assertEqual(set(report["reader_source_successors"]), set(gate.READER_SUCCESSORS))
            self.assertTrue(all(row["complete_inverse_and_forward_verified"]
                                for row in report["reader_source_successors"].values()))
            self.assertTrue(report["current"]["passed"])
            historical = report["historical"]
            self.assertTrue(historical["passed"])
            self.assertEqual(historical["tests_run"], 11)
            self.assertEqual(historical["loaded_test_ids"], list(gate.ORIGINAL_IDS))
            self.assertFalse(any(historical[name] for name in (
                "failures", "errors", "skips", "expected_failures", "unexpected_successes")))
            changed = set()
            for name, row in report["physical_sources"].items():
                current = (ROOT / name).read_bytes()
                old = (output / "historical-inputs" / name).read_bytes()
                self.assertEqual(gate.pin(current), {key: row[key] for key in ("bytes", "sha256")})
                if old != current:
                    changed.add(name)
                    self.assertEqual(gate.pin(old), report["historical_replacements"][name])
            self.assertEqual(changed, set(report["historical_replacements"]))
            self.assertEqual(len(changed), 6)
            self.assertTrue(report["complete_current_forward_replay_after_original_tests"])
            self.assertFalse(report["native_execution_claimed"])
            self.assertFalse(report["whole_cold_qualified"])
            self.assertFalse(report["whole_native_delivery_qualified"])
        self.assertIs(sys.modules[gate.ORIGINAL_MODULE], original_module)
        self.assertIs(getattr(importlib.import_module("tests"), gate.ORIGINAL_MODULE.rsplit(".", 1)[1]),
                      original_module)
        self.assertEqual(original_module.ROOT, original_root)

    def test_complete_historical_fixture_is_fenced_after_original_methods(self):
        original_run = gate.run_original
        def altered(inputs, fixture, log):
            report = original_run(inputs, fixture, log)
            self.assertTrue(report["passed"])
            target = fixture / gate.SELFHOST
            target.chmod(0o600)
            target.write_bytes(target.read_bytes() + b"\n")
            return report
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "scope"
            with patch.object(gate, "run_original", altered), self.assertRaises(ValueError):
                gate.qualify(ROOT, output)
            report = json.loads((output / "report.json").read_bytes())
            self.assertFalse(report["passed"])
            self.assertTrue(report["historical"]["passed"])

    def test_original_discovery_cannot_omit_one_method(self):
        original_load = gate.load_declared_suite
        def shortened(selectors):
            suite, identities = original_load(selectors)
            return suite, identities[:-1]
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary) / "scope"
            with patch.object(gate, "load_declared_suite", shortened), \
                    self.assertRaisesRegex(ValueError, "eleven-method inventory"):
                gate.qualify(ROOT, output)
            self.assertFalse(json.loads((output / "report.json").read_bytes())["passed"])

    def test_current_author_must_still_reproduce_production_after_original_tests(self):
        original_run = gate.run_original
        module = importlib.import_module(self.authority["recipes"][0]["author_module"])
        original_build = module.build_recipe
        class ChangedRecipe:
            def binary(self):
                return b"third graph"
        def changed_after_history(inputs, fixture, log):
            report = original_run(inputs, fixture, log)
            self.assertTrue(report["passed"])
            module.build_recipe = lambda: (ChangedRecipe(), [], [])
            return report
        try:
            with tempfile.TemporaryDirectory() as temporary:
                output = Path(temporary) / "scope"
                with patch.object(gate, "run_original", changed_after_history), \
                        self.assertRaisesRegex(ValueError, "actual current author"):
                    gate.qualify(ROOT, output)
                report = json.loads((output / "report.json").read_bytes())
                self.assertFalse(report["passed"])
                self.assertTrue(report["historical"]["passed"])
        finally:
            module.build_recipe = original_build


if __name__ == "__main__":
    unittest.main()
