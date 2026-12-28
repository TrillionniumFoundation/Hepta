"""Counterexamples for the published descriptor-reuse trial. All checks run offline."""
import argparse
from copy import deepcopy
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest


HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE / "analyze_borrow.py"))
REPEAT = runpy.run_path(str(HERE / "repeat.py"))
read, digest = (A[k] for k in ("read", "digest"))
FULL = HERE.parent / "hia_records_full"
PRIOR = HERE.parent / "hia_partition_qualify"
OWNERS = "bbae67d8995a5e9425f2bae3d8abea3cd31ac999f556d696f7bcce256c941790"
PREVIOUS = "2d2b989a5b9065d30d013bb261a15ca616ed40d7d0f5a78adda0870f4c3cab6e"
SECOND = "2e8d170cbe02a7870f496de0160f180eda0d56329de90ea7783d2ea3c7bff4f5"


class Borrow(unittest.TestCase):
    def test_replay(self):
        result = A["analyze"](HERE, FULL)
        q = read(HERE / "qualification.json", A["VERIFY"])
        A["qualification"](q)
        owners = read(HERE / "owners.json", OWNERS)
        previous = read(PRIOR / "owners.json", PREVIOUS)
        result["owner_bytes"] = A["owner_summary"](owners, q, previous)
        self.assertEqual(result["pooled"]["invocations"], 20448)
        self.assertEqual(result["pooled"]["passes"], 48)
        self.assertEqual(result, read(HERE / "summary.json",
                                      "0efd984872d59fb771a02365dd53e197ac0dec0b606aeae41aa6f02010806037"))
        baseline = read(PRIOR / "repeat.json", "69ac1034a4f8fe27a61ff6dce031fbd9ef786302dae59f75420954c85216bc6a")
        self.assertEqual(baseline["compared"], q["compared"])
        self.assertEqual(baseline["counts"], q["counts"])

    def test_repeat(self):
        first = read(HERE / "qualification.json", A["VERIFY"])
        second = read(HERE / "repeat.json", SECOND)
        REPEAT["check"](first, second)
        for field in ("sources", "compiler", "controller"):
            x = deepcopy(second)
            if field == "sources":
                x["cold"]["sources"] = first["cold"]["sources"]
            if field == "compiler":
                x["cold"]["modified_generations"][0] = x["cold"]["generations"][0]
            if field == "controller":
                x["compared"]["output"]["inventory_sha256"] = "0" * 64
            with self.assertRaises(ValueError):
                REPEAT["check"](first, x)

    def test_qualification(self):
        q = read(HERE / "qualification.json")
        for field in ("generation", "ctrl", "limit", "omission"):
            x = deepcopy(q)
            if field == "generation":
                x["cold"]["generations"][-1] = x["cold"]["modified_generations"][-1]
            if field == "ctrl":
                x["candidate"]["pending"].clear()
            if field == "limit":
                x["cold"]["elapsed_ns"] = 181 * 10**9
            if field == "omission":
                x["cold"]["selected"].pop()
            with self.assertRaises(ValueError):
                A["qualification"](x)
        owners = read(HERE / "owners.json")
        owners["products"][0]["candidate"]["admitted"] = True
        with self.assertRaises(ValueError):
            A["owner_summary"](owners, q, read(PRIOR / "owners.json"))

    def test_image_and_order(self):
        r = read(HERE / "report.json")
        reference = read(FULL / "bulk/report.json")
        for field in ("compiler", "program", "treatment", "swap"):
            x = deepcopy(r)
            if field == "compiler":
                x["new_generations"][-1] = x["generations"][-1]
            if field == "program":
                x["binaries"]["borrow_bulk"] = x["binaries"]["full_bulk"]
            if field == "treatment":
                x["blocks"][1]["logical_cpus"] = x["blocks"][0]["logical_cpus"]
            if field == "swap":
                x["swap_per_compiler"]["refused"] = 0
            with self.assertRaises(ValueError):
                A["bindings"](x, reference)

    def test_altered_stream_with_matching_hash(self):
        runner = A["R"]
        b = runner["base"](FULL)
        checks = runpy.run_path(str(FULL / "analyze.py"))
        order = {"TOOLS": runner["TOOLS"], "schedule": lambda i: runner["schedule"](b, i)}
        entry = read(HERE / "report.json")["blocks"][0]
        rows = (HERE / "block-0.csv").read_bytes().splitlines(keepends=True)
        with TemporaryDirectory() as tmp:
            path = Path(tmp) / "block-0.csv"
            for bad in (rows[:-1], rows + rows[-1:], [rows[0], rows[2], rows[1]] + rows[3:]):
                raw = b"".join(bad)
                entry["sha256"] = digest(raw)
                path.write_bytes(raw)
                with self.assertRaises(ValueError):
                    checks["rows"](path.parent, entry, order)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--full", type=Path, default=FULL)
    parser.add_argument("--prior", type=Path, default=PRIOR)
    args = parser.parse_args()
    FULL, PRIOR = args.full, args.prior
    unittest.main(argv=[__file__])
