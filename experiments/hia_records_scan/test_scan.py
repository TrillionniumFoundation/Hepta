"""Audit measured data and check the scan predicates against scalar definitions."""
from hashlib import sha256
import json
from pathlib import Path
import runpy
import tempfile
import unittest


HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/"analyze_scan.py"))
FLOW=HERE.parent/"hia_records_flow"
CONTROL=HERE/"validation.json"
MEASURE="8a28d8e70ca7f69ded6e421c76fe061de1639e8037d0e3cf1bb2df1af8c1d2cd"


class Scan(unittest.TestCase):
    def test_replay(self):
        self.assertEqual(sha256((HERE/"reader.json").read_bytes()).hexdigest(),MEASURE)
        result=A["analyze"](FLOW,HERE,CONTROL)
        self.assertEqual(result,json.loads((HERE/"summary.json").read_bytes()))
        self.assertEqual(result["pooled"]["commands"],66240)
        self.assertEqual(result["pooled"]["workspaces"],8928)

    def test_control_count(self):
        checks=runpy.run_path(str(HERE/"check_reader.py"))
        self.assertEqual(sum(1 for _ in checks["controls"]()),6350)
        kept=json.loads(CONTROL.read_bytes())
        self.assertEqual(sum(kept["controls"].values()),6350)
        self.assertEqual(sum(1 for _ in checks["limits"]()),80)
        edges=json.loads((HERE/"limits.json").read_bytes())
        self.assertEqual(sum(edges["counts"].values()),80)
        self.assertEqual(sum(v for k,v in edges["counts"].items() if k.endswith("_3")),44)
        self.assertEqual(kept["vm"]["counts"],dict(short_scratch=3,limit=84,full=10))

    def test_byte_windows(self):
        high=0x8080808080808080
        low=0x0101010101010101
        for offset in range(7):
            block=bytearray(b"abcdefgh")
            for pair in range(65536):
                block[offset:offset+2]=pair.to_bytes(2,"little")
                q=int.from_bytes(block,"little")
                plain=((q | (q - 32*low)) & high) == 0
                self.assertEqual(plain,32<=min(block) and max(block)<=127)
                delta=q ^ (10*low)
                self.assertEqual(bool((delta-low) & ~delta & high),10 in block)

    def test_classification(self):
        for ch in range(256):
            start=ch==95 or 65<=ch<=90 or 97<=ch<=122
            wrapped=lambda v:v%(1<<64)
            letter=ch==95 or wrapped((ch|32)-97)<=25
            self.assertEqual(letter,start)
            self.assertEqual(letter or wrapped(ch-48)<=9,start or 48<=ch<=57)

    def test_refuse(self):
        for key in ("routes","driver","sources","inventory","images"):
            meta=json.loads((HERE/"reader.json").read_bytes())
            meta[key] = {} if key=="images" else None
            with self.subTest(key=key),tempfile.TemporaryDirectory() as tmp:
                p=Path(tmp)
                (p/"reader.json").write_text(json.dumps(meta))
                with self.assertRaises(ValueError):
                    A["analyze"](FLOW,p,CONTROL)


if __name__=="__main__":
    unittest.main()
