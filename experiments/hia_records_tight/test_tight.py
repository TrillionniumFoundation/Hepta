"""Replay the public samples and exercise negative controls without invoking a Worker."""
import copy
import json
import os
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest


HERE = Path(__file__).resolve().parent
PRIOR = Path(os.environ.get("HIA_PACK_STUDY", HERE.parent / "hia_records_pack"))
A = runpy.run_path(str(HERE / "analyze_tight.py"))
Q = runpy.run_path(str(HERE / "qualify.py"))
P = A["P"]
PIN = {
    "report": "4b8f0c1766f1582c79b9a5f7a97fd12334277eeb4b23400bca6ea5970eb74061",
    "qualification": "01f4f4ec1bd3083b059e1e893283e0f525cb77dac45fdc0d44e16e3faab5d81b",
    "validation": "2bc53940a3e0b49dd7db38e495aa22195f24dbc7ac6caab31ccdee0afe5b0fba",
    "repeat": "ca0c091e2ecaf888b3518fbab4a6ff269beeb93146d5dc81d4baf2d2d2fc5ac0",
    "summary": "4eada8f623367bcf6cb8ce5f17c1c90d060f596e4888c7482465dfd8b095fadb",
}


def load(name):
    return json.loads(A["pin"](HERE / (name + ".json"), PIN[name]))


class Tight(unittest.TestCase):
    def test_all_observations(self):
        for name in PIN:
            load(name)
        result = A["analyze"](HERE, PRIOR, HERE/"validation.json", HERE/"qualification.json", HERE)
        self.assertEqual(result, load("summary"))
        for stage, n, trials in (("initial", 81792, 96), ("repeat", 28400, 80)):
            view = result[stage]
            self.assertEqual((view["pooled"]["invocations"], view["pooled"]["passes"]), (n, trials))
            for k in ("single", "rust", "cpp"):
                for block in view["blocks"]:
                    self.assertLess(block["paired"]["lanes_short/"+k]["wall_ratio"], 1)

    def test_copy_transcripts(self):
        cases = list(Q["boundaries"]())
        self.assertEqual(len(cases), 1311)
        for frame, output in cases:
            if output is None:
                self.assertTrue(len(frame) < 3 or sum(frame[1:3])+3 > len(frame))
                continue
            dest, start, count = frame[:3]
            self.assertEqual(output[:dest], bytes([170])*dest)
            self.assertEqual(output[dest:dest+count], frame[3+start:])
            self.assertEqual(output[dest+count:], bytes([170])*(512-dest-count))

    def test_cold_and_controller_fail_closed(self):
        for path in (("cases", "accepted"), ("cold", "checks"), ("cold", "cold_checks"),
                     ("changes", "examples/hia_bootstrap/selfhost.hepta"),
                     ("stdio", "pending"), ("compared", "output", "pairs")):
            candidate = load("qualification")
            row = candidate["profiles"]["lanes"]
            for k in path[:-1]:
                row = row[k]
            row[path[-1]] = 0
            with self.subTest(path=path), self.assertRaises(ValueError):
                A["qualify"](candidate, load("report"))

    def test_binding_rejects_mismatches(self):
        prior = json.loads((PRIOR / "report.json").read_bytes())
        for path in (("programs", "short", "compiler"), ("copy_compilers", "pair", "source"),
                     ("binaries", "lanes_short", "sha256"), ("binaries", "single", "bytes")):
            report = load("report")
            report[path[0]][path[1]][path[2]] = "changed"
            with self.subTest(path=path), self.assertRaises(ValueError):
                A["bindings"](report, prior)

    def test_lexical_controls_bound(self):
        for k in ("agent", "transcript", "lexical", "lexical_sha256"):
            check = load("validation")
            check[k] = None
            with self.subTest(key=k), self.assertRaises(ValueError):
                A["validate"](check, load("report"), PIN["report"])

    def test_rehashed_samples_reject_truncation_and_misordering(self):
        with TemporaryDirectory() as d:
            for label, file, repeat in (("report", "block-0.csv", False), ("repeat", "repeat-0.csv", True)):
                lines = (HERE / file).read_bytes().splitlines(keepends=True)
                for test in (lines[:-1], [lines[0], lines[2], lines[1], *lines[3:]], lines+[lines[-1]]):
                    raw = b"".join(test)
                    (Path(d) / file).write_bytes(raw)
                    item = copy.deepcopy(load(label)["blocks"][0])
                    item["sha256"] = A["digest"](raw)
                    with self.subTest(file=file), self.assertRaises(ValueError):
                        A["samples"](Path(d), item, repeat)


if __name__ == "__main__":
    unittest.main()
