"""Current four-source root controls; these tests do not claim native replay."""
from copy import deepcopy
import os
from pathlib import Path
import tempfile
import time
import unittest

from tools import hia_current_publication_root_replay_binding as binding

ROOT = Path(__file__).resolve().parents[1]


class CurrentPublicationRootReplayBindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = binding.RootInputs()

    def test_current_four_sources_have_complete_inverses(self):
        inputs, release = self.inputs, binding.release
        self.assertEqual(set(inputs.current), set(release.NATIVE_PATHS))
        self.assertEqual(set(inputs.previous), set(release.NATIVE_PATHS))
        self.assertEqual(len(inputs.current), 4)
        current, previous, original_report = release.generated()
        self.assertEqual(current, inputs.current)
        self.assertEqual(previous, inputs.previous)
        self.assertEqual(original_report, inputs.historical_root)
        self.assertFalse(inputs.record()["native_execution_claimed"])
        self.assertFalse(inputs.record()["whole_release_qualified"])
        self.assertFalse(inputs.record()["serialized_evidence_is_execution_authority"])

    def test_original_three_source_reader_stays_strict(self):
        # The old observer remains bound to its original graph and source.
        with self.assertRaisesRegex(ValueError, "not the actual physical inputs"):
            binding.release.previous.predecessors()
        self.assertEqual(binding.pin((ROOT / binding.release.OBSERVER).read_bytes()),
                         binding.release.OBSERVER_PIN)

    def test_all_root_comparisons_preserved_with_two_metadata_successors(self):
        inputs = self.inputs
        before = inputs.historical_root["strict_replays"][0]
        after = inputs.expected["generation_root"]
        self.assertEqual(len(after["comparisons"]), 578)
        different = [old["node"] for old, new in zip(before["comparisons"], after["comparisons"], strict=True)
                     if old != new]
        self.assertEqual(different, [1863, 1866])
        for key in before:
            if key not in ("graph", "comparisons"):
                self.assertEqual(after[key], before[key])
        self.assertNotEqual(after["graph"], before["graph"])
        self.assertTrue(inputs.check_observation("generation_root", after))

    def test_both_dependencies_require_complete_actual_current_graphs(self):
        self.assertEqual(set(self.inputs.expected), set(binding.STAGES))
        for stage, expected_count in (("generation_prepare", 246), ("generation_sidecar", 392)):
            row = self.inputs.expected[stage]
            self.assertEqual(len(row["comparisons"]), expected_count)
            self.assertEqual(row["graph"], binding.pin((ROOT / binding.graph_path(stage)).read_bytes()))
            self.assertTrue(self.inputs.check_observation(stage, row))

    def test_component_constructor_keeps_its_original_named_extent_guards(self):
        from tools import build_hia_current_prepare_products as constructor
        with tempfile.TemporaryDirectory(prefix="hia-root-constructor-source-") as folder:
            view = constructor.observer_view(ROOT, Path(folder), time.monotonic(), {})
            raws = {stage: (ROOT / binding.graph_path(stage)).read_bytes() for stage in binding.STAGES[:2]}
            for stage, raw in raws.items():
                publications, nodes = binding.release.parse_graph(raw)
                view["PINS"][stage] = len(raw), binding.pin(raw)["sha256"], len(nodes), publications
            registry = view["Registry"](raws)
            prepare = view["Graph"]("generation_prepare", raws["generation_prepare"], {}, registry, "source-shape")
            self.assertEqual(len(prepare.allowed), 20)
            self.assertEqual({row["role"] for row in prepare.allowed.values()},
                             set(self.inputs.expected["generation_prepare"]["subjects"]))
            self.assertEqual(prepare.changes, {})
            self.assertEqual(prepare.comparisons, [])
            self.assertEqual(prepare.publications, {})

    def test_missing_failed_reordered_or_changed_comparison_is_rejected(self):
        for stage in binding.STAGES:
            original = self.inputs.expected[stage]
            changes = []
            row = deepcopy(original)
            row["comparisons"].pop()
            changes.append(row)
            row = deepcopy(original)
            row["comparisons"][0]["matched"] = False
            changes.append(row)
            row = deepcopy(original)
            row["comparisons"][0], row["comparisons"][1] = row["comparisons"][1], row["comparisons"][0]
            changes.append(row)
            row = deepcopy(original)
            row["comparisons"][0]["left"]["sha256"] = "0" * 64
            changes.append(row)
            for altered in changes:
                with self.subTest(stage=stage, change=changes.index(altered)):
                    with self.assertRaisesRegex(ValueError, "complete current physical observation"):
                        self.inputs.check_observation(stage, altered)

    def test_old_root_observation_cannot_qualify_the_current_endpoint(self):
        with self.assertRaisesRegex(ValueError, "complete current physical observation"):
            self.inputs.check_observation("generation_root", self.inputs.historical_root["strict_replays"][0])

    def test_complete_ordered_native_call_controls_cannot_be_shortened_or_substituted(self):
        calls = [dict(row, elapsed_seconds=1.0) for row in self.inputs.native_call_controls]
        self.assertTrue(self.inputs.check_native_calls(calls))
        with self.assertRaisesRegex(ValueError, "all 368 complete ordered native calls"):
            self.inputs.check_native_calls(calls[:-1])
        altered = deepcopy(calls)
        altered[0]["image"], altered[1]["image"] = altered[1]["image"], altered[0]["image"]
        altered[0]["stdin"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "native image, arguments or I/O differ"):
            self.inputs.check_native_calls(altered)
        altered = deepcopy(calls)
        altered[0], altered[1] = altered[1], altered[0]
        with self.assertRaisesRegex(ValueError, "native image, arguments or I/O differ"):
            self.inputs.check_native_calls(altered)

    def test_fake_actual_source_callback_is_rejected(self):
        name = binding.release.previous.GRAPH
        old = self.inputs.previous[name]
        with self.assertRaisesRegex(ValueError, "callback differs from actual source bytes"):
            binding.RootInputs(lambda path: old if path == name else (ROOT / path).read_bytes())

    def test_physical_capture_rejects_symlink_and_shared_inode(self):
        with tempfile.TemporaryDirectory(prefix="hia-current-root-physical-") as folder:
            path = Path(folder) / "input"
            path.write_bytes(b"complete actual input")
            alias = path.with_name("alias")
            alias.symlink_to(path)
            with self.assertRaisesRegex(ValueError, "single-link file"):
                binding._physical_read(alias)
            alias.unlink()
            os.link(path, alias)
            with self.assertRaisesRegex(ValueError, "single-link file"):
                binding._physical_read(path)
            alias.unlink()
            actual, identity = binding._physical_read(path)
            self.assertEqual(actual, b"complete actual input")
            self.assertEqual(len(identity), 9)

    def test_source_relation_or_historical_report_is_not_a_current_replay(self):
        for record in (self.inputs.record(), self.inputs.historical_root):
            with self.subTest(schema=record["schema"]):
                with self.assertRaisesRegex(ValueError, "current physical replay source"):
                    binding.consume_replay(record,
                        expected_source={"commit": "unobserved", "tree": "unobserved"}, product_bytes={})

    def test_retained_evidence_and_source_record_are_unchanged(self):
        self.inputs.verify()
        record = self.inputs.record()
        self.assertEqual(record["complete_source_edges"], 4)
        self.assertEqual(record["complete_graph_literal_changes"], 28)
        self.assertFalse(record["historical_qualification_transferred"])
        self.assertEqual(self.inputs.historical_root["source_before"], binding.release.SOURCE_STATE)


if __name__ == "__main__":
    unittest.main()
