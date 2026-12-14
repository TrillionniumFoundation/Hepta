"""Ordinary proof preparation selects current Root4 and preserves old scopes."""
from copy import deepcopy
from pathlib import Path
import unittest

from tools import hia_current_publication_root_binding as binding
from tools import hia_current_constructor_physical_evidence as current_physical
from tools import hia_current_publication_root_physical_evidence as historical_physical
from tools import hia_current_publication_policy_binding as policy
from tools import hia_native_final_proof_consumer_prepare as outer

ROOT = Path(__file__).resolve().parents[1]


class CurrentPublicationRootOrdinaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.reader = outer.publication_policy_reader(ROOT)

    def test_actual_current_reader_preserves_root4_and_all_37_buffers_and_50_relations(self):
        reader = self.reader
        expected = set(outer.COMPONENT_CURRENT_PATHS) | set(binding.NATIVE_PATHS) | set(policy.NATIVE_PATHS)
        self.assertEqual(len(expected), 37)
        self.assertEqual(set(reader.current_files), expected)
        self.assertEqual(set(reader.previous_files), expected)
        for name in expected:
            self.assertEqual(reader.current_files[name], (ROOT / name).read_bytes())
            self.assertEqual(reader.physical.rows[name][0], reader.current_files[name])
            self.assertEqual(reader.read(name), reader.previous_files[name])
        root_graph = binding.release.previous.GRAPH
        self.assertEqual(reader.forward_graph("generation_root", reader.previous_files[root_graph]),
                         reader.current_files[root_graph])
        record = reader.publication_root_record()
        self.assertEqual(record["complete_unique_paths"], 34)
        self.assertEqual(record["complete_relation_edges"], 41)
        self.assertEqual(record["retained_preparation_unique_paths"], 33)
        self.assertEqual(record["retained_preparation_relation_edges"], 37)
        self.assertFalse(record["retained_preparation_maps_changed"])
        self.assertFalse(record["whole_cold_qualified"])
        self.assertFalse(record["whole_native_delivery_qualified"])
        policy_record = reader.publication_policy_record()
        self.assertEqual(policy_record["complete_unique_paths"], 37)
        self.assertEqual(policy_record["complete_relation_edges"], 50)
        self.assertEqual(policy_record["retained_root_unique_paths"], 34)
        self.assertEqual(policy_record["retained_root_relation_edges"], 41)
        self.assertFalse(policy_record["retained_root_maps_changed"])
        self.assertFalse(policy_record["historical_qualification_transferred"])
        self.assertFalse(policy_record["current_whole_source_execution_qualified"])
        reader.verify()

    def test_current_component_evidence_binds_the_complete_actual_physical_run(self):
        selected = self.reader.prepare_compiler_record()
        evidence = selected["complete_physical_graph_construction"]
        self.assertEqual(evidence["native_calls"], 368)
        self.assertEqual(evidence["complete_actual_source_captures"], 2209)
        self.assertEqual(historical_physical.SOURCE_CAPTURE_COUNT, 458)
        self.assertEqual(evidence["source"], current_physical.SOURCE_STATE)
        self.assertEqual(evidence["report"], {
            "path": current_physical.REPORT, "compressed": current_physical.REPORT_PIN,
            "expanded": current_physical.EXPANDED_PIN})
        self.assertEqual(evidence["strict_replays_per_graph"], 2)
        self.assertFalse(selected["historical_native_construction_reference"]
                         ["current_host_input_qualification"])
        self.assertFalse(selected["historical_qualification_transferred"])
        self.reader.verify()

    def test_original_37_relation_entry_still_rejects_later_host_source(self):
        self.assertEqual(len(outer.COMPONENT_CURRENT_PATHS), 33)
        graph_path = ROOT / outer.PROOF.RECIPE
        graph_before = graph_path.read_bytes()
        self.assertNotEqual(outer.PROOF.pin(graph_before), outer.PROOF.CONSTANTS["graph_after"])
        with self.assertRaisesRegex(ValueError,
                r"^background bridge successor: current physical proof graph is not the explicit 943-node successor$"):
            outer.component_reader(ROOT)
        self.assertEqual(graph_path.read_bytes(), graph_before)

    def test_ordinary_bridge_profile_selects_the_actual_root_graph(self):
        bridge = outer.bridge_view()
        profile = bridge.load_profile(ROOT)
        graph = binding.release.previous.GRAPH
        self.assertEqual(profile["schema"], "hepta.hia.current-publication-policy-bridge-selection.v1")
        self.assertEqual(profile["graphs"]["generation_root"]["current"],
                         binding.pin((ROOT / graph).read_bytes()))
        self.assertEqual(profile["root_metadata_selection"]["actual_current"],
                         binding.pin((ROOT / binding.release.METADATA).read_bytes()))
        self.assertEqual(profile["publication_policy_selection"]["complete_relation_edges"], 9)
        self.assertEqual(profile["publication_policy_selection"]["actual_current_sources"],
                         policy.CURRENT_PINS)
        changed = deepcopy(profile)
        changed["root_metadata_selection"]["actual_current"]["sha256"] = "0" * 64
        with self.assertRaisesRegex(ValueError, "complete current publication policy bridge selection"):
            bridge.retained_reader(lambda name: (ROOT / name).read_bytes(), profile=changed)


if __name__ == "__main__":
    unittest.main()
