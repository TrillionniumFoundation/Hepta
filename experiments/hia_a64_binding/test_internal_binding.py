"""Offline tests for the opt-in constant-only void function."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import qualify_binding as q
from qualify_arm import pin, checked


class BindingTests(unittest.TestCase):
    def setUp(self):
        self.sample = checked(HERE/"keep.hepta", q.SAMPLE)
        self.record = json.loads(checked(HERE/"observation.json",
                                        "68f634333c1bb9f7aba7de0aa28f661e9caf5a8dd969fe1ec60369df5e17cc99"))

    def test_source_and_previous_limits(self):
        raw = checked(HERE/"binding.hepta",q.SOURCE)
        self.assertEqual(q.author.assembly(), raw)
        doc = q.author.src.asm.assemble_program(raw).as_dict()
        self.assertLessEqual(max(len(b["params"]) for f in doc["functions"] for b in f["blocks"]), 16)
        self.assertEqual(pin(q.author.src.oracle(raw)),q.PRODUCT)
        for i in range(4):
            self.assertEqual(self.record["tools"]["stage"+str(i)],q.PRODUCT)
        for name, digest in self.record["sources"].items():
            checked(HERE/name,digest)

    def test_binding_bytes_and_one_bit_control(self):
        alternate = self.sample.replace(b"81985529216486895",b"81985529216486894")
        a, b = q.prepare(self.sample), q.prepare(alternate)
        self.assertEqual(pin(a),q.APP)
        self.assertEqual(pin(b),q.CHANGE)
        edits = [i for i,(x,y) in enumerate(zip(a,b,strict=True)) if x != y]
        self.assertEqual(edits,self.record["edited_offsets"])
        self.assertEqual(edits,[8464])
        self.assertEqual((a[8464] ^ b[8464]).bit_count(),1)
        for label,raw,data in (("sample",self.sample,a),("control",alternate,b)):
            self.assertEqual(q.audit_tail(raw,data,label),self.record[label])

    def test_decoder_rejects_structure_changes(self):
        image = q.prepare(self.sample)
        pos = self.record["sample"]["offset"]
        for field in [0, 18, 96, pos, pos+12, pos+16, pos+20, pos+80, len(image)-1]:
            change = bytearray(image)
            change[field] ^= 1
            with self.subTest(offset=field), self.assertRaises(ValueError):
                q.unpack(change,pos)

    def test_all_case_constants(self):
        self.assertEqual(len(self.record["records"]),6)
        for item in self.record["records"]:
            raw = checked(q.author.src.ROOT/item["name"],item["source"]["sha256"])
            program = q.author.src.asm.assemble_program(raw).as_dict()
            body = program["functions"][-1]
            self.assertEqual(body["name"],"adapter_binding")
            values = [ins["attrs"]["value"] for ins in body["blocks"][0]["ops"]]
            self.assertEqual(item["values"],values)
        self.assertEqual(sum(len(r["values"]) for r in self.record["records"]),65)

    def test_negative_controls(self):
        for key,raw in q.controls(self.sample).items():
            with self.subTest(case=key), self.assertRaises(ValueError):
                q.prepare(raw)
        with self.assertRaises(ValueError):
            q.author.named.oracle(self.sample)
        with self.assertRaisesRegex(ValueError,"explicit selfhost_exec"):
            q.prepare(self.sample.replace(b"selfhost_exec",b"data"))

    def test_inventory(self):
        inventory = json.loads(checked(HERE/"inventory.json",
                                      "869ddc6704795994e60217631d15d7d8458b3943846382fb9b7355ad8b55dbbb"))
        self.assertEqual(inventory["counts"],{"direct":432, "unsupported":24})
        self.assertEqual(inventory["raw_statuses"],{"0":432, "2":24})
        self.assertEqual(inventory["host_rewritten_inputs"],0)
        self.assertEqual(inventory["explicit_selfhost_exec"],85)
        self.assertEqual(inventory["newly_direct"],[r["name"] for r in self.record["records"]])
        checked(HERE/"binding_inventory.py",inventory["driver_sha256"])
        checked(HERE/"checked_binding.py",inventory["checked_api_sha256"])

    def test_boundaries(self):
        for amount in (0,64):
            raw = q.capacity(self.sample,amount)
            row = q.audit_tail(raw,q.prepare(raw),"limit")
            self.assertEqual(row["values"],list(range(amount)))


if __name__ == "__main__":
    unittest.main()
