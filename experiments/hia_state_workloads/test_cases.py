"""Offline mutation checks for the workload receipts and JSON token oracle."""
import copy
import json
from pathlib import Path
import sys
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import audit
from cases import markers


class WorkloadTests(unittest.TestCase):
    def test_escaped_boundaries(self):
        document = b'["' + bytes((92, 34, 44, 58, 92, 92)) + b'"]'
        json.loads(document)
        output, states = markers(document, 1)
        self.assertEqual(output, bytes((91, 1, 0, 0, 0, 0, 0, 0, 2, 93)))
        self.assertEqual(states, [0, 1, 2, 1, 1, 1, 2, 1, 0, 0])
        for stride in range(1, len(document)+1):
            observed, carries = markers(document, stride)
            self.assertEqual(output, observed)
            self.assertEqual(carries, [states[min(i+stride, len(document))-1]
                                       for i in range(0, len(document), stride)])

    def test_audit_rejects_incomplete_or_changed_runs(self):
        base = json.loads(Path(__file__).with_name("results.json").read_bytes())
        audit(base)
        changes = [
            lambda row: row["runs"].pop(),
            lambda row: row["runs"][0][3].__setitem__(-1, 0),
            lambda row: row["runs"][1].__setitem__(3, {"failure": "timeout"}),
            lambda row: row["runs"][2][3].__setitem__(4, 0),
            lambda row: row["negative_controls"].pop(),
            lambda row: row["build"]["direct"]["claims"].update(fallback_used=True),
            lambda row: row["datasets"]["json_marks"].update(boundary_states={"0": 3039}),
            lambda row: row["datasets"]["histogram"]["totals"].__setitem__(255, 0),
        ]
        for change in changes:
            with self.assertRaises(ValueError):
                data = copy.deepcopy(base)
                change(data)
                audit(data)


if __name__ == "__main__":
    unittest.main()
