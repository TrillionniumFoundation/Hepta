"""Ordinary source and entrypoint coverage for the complete proof consumer."""
from __future__ import annotations

from pathlib import Path
import struct
import unittest

from tools import hia_proof_consumer_successor as relation
from tools import hia_native_final_proof_consumer_prepare as selected

ROOT = Path(__file__).resolve().parents[1]


class ProofConsumerSuccessorTests(unittest.TestCase):
    def test_complete_graph_inverse_changes_only_two_typed_literals(self):
        current = (ROOT / relation.GRAPH).read_bytes()
        previous = relation.predecessor(current)
        self.assertEqual(relation.pin(previous), relation.PREVIOUS_GRAPH)
        self.assertEqual(relation.forward(previous), current)
        old_count, old = relation.parse_graph(previous)
        new_count, new = relation.parse_graph(current)
        self.assertEqual((old_count, new_count, len(old), len(new)), (2, 2, 954, 954))
        self.assertEqual([i for i, pair in enumerate(zip(old, new, strict=True))
                          if pair[0] != pair[1]], [939, 942])
        self.assertEqual([row[:3] for row in old], [row[:3] for row in new])

    def test_consumer_uses_complete_current_producer_identity(self):
        current = (ROOT / relation.GRAPH).read_bytes()
        record = relation.observation(current)
        _, nodes = relation.parse_graph(current)
        _, producer = relation.producer.metadata()
        identity = producer["current_products"][relation.PRODUCT]
        self.assertEqual(struct.unpack("<Q", nodes[939][3])[0], identity["bytes"])
        self.assertEqual(nodes[942][3].hex(), identity["sha256"])
        self.assertEqual(record["current_product"], identity)
        self.assertEqual(record["previous_product"],
                         producer["historical_product_pins"][relation.PRODUCT])
        self.assertFalse(record["whole_native_delivery_qualified"])
        self.assertFalse(producer["successor_semantics_qualified"])
        self.assertFalse(producer["whole_native_release_qualified"])

    def test_original_strict_binder_history_still_executes_in_full(self):
        current = (ROOT / relation.GRAPH).read_bytes()
        retained = relation.predecessor(current)
        profile = relation.strict.load_profile(ROOT)
        original = relation.strict.predecessor(retained, relation.STAGE, profile=profile)
        self.assertEqual(relation.pin(original), relation.strict.PREVIOUS_GRAPHS[relation.STAGE])
        self.assertEqual(relation.strict.bind_graph(original, relation.STAGE, profile=profile), retained)

    def test_all_thirty_release_dags_have_no_historical_proof_identity_literal(self):
        from tools.generate_hia_release_owner import RELEASE_DAGS
        old, _, _ = relation.identities()
        self.assertEqual(len(RELEASE_DAGS), 30)
        stale = {relation.literal(old, field) for field in ("bytes", "sha256")}
        found = []
        for stage in RELEASE_DAGS:
            path = ROOT / ("examples/hia_bootstrap/release_stage_" + stage + ".hiastd")
            _, nodes = relation.parse_graph(path.read_bytes())
            found.extend((stage, index) for index, row in enumerate(nodes)
                         if row[0] == 12 and row[3] in stale)
        self.assertEqual(found, [])


class ProofConsumerPreparationTests(unittest.TestCase):
    def test_reader_keeps_actual_current_rows_and_all_fourteen_whole_preimages(self):
        reader = selected.ConsumerReader(ROOT)
        self.assertEqual(set(reader.current_files), set(selected.CURRENT_PATHS))
        self.assertEqual(len(reader.current_files), 14)
        self.assertTrue(selected.checked_preimages(reader.current_files, reader.previous_files))
        for name in selected.CURRENT_PATHS:
            actual = (ROOT / name).read_bytes()
            self.assertEqual(reader.physical.rows[name][0], actual)
            self.assertEqual(reader.read(name), reader.previous_files[name])
        self.assertEqual(reader.record()["registered_whole_predecessors"], 11)
        self.assertEqual(reader.consumer_record()["complete_additional_predecessors"], 3)
        reader.verify()

    def test_normal_entrypoints_have_complete_public_inverses(self):
        from tools import hia_native_final_native_prepare as producer
        from tools import hia_native_final_source_derivation as observer
        self.assertIs(producer.release, selected)
        self.assertIs(observer.release, selected)
        for name in selected.ENTRYPOINT_BEFORE:
            raw = (ROOT / name).read_bytes()
            original = selected.entrypoint_input_predecessor(name, raw)
            self.assertEqual(selected.pin(original), selected.ENTRYPOINT_BEFORE[name])
            self.assertEqual(selected.entrypoint_predecessor(name, raw),
                             selected.previous.entrypoint_predecessor(name, original))
        self.assertTrue(callable(producer.preparation_function()))
        self.assertTrue(callable(observer.preparation_validator()))

    def test_normal_author_keeps_complete_original_fourteen_graph_replay(self):
        result = selected.prepare(ROOT)
        self.assertEqual(result["retained_preparation"]["retained_graphs_replayed"], 14)
        self.assertTrue(result["complete_original_function_inverse_verified"])
        self.assertEqual(result["native_final_policy_selection"]["registered_whole_predecessors"], 11)
        edge = result["native_final_proof_consumer_selection"]
        self.assertEqual(edge["changed_literal_nodes"], [939, 942])
        self.assertFalse(edge["current_physical_capture_rewritten"])
        self.assertFalse(edge["whole_native_delivery_qualified"])

    def test_normal_fixture_adds_three_rows_without_changing_original_eighteen(self):
        from tools import qualify_hia_native_final_retained_controls as controls
        capture = controls.original.PhysicalInputs(ROOT)
        original, old_archive, old_verify = controls.historical_buffers("bridge-source", capture)
        current, archive, verify = controls.current_historical_buffers("bridge-source", capture)
        self.assertEqual(len(original), 18)
        self.assertEqual(len(current), 21)
        self.assertEqual({name: current[name] for name in original}, original)
        self.assertEqual(set(current) - set(original), set(selected.ADDITIONAL_PATHS))
        self.assertEqual(archive, old_archive)
        old_verify()
        verify()
        capture.verify()


if __name__ == "__main__":
    unittest.main()
