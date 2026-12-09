"""Exact lineage and rejection controls; no native qualification is inferred."""
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import json
import sys
import unittest

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import hia_borrowed_u64_cold_profile as cold
from tools import hia_borrowed_u64_release_binding as binding
from tools import hia_borrowed_u64_prepare as prepare
from tools import hia_native_toolchain_binding as graph


class BorrowedU64BindingTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.profile = binding.load_profile(ROOT)

    def test_all_fourteen_complete_graphs_recover_current_retained_lineage(self):
        self.assertEqual(set(self.profile["graphs"]), set(graph.STAGES))
        self.assertEqual(len(self.profile["builder_stages"]), 12)
        for stage in graph.STAGES:
            raw = (ROOT / graph.BOOT / ("release_stage_" + stage + ".hiastd")).read_bytes()
            old = binding.reverse(raw, stage, profile=self.profile)
            self.assertEqual(binding.pin(old), self.profile["graphs"][stage]["previous"])
            current, edits = binding.forward(old, stage, profile=self.profile)
            self.assertEqual(current, raw)
            self.assertEqual(edits, self.profile["graphs"][stage]["edits"])
            self.assertEqual(binding.bind_graph(raw, stage, profile=self.profile), raw)

    def test_complete_graph_truncation_addition_and_unknown_stage_refuse(self):
        for stage in graph.STAGES:
            raw = (ROOT / graph.BOOT / ("release_stage_" + stage + ".hiastd")).read_bytes()
            for changed in (raw[:-1], raw + b"\0", b"BADMAGIC" + raw[8:]):
                with self.assertRaises(ValueError):
                    binding.bind_graph(changed, stage, profile=self.profile)
        with self.assertRaises(ValueError):
            binding.bind_graph(raw, "unregistered", profile=self.profile)

    def _old(self):
        stage = "value_extension"
        raw = (ROOT / graph.BOOT / ("release_stage_" + stage + ".hiastd")).read_bytes()
        old = binding.reverse(raw, stage, profile=self.profile)
        published, nodes = graph.parse_graph(old)
        return stage, published, nodes

    def test_builder_comparison_cannot_gain_an_extra_consumer(self):
        stage, published, nodes = self._old()
        edit = self.profile["graphs"][stage]["edits"]["source_builder"][0]
        nodes.append(nodes[edit["comparison_node"]])
        changed = graph.encode_graph(published, nodes)
        with self.assertRaises(ValueError):
            binding.forward(changed, stage, profile=self.profile)

    def test_kit_literal_cannot_be_used_as_program_data(self):
        stage, published, nodes = self._old()
        edit = next(row for row in self.profile["graphs"][stage]["edits"]["toolchain"]
                    if row["operation"] == 12)
        handle = max(row[1] for row in nodes) + 1
        nodes.append((16, handle, (edit["handle"],), b""))
        with self.assertRaises(ValueError):
            binding.forward(graph.encode_graph(published, nodes), stage, profile=self.profile)

    def test_kit_slice_cannot_select_different_bytes(self):
        stage, published, nodes = self._old()
        edit = next(row for row in self.profile["graphs"][stage]["edits"]["toolchain"]
                    if row["operation"] == 15)
        index = edit["node"]
        op, handle, args, payload = nodes[index]
        nodes[index] = op, handle, (args[0], args[1] + 1, args[2]), payload
        with self.assertRaises(ValueError):
            binding.forward(graph.encode_graph(published, nodes), stage, profile=self.profile)

    def test_metadata_inverse_keeps_original_budgets_claims_and_all_sixty_phases(self):
        raw = (ROOT / cold.METADATA).read_bytes()
        old = cold.metadata_predecessor(raw)
        self.assertEqual(cold.pin(old), cold.PREVIOUS_METADATA)
        current = json.loads(raw)
        variants = []
        altered = deepcopy(current)
        altered["native_cold_qualification"]["qualification_wall_limit_seconds"] = 181
        variants.append(altered)
        altered = deepcopy(current)
        altered["native_cold_qualification"]["cleanup_wall_limit_seconds"] = 4
        variants.append(altered)
        altered = deepcopy(current)
        altered["claims"]["whole_HIA_language_self_hosted"] = True
        variants.append(altered)
        altered = deepcopy(current)
        altered["native_cold_qualification"]["phase_plan_catalog"].pop()
        variants.append(altered)
        for document in variants:
            with self.assertRaises(ValueError):
                cold.metadata_predecessor((json.dumps(document, indent=2, sort_keys=True) + "\n").encode())
        with self.assertRaises(ValueError):
            cold.metadata_predecessor(old)

    def test_reference_core_changes_only_the_real_block_count_assertion(self):
        raw = (ROOT / cold.CORE_PLAN).read_bytes()
        old = cold.plan_predecessor(raw)
        self.assertEqual(cold.pin(old), cold.PREVIOUS_PLAN)
        self.assertEqual(len(raw), len(old))
        self.assertEqual(sum(a != b for a, b in zip(raw, old)), 1)
        for changed in (old, raw[:-1], raw + b"\0", raw[:40] + bytes([raw[40] ^ 1]) + raw[41:]):
            with self.assertRaises(ValueError):
                cold.plan_predecessor(changed)

    def test_complete_preparation_body_inverse_is_required(self):
        raw = (ROOT / "tools/hia_native_cold_prepare.py").read_bytes()
        selected = prepare.select_main(raw)
        self.assertTrue(selected.body)
        with self.assertRaises(ValueError):
            prepare.select_main(raw.replace(b'"cleanup_wall_limit_seconds": 3', b'"cleanup_wall_limit_seconds": 4'))
        with self.assertRaises(ValueError):
            prepare.select_main(raw + b"\n")


    def test_explicit_source_authority_recovers_all_original_service_bytes(self):
        physical = (ROOT / cold.service.AUTHORITY).read_bytes()
        current = cold.compose_source_authority(physical)
        previous = cold.source_authority_predecessor(current)
        self.assertEqual(cold.pin(previous), cold.service.AUTHORITY_PIN)
        self.assertEqual(cold.service.compose_authority(previous), previous)
        self.assertEqual(cold.compose_source_authority(previous), current)
        self.assertEqual(cold.compose_source_authority(current), current)
        before, after = json.loads(previous), json.loads(current)
        self.assertEqual(len(before["paths"]), 1911)
        self.assertEqual(len(after["paths"]), 1912)
        self.assertEqual(set(after["paths"]) - set(before["paths"]), {cold.EXPLICIT_SOURCE_INPUT})
        self.assertEqual(set(before["paths"]) - set(after["paths"]), set())
        self.assertEqual(cold.compose_source_authority(cold.service.inverse_authority(previous)), current)

    def test_explicit_source_authority_rejects_any_other_complete_domain(self):
        current = cold.compose_source_authority((ROOT / cold.service.AUTHORITY).read_bytes())
        previous = cold.source_authority_predecessor(current)
        changed = [current[:-1], current + b"\n", previous[:-1], previous + b"\n"]
        for raw in (previous, current):
            document = json.loads(raw)
            for field, value in (("schema", True), ("extra", []),
                                 ("paths", document["paths"][1:]),
                                 ("paths", sorted([*document["paths"], "tools/undeclared.py"])),
                                 ("paths", [*document["paths"], document["paths"][-1]])):
                altered = deepcopy(document)
                altered[field] = value
                changed.append(cold.service.encoded(altered))
        for raw in changed:
            with self.subTest(bytes=len(raw)):
                with self.assertRaises(ValueError):
                    cold.compose_source_authority(raw)
                with self.assertRaises(ValueError):
                    cold.source_authority_predecessor(raw)
        for raw in (bytearray(current), memoryview(current), None):
            with self.assertRaises(ValueError):
                cold.compose_source_authority(raw)

    def test_original_service_authority_reader_still_refuses_new_domain(self):
        current = cold.compose_source_authority((ROOT / cold.service.AUTHORITY).read_bytes())
        with self.assertRaises(ValueError):
            cold.service.inverse_authority(current)
        with self.assertRaises(ValueError):
            cold.service.compose_authority(current)



if __name__ == "__main__":
    unittest.main()
