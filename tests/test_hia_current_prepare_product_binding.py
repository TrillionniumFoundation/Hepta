"""Complete current prepare production edges and unchanged historical guards."""
from pathlib import Path
import unittest

from tools import hia_prepare_compiler_release_successor as products
from tools import hia_current_prepare_product_binding as binding
from tools.hia_native_toolchain_binding import parse_graph, encode_graph

ROOT = Path(__file__).resolve().parents[1]


class CurrentPrepareProductBindingTests(unittest.TestCase):
    def test_complete_six_actual_endpoints_and_all_construction_inputs(self):
        old, report = products.predecessors()
        self.assertEqual(set(old), set(products.NATIVE_PATHS))
        self.assertEqual(len(old), 6)
        self.assertEqual(len(report["native_calls"]), 156)
        actual = {name: (ROOT / name).read_bytes() for name in products.NATIVE_PATHS}
        self.assertEqual(products.generated(), {name: actual[name] for name in (products.METADATA, products.GRAPH)})
        for name in products.admission.NATIVE_PATHS:
            self.assertEqual(products.admission.TRANSFORMS[name](old[name]), actual[name])
        self.assertEqual(products.transform_graph(old[products.GRAPH], report, actual[products.METADATA]),
                         actual[products.GRAPH])
        self.assertEqual(products.metadata_predecessor(actual[products.METADATA], report), old[products.METADATA])

    def test_unrelated_graph_payload_change_cannot_be_hidden_by_identity_edits(self):
        record = products.construction()
        metadata = (ROOT / products.METADATA).read_bytes()
        raw = (ROOT / products.GRAPH).read_bytes()
        publications, nodes = parse_graph(raw)
        changed = {row["node"] for row in products.literal_changes(record, metadata)}
        index = next(i for i, row in enumerate(nodes) if row[0] == 12 and row[3] and i not in changed)
        altered = list(nodes)
        op, handle, args, payload = altered[index]
        altered[index] = op, handle, args, bytes([payload[0] ^ 1]) + payload[1:]
        with self.assertRaisesRegex(ValueError, "inverse/replay"):
            products.transform_graph(encode_graph(publications, altered), record, metadata, inverse=True)

    def test_complete_metadata_and_native_receipt_tampering_is_rejected(self):
        actual = (ROOT / products.METADATA).read_bytes()
        value = products.json.loads(actual)
        value["whole_native_release_qualified"] = True
        with self.assertRaisesRegex(ValueError, "metadata inverse/replay"):
            products.metadata_predecessor(products.canonical(value), products.construction())
        packed = (ROOT / products.REPORT).read_bytes()
        altered = packed[:-1] + bytes([packed[-1] ^ 1])
        with self.assertRaisesRegex(ValueError, "compressed construction evidence"):
            products.construction(lambda name: altered if name == products.REPORT else (ROOT / name).read_bytes())

    def test_recorded_other_source_drift_fails_the_complete_capture_domain(self):
        record = products.construction()
        names = [name.removeprefix(products.RECORDED_SOURCE) for name in record["input_captures"]
                 if name.startswith(products.RECORDED_SOURCE)]
        name = next(name for name in names if name not in products.SOURCES)
        altered = (ROOT / name).read_bytes() + b"\n"
        with self.assertRaisesRegex(ValueError, "complete construction input differs"):
            products.predecessors(lambda path: altered if path == name else (ROOT / path).read_bytes())

    def test_physical_capture_cannot_be_replaced_with_a_comparison_buffer(self):
        metadata = (ROOT / products.METADATA).read_bytes()
        old = products.metadata_predecessor(metadata, products.construction())
        with self.assertRaisesRegex(ValueError, "actual complete bytes"):
            binding.CurrentPrepareProductInputs(ROOT,
                lambda name: old if name == products.METADATA else (ROOT / name).read_bytes())

    def test_final_physical_replays_bind_all_current_sources_without_normalization(self):
        physical = binding.physical_evidence
        record = physical.checked_record()
        captures = {name.removeprefix(physical.RECORDED_SOURCE): row
                    for name, row in record["input_captures"].items()
                    if name.startswith(physical.RECORDED_SOURCE)}
        self.assertEqual(len(captures), 162)
        self.assertEqual(len(record["native_calls"]), 104)
        for name, row in captures.items():
            self.assertEqual(products.pin((ROOT / name).read_bytes()),
                             {"bytes": row["bytes"], "sha256": row["sha256"]})
        for stage in ("generation_prepare", "generation_sidecar"):
            rows = record["strict_replays"][stage]
            self.assertEqual(len(rows), 2)
            self.assertEqual(rows[0], rows[1])

    def test_final_physical_evidence_cannot_be_changed(self):
        physical = binding.physical_evidence
        raw = (ROOT / physical.REPORT).read_bytes()
        altered = raw[:-1] + bytes([raw[-1] ^ 1])
        with self.assertRaisesRegex(ValueError, "complete physical compressed evidence"):
            physical.checked_record(lambda name: altered if name == physical.REPORT else (ROOT / name).read_bytes())

    def test_actual_current_reader_preserves_all_33_buffers_and_37_relations(self):
        from tools import hia_native_final_proof_consumer_prepare as outer
        reader = binding.make_reader(outer, base=outer.CurrentSidecarReader)(ROOT)
        expected = set(outer.SIDECAR_CURRENT_PATHS) | set(products.NATIVE_PATHS)
        self.assertEqual(len(expected), 33)
        self.assertEqual(set(reader.current_files), expected)
        self.assertEqual(set(reader.previous_files), expected)
        for name in expected:
            self.assertEqual(reader.current_files[name], (ROOT / name).read_bytes())
            self.assertEqual(reader.physical.rows[name][0], reader.current_files[name])
            self.assertEqual(reader.read(name), reader.previous_files[name])
        self.assertTrue(binding.checked_preimages(reader.current_files, reader.previous_files,
            reader.take, base_paths=outer.SIDECAR_CURRENT_PATHS, base_check=outer.checked_sidecar_preimages))
        old_graph = reader.previous_files[products.GRAPH]
        self.assertEqual(reader.forward_graph("generation_prepare", old_graph), reader.current_files[products.GRAPH])
        record = reader.prepare_compiler_record()
        self.assertEqual(record["complete_relation_edges"], 37)
        self.assertEqual(record["complete_unique_paths"], 33)
        self.assertEqual(record["complete_source_edges"], 6)
        self.assertTrue(record["composed_generation_library_binding_verified"])
        self.assertEqual(record["complete_physical_graph_construction"]["native_calls"], 104)
        self.assertEqual(record["complete_physical_graph_construction"]["complete_actual_source_captures"], 162)
        self.assertFalse(record["whole_cold_qualified"])
        self.assertFalse(record["whole_native_delivery_qualified"])
        reader.verify()


if __name__ == "__main__":
    unittest.main()
