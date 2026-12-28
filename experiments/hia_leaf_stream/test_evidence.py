"""The offline verifier must reject each individual mutation."""
import copy
import json
from pathlib import Path
import runpy
import unittest


class EvidenceTests(unittest.TestCase):
    def test_reject_tampered_observations(self):
        root = Path(__file__).resolve().parents[1]
        verify = runpy.run_path(str(root / "hia_leaf_stream/audit.py"))["verify"]
        live, prior, base = (json.loads((root / name / "results.json").read_bytes()) for name in
                             ("hia_leaf_stream", "hia_leaf_opt", "hia_state_workloads"))
        verify(live, prior, base)
        for path, wrong in (
                (("samples", 0, 3, -1), 1),
                (("samples", 25, 3, 0), 0),
                (("images", "tables", "functions", "json_marks", "tables", 0, "sha256"), "changed"),
                (("negative_controls", 3, 3), 0),
                (("datasets", "ci_record", "chunks"), 6472),
                (("artifacts", "rust.so"), "changed"),
                (("rounds", 0, 0), "unknown")):
            data = copy.deepcopy(live)
            item = data
            for key in path[:-1]:
                item = item[key]
            item[path[-1]] = wrong
            with self.assertRaises(ValueError):
                verify(data, prior, base)


if __name__ == "__main__":
    unittest.main()
