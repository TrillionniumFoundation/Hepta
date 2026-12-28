"""Recheck trajectories and independently exercise the indexed and line predicates."""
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
    "fast.json": "ce141c1fece62b351a6e1850ee4e8d09519a48f4fc5afb87f6f2154f03e95ba1",
    "flow-0.csv": "cc9a5e42868f447533c15bd3be34ad4cb4df93e4ed3752d8be15aa9a8077e214",
    "flow-1.csv": "fb65e39092678ab03488b4a05b237a29729749a1eeb155dc9a8fbfb19283dc5f",
    "index.hepta": "b1a7aa9b892f6401ce463b8209126f3b7b8c3c2be24fbbd946c4c9ff73592f7a",
    "inline.hepta": "ccc6919dbc2b5753cad2f66416d07696756a470f684dbec4241b97ae50d330b4",
    "combo.hepta": "6ea76a7c739706bd355dff8f5711f2ff257265c6032fc94df3419ec9e2e47150",
    "ablation.json": "c9adfbe107ef188282c471100faf71a72e5b872de8dcce5a8d36dbf1847b66a9",
    "reader-0.csv": "98b8275a5580bb22c1fc2b58c6dee858c0611fc5eb33bbfdd13a28ff58513f95",
    "reader-1.csv": "8a736d903286e895ff26e6eab004ead929bbc1cd6fe3de1d71f719286c26cf25",
    "validation.json": "fd04d670b90c1430e7006a97b673c2c93c561f5dbcc27548d8d5001b25fc0619",
    "controls.json": "506be6cdebdf01dd13a2107e174efba28b9894257877f6bef1654b64c5639441",
    "edges.json": "86d0dc513581bc18590e5ef454d7067479067635a3c908751686558b5b7e53f1"
}


MASK=(1<<64)-1
HIGH=0x8080808080808080


def digits(data):
    raw=int.from_bytes(data,"little")
    diff=(raw | raw+0x0606060606060606)^0x3030303030303030
    mixed=(diff | raw^0x3030303030303030)&0xf0f0f0f0f0f0f0f0
    bad=(mixed | mixed+0x7070707070707070)&HIGH
    return ((((bad&-bad)>>7)*0x0001020304050607)&MASK)>>56


def plain(words):
    return not any((v | v-0x2020202020202020)&HIGH for v in words)


def newline(words):
    def contains(v):
        probe=v^0x0a0a0a0a0a0a0a0a
        return (probe-0x0101010101010101)&~probe&HIGH
    return any(map(contains,words))


class ReaderScans(unittest.TestCase):
    def test_digits(self):
        for lane in range(7):
            for value in range(256):
                src=b"1"*lane+bytes([value])+b"9"*(6-lane)
                self.assertEqual(digits(src),7 if 48<=value<=57 else lane)

    def test_word_pairs(self):
        for lane in range(16):
            for value in range(256):
                src=b"v"*lane+bytes([value])+b"0"*(15-lane)
                words=[int.from_bytes(src[i:i+8],"little") for i in (0,8)]
                self.assertEqual(plain(words),32<=value<=127)
                self.assertEqual(newline(words),value==10)

    def test_controls(self):
        edges=json.loads((HERE/"edges.json").read_bytes())
        self.assertEqual(sum(edges["process"]["counts"].values()),16658)
        self.assertEqual(sum(edges["vm"]["counts"].values()),2436)
        self.assertEqual(edges["prior"],sha256((HERE.parent/"hia_records_lists"/"edges.py").read_bytes()).hexdigest())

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
                data["images"]["types"]=data["images"]["combo"]
            if label=="route":
                data["routes"]["rust"][1]="types"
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
        edges["process"]["counts"]["word_1"]=1
        with self.assertRaises(ValueError):
            A["verify_edges"](data,validation,edges)


if __name__=="__main__":
    unittest.main()
