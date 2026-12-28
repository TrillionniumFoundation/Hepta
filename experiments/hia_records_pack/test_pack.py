"""Offline checks for record packers, compiler identity and balanced per-batch order."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest


HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE / "analyze_pack.py"))
C = A["C"]
P = A["P"]
PRIOR = HERE.parent / "hia_records_words"


def read(name):
    return json.loads((HERE / name).read_bytes())


class Pack(unittest.TestCase):
    def test_all_samples(self):
        A["pin"](HERE / "validation.json", "d99be2af4b1012a987822d9a3f7d83c999e8d58a9c4f48f0caad3f81add0e99a")
        A["pin"](HERE / "summary.json", "ccb41e14e4d5722fe659a08ef59248f7d2959a8d25837f156266e7e828b0da3d")
        summary = A["analyze"](HERE, PRIOR, HERE / "validation.json")
        self.assertEqual(summary, read("summary.json"))
        self.assertEqual(summary["pooled"]["invocations"], 46008)
        self.assertEqual(summary["pooled"]["passes"], 72)
        trial = read("report.json")
        prior = json.loads((PRIOR / "report.json").read_bytes())
        for key in ("rust", "cpp", "borrow_words"):
            self.assertEqual(trial["binaries"][key], prior["binaries"][key])
        self.assertEqual(trial["versions"], prior["versions"])

    def test_strict_mutation_is_unique(self):
        validation = read("validation.json")
        for name in ("single", "literal"):
            raw = (HERE / (name + ".hepta")).read_bytes()
            changed = C["strict"](name, raw)
            self.assertEqual(A["digest"](changed), validation["images"][name]["specialized"]["source"])
            self.assertEqual(sum(x != y for x, y in zip(raw.splitlines(), changed.splitlines(), strict=True)), 1)
            for data in (changed, raw + b"\n", raw[:-1]):
                with self.assertRaises(ValueError):
                    C["strict"](name, data)

    def test_controls(self):
        trial = read("report.json")
        for key in ("vm", "transcript", "frames", "compiler", "strict"):
            v = read("validation.json")
            if key == "vm":
                v["vm"]["scatter"] -= 1
            if key == "transcript":
                v[key] = "0" * 64
            if key == "frames":
                v[key] -= 1
            if key == "compiler":
                v[key] = v["candidate"]
            if key == "strict":
                v["images"]["literal"]["specialized"] = v["images"]["literal"]["normal"]
            with self.assertRaises(ValueError):
                A["validate"](v, trial, A["REPORT"])

    def test_bindings(self):
        prior = json.loads((PRIOR / "report.json").read_bytes())
        original = read("report.json")
        for key in ("extra", "rounds", "inventory", "image", "affinity", "order"):
            t = deepcopy(original)
            if key == "extra":
                t[key]["rejected"] = 0
            if key == "rounds":
                t[key] -= 1
            if key == "inventory":
                t[key][55] = t[key][61]
            if key == "image":
                t["binaries"]["literal"] = t["binaries"]["slim"]
            if key == "affinity":
                t["blocks"][0]["logical_cpus"] = [3, 6]
            if key == "order":
                t["blocks"][1]["start"] = t["blocks"][0]["start"]
            with self.assertRaises(ValueError):
                A["bindings"](t, prior)

    def test_damaged_stream_with_matching_hash(self):
        info = read("report.json")["blocks"][0]
        records = (HERE / "block-0.csv").read_bytes().splitlines(keepends=True)
        changed = records[1].split(b",")
        changed[5] = b"-1"
        with TemporaryDirectory() as tmp:
            for rows in (records[:-1], records + records[-1:], [records[0], records[2], records[1]] + records[3:],
                         [records[0], b",".join(changed)] + records[2:]):
                raw = b"".join(rows)
                info["sha256"] = A["digest"](raw)
                (Path(tmp) / "block-0.csv").write_bytes(raw)
                with self.assertRaises(ValueError):
                    A["samples"](Path(tmp), info)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--prior", type=Path, default=PRIOR)
    PRIOR = p.parse_args().prior
    unittest.main(argv=[__file__])
