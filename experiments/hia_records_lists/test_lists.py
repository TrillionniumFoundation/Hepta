"""Recheck trajectories and independently exercise the packed word writes."""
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
    "fast.json": "f51fad26b74e23c65f79970c2491a99dfe2122c32a1c1a02d69cad1a7e2f58e0",
    "flow-0.csv": "94972a8afd33d7ea476e5cf5028c325382a078e69aa6b100e85ba0a96f7a8346",
    "flow-1.csv": "5de00e213e7e4566e153a430c5478c10100c1dc7d335b97922822efb69b5713a",
    "types.hepta": "76011b1b5fab7a014737f68f567c5d137f40f056af154b78e5308cb6d205561d",
    "suffix.hepta": "c41f9a9c5c9b2fdd7814190912b1e78fee173c41b096a1ef71a34d9ef137f967",
    "join.hepta": "e83b91ca845790c3b8fe18b34174892c68d288b1c0a13aa3d0205a1f1714f01b",
    "ablation.json": "eb6588fc6edf601328a1cb2787f43dfdd45b55383bb4731050025969d6af4dfa",
    "reader-0.csv": "632ddc8366fe61e70aef19dc84929bb5aa26f4518478c41f996ce5cde0f6c685",
    "reader-1.csv": "5bf456647ac03b3d1fe7b2834f1e39ca9389692e0fd13d98284f791012fd632a",
    "validation.json": "a911aaf9fc06bc844dfb989eb1b804f7a0c1424550ede7b39f7654bd761eca45",
    "controls.json": "055e6c49f65d06328a3d33542b391c7690a4ed4682fde092b55a98f412317719",
    "edges.json": "132139fc4bdd060505adf27001c81fa70fa1cb57bdbd34d4a992602fdd914542"
}


def pack_name(prefix,name,suffix):
    words=bytearray(prefix+b"?"*(len(name)+2))
    end=len(words)
    shift=(6-len(name))*8
    old=int.from_bytes(words[-8:],"little") & ((1<<shift)-1)
    src=int.from_bytes((name+suffix)[:8],"little")
    merged=old | ((((src<<8)|34)<<shift)&0x00ffffffffffffff) | 0x2200000000000000
    words[end-8:]=merged.to_bytes(8,"little")
    return words


class CompactLists(unittest.TestCase):
    def test_write(self):
        for width in range(1,7):
            name=b"v"+b"0"*(width-1)
            for i in range(8):
                prior=bytes(range(255-i))
                for tail in (b"AAAAAAAA",b"\x00"*8,b"\xff"*8):
                    self.assertEqual(pack_name(prior,name,tail),prior+b'"'+name+b'"')

    def test_overlaps(self):
        for name in (b"a",b"v12",b"v123456",b"b234"):
            for tag in (b"u64",b"mutbuf",b"readbuf",b"bool",b"u8",b"u32",b"usize"):
                expected=json.dumps(dict(name=name.decode(),type=tag.decode()),separators=(",",":")).encode()
                buf=bytearray(b"!"*len(expected))
                loc=9+len(name)
                buf[:8]=b'{"name":'
                buf[8:16]=(b'"'+name+b"?"*8)[:8]
                tail=b'","type":"'+tag+b'"}'
                buf[loc:loc+8]=tail[:8]
                buf[loc+5:loc+13]=tail[5:13]
                buf[loc+4+len(tag):]=tail[-8:]
                self.assertEqual(buf,expected)

    def test_controls(self):
        edges=json.loads((HERE/"edges.json").read_bytes())
        self.assertEqual(sum(edges["process"]["counts"].values()),12256)
        self.assertEqual(sum(edges["vm"]["counts"].values()),1518)
        self.assertEqual(edges["prior"],sha256((HERE.parent/"hia_records_pairs"/"edges.py").read_bytes()).hexdigest())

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
                data["images"]["paired"]=data["images"]["join"]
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
        edges["process"]["counts"]["type_1"]=1
        with self.assertRaises(ValueError):
            A["verify_edges"](data,validation,edges)


if __name__=="__main__":
    unittest.main()
