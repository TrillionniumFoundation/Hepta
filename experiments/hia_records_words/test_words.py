"""Offline regressions for the fixed Core and all four process streams."""
import argparse
from copy import deepcopy
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest


HERE = Path(__file__).resolve().parent
F = runpy.run_path(str(HERE / "fixed.py"))
A = F["A"]
read, W = A["read"], A["W"]
FULL = HERE.parent / "hia_records_full"
BORROW = HERE.parent / "hia_records_borrow"


class Records(unittest.TestCase):
    def test_all_samples(self):
        computed = A["summarize"](HERE, FULL, BORROW)
        expected = read(HERE / "summary.json", "c52da2aa5b01aab28a42a07d27c30eff580da7ca68f8b31bca569262011cde5f")
        self.assertEqual(computed, expected)
        self.assertEqual(computed["pooled"]["invocations"], 20448)
        prior = read(BORROW / "report.json", A["PRIOR"])
        trial = read(HERE / "report.json")
        for name in prior["binaries"]:
            self.assertEqual(trial["binaries"][name], prior["binaries"][name])
        self.assertEqual(prior["versions"], trial["versions"])

    def test_direct_and_cold(self):
        cold = read(BORROW / "repeat.json", "2e8d170cbe02a7870f496de0160f180eda0d56329de90ea7783d2ea3c7bff4f5")
        direct = read(HERE / "direct.json", "460b5e15bbca8912e2758145e626458364325caed50bbbaaee0691f69e7c49a2")
        report = read(HERE / "report.json")
        F["check"](direct, cold, report)
        for key in ("checks", "modified", "compiled", "candidate_cli"):
            t = deepcopy(direct)
            if key == "checks":
                t[key] -= 1
            if key in ("modified", "compiled"):
                t[key][1] = "0" * 64
            if key == "candidate_cli":
                t[key] = report["seed"]
            with self.assertRaises(ValueError):
                F["check"](t, cold, report)

    def test_trial(self):
        prior = read(BORROW / "report.json")
        doc = read(HERE / "report.json")
        for key in ("controls", "batch", "words", "binary", "static", "CPU"):
            t = deepcopy(doc)
            if key in ("controls", "batch", "words"):
                t[key] = "0" * 64
            if key == "binary":
                t["binaries"]["borrow_words"] = t["binaries"]["stock_words"]
            if key == "static":
                t["binaries"]["rust"]["static_exec"] = False
            if key == "CPU":
                t["blocks"][0]["logical_cpus"] = [3, 6]
            with self.assertRaises(ValueError):
                A["bindings"](t, prior)

    def test_reordered_samples_with_recomputed_hashes(self):
        b = W["base"](BORROW)["base"](FULL)
        a = runpy.run_path(str(FULL / "analyze.py"))
        trial = read(HERE / "report.json")["blocks"][0]
        runner = {"TOOLS": W["TOOLS"], "schedule": lambda i: W["schedule"](b, i)}
        rows = (HERE / "block-0.csv").read_bytes().splitlines(keepends=True)
        with TemporaryDirectory() as tmp:
            for bad in (rows[:-1], rows + rows[-1:], [rows[0], rows[2], rows[1]] + rows[3:]):
                raw = b"".join(bad)
                (Path(tmp) / "block-0.csv").write_bytes(raw)
                trial["sha256"] = F["digest"](raw)
                with self.assertRaises(ValueError):
                    a["rows"](Path(tmp), trial, runner)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--full", type=Path, default=FULL)
    p.add_argument("--borrow", type=Path, default=BORROW)
    args = p.parse_args()
    FULL, BORROW = args.full, args.borrow
    unittest.main(argv=[__file__])
