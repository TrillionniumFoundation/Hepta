"""Offline replay for local symbols, code identity and slot ABI controls."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import qualify_local as q
from qualify_arm import checked, pin, record


class LocalTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data = json.loads(checked(HERE/"observation.json",
                                      "718b63d93650022a14bb3e263598319719e28d2c08e4a592618018e6b9d8a857"))
        cls.cases = q.samples()

    def test_compiler(self):
        raw = checked(HERE/"local.hepta",q.SOURCE)
        self.assertEqual(raw,q.author.assembly())
        self.assertEqual(pin(q.author.src.oracle(raw)),q.PRODUCT)
        self.assertEqual(self.data["tools"]["x86-to-arm"],q.BRIDGE)
        self.assertEqual(len(self.data["calls"]),68)
        for i in range(4):
            self.assertEqual(self.data["tools"]["stage"+str(i)],q.PRODUCT)
        for name,digest in self.data["sources"].items():
            checked(HERE/name,digest)

    def test_all_local_symbols(self):
        for key,row in self.data["records"].items():
            with self.subTest(key=key):
                path,raw = self.cases[key]
                self.assertEqual((path,record(raw)),(row["path"],row["source"]))
                obj = q.prepare(raw)
                doc,names = q.trial.admission(raw)
                text,offsets = q.trial.encode(doc)
                sizes = [b-a for a,b in zip(offsets,offsets[1:]+[len(text)],strict=True)]
                symbols=dict(zip(names,zip(offsets,sizes,strict=True),strict=True))
                self.assertEqual(q.trial.inspect_elf(obj,".text",text,symbols),row["object"])
                self.assertEqual(row["linked"]["text"],record(text))
                self.assertEqual(row["symbols"],names)
                self.assertEqual(row["linked"]["local_functions"],len(names))

    def test_workloads(self):
        records = {**self.data["records"],"arithmetic":self.data["arithmetic"]}
        self.assertEqual(sum(r["cases"] for r in records.values()),854)
        self.assertEqual(sum(r["traps"] for r in records.values()),36)
        for key,row in records.items():
            with self.subTest(key=key):
                cases = list(q.trial.workloads(key))
                self.assertEqual(row["cases"],len(cases))
                self.assertEqual(row["traps"],sum(c[2] is None for c in cases))
                self.assertTrue(all(c[0] in row["symbols"] for c in cases))
                self.assertEqual(row["checked_output_prefix_bytes"],200 if key=="affine159" else None)

    def test_refusals(self):
        self.assertEqual(len(self.data["records"]),14)
        self.assertEqual(set(self.data["refusals"]),set(self.cases)-set(self.data["records"]))
        rejected={**q.controls(),**{k:self.cases[k][1] for k in self.data["refusals"]}}
        for key,raw in rejected.items():
            with self.subTest(key=key),self.assertRaises(ValueError):
                q.prepare(raw)
            call, = [r for r in self.data["calls"] if r["tool"]=="stage3" and r["input"]==record(raw)]
            self.assertEqual((call["status"],call["output"]),(2,record(b"")))

    def test_symbol_and_text_mutations(self):
        raw=self.cases["slot"][1]
        doc,names=q.trial.admission(raw)
        text,_=q.trial.encode(doc)
        obj=q.prepare(raw)
        symbols={names[0]:(0,len(text))}
        for offset in (0,18,64,64+len(text)-1):
            edited=bytearray(obj)
            edited[offset]^=1
            with self.subTest(offset=offset),self.assertRaises(ValueError):
                q.trial.inspect_elf(bytes(edited),".text",text,symbols)
        with self.assertRaises(ValueError):
            q.trial.inspect_elf(obj,".text",text,{"wrong":(0,len(text))})

    def test_mode_separation(self):
        with self.assertRaises(ValueError):
            q.prepare(self.cases["scan"][1],executable=True)
        with self.assertRaises(ValueError):
            q.prepare((HERE.parent/"hia_a64_binding/keep.hepta").read_bytes())
        with self.assertRaises(ValueError):
            q.prepare((q.author.src.ROOT/"experiments/hia_assembler_android/sum.hepta").read_bytes())


if __name__=="__main__":
    unittest.main()
