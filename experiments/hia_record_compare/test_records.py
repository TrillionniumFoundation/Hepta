"""Offline negative controls for batch comparison receipts."""
import json
from pathlib import Path
import runpy
import unittest

HERE = Path(__file__).resolve().parent
a = runpy.run_path(str(HERE / "analyze.py"))
raw = (HERE/"samples.csv").read_bytes()
meta = (HERE/"receipt.json").read_bytes()
reference = (HERE.parent/"hia_workspace_frontend/results.json").read_bytes()


class Controls(unittest.TestCase):
    def test_pass(self):
        r = a["audit"]()
        self.assertEqual((r["timed"], r["input_bytes"], r["output_bytes"]), (5112, 20418048, 20427125))

    def test_inputs(self):
        for key, value in (("compiler", ""), ("controls", ""), ("tree", ""), ("source", ""),
                           ("flags", {}), ("files", {}), ("reference", ""), ("blocks", [])):
            with self.subTest(key=key), self.assertRaises(ValueError):
                d = json.loads(meta)
                d[key] = value
                a["check"](d, raw, reference)

    def test_inventory(self):
        for key in (0, 2, 3, 4, 5, 6, 7):
            with self.subTest(key=key), self.assertRaises(ValueError):
                d = json.loads(meta)
                d["inventory"][0][key] = "" if key in (0, 4, 5, 6) else 0 if key == 3 else 1
                a["check"](d, raw, reference)

    def test_rehashed_bad_schedule(self):
        rows = raw.splitlines(keepends=True)
        for change in (rows[:-1], rows + rows[-1:], rows[:2]+rows[1:2]+rows[3:],
                       rows[:1]+rows[2:3]+rows[1:2]+rows[3:]):
            payload = b"".join(change)
            d = json.loads(meta)
            d["samples"] = a["sha"](payload)
            with self.assertRaises(ValueError):
                a["check"](d, payload, reference)


if __name__ == "__main__":
    unittest.main()
