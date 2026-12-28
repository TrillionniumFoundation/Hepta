"""Recheck trajectories and independently exercise the paired-byte predicate."""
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
    "fast.json": "98e3603fb17446573b1dcc8330937458f1c71707a63c189564363ea8e5c225ed",
    "flow-0.csv": "0e3a7096ba93c4d77b6a9e19e4d1e91de3ccd39a378cb5cc8ab5d676f0b30253",
    "flow-1.csv": "797a5335a9c4c78257f020448ca9b6028bbf8ca9354acaa3245835fe009b7629",
    "both.hepta": "442d029f028c5d9422d35d5716685f1e47aa5f8af9f53c0e83bff0a265c6973c",
    "edges.json": "7f4f2dabc4d65114ff9a827ae2537658f0c4cd45f70089907d320bc3419472b7",
    "ablation.json": "c08a7e445f04b692a0340aa8e408441323d0cc117611f5ab5059bd95618ac970",
    "reader-0.csv": "0bf5c0935ff22c67eda4d64227f8ccb247d8c3649b47af4da00bd0f83b15edd5",
    "reader-1.csv": "04aa342e2ea904c4688225961feb412286c10410313c50bfe294323b8b32d96d",
    "validation.json": "f1a5315df452028ffa55cb03ac5f356437103e98dc7f4e2ffbeac376c82d7e26",
    "controls.json": "c593ec1a920fde9ac1183d6ab0183d7269554d74cf1865731f897f98dba78ae6",
    "paren.hepta": "23b0122718554f9f3b49fc635cd398cd6fa5e540572acef82ab6c937d9b366a0",
    "paired.hepta": "11fe2739202652d88903888b4436198d1044cb9ed9600e855eb3931e0dce1e7b"
}


def first(raw):
    both=int.from_bytes(raw,"little")
    probe=(both & 0xfefefefefefefefe)^0x2828282828282828
    mask=(probe-0x0101010101010101)&~probe&0x8080808080808080
    if not mask:
        return None
    low=(mask&-mask)>>7
    return ((low*0x0001020304050607)&((1<<64)-1))>>56


class Parentheses(unittest.TestCase):
    def test_octets(self):
        for lane in range(8):
            for value in range(256):
                raw=b"v"*lane+bytes([value])+b"x"*(7-lane)
                self.assertEqual(first(raw),lane if value in (40,41) else None)

    def test_first_match(self):
        for i in range(8):
            for j in range(i+1,8):
                for x in (40,41):
                    for y in (40,41):
                        raw=b"v"*i+bytes([x])+b"x"*(j-i-1)+bytes([y])+b"0"*(7-j)
                        self.assertEqual(first(raw),i)

    def test_replay(self):
        for name,pin in PINS.items():
            self.assertEqual(sha256((HERE/name).read_bytes()).hexdigest(),pin)
        result=A["analyze"](HERE,FLOW)
        self.assertEqual(result,json.loads((HERE/"summary.json").read_bytes()))
        self.assertEqual(result["pooled"]["commands"],66240)
        self.assertEqual(result["pooled"]["workspaces"],8928)
        self.assertEqual(result["isolated"]["pooled"]["commands"],10224)

    def test_reject_changes(self):
        trial=json.loads((HERE/"fast.json").read_bytes())
        for label in ("image","route","frame","cpu"):
            data=deepcopy(trial)
            if label=="image":
                data["images"]["paired"]=data["images"]["both"]
            if label=="route":
                data["routes"]["rust"][1]="paired"
            if label=="frame":
                data["inventory"][0]["requests"][0][-1]="0"*64
            if label=="cpu":
                data["blocks"][1]["cpus"]=data["blocks"][0]["cpus"]
            with self.subTest(label=label),self.assertRaises(ValueError):
                A["validate"](data,FLOW)

    def test_reject_bad_status(self):
        edges=json.loads((HERE/"edges.json").read_bytes())
        data=json.loads((HERE/"fast.json").read_bytes())
        validation=json.loads((HERE/"validation.json").read_bytes())
        edges["process"]["counts"]["paren_1"]=1
        with self.assertRaises(ValueError):
            A["verify_edges"](data,validation,edges)


if __name__=="__main__":
    unittest.main()
