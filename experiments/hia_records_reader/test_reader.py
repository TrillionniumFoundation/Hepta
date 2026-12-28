"""Offline integrity and negative controls for the published reader comparison."""
import argparse
import csv
from hashlib import sha256
import json
from pathlib import Path
import runpy
import tempfile
import unittest


HERE = Path(__file__).resolve().parent
A = runpy.run_path(str(HERE/"analyze_reader.py"))
FLOW = HERE.parent/"hia_records_flow"
RECORD = "1cd15c9e2a2d502d726c5ea06b6e8a321770354ae22f1554977c791341da748e"
CHECKS = HERE/"validation.json"


class Reader(unittest.TestCase):
    def test_published(self):
        raw = (HERE/"reader.json").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(),RECORD)
        result = A["analyze"](FLOW,HERE,CHECKS)
        self.assertEqual(result,json.loads((HERE/"summary.json").read_bytes()))
        pooled = result["pooled"]
        self.assertEqual(pooled["commands"],66240)
        self.assertEqual(pooled["workspaces"],8928)

    def test_boundary(self):
        checks = json.loads(CHECKS.read_bytes())
        samples = runpy.run_path(str(HERE/"check_reader.py"))["controls"]()
        self.assertEqual(len(list(samples)),1272)
        self.assertEqual(sum(checks["controls"].values()),1272)
        self.assertEqual(checks["vm"]["counts"],dict(full=10,limit=84,short_scratch=3))

    def test_inputs(self):
        for key in ("routes","inventory","controls","images","sources","driver"):
            data = json.loads((HERE/"reader.json").read_bytes())
            data[key] = None if key=="driver" else {} if key!="inventory" else data[key][1:]
            with self.subTest(key=key),tempfile.TemporaryDirectory() as tmp:
                base=Path(tmp)
                (base/"reader.json").write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    A["analyze"](FLOW,base,CHECKS)

    def test_timing(self):
        for field in ("missing","swapped","clocks"):
            data = json.loads((HERE/"reader.json").read_bytes())
            with (HERE/"flow-0.csv").open() as stream:
                rows = list(csv.reader(stream))
            if field=="missing":
                rows.pop(4)
            elif field=="swapped":
                rows[2],rows[3] = rows[3],rows[2]
            else:
                rows[5][7]="0"
            with self.subTest(field=field),tempfile.TemporaryDirectory() as tmp:
                base=Path(tmp)
                csvpath=base/"flow-0.csv"
                with csvpath.open("w",newline="") as stream:
                    csv.writer(stream,lineterminator="\n").writerows(rows)
                data["blocks"][0]["sha256"]=sha256(csvpath.read_bytes()).hexdigest()
                (base/"reader.json").write_text(json.dumps(data))
                with self.assertRaises(ValueError):
                    A["analyze"](FLOW,base,CHECKS)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--flow",type=Path,default=FLOW)
    FLOW=p.parse_args().flow.resolve(strict=True)
    unittest.main(argv=[__file__])
