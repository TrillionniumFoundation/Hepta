"""Offline checks for the explicit AAPCS64 scalar object experiment."""
from __future__ import annotations

import json
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import qualify_export as q
from read_export import compare, bind_arm64_scalar_object, OBJECT_TARGET
from qualify_arm import pin, checked, record


class ExportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.cases = q.samples()
        cls.audit = json.loads(checked(HERE/"observation.json",
                                        "99a9a66400e95ea064c1261d69332ef62d9e45f7ba44e2aeff3b2070a42f06a8"))
        cls.rows = {r["key"]:r for r in cls.audit["records"]}

    def test_source_and_bridges(self):
        raw = checked(HERE/"export.hepta",q.SOURCE)
        self.assertEqual(raw,q.author.assembly())
        doc = q.author.src.asm.assemble_program(raw).as_dict()
        self.assertLessEqual(max(len(b["params"]) for f in doc["functions"] for b in f["blocks"]),16)
        self.assertEqual(pin(q.author.src.oracle(raw)),q.PRODUCT)
        for name,digest in self.audit["sources"].items():
            checked(HERE/name,digest)
        for stage in range(4):
            self.assertEqual(self.audit["tools"]["stage"+str(stage)],q.PRODUCT)
        self.assertEqual(self.audit["tools"]["x86-to-arm"],q.BRIDGE)
        self.assertEqual(len(self.audit["calls"]),55)

    def test_all_objects(self):
        self.assertEqual(set(self.cases),set(self.rows))
        for key,(path,raw) in self.cases.items():
            row = self.rows[key]
            with self.subTest(key=key):
                self.assertEqual((row["path"],row["source"]),(path,record(raw)))
                obj = q.prepare(raw)
                self.assertEqual(record(obj),row["object"])
                bound = bind_arm64_scalar_object(obj,row["symbol"],OBJECT_TARGET)
                self.assertEqual(record(bound.text),row["text"])
                self.assertEqual(bound.binding["imports"],[])
                self.assertEqual(bound.binding["relocations"],[])
                self.assertEqual(bound.binding["nonexecuting_stack_note"],True)
                result = compare(raw,bound.text)
                self.assertEqual(result["result"],"unsat")
                for k in ("instructions","stack_bytes","text_sha256","core_sha256","local_stack_offsets"):
                    self.assertEqual(result[k],row["linked_function"][k])
                native = row["public_object_check"]
                self.assertEqual(native["status"],"unsupported" if key=="adjust" else "smt_validated_not_executed")
                self.assertEqual(len(native["obligations"]),0 if key=="adjust" else 5)
                self.assertTrue(all(r["result"]==r["expected"] for r in native["obligations"]))

    def test_tables_and_refutation(self):
        self.assertEqual(sum(len(q.expected(k)) for k in self.cases),66560)
        for key,row in self.rows.items():
            self.assertEqual(record(q.expected(key)),row["table"])
        self.assertEqual(q.expected("baseline"),q.expected("candidate"))
        self.assertTrue(all(a!=b for a,b in zip(q.expected("negative"),q.expected("candidate"),strict=True)))
        obj = q.prepare(self.cases["negative"][1])
        text = bind_arm64_scalar_object(obj,"affine",OBJECT_TARGET).text
        result = compare(self.cases["candidate"][1],text)
        self.assertEqual(result["result"],"sat")
        self.assertNotEqual(result["counterexample"]["actual"],result["counterexample"]["expected"])
        self.assertEqual(result["text_sha256"],self.audit["refuted"]["text_sha256"])

    def test_machine_refuses_structural_mutations(self):
        raw = self.cases["sum"][1]
        obj = q.prepare(raw)
        text = bind_arm64_scalar_object(obj,"combine",OBJECT_TARGET).text
        for off in (0,8,12,len(text)-4):
            with self.subTest(off=off),self.assertRaises(ValueError):
                compare(raw,text[:off]+bytes(4)+text[off+4:])
        for off in (0,16,18,len(obj)-1):
            damaged = bytearray(obj)
            damaged[off] ^= 1
            with self.subTest(off=off),self.assertRaises(ValueError):
                bind_arm64_scalar_object(bytes(damaged),"combine",OBJECT_TARGET)

    def test_mode_separation_and_negative_sources(self):
        sample = self.cases["sum"][1]
        with self.assertRaises(ValueError):
            q.prepare(sample,executable=True)
        echo = (HERE.parent/"hia_a64_binding/keep.hepta").read_bytes()
        with self.assertRaises(ValueError):
            q.prepare(echo)
        self.assertEqual(q.prepare(echo,executable=True),q.author.bind.oracle(echo))
        negatives = q.controls(sample)
        self.assertEqual(len(negatives),self.audit["negative_controls"])
        for key,bad in negatives.items():
            with self.subTest(key=key),self.assertRaises(ValueError):
                q.prepare(bad)
            call, = [r for r in self.audit["calls"] if r["label"]==key]
            self.assertEqual((call["input"],call["status"],call["output"]),(record(bad),2,record(b"")))

    def test_boundaries(self):
        for key,raw in q.boundaries().items():
            with self.subTest(key=key):
                obj = q.prepare(raw)
                text = bind_arm64_scalar_object(obj,"probe",OBJECT_TARGET).text
                proof = compare(raw,text)
                self.assertEqual(proof["result"],"unsat")
                self.assertEqual(proof["text_sha256"],self.audit["additional_semantic_checks"][key]["text_sha256"])

    def test_inventory(self):
        report = json.loads(checked(HERE/"inventory.json",
                                    "5a5d3e46961d9807e4193838877ed80335f4d8850ebe4f6eeeb9a2c83bec1a80"))
        self.assertEqual(report["counts"],{"direct":432,"object":5,"unsupported":19})
        self.assertEqual(report["raw_statuses"],{"0":437,"2":19})
        self.assertEqual(report["host_rewritten_inputs"],0)
        self.assertEqual(report["explicit_selfhost_exec"],85)
        self.assertEqual(report["binding_sha256"],q.INVENTORY)
        self.assertEqual(report["new_objects"],[row["path"] for row in self.audit["records"]])
        checked(HERE/"export_inventory.py",report["driver_sha256"])
        checked(HERE/"checked_export.py",report["checked_api_sha256"])


if __name__=="__main__":
    unittest.main()
