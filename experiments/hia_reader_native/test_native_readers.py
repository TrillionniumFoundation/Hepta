"""Check all retained measurements and fail closed on route or observation changes."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import unittest

HERE = Path(__file__).resolve().parent
V = runpy.run_path(str(HERE/"analyze.py"))
M = V["M"]
pin = V["pin"]
BUILD = "b44cda3404f23ecf72660f766c5c977a519fd8f06231cc7640bc5c09db2d961a"
PAIRS = "27566307305e5b65e3a7d6b61f4023a1f7fa27e1f6c125064e090d81cb3b21b1"
SUMMARY = "f24f3604cc5788f1d1dd8bdfb879e2ab691c977dd6a903b483c0aace6b69a192"


class NativeReaders(unittest.TestCase):
    def setUp(self):
        self.build = json.loads(pin(HERE/"build.json", BUILD))
        self.pairs = json.loads(pin(HERE/"pairs.json", PAIRS))

    def test_complete_replay(self):
        self.assertEqual(self.pairs["build"], BUILD)
        actual = V["analyze"](HERE)
        self.assertEqual(actual, json.loads(pin(HERE/"summary.json", SUMMARY)))
        self.assertEqual((actual["pooled"]["workspaces"], actual["pooled"]["commands"]), (5952,44160))
        inventory, _ = M["validate"](self.build)
        self.assertEqual([sum(q[0]==n for item in inventory for q in item["requests"])
                          for n in range(4)], [62,71,71,256])
        self.assertEqual(sum(row["bytes"] for row in inventory), 8209909)
        self.assertEqual(sum(row["final"] for row in inventory), 20580952)
        self.assertEqual(sum(row["functions"] for row in inventory), 2112)

    def test_mixed_routes(self):
        for language in ("rust", "cpp"):
            for stage in range(4):
                bad = deepcopy(self.build)
                bad["routes"][language][stage] = bad["routes"]["combined"][stage]
                with self.subTest(language=language, stage=stage), self.assertRaises(ValueError):
                    M["validate"](bad)
            bad = deepcopy(self.build)
            bad["cross"][language]["flags"].pop()
            with self.assertRaises(ValueError):
                M["validate"](bad)

    def test_wrong_transcripts(self):
        for key in ("syntax", "limits", "lists"):
            bad = deepcopy(self.build)
            bad["readers"][key]["transcript"] = "0"*64
            with self.assertRaises(ValueError):
                M["validate"](bad)
        for language in ("rust", "cpp"):
            bad = deepcopy(self.build)
            bad["cross"][language]["transcript"] = "0"*64
            with self.assertRaises(ValueError):
                M["validate"](bad)
            bad = deepcopy(self.build)
            bad["images"]["reader_"+language] = bad["images"]["combined"]
            with self.assertRaises(ValueError):
                M["validate"](bad)

    def test_affinity_and_time(self):
        bad = deepcopy(self.pairs)
        bad["siblings"][1] = bad["siblings"][0]
        with self.assertRaises(ValueError):
            V["audit"](bad)
        bad = deepcopy(self.pairs)
        bad["blocks"][1]["start"] = bad["blocks"][0]["start"]
        with self.assertRaises(ValueError):
            V["audit"](bad)

    def test_command_omission_or_reordering(self):
        inventory, _ = M["validate"](self.build)
        rows = V["A"]["stream"](HERE, 0).splitlines(keepends=True)
        for bad in (rows[:-1], rows+[rows[-1]], [rows[0],rows[2],rows[1],*rows[3:]]):
            with self.assertRaises(ValueError):
                M["read"](b"".join(bad), 0, inventory, None)


if __name__=="__main__":
    unittest.main()
