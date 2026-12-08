"Exact Source2 entry and complete original inputs over current physical custody."
from __future__ import annotations

from contextlib import ExitStack
import copy
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from tools import hia_current_source_generation as generation
from tools import hia_native_cold_caller_history as cold
from tools import qualify_hia_current_source_generation as gate

ROOT = Path(__file__).resolve().parents[1]


def suite_with(mode="pass"):
    methods = {"__module__": "tests.test_hia_caller_qualifier_successor"}
    for index, name in enumerate(gate.QUALIFIER_METHODS):
        def method(self, index=index):
            if index == 0:
                if mode == "skip":
                    self.skipTest("actual incomplete source gate")
                if mode in ("failure", "expected_failure"):
                    self.fail("actual source assertion")
                if mode == "error":
                    raise RuntimeError("actual source exception")
            count = (108, 170)[index]
            if mode == "missing_observation" and index == 1:
                count -= 1
            for number in range(count):
                with self.subTest(number=number):
                    if mode == "last_failure" and index == 1 and number == 169:
                        self.fail("last original qualifier control")
        method.__name__ = name
        if index == 0 and mode in ("expected_failure", "unexpected_success"):
            method = unittest.expectedFailure(method)
        methods[name] = method
    case = type("CallerQualifierSuccessorSourceTests", (unittest.TestCase,), methods)
    return unittest.defaultTestLoader.loadTestsFromTestCase(case)


class CallerQualifierSourceGateTests(unittest.TestCase):
    def test_original393_stays_separate_from_exact_two_complete_qualifier_methods(self):
        self.assertEqual(len(gate.SELECTORS), 47)
        self.assertEqual(gate.EXPECTED_TESTS, 393)
        self.assertEqual(gate.ORIGINAL_TIMEOUT, 900)
        self.assertIn("tests.test_hia_caller_terminal_admission.CallerTerminalAdmissionSourceTests",
                      gate.SELECTORS)
        self.assertIn("tests.test_hia_caller_terminal_readback.CallerTerminalReadbackSourceTests",
                      gate.SELECTORS)
        self.assertNotIn(gate.QUALIFIER_SELECTOR, gate.SELECTORS)
        self.assertEqual(gate.QUALIFIER_METHODS, (
            "test_01_complete_qualifier_matrix_and_absent_authority_preserve_old_boundary",
            "test_02_whole_source_authorities_exact_splices_and_actual_terminal_rereads"))
        self.assertEqual(tuple(gate.QUALIFIER_SUBTESTS.values()), (108, 170))

    def test_missing_duplicate_extra_and_reordered_ids_never_begin(self):
        for transform in (lambda rows: rows[:-1], lambda rows: rows + rows[:1],
                          lambda rows: list(reversed(rows)),
                          lambda rows: rows + [unittest.FunctionTestCase(lambda: None)]):
            with self.subTest(transform=transform), mock.patch.object(gate._QualifierEvents, "startTest") as start:
                with self.assertRaisesRegex(ValueError, "exact original two"):
                    gate._run_qualifier_suite(unittest.TestSuite(transform(list(suite_with()))),
                                              stream=io.StringIO())
                start.assert_not_called()

    def test_real_skips_expected_failures_exceptions_and_last_observation_cannot_pass(self):
        for mode in ("skip", "expected_failure", "unexpected_success", "failure", "error",
                     "missing_observation", "last_failure"):
            with self.subTest(mode=mode):
                result = gate._run_qualifier_suite(suite_with(mode), stream=io.StringIO())
                self.assertFalse(result["complete_pass"])
                self.assertEqual(result["started"], list(gate.QUALIFIER_IDS))
                self.assertEqual(result["finished"], list(gate.QUALIFIER_IDS))

    def test_incomplete_receipts_and_altered_control_counts_are_rejected(self):
        result = gate._run_qualifier_suite(suite_with(), stream=io.StringIO())
        self.assertTrue(gate._qualifier_complete(result))
        self.assertEqual(len(result["subtests"]), 278)
        for key in ("planned", "started", "finished", "successes", "subtests"):
            changed = copy.deepcopy(result)
            changed[key].pop()
            with self.subTest(key=key):
                self.assertFalse(gate._qualifier_complete(changed))
        for key, value in (("tests_run", True), ("tests_run", 3), ("skipped", [["x", "reason"]])):
            changed = copy.deepcopy(result)
            changed[key] = value
            with self.subTest(key=key):
                self.assertFalse(gate._qualifier_complete(changed))

    def test_changed_or_missing_complete_original_module_refuses_before_any_method(self):
        from tests.hia_caller_original_preparation import original_control_source
        raw = original_control_source(gate.QUALIFIER_SOURCE,
                                      (ROOT / gate.QUALIFIER_SOURCE).read_bytes())
        self.assertEqual(generation.pin(raw), gate.QUALIFIER_PIN)
        with tempfile.TemporaryDirectory(prefix="hia-qualifier-original-pin-") as temporary:
            root = Path(temporary)
            path = root / gate.QUALIFIER_SOURCE
            path.parent.mkdir()
            for index, replacement in enumerate((raw + b"\n", raw[:-1], None)):
                if replacement is not None:
                    path.write_bytes(replacement)
                elif path.exists():
                    path.unlink()
                receipt = root / ("refused-" + str(index) + ".json")
                with self.subTest(index=index), mock.patch.object(gate, "ROOT", root), \
                        mock.patch.object(gate, "_run_qualifier_suite") as run:
                    with self.assertRaises((ValueError, FileNotFoundError)):
                        gate._qualifier_child(receipt)
                    run.assert_not_called()
                    self.assertFalse(receipt.exists())


class CallerQualifierProjectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.names = generation.QUALIFIER_DOMAIN_INPUTS
        cls.cold_names = generation.QUALIFIER_CALLER_SOURCES
        cls.name = cls.cold_names[0]
        with ExitStack() as scope:
            fixture_root = ROOT
            if generation._merged_source(ROOT):
                from tools import hia_merge_source_history as merged
                # Keep the unchanged Source2 assertions over explicitly
                # authenticated D comparison data.  Current custody is held
                # separately until this fixture has been captured in full.
                fixture_root, _, _ = scope.enter_context(
                    merged.retained_source_root(ROOT, names=cls.names))
            temporary = scope.enter_context(
                tempfile.TemporaryDirectory(prefix="hia-qualifier-capture-"))
            with generation.original_source_view(fixture_root, Path(temporary) / "view", cls.names,
                    project_qualifier_caller=True) as (view, review, history):
                cls.sources = dict(history.captures)
                cls.priors = {name: (view / name).read_bytes() for name in cls.names}
                selected = review["caller_qualifier_source_history"]
                cls.authorities = tuple(sorted(
                    (set(selected["actual_captured_files"]) - set(cls.names))
                    | set(selected["original_source_domain"]["captured_authorities"])))
        # This retained fixture exercises the unchanged original Source2 domain.
        # The new bare-discovery entry has its own physical-current controls.
        from tests import hia_caller_original_preparation as entry
        cls.sources[gate.QUALIFIER_SOURCE] = entry.original_control_source(
            gate.QUALIFIER_SOURCE, cls.sources[gate.QUALIFIER_SOURCE])
        cls.sources.pop(entry.SOURCE, None)
        cls.authorities = tuple(name for name in cls.authorities if name != entry.SOURCE)
        cls.currents = {name: cls.sources[name] for name in cls.names}

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-qualifier-projection-")
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.root = self.directory / "physical"
        self.root.mkdir()
        for name, raw in self.sources.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)

    def project(self):
        history = generation.PhysicalHistory(self.root, Path.read_bytes)
        selected, custody = generation._qualifier_caller_sources(history, self.names)
        return selected, history, custody

    def finish(self, history, custody):
        cold.verify_unchanged(custody)
        generation.verify_unchanged(history)

    def test_only_explicit_domain_uses_complete_original_git_sources_and_existing_cold_chain(self):
        self.assertEqual(len(self.names), 43)
        for selected in (False, True):
            with generation.original_source_view(self.root, self.directory / str(selected),
                    self.names, project_qualifier_caller=selected) as (view, review, history):
                for name in self.names:
                    if selected:
                        self.assertEqual((view / name).read_bytes(), self.priors[name])
                    elif name in self.cold_names:
                        self.assertEqual((view / name).read_bytes(), self.currents[name])
                    self.assertEqual(history.captures[name], self.currents[name])
                    self.assertEqual((self.root / name).read_bytes(), self.currents[name])
                self.assertFalse(review["current_product_execution_qualified"])
                self.assertFalse(review["whole_native_stack_qualified"])
                self.assertEqual(review["caller_qualifier_source_history"] is None, not selected)
                self.assertEqual(generation.QUALIFIER_DOMAIN_FIXTURE in history.captures, selected)
                if selected:
                    domain = review["caller_qualifier_source_history"]["original_source_domain"]
                    self.assertEqual(domain["source_count"], 43)
                    self.assertEqual(domain["original_commit"],
                                     "a2c7718abfd922e704b41814f3f86b7d3a5b34cc")
                    self.assertEqual(domain["complete_physical_sources"],
                                     {name: generation.pin(raw) for name, raw in self.currents.items()})
                    self.assertEqual(domain["complete_original_sources"],
                                     {name: generation.pin(raw) for name, raw in self.priors.items()})
                    self.assertFalse(domain["original_test_methods_changed"])
                    self.assertFalse(domain["original_fixed_authorities_changed"])
            self.assertTrue(review["terminal_reread_identical"])
        self.assertEqual(self.priors[gate.QUALIFIER_SOURCE], self.currents[gate.QUALIFIER_SOURCE])
        self.assertEqual(generation.pin(self.priors[gate.QUALIFIER_SOURCE]), gate.QUALIFIER_PIN)
        from tests.hia_installed_distribution_history import predecessor
        from tests.hia_store_delivery_successor import EVALUATE_FIXTURE, evaluate_records, reverse_exact
        middle = predecessor(self.name, self.priors[self.name], root=ROOT)
        self.assertEqual(generation.pin(middle), {
            "bytes": 47746, "sha256": "5bb126c14712e790f5714559a5f4c8bfbdef1bb23d5b46940413caf01f1644ea"})
        original = {"bytes": 47283, "sha256": "53c9b46fe290441062866b6f4106477dfbe61b178569b1688f568fc265e4c135"}
        row = evaluate_records((ROOT / EVALUATE_FIXTURE).read_bytes())["build_inventory_test"]
        self.assertEqual(generation.pin(reverse_exact(middle, row, original)), original)
        authority = (ROOT / "tests/fixtures/caller_qualifier_successor_provenance_v1.json").read_bytes()
        self.assertEqual(generation.pin(authority), {"bytes": 29822,
            "sha256": "36ad92a954cb3244bc31a6e95f1bcd8cbaf7b215856e6624b54fee3e66f686f4"})
        records = json.loads(authority)["files"]
        self.assertEqual(set(records), set(self.cold_names[1:]))
        for name in self.cold_names[1:]:
            self.assertEqual(generation.pin(self.priors[name]), records[name]["new"])

    def test_all_declared_inputs_reject_unknown_truncated_reverted_missing_or_partial_groups(self):
        for name in (*self.names, *self.authorities):
            path = self.root / name
            current = self.sources[name]
            variants = [current + b"\n", None]
            if current:
                variants.append(current[:-1])
            if name in self.priors and self.priors[name] != current:
                variants.append(self.priors[name])
            for index, replacement in enumerate(variants):
                try:
                    if replacement is None:
                        path.unlink()
                    else:
                        path.write_bytes(replacement)
                    with self.subTest(name=name, index=index), self.assertRaises((ValueError, OSError)):
                        self.project()
                finally:
                    path.write_bytes(current)
            if name in self.names:
                with self.subTest(omitted=name), self.assertRaisesRegex(ValueError, "omitted a complete declared input"):
                    history = generation.PhysicalHistory(self.root, Path.read_bytes)
                    generation._qualifier_caller_sources(history,
                        [item for item in self.names if item != name])
        destination = self.directory / "refused-before-materialization"
        (self.root / self.name).write_bytes(self.currents[self.name] + b"\n")
        with self.assertRaises(ValueError):
            with generation.original_source_view(self.root, destination, self.names,
                    project_qualifier_caller=True):
                self.fail("unreviewed complete source entered the original qualifier view")
        self.assertFalse(destination.exists())

    def test_all_captured_inputs_and_modes_are_physically_reread_at_terminal(self):
        for name in (*self.names, *self.authorities):
            path = self.root / name
            raw = path.read_bytes()
            for change in ("bytes", "mode"):
                try:
                    _, history, custody = self.project()
                    if change == "mode":
                        path.chmod(0o600)
                    else:
                        path.write_bytes(raw + b"\n")
                    with self.subTest(name=name, change=change), self.assertRaises(ValueError):
                        self.finish(history, custody)
                finally:
                    path.write_bytes(raw)
                    path.chmod(0o644)

    def test_review_and_projected_bytes_do_not_replace_current_physical_custody(self):
        for index, action in enumerate(("review", "view", "capture")):
            with self.subTest(action=action), self.assertRaises(ValueError):
                with generation.original_source_view(self.root, self.directory / ("rewrite-" + str(index)),
                        self.names, project_qualifier_caller=True) as (view, review, history):
                    if action == "review":
                        review["caller_qualifier_source_history"]["original_source_domain"]["source_count"] = 42
                    elif action == "view":
                        (view / self.name).write_bytes(self.currents[self.name])
                    else:
                        history.captures[self.name] = self.priors[self.name]

if __name__ == "__main__":
    unittest.main()
