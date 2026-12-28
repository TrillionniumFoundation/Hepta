"""Offline replay plus lane arithmetic and tamper checks."""
from copy import deepcopy
import json
from pathlib import Path
import runpy
import unittest

HERE=Path(__file__).resolve().parent
A=runpy.run_path(str(HERE/"analyze.py"))
M,pin=A["M"],A["pin"]
BUILD="4193c19244de354cc2c66a1e45bf90c0196fb4856bc15312c8cb9602d40f863a"
PAIRS="cc9e8852cd269b72a8f06f1ae69d0487ab44e2503d83998c4e9d50f41bafbadf"
SUMMARY="6745a273519ccc1ae24bdaa22119c5d136ab666e497351ffadd5941d91979111"
ALL=(1<<64)-1
ONES=0x0101010101010101
HIGH=0x8080808080808080


def first(mask):
    below=((mask & (-mask & ALL))-1) & ALL
    return ((((below>>7)&ONES)*ONES)&ALL)>>56


class Scans(unittest.TestCase):
    def test_all_masks(self):
        for bits in range(256):
            lanes=[k for k in range(8) if bits & (1<<k)]
            mask=sum(128<<(8*k) for k in lanes)
            self.assertEqual(first(mask),min(lanes,default=8))

    def test_first_marked_byte(self):
        # Include borrow chains after an earlier match or invalid byte.
        for lane in range(8):
            for byte in range(256):
                for following in (0,10,11,31,32,40,41,47,48,57,58,128,255):
                    data=b"5"*lane+bytes([byte])+bytes([following])*(7-lane)
                    word=int.from_bytes(data,"little")
                    lf=word^(10*ONES)
                    paren=(word&(254*ONES))^(40*ONES)
                    for mask,accept in (
                        ((lf-ONES)&~lf, lambda c:c!=10),
                        ((paren-ONES)&~paren, lambda c:c not in (40,41)),
                        (word|(word-32*ONES),lambda c:32<=c<128),
                        (word|(word-48*ONES)|(57*ONES-word),lambda c:48<=c<=57)):
                        expected=next((i for i,c in enumerate(data) if not accept(c)),8)
                        self.assertEqual(first(mask&HIGH),expected)


class Trial(unittest.TestCase):
    def setUp(self):
        self.doc=json.loads(pin(HERE/"build.json",BUILD))
        self.meta=json.loads(pin(HERE/"pairs.json",PAIRS))

    def test_all_rows(self):
        self.assertEqual(self.meta["build"],BUILD)
        pin(HERE/"direct.hepta",M["D"]["PINS"]["direct"][0])
        result=A["analyze"](HERE)
        self.assertEqual(result,json.loads(pin(HERE/"summary.json",SUMMARY)))
        self.assertEqual((result["pooled"]["commands"],result["pooled"]["workspaces"]),(66240,8928))

    def test_wrong_commands(self):
        for name in ("lines","direct","direct_seed","fused","reader_cpp","reader_rust"):
            bad=deepcopy(self.doc)
            bad["images"][name]["sha256"]="0"*64
            with self.subTest(name=name),self.assertRaises(ValueError):
                M["validate"](bad)
        for name in ("rust","cpp"):
            bad=deepcopy(self.meta)
            bad["routes"][name][1]="direct"
            with self.assertRaises(ValueError):
                A["metadata"](bad)

    def test_wrong_controls(self):
        for key in ("syntax","limits","extra","vm","dirty"):
            bad=deepcopy(self.doc)
            bad["controls"][key]["transcript"]="0"*64
            with self.subTest(name=key),self.assertRaises(ValueError):
                M["validate"](bad)

    def test_order_and_coverage(self):
        inventory,_=M["validate"](self.doc)
        rows=A["A"]["stream"](HERE,0).splitlines(keepends=True)
        for bad in (rows[:-1],rows+[rows[-1]],[rows[0],rows[2],rows[1],*rows[3:]]):
            with self.assertRaises(ValueError):
                A["read"](b"".join(bad),0,inventory)


if __name__=="__main__":
    unittest.main()
