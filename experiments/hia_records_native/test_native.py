"""Offline checks for the published four-command routes."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import tempfile
import unittest


HERE=Path(__file__).resolve().parent
FLOW=HERE.parent/"hia_records_flow"
A=runpy.run_path(str(HERE/"analyze.py"))
PIN="94055463dcc23ce5e78048ed491f1a2b76b60e13afa6f59a223ca9c7682415ce"


class Native(unittest.TestCase):
    def test_trial(self):
        self.assertEqual(sha256((HERE/"native.json").read_bytes()).hexdigest(),PIN)
        result=A["analyze"](HERE,FLOW)
        self.assertEqual(result,json.loads((HERE/"summary.json").read_bytes()))
        self.assertEqual(result["pooled"]["commands"],66240)
        self.assertEqual(result["pooled"]["workspaces"],8928)

    def test_control_inventory(self):
        data=json.loads((HERE/"controls.json").read_bytes())
        self.assertEqual(sum(data["reader"]["counts"].values()),6350)
        self.assertEqual(sum(data["limits"]["counts"].values()),80)
        self.assertEqual(sum(data["writer"]["counts"].values()),1475)
        self.assertEqual(len(set(data["images"].values())),6)

    def test_changed_binding(self):
        controls=json.loads((HERE/"controls.json").read_bytes())
        for method in ("image","alias","prior","generated","order","frame"):
            data=json.loads((HERE/"native.json").read_bytes())
            if method=="image":
                data["images"]["reader_rust"]["sha256"]=data["images"]["full"]["sha256"]
            if method=="alias":
                data["routes"]["cpp"][3]="writer_opt"
            if method=="prior":
                del data["controls"]["writer"]["writer_cpp"]
            if method=="generated":
                data["generated"]["reader.rs"]=data["generated"]["reader.cpp"]
            if method=="order":
                data["blocks"].reverse()
            if method=="frame":
                data["inventory"][0]["requests"][-1][3]="0"*64
            with self.subTest(method=method),self.assertRaises(ValueError):
                A["validate"](data,controls,FLOW)

    def test_missing_invocation(self):
        data=json.loads((HERE/"native.json").read_bytes())
        f=A["M"]["instance"](FLOW)
        reader=runpy.run_path(str(FLOW/"analyze_flow.py"))
        block=A["bind"](reader["block"],F=f)
        with tempfile.TemporaryDirectory() as folder:
            name="flow-0.csv"
            rows=(HERE/name).read_bytes().splitlines(keepends=True)
            reduced=b"".join(rows[:5]+rows[6:])
            (Path(folder)/name).write_bytes(reduced)
            data["blocks"][0]["sha256"]=sha256(reduced).hexdigest()
            with self.assertRaises(ValueError):
                block(Path(folder),0,data)


if __name__=="__main__":
    unittest.main()
