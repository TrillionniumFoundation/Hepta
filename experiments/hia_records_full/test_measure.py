"""Offline checks for independently rebuilt function record executables and all timings."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest


HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE / "analyze.py"))
PINS = {
    "report.json": "02a588fee33e8222607bb8750a46e04b91d9b9a3bd859562a60833c2f165f841",
    "bulk/report.json": "a4e9f27b71893c0a2fa93e6b141ac90590e72338c443eef9ac2209d5f5663916",
    "summary.json": "c3e0641d816a656c438414014f0d81678c63dc21dae60e2c15c10b17b16cd0fe",
}


class Comparison(unittest.TestCase):
    def test_offline(self):
        for name, expected in PINS.items():
            self.assertEqual(sha256((HERE / name).read_bytes()).hexdigest(), expected)
        actual = A["summarize"](HERE, HERE / "bulk")
        self.assertEqual(actual, json.loads((HERE / "summary.json").read_bytes()))
        self.assertEqual(actual["original"]["pooled"]["invocations"], 13632)
        self.assertEqual(actual["bulk"]["pooled"]["invocations"], 20448)
        self.assertEqual(actual["bulk"]["pooled"]["passes"], 48)

    def test_qualification(self):
        r = json.loads((HERE / "bulk/report.json").read_bytes())
        for key in ("constraints", "batch", "controls", "executable", "inventory", "affinity", "generation"):
            with self.subTest(key=key):
                t = deepcopy(r)
                if key == "constraints":
                    t["flags"]["cpp"].remove("-O3")
                if key == "batch":
                    t["batch"] = t["bulk"]
                if key == "controls":
                    t["controls"] = "f" * 64
                if key == "executable":
                    t["binaries"]["full_bulk"]["sha256"] = t["binaries"]["bulk"]["sha256"]
                if key == "inventory":
                    t["inventory"][-1] = t["inventory"][0]
                if key == "affinity":
                    t["blocks"][0]["logical_cpus"] = [3, 6]
                if key == "generation":
                    t["generations"][-1]["bytes"] += 8
                with self.assertRaises(ValueError):
                    A["verify"](t, True)

    def test_stream_counterexamples_with_recomputed_hashes(self):
        with TemporaryDirectory() as tmp:
            dest = Path(tmp) / "block-0.csv"
            for folder, runner in ((HERE, A["M"]), (HERE / "bulk", A["B"])):
                rows = (folder / dest.name).read_bytes().splitlines(keepends=True)
                entry = json.loads((folder / "report.json").read_bytes())["blocks"][0]
                changed = rows[1].split(b",")
                changed[5] = b"-1"
                for bad in (rows[:-1], rows + rows[-1:], rows[:1] + rows[2:3] + rows[1:2] + rows[3:],
                            rows[:1] + [b",".join(changed)] + rows[2:]):
                    data = b"".join(bad)
                    entry["sha256"] = sha256(data).hexdigest()
                    dest.write_bytes(data)
                    with self.assertRaises(ValueError):
                        A["rows"](dest.parent, entry, runner)


if __name__ == "__main__":
    unittest.main()
