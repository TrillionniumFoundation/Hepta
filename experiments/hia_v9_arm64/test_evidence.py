"""Counterexamples for the archived native and transport observations."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import unittest

HERE = Path(__file__).resolve().parent
verify = runpy.run_path(str(HERE / "audit.py"))["verify"]


class EvidenceTests(unittest.TestCase):
    def test_tampering(self):
        original = json.loads((HERE / "results.json").read_bytes())
        ref = json.loads((HERE.parent / "hia_native_partition/records.json").read_bytes())
        self.assertEqual(len(verify(original, ref)), 2)
        for path, change in (
                (("observations", "cleanup_confirmed"), False),
                (("observations", "trap_exits", 4), 0),
                (("observations", "runs", 0, "loaded_after_sha256"), "different"),
                (("observations", "runs", 1, "rows", 0, "output_sha256"), "different"),
                (("observations", "runs", 0, "rows", 2, "input_bytes"), 2),
                (("observations", "runs", 0, "rows", -1, "return_u64"), 0),
                (("observations", "runs", 0, "rows", 4, "elapsed_ns"), 0),
                (("build", "images", "planner", "calls", 0, "addend"), 4),
                (("build", "images", "word", "symbols", 0, "size"), 1),
                (("build", "commands", 0, -1), "planner.o")):
            copy = deepcopy(original)
            cursor = copy
            for key in path[:-1]:
                cursor = cursor[key]
            cursor[path[-1]] = change
            with self.assertRaises(ValueError):
                verify(copy, ref)


if __name__ == "__main__":
    unittest.main()
