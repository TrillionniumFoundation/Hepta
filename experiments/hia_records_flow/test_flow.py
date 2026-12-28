"""Offline controls for the complete source-to-workspace comparison."""
import json
import os
from pathlib import Path
import runpy
from tempfile import TemporaryDirectory
import unittest


HERE = Path(__file__).resolve().parent
EXP = Path(os.environ.get("HIA_FLOW_EXPERIMENTS",HERE.parent))
A = runpy.run_path(str(HERE/"analyze_flow.py"))
PINS = {
    "build":"38dbb65764793849bc1f855ee0a66d30f6cad9027cfbd6ae2b22e4fdecc343b3",
    "flow":"097e14fc9400ee45e3ad9e4cb61263560d4a152574d3cc2eddf69f3425a85512",
    "summary":"2708af92b9dbb6602ee2c109df688601dd4aba52e04dd9c226d332c7a3c1d1a8",
}


def load(key):
    return json.loads(A["pin"](HERE/(key+".json"), PINS[key]))


class Replay(unittest.TestCase):
    def test_all_jobs(self):
        load("flow")
        load("build")
        values = A["analyze"](HERE,HERE/"build.json",EXP)
        self.assertEqual(values,load("summary"))
        pooled = values["pooled"]
        self.assertEqual((pooled["commands"], pooled["workspaces"]), (66240,8928))
        self.assertEqual(pooled["paired"]["fused/stock"]["files_faster"], 62)
        self.assertEqual(pooled["paired"]["records/stock"]["wins"],24)

    def test_command_substitution(self):
        for key in ("fused", "rust", "cpp"):
            doc=load("flow")
            doc["routes"][key][0]="planner"
            with self.assertRaises(ValueError):
                A["validate"](doc,load("build"),EXP,PINS["build"])

    def test_reader_output_and_final_workspace(self):
        for mutate in ("reader","workspace","length","order","controls","cpu"):
            doc=load("flow")
            entry=doc["inventory"][0]
            if mutate=="reader":
                entry["requests"][2][3]="0"*64
            elif mutate=="workspace":
                entry["workspace"]="1"*64
            elif mutate=="length":
                entry["requests"][-1][2] += 1
            elif mutate=="order":
                doc["inventory"].reverse()
            elif mutate=="controls":
                doc["controls"]["writer"]["writer_opt"]["refusals"]=0
            else:
                doc["blocks"][1]["cpus"]=doc["blocks"][0]["cpus"]
            with self.subTest(mutate=mutate), self.assertRaises(ValueError):
                A["validate"](doc,load("build"),EXP,PINS["build"])

    def test_rehash_cannot_hide_missing_or_reordered_observations(self):
        with TemporaryDirectory() as d:
            path=Path(d)/"flow-0.csv"
            lines=(HERE/path.name).read_bytes().splitlines(keepends=True)
            for rev in (lines[:-1],lines+[lines[-1]],[lines[0],lines[2],lines[1],*lines[3:]]):
                data=b"".join(rev)
                doc=load("flow")
                doc["blocks"][0]["sha256"]=A["digest"](data)
                path.write_bytes(data)
                with self.assertRaises(ValueError):
                    A["block"](Path(d),0,doc)


if __name__=="__main__":
    unittest.main()
