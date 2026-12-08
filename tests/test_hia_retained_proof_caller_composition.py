"""The retained Source393 view composes the physical proof caller separately."""
from contextlib import ExitStack
from pathlib import Path
import tempfile
import unittest

from tools import hia_current_source_generation as generation
from tools import hia_agent_proof_source_history as proof

ROOT = Path(__file__).resolve().parents[1]


class RetainedProofCallerCompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.names = (*generation.RETAINED_STORE_CURRENT, generation.PROOF_CALLER_SOURCE)
        with ExitStack() as scope:
            fixture_root = ROOT
            if generation._merged_source(ROOT):
                from tools import hia_merge_source_history as merged
                fixture_root, _, _ = scope.enter_context(
                    merged.retained_source_root(ROOT, names=cls.names))
            folder = scope.enter_context(
                tempfile.TemporaryDirectory(prefix="hia-proof-source-inputs-"))
            with generation.original_source_view(
                    fixture_root, Path(folder) / "view", cls.names,
                    project_store_sources=True) as (view, review, history):
                cls.physical = dict(history.captures)
                cls.modes = {name: row[1] for name, row in history._initial.items()}
                cls.prior = (view / generation.PROOF_CALLER_SOURCE).read_bytes()
        cls.caller = generation.PROOF_CALLER_SOURCE
        cls.reader = generation.PROOF_CALLER_HISTORY

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-retained-proof-source-")
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.root = self.folder / "physical"
        self.root.mkdir()
        for name, raw in self.physical.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(self.modes[name])

    def view(self, name, **kwargs):
        return generation.original_source_view(
            self.root, self.folder / name, self.names, **kwargs)

    def test_only_explicit_retained_view_projects_the_two_added_methods(self):
        with self.view("default") as (view, review, history):
            self.assertEqual((view / self.caller).read_bytes(), self.physical[self.caller])
            self.assertIsNone(review["retained_proof_caller_source_history"])
        with self.view("retained", project_store_sources=True) as (view, review, history):
            restored = (view / self.caller).read_bytes()
            self.assertEqual(restored, self.prior)
            self.assertEqual(generation.pin(restored), proof.PRIOR)
            self.assertEqual(history.captures[self.caller], self.physical[self.caller])
            self.assertEqual(generation.pin(history.captures[self.caller]), proof.CURRENT)
            self.assertEqual((self.root / self.caller).read_bytes(), self.physical[self.caller])
            relation = review["retained_proof_caller_source_history"]
            self.assertEqual(relation["exact_additional_test_methods"], list(proof.ADDED_METHODS))
            self.assertTrue(relation["complete_inverse_and_forward_replay_verified"])
            self.assertFalse(relation["physical_capture_rewritten"])
            self.assertFalse(relation["current_product_execution_qualified"])
            self.assertFalse(relation["whole_native_stack_qualified"])

    def test_the_complete_prior_domain_requires_no_new_reader(self):
        (self.root / self.caller).write_bytes(self.prior)
        (self.root / self.reader).unlink()
        with self.view("prior", project_store_sources=True) as (view, review, history):
            self.assertEqual((view / self.caller).read_bytes(), self.prior)
            self.assertEqual(history.captures[self.caller], self.prior)
            self.assertNotIn(self.reader, history.captures)
            self.assertIsNone(review["retained_proof_caller_source_history"])

    def test_unknown_missing_and_truncated_caller_or_reader_never_reach_controls(self):
        for name in (self.caller, self.reader):
            path = self.root / name
            for index, raw in enumerate((None, self.physical[name][:-1],
                                         self.physical[name] + b"\n")):
                try:
                    if raw is None:
                        path.unlink()
                    else:
                        path.write_bytes(raw)
                    destination = name.replace("/", "-") + "-" + str(index)
                    with self.subTest(path=name, fault=index), self.assertRaises((ValueError, OSError)):
                        with self.view(destination, project_store_sources=True):
                            self.fail("unknown proof source reached retained controls")
                    self.assertFalse((self.folder / destination).exists())
                finally:
                    path.write_bytes(self.physical[name])
                    path.chmod(self.modes[name])

    def test_physical_bytes_modes_and_returned_relation_are_reread_at_terminal(self):
        for name in (self.caller, self.reader):
            path = self.root / name
            for fault in ("bytes", "mode"):
                try:
                    with self.subTest(path=name, fault=fault), self.assertRaises(ValueError):
                        with self.view(name.replace("/", "-") + fault,
                                       project_store_sources=True):
                            if fault == "bytes":
                                path.write_bytes(self.physical[name] + b"\n")
                            else:
                                path.chmod(self.modes[name] ^ 0o100)
                finally:
                    path.write_bytes(self.physical[name])
                    path.chmod(self.modes[name])
        with self.assertRaisesRegex(ValueError, "proof caller source review changed"):
            with self.view("review", project_store_sources=True) as (view, review, history):
                review["retained_proof_caller_source_history"]["current_product_execution_qualified"] = True

    def test_final_reader_capture_cannot_rewrite_the_original_physical_caller(self):
        for fault in ("bytes", "mode"):
            path = self.root / self.caller
            fired = []
            def take(target):
                raw = target.read_bytes()
                if target == self.root / self.reader and not fired:
                    if fault == "bytes":
                        path.write_bytes(self.physical[self.caller] + b"\n")
                    else:
                        path.chmod(self.modes[self.caller] ^ 0o100)
                    fired.append(True)
                return raw
            try:
                with self.subTest(fault=fault), self.assertRaises(ValueError):
                    with self.view("callback-" + fault, project_store_sources=True, take=take):
                        self.fail("late physical source mutation reached retained controls")
                self.assertEqual(fired, [True])
            finally:
                path.write_bytes(self.physical[self.caller])
                path.chmod(self.modes[self.caller])


class RetainedReleaseInstallerCompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.name = generation.RELEASE_INSTALL_SOURCE
        cls.names = (*generation.RETAINED_STORE_CURRENT, cls.name)
        with ExitStack() as scope:
            fixture_root = ROOT
            if generation._merged_source(ROOT):
                from tools import hia_merge_source_history as merged
                fixture_root, _, _ = scope.enter_context(
                    merged.retained_source_root(ROOT, names=cls.names))
            folder = scope.enter_context(
                tempfile.TemporaryDirectory(prefix="hia-release-source-inputs-"))
            with generation.original_source_view(
                    fixture_root, Path(folder) / "view", cls.names,
                    project_store_sources=True) as (view, review, history):
                cls.physical = dict(history.captures)
                cls.modes = {name: row[1] for name, row in history._initial.items()}
                cls.prior = (view / cls.name).read_bytes()

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-retained-release-source-")
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.root = self.folder / "physical"
        self.root.mkdir()
        for name, raw in self.physical.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(self.modes[name])

    def view(self, name, **kwargs):
        return generation.original_source_view(
            self.root, self.folder / name, self.names, **kwargs)

    def test_current_setup_and_its_complete_historical_metadata_remain_separate(self):
        relation = generation.RELEASE_INSTALL_SOURCE_RELATION
        with self.view("default") as (view, review, history):
            self.assertEqual((view / self.name).read_bytes(), self.physical[self.name])
            self.assertIsNone(review["retained_release_install_source_history"])
        with self.view("retained", project_store_sources=True) as (view, review, history):
            self.assertEqual((view / self.name).read_bytes(), self.prior)
            self.assertEqual(generation.pin(self.prior), {
                "bytes": relation["old_bytes"], "sha256": relation["old_sha256"]})
            self.assertEqual(history.captures[self.name], self.physical[self.name])
            self.assertEqual((self.root / self.name).read_bytes(), self.physical[self.name])
            record = review["retained_release_install_source_history"]
            self.assertTrue(record["complete_inverse_and_forward_replay_verified"])
            self.assertFalse(record["physical_capture_rewritten"])
            self.assertFalse(record["current_product_execution_qualified"])
            self.assertFalse(record["whole_native_stack_qualified"])

    def test_original_complete_fixture_needs_no_successor_authority(self):
        root = self.folder / "original-only"
        path = root / self.name
        path.parent.mkdir(parents=True)
        path.write_bytes(self.prior)
        history = generation.PhysicalHistory(root, Path.read_bytes)
        projected, review = generation._retained_release_install_source(history, [self.name])
        self.assertEqual(projected, {})
        self.assertIsNone(review)
        self.assertEqual(history.captures, {self.name: self.prior})
        generation._terminal_physical(history)

    def test_unknown_sources_and_terminal_source_or_review_drift_are_refused(self):
        path = self.root / self.name
        for index, raw in enumerate((None, self.physical[self.name][:-1],
                                     self.physical[self.name] + b"\n")):
            try:
                if raw is None:
                    path.unlink()
                else:
                    path.write_bytes(raw)
                with self.subTest(fault=index), self.assertRaises((ValueError, OSError)):
                    with self.view("bad-" + str(index), project_store_sources=True):
                        self.fail("unreviewed release source reached retained controls")
                self.assertFalse((self.folder / ("bad-" + str(index))).exists())
            finally:
                path.write_bytes(self.physical[self.name])
                path.chmod(self.modes[self.name])
        for fault in ("bytes", "mode"):
            try:
                with self.subTest(terminal=fault), self.assertRaises(ValueError):
                    with self.view("late-" + fault, project_store_sources=True):
                        if fault == "bytes":
                            path.write_bytes(self.physical[self.name] + b"\n")
                        else:
                            path.chmod(self.modes[self.name] ^ 0o100)
            finally:
                path.write_bytes(self.physical[self.name])
                path.chmod(self.modes[self.name])
        with self.assertRaisesRegex(ValueError, "release installer source review changed"):
            with self.view("review", project_store_sources=True) as (view, review, history):
                review["retained_release_install_source_history"]["physical_capture_rewritten"] = True


class DeliveryProofCallerCompositionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools import hia_delivery_source9_history as delivery
        from tests.hia_delivery_source9_control_data import fixture_data
        context = fixture_data(ROOT)
        data = context.__enter__()
        cls.addClassCleanup(context.__exit__, None, None, None)
        cls.delivery = delivery
        cls.caller = generation.PROOF_CALLER_SOURCE
        cls.reader = generation.PROOF_CALLER_HISTORY
        actual = data['actual_sources'][cls.caller]
        reader = data['actual_sources'][cls.reader]
        if (generation.pin(actual) != proof.CURRENT
                or actual != data['retained_d_sources'][cls.caller]
                or reader != data['sources'][cls.reader]):
            raise ValueError('Delivery proof fixture lost its complete actual successor')
        proof.verify_executed_source(reader)
        cls.relation = data['relation']
        cls.prior = dict(data['prior'])
        cls.physical = dict(data['sources'])
        cls.physical[cls.caller] = actual
        cls.modes = dict(data['modes'])
        cls.names = sorted(cls.physical)

    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-delivery-proof-source-")
        self.addCleanup(temporary.cleanup)
        self.folder = Path(temporary.name)
        self.root = self.folder / "physical"
        self.root.mkdir()
        for name, raw in self.physical.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(self.modes[name])

    def view(self, name, **kwargs):
        return generation.original_source_view(
            self.root, self.folder / name, self.names,
            project_delivery_source9=True, **kwargs)

    def test_complete_physical_caller_composes_into_the_unchanged_153_file_domain(self):
        self.assertEqual(generation.pin(self.physical[self.caller]), proof.CURRENT)
        with self.view("complete") as (view, record, history):
            relation = record["delivery_source9_history"]
            self.assertEqual(relation["complete_source_count"], 153)
            self.assertEqual(relation["changed_source_count"], 49)
            self.assertEqual(relation["original_method_count"], 9)
            self.assertEqual(relation["complete_physical_sources"][self.caller]["sha256"],
                             proof.CURRENT["sha256"])
            self.assertEqual(history.captures[self.caller], self.physical[self.caller])
            self.assertEqual((self.root / self.caller).read_bytes(), self.physical[self.caller])
            self.assertEqual((view / self.caller).read_bytes(), self.prior[self.caller])
            self.assertTrue(relation["additive_proof_caller_source_history"][
                "complete_inverse_and_forward_replay_verified"])
            self.assertFalse(relation["physical_capture_rewritten"])
            self.assertFalse(relation["current_product_execution_qualified"])
            for name in self.delivery.CONTROL_PATHS:
                self.assertEqual((view / name).read_bytes(), self.physical[name])
        self.assertTrue(record["terminal_reread_identical"])

    def test_unknown_or_missing_current_caller_and_relation_fail_before_materialization(self):
        for name in (self.caller, self.reader):
            path = self.root / name
            for index, raw in enumerate((None, self.physical[name][:-1], self.physical[name] + b"\n")):
                target = name.replace("/", "-") + str(index)
                try:
                    if raw is None:
                        path.unlink()
                    else:
                        path.write_bytes(raw)
                    with self.subTest(path=name, fault=index), self.assertRaises((ValueError, OSError)):
                        with self.view(target):
                            self.fail("unreviewed current caller reached Delivery controls")
                    self.assertFalse((self.folder / target).exists())
                finally:
                    path.write_bytes(self.physical[name])
                    path.chmod(self.modes[name])

    def test_complete_physical_successor_and_its_relation_remain_bound_at_terminal(self):
        for name in (self.caller, self.reader):
            path = self.root / name
            for fault in ("bytes", "mode"):
                try:
                    with self.subTest(path=name, fault=fault), self.assertRaises(ValueError):
                        with self.view(name.replace("/", "-") + fault):
                            if fault == "bytes":
                                path.write_bytes(self.physical[name] + b"\n")
                            else:
                                path.chmod(self.modes[name] ^ 0o100)
                finally:
                    path.write_bytes(self.physical[name])
                    path.chmod(self.modes[name])
        with self.assertRaisesRegex(ValueError, "Delivery Source9 source review changed"):
            with self.view("review") as (view, record, history):
                record["delivery_source9_history"]["additive_proof_caller_source_history"][
                    "current_product_execution_qualified"] = True


if __name__ == "__main__":
    unittest.main()
