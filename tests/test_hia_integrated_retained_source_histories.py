"""Independent source histories meet without changing original control inputs."""
from pathlib import Path
import json
import unittest

from tools import hia_native_mainline_audit_source_history as mainline
from tools import hia_native_final_proof_consumer_prepare as consumer
from tools import hia_ndu_constructor_successor as constructor
from tools import qualify_hia_native_final_retained_controls as selected

ROOT = Path(__file__).resolve().parents[1]


class IntegratedRetainedSourceHistoryTests(unittest.TestCase):
    def test_both_original_domains_keep_physical_current_inputs(self):
        for kind, old_count in (("bridge-source", 21), ("generation-predecessor", 22)):
            with self.subTest(kind=kind):
                capture = selected.original.PhysicalInputs(ROOT)
                before = capture.read(selected.current.current.AUTHORITY)
                old, old_archive, old_verify = selected.current_historical_buffers(kind, capture)
                actual, archive, verify = selected.integrated_historical_buffers(kind, capture)
                self.assertEqual(len(old), old_count)
                self.assertEqual(len(actual), old_count + 15)
                self.assertEqual({name: actual[name] for name in old}, old)
                ndu_paths = {constructor.RANK, constructor.GRAPH, constructor.PACKAGE_POLICY, *constructor.HOST_SOURCES}
                self.assertEqual(set(actual) - set(old), set(mainline.PATHS) | set(consumer.DEPOT_PATHS) | ndu_paths)
                self.assertEqual(old_archive, archive)
                self.assertEqual(len(archive), 58)
                self.assertEqual(len(json.loads(before)["paths"]), 1878)
                for name in (*mainline.PATHS, *consumer.DEPOT_PATHS, *sorted(ndu_paths)):
                    raw = (ROOT / name).read_bytes()
                    self.assertEqual(capture.read(name), raw)
                    self.assertEqual(capture.rows[name][:2], (len(raw), selected.original.sha256(raw).hexdigest()))
                    self.assertNotEqual(actual[name], raw)
                self.assertEqual(capture.read(selected.current.current.AUTHORITY), before)
                old_verify()
                verify()
                capture.verify()


if __name__ == "__main__":
    unittest.main()
