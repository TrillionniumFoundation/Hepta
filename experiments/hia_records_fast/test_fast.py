"""Negative and full offline checks for the reader study."""
import copy
from hashlib import sha256
import json
from pathlib import Path
import runpy
import tempfile
import unittest


HERE=Path(__file__).resolve().parent
FLOW=HERE.parent/"hia_records_flow"
A=runpy.run_path(str(HERE/"analyze_fast.py"))
FAST="bf0bef0bf90005914aed312821b8738475f0e50af943efbbc66a111fa099f4ae"
CHECKS="e0aa87f5b886de16dc490f8dfe0dedfb62bc793c9cf96481f74a438e57184e7d"


class Fast(unittest.TestCase):
    def setUp(self):
        self.data=json.loads(A["pin"](HERE/"fast.json",FAST))
        self.checks=json.loads(A["pin"](HERE/"controls.json",CHECKS))
        self.validation=json.loads(A["pin"](HERE/"validation.json",self.checks["base"]))

    def test_evidence(self):
        A["pin"](HERE/"ablation.json","24eb9756fd2b3886f344a6b16dae2cc4da48b5b50ffa539660e9cf58d6087116")
        summary=A["analyze"](HERE,FLOW)
        self.assertEqual(summary,json.loads((HERE/"summary.json").read_bytes()))
        self.assertEqual(summary["pooled"]["commands"],66240)
        self.assertEqual(summary["pooled"]["workspaces"],8928)
        self.assertEqual(summary["isolated"]["pooled"]["commands"],10224)
        self.assertEqual(sum(self.checks["extra"]["counts"].values()),1365)
        self.assertEqual(sum(self.validation["controls"].values()),6350)

    def test_no_substitution(self):
        for changed in ("writer","reader","response","source","command","ordering"):
            d=copy.deepcopy(self.data)
            if changed=="writer":
                d["routes"]["cpp"][-1]="writer_opt"
            if changed=="reader":
                d["routes"]["rust"][1]="fused"
            if changed=="response":
                d["inventory"][0]["requests"][1][-1]="0"*64
            if changed=="source":
                d["generated"]["fused.hepta"]=d["generated"]["joint.hepta"]
            if changed=="command":
                d["images"]["fused"]=d["images"]["full"]
            if changed=="ordering":
                d["blocks"].reverse()
            with self.subTest(changed=changed),self.assertRaises(ValueError):
                A["validate"](d,FLOW)

    def test_weaker_validation(self):
        for item in ("scratch","partial","seed","case","resource"):
            c,v=map(copy.deepcopy,(self.checks,self.validation))
            if item=="scratch":
                c["dirty"]["counts"]["key"]-=1
            if item=="partial":
                v["vm"]["counts"]["full"]-=1
            if item=="seed":
                v["images"]["fused"]["seed"]=v["images"]["fused"]["optimized"]
            if item=="case":
                c["extra"]["counts"].clear()
            if item=="resource":
                c["limits"]["transcript"]="1"*64
            with self.subTest(item=item),self.assertRaises(ValueError):
                A["verify"](self.data,v,c)

    def test_reader_order(self):
        f=A["N"]["instance"](FLOW)
        meta=json.loads((HERE/"ablation.json").read_bytes())
        with tempfile.TemporaryDirectory() as folder:
            name="reader-1.csv"
            lines=(HERE/name).read_bytes().splitlines(keepends=True)
            lines[3],lines[4]=lines[4],lines[3]
            data=b"".join(lines)
            (Path(folder)/name).write_bytes(data)
            meta["blocks"][1]["sha256"]=sha256(data).hexdigest()
            with self.assertRaises(ValueError):
                A["isolated_rows"](Path(folder),meta,self.data,1,f)


if __name__=="__main__":
    unittest.main()
