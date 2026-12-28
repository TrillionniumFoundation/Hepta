"""Check the retained bytes, control outcomes and paired workspace schedule offline."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import unittest

HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE/"analyze.py"))
M = A["M"]
pin = M["pin"]
RESULTS = "44607980d480b293dab01ee81abddc5a923908ebf84d205a0c0b9ee8eb7942f3"
SUMMARY = "a8c36ffd2c7a8ddfc11e9310618969574988332ff81d1e963532c140e1a9c1cb"
CPP = "ba31b95b375852dffe3772f412a399862ed08df5e1acea95e7ee368921ba4ce1"


class Reader(unittest.TestCase):
    def setUp(self):
        self.result = json.loads(pin(HERE/"results.json", RESULTS))

    def test_all_observations(self):
        pin(HERE/"combined.hepta", M["PINS"]["combined"][0])
        values = A["analyze"](HERE)
        self.assertEqual(values, json.loads(pin(HERE/"summary.json", SUMMARY)))
        self.assertEqual((values["pooled"]["commands"],values["pooled"]["workspaces"]), (44160,5952))

    def test_native_agreement(self):
        doc = json.loads(pin(HERE/"cpp.json", CPP))
        pin(HERE/"cross.py", doc["code"])
        native = json.loads(pin(HERE.parent/"hia_records_native/native.json", A["NATIVE"]))
        build = json.loads(pin(M["FLOW"]/"build.json", M["BUILD"]))
        self.assertEqual(doc["native_reference"], A["NATIVE"])
        self.assertEqual(doc["flags"], build["flags"]["cpp"])
        self.assertEqual(doc["routes"]["cpp"], native["routes"]["cpp"])
        self.assertEqual(doc["routes"]["combined"], self.result["routes"]["combined"])
        self.assertEqual((doc["commands_per_route"],doc["workspaces_per_route"]), (460,62))
        for name in doc["routes"]["combined"]:
            self.assertEqual(doc["images"][name], self.result["images"][name])
        self.assertEqual(len({row["sha256"] for row in doc["images"].values()}),8)
        self.assertEqual(doc["transcript"], "66ffd3b83978a93ae6b9f0c9ac17d0440f0675a21abfa4435c20c20291892f70")

    def test_all_native_pairs(self):
        pair = json.loads(pin(HERE/"pair.json", "95c5494d5bdd607aea7ebf88685c9b7abdbe5714aa003150131f8b33cdadce41"))
        self.assertEqual(pair["cross"], json.loads(pin(HERE/"cpp.json", CPP)))
        analyzer = runpy.run_path(str(HERE/"analyze_pair.py"))
        summary = analyzer["analyze"](HERE, HERE)
        self.assertEqual((summary["commands"], summary["workspaces"]), (11040,1488))
        self.assertEqual(summary, json.loads(pin(HERE/"paired.json",
                         "0f8ac3fdddc9925a24ec5a3539a8f14c496c1d6b2cc7baa46b1bf328a3259338")))

    def test_wrong_tools_or_controls(self):
        for name in ("full","lists","scalar","combined"):
            doc=deepcopy(self.result)
            doc["routes"][name][1]="reader"
            with self.subTest(name=name), self.assertRaises(ValueError):
                A["validate"](doc)
        for name in ("vm","list_vm","limits","lists","syntax"):
            doc=deepcopy(self.result)
            doc["controls"][name]["transcript"]="0"*64
            with self.subTest(name=name), self.assertRaises(ValueError):
                A["validate"](doc)

    def test_missing_or_permuted_calls(self):
        inventory=A["validate"](self.result)
        rows=A["stream"](HERE,0).splitlines(keepends=True)
        for bad in (rows[:-1], rows+[rows[-1]], [rows[0],rows[2],rows[1],*rows[3:]]):
            with self.assertRaises(ValueError):
                A["read"](b"".join(bad),0,inventory)


if __name__=="__main__":
    unittest.main()
