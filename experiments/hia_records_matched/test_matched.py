"""Check reader identity, route isolation and all complete timing samples."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import unittest


HERE=Path(__file__).resolve().parent
FLOW=HERE.parent/"hia_records_flow"
A=runpy.run_path(str(HERE/"analyze.py"))
PINS={
    "matched.json": "da4f4b78fb2afa8fac3d6dea7fc454adcf5828acddaa749a1cef48591c3513e6",
    "flow-0.csv": "e4364a0342258bf6c06c61213278a3e652c5c90915d4bb6c332c4bf085aa3a80",
    "flow-1.csv": "33661b281f20a95308607e83bca04cfb4a56787fcd9370e448d2eafe8f6636a7",
    "matched.cpp": "eb3d5eb0c6721288c455e878075e6e3fdb93313605fbcf11a4d202ee6d8c37b2",
    "matched.rs": "bc2281d76e63d0d05ca5c1bbb603f1e00febe745ecedca1858af3973f867a411",
    "verified.json": "4d902b05761e4e9a363a9f9ac5f31d4130babfe1c7f40d001069016d53405cac",
    "repeat/matched.json": "c097b8520978f1afd473742a3642cf6d075900238fd68e29d78d8beb8f29a676",
    "repeat/flow-0.csv": "90897a2dbf01497dcf2748d01838465eb25b2c715c3d9c00ed20adbeedc47981",
    "repeat/flow-1.csv": "dc6946692df38c5b71c40612c24dd7c207e0e4269a4e95d0e5b70ad9ab2b06a0",
    "repeat/verified.json": "d90f7e760b8d28f8f2b0994bcfe25f55ca62d7ddfa5b8b69f35635dc34e499de",
    "repeat_controls.py": "949899dbdb381a00277c12cf774c7a6f9e1257e142562078fee7c0f07890b090"
}


class MatchedReaders(unittest.TestCase):
    def test_replay(self):
        for name,pin in PINS.items():
            self.assertEqual(sha256((HERE/name).read_bytes()).hexdigest(),pin)
        result=A["analyze"](HERE,FLOW)
        self.assertEqual(result,json.loads((HERE/"summary.json").read_bytes()))
        self.assertEqual(result["pooled"]["commands"],66240)
        self.assertEqual(result["pooled"]["workspaces"],8928)
        for row in result["pooled"]["reader_pairs"].values():
            self.assertEqual(row["passes"],24)

    def test_repeat(self):
        repeat=HERE/"repeat"
        a=json.loads((HERE/"matched.json").read_bytes())
        b=json.loads((repeat/"matched.json").read_bytes())
        for key in ("generated","images","routes","scalar_source","inventory","controls"):
            self.assertEqual(a[key],b[key])
        controls=lambda path:json.loads((path/"verified.json").read_bytes())["sets"]
        self.assertEqual(controls(HERE),controls(repeat))
        self.assertLessEqual(a["blocks"][-1]["finish"],b["blocks"][0]["start"])
        result=A["analyze"](repeat,FLOW,repeat=True)
        self.assertEqual(result,json.loads((repeat/"summary.json").read_bytes()))
        self.assertEqual(result["pooled"]["commands"],66240)
        self.assertEqual(result["pooled"]["workspaces"],8928)

    def test_order(self):
        first=A["N"]["instance"](FLOW)
        second=A["REP"]["load"](A["NATIVE"])["instance"](FLOW)
        for k in (0,1):
            x,y=[list(f["schedule"](k)) for f in (first,second)]
            self.assertEqual(len(x),len(y))
            self.assertNotEqual([r[1] for r in x],[r[1] for r in y])
            self.assertNotEqual([r[2] for r in x],[r[2] for r in y])

    def test_gaps(self):
        code=runpy.run_path(str(HERE/"attribute.py"))
        combined=code["aggregate"](HERE,HERE/"repeat",FLOW)
        self.assertEqual(combined,json.loads((HERE/"gaps.json").read_bytes()))
        for tag in ("hia_minus_rust","hia_minus_cpp"):
            gap=combined[tag]
            raw=gap["wall_ns"]
            self.assertEqual(raw["total"],sum(val for key,val in raw.items() if key!="total"))
            by_source=gap["by_reader_cpu"]
            self.assertEqual(len({row["source"] for row in by_source}),62)
            self.assertEqual(sum(row["reader_slices"] for row in by_source),71)
            self.assertEqual(sum(row["reader_cpu_us"] for row in by_source),gap["reader_cpu_us"])
            self.assertEqual(sum(row["reader_wall_ns"] for row in by_source),raw["reader"])
            self.assertEqual(sum(row["route_wall_ns"] for row in by_source),raw["total"])

    def test_programs(self):
        raw=json.loads((HERE/"matched.json").read_bytes())
        for key in ("hia","cpp","rust"):
            a,b=(raw["routes"][key+suffix] for suffix in ("","_scan"))
            self.assertEqual([index for index in range(4) if a[index]!=b[index]],[1])
        self.assertEqual(len({label for row in raw["routes"].values() for label in row}),15)
        self.assertEqual(len({raw["images"][row[1]]["sha256"] for row in raw["routes"].values()}),6)

    def test_changed_program(self):
        trial=json.loads((HERE/"matched.json").read_bytes())
        for label in ("image","route","syntax","frame","cpu"):
            data=deepcopy(trial)
            if label=="image":
                data["images"]["matched_cpp"]=data["images"]["reader_cpp"]
            if label=="route":
                data["routes"]["rust"][1]="types"
            if label=="syntax":
                data["scalar_source"]="0"*64
            if label=="frame":
                data["inventory"][0]["requests"][0][-1]="0"*64
            if label=="cpu":
                data["blocks"][1]["cpus"]=data["blocks"][0]["cpus"]
            with self.subTest(label=label),self.assertRaises(ValueError):
                A["validate"](data,HERE,FLOW)

    def test_changed_controls(self):
        raw=(HERE/"matched.json").read_bytes()
        data=json.loads(raw)
        original=json.loads((HERE/"verified.json").read_bytes())
        for key in ("omitted","image","bytes","count","source"):
            control=deepcopy(original)
            if key=="omitted":
                del control["sets"]["edges"]
            if key=="image":
                control["images"]["matched_rust"]=control["images"]["reader_rust"]
            if key=="bytes":
                control["sets"]["syntax"]["transcript"]="0"*64
            if key=="count":
                control["sets"]["extra"]["counts"]["extra_2"]=1
            if key=="source":
                control["source"]="f"*64
            with self.subTest(key=key),self.assertRaises(ValueError):
                A["validate_controls"](control,data,sha256(raw).hexdigest())


if __name__=="__main__":
    unittest.main()
