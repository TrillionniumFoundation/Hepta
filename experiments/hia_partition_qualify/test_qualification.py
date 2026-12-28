"""Offline receipt checks and counterexamples. No native code runs here."""
import argparse
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
ANALYZE = runpy.run_path(str(HERE / "analyze.py"))
CONFIRM = runpy.run_path(str(HERE / "confirmation.py"))
REVIEW = CONFIRM["REVIEW"]
BACKEND = HERE.parent / "hia_partition_next"
PINS = {
    "summary.json": "2354a4135cea1ae9b872706a584d9e6a3590f303fe850cc1f1e2a5fa2ab078ee",
    "timing.json": "23d84bda3e21b5c96831cb2d40b84a7245d655718bc92d5c5203a78882a2081b",
    "verification.json": "bef5421d0f68f767dec2495659090d3963d6fd147225ec680a22d4bbf78903f9",
    "repeat.json": "69ac1034a4f8fe27a61ff6dce031fbd9ef786302dae59f75420954c85216bc6a",
}


def read(name):
    return json.loads((HERE / name).read_bytes())


class Qualification(unittest.TestCase):
    def test_bound_records(self):
        for name, pin in PINS.items():
            self.assertEqual(sha256((HERE / name).read_bytes()).hexdigest(), pin)
        first = read("verification.json")
        for name, field in (("families.json", "compact_hold_sha256"), ("owners.json", "owners_sha256")):
            self.assertEqual(sha256((HERE / name).read_bytes()).hexdigest(), first[field])
        self.assertEqual(REVIEW["precheck"](read("families.json"), read("owners.json")), first["bytes"])
        second = read("repeat.json")
        CONFIRM["compare"](first, second)
        for attempt in second["prior_cold_attempts"]:
            self.assertEqual(attempt["status"], "FAIL")
            self.assertGreater(attempt["elapsed_ns"], 180 * 10**9)
            self.assertTrue(attempt["checks"]["owned_process_tree_cleanup_confirmed"])
        for item in (first, second):
            self.assertEqual(sum(item["counts"].values()), 681)
            self.assertEqual(item["compared"]["output"]["pairs"], 1206)
            self.assertEqual(item["packed_catalog"]["status"], 155883)
            self.assertLessEqual(item["full"]["cold_elapsed_ns"], 180 * 10**9)

    def test_preserve_failures(self):
        owners = read("owners.json")
        old = read("families.json")
        changed = deepcopy(old)
        changed["status"] = "PASS"
        with self.assertRaisesRegex(ValueError, "compact control"):
            REVIEW["precheck"](changed, owners)
        changed = deepcopy(old)
        next(x["failed"] for x in changed["families"] if x["family"] == "cli" and x["failed"]).pop()
        with self.assertRaisesRegex(ValueError, "compact control"):
            REVIEW["precheck"](changed, owners)
        owners["products"][0]["full"]["admitted"] = True
        with self.assertRaisesRegex(ValueError, "direct refusals"):
            REVIEW["precheck"](old, owners)

    def test_repeat_qualification(self):
        first = read("verification.json")
        for field in ("cases", "compiler", "count", "elapsed"):
            second = read("repeat.json")
            if field == "cases":
                second["compared"]["output"]["inventory_sha256"] = "0" * 64
            if field == "compiler":
                second["full"]["generation_sha256"][1] = "0" * 64
            if field == "count":
                second["full"]["qualification"][1]["checks"] -= 1
            if field == "elapsed":
                second["full"]["cold_elapsed_ns"] = 181 * 10**9
            with self.assertRaises(ValueError):
                CONFIRM["compare"](first, second)

    def test_all_measurements(self):
        timing = read("timing.json")
        owners = read("owners.json")
        for trial in timing["trials"]:
            self.assertEqual(trial["names"], [r["name"] for r in owners["products"]])
            self.assertEqual(trial["images"]["full"]["sha256"], owners["planner_image"])
        summary = ANALYZE["verify"](HERE, BACKEND)
        self.assertEqual(summary, read("summary.json"))
        self.assertEqual(summary["combined"]["invocations"], 17856)

    def test_stream_with_matching_hash(self):
        rows = (HERE / "timing-1.csv").read_bytes().splitlines(keepends=True)
        study = runpy.run_path(str(BACKEND / "study.py"))
        trial = read("timing.json")["trials"][0]
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder) / "timing-1.csv"
            for changed in (rows[:-1], rows + rows[-1:], [rows[0], rows[2], rows[1]] + rows[3:],
                            [rows[0], b"0,50,0,full,-1,0,0,0,0,0,0\n"] + rows[2:]):
                raw = b"".join(changed)
                path.write_bytes(raw)
                trial["stream_sha256"] = sha256(raw).hexdigest()
                with self.assertRaises(ValueError):
                    ANALYZE["process"](trial, path.parent, study)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--backend", type=Path, default=BACKEND)
    BACKEND = parser.parse_args().backend
    unittest.main(argv=[__file__])
