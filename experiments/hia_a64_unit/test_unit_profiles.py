"""Offline regression checks for explicit unit, local, signed and executable modes."""
import json
from pathlib import Path
import sys
import unittest

HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
import qualify_unit as q
from qualify_arm import checked, pin, record


class UnitTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=json.loads(checked(HERE/"observation.json",
                                     "f9d01e8c9839636dac3d052a772b4d80df3fa4cd9c01bad66c0e08a8e19a4531"))
        cls.rows={r["path"]:r for r in cls.data["cases"]}

    def test_compiler(self):
        raw=checked(HERE/"unit.hepta",q.SOURCE)
        self.assertEqual(raw,q.author.assembly())
        self.assertEqual(pin(q.author.src.oracle(raw)),q.PRODUCT)
        for name,digest in self.data["sources"].items():
            checked(HERE/name,digest)
        for i in range(4):
            self.assertEqual(self.data["tools"]["stage"+str(i)],q.PRODUCT)
        self.assertEqual(self.data["tools"]["x86-to-arm"],q.BRIDGE)
        self.assertEqual(len(self.data["calls"]),79)
        program=q.author.src.asm.assemble_program(raw)
        self.assertLessEqual(max(len(b["params"]) for f in program.as_dict()["functions"] for b in f["blocks"]),16)

    def test_original_inputs(self):
        self.assertEqual(len(self.rows),28)
        for path,kind,raw in q.cases():
            with self.subTest(path=path):
                row=self.rows[path]
                self.assertEqual((kind,record(raw)),(row["kind"],row["input"]))
                obj=q.prepare(raw,kind=kind)
                self.assertEqual(record(obj),row["output"])
                self.assertEqual(obj[16:20],(b"\x02" if kind=="exec" else b"\x01")+b"\x00\xb7\x00")
                calls=[r for r in self.data["calls"] if r["label"]==path]
                self.assertEqual({c["tool"] for c in calls},{"stage3","x86-to-arm"})
                self.assertTrue(all(c["output"]==row["output"] for c in calls))

    def test_signed_and_multi_result(self):
        signed=[r["trial"] for r in self.rows.values() if r["kind"]=="signed"]
        self.assertEqual(sum(t["cases"] for t in signed),1024)
        self.assertEqual(sum(sum(t["traps"].values()) for t in signed),104)
        component=self.rows["examples/hia_bootstrap/components.hepta"]["trial"]
        self.assertEqual(component["cases"],27)
        self.assertEqual(component["object"]["local_functions"],30)
        self.assertEqual(component["object"]["text"],component["linked"]["text"])
        self.assertEqual(self.data["dedicated_trial_cases"],1809)
        self.assertEqual(len(list(q.trials.component_cases())),27)

    def test_normalizer(self):
        proof=[r for r in self.data["calls"] if r["tool"]=="normalizer"]
        self.assertEqual([r["status"] for r in proof],[0,2,86,86])
        self.assertEqual(proof[0]["input"],dict(bytes=588448,sha256=q.REQUEST))
        self.assertEqual(proof[0]["output"],dict(bytes=587373,sha256=q.BODY))
        old,=[r for r in self.data["calls"] if r["tool"]=="old-x86"]
        self.assertEqual((old["status"],old["output"]),(2,record(b"")))

    def test_rejections(self):
        for label,raw in q.controls().items():
            kind="signed" if b"program.v6" in raw else "exec" if b"selfhost_exec" in raw else "local"
            with self.subTest(key=label),self.assertRaises(ValueError):
                q.prepare(raw,kind=kind)
            call,=[r for r in self.data["calls"] if r["label"]==label]
            self.assertEqual((call["input"],call["output"],call["status"]),(record(raw),record(b""),2))

    def test_mode_separation(self):
        found=set()
        kinds={"signed","exec","local","scalar"}
        for _,kind,raw in q.cases():
            if kind in found:
                continue
            found.add(kind)
            for other in kinds-{kind}:
                with self.subTest(kind=kind,other=other),self.assertRaises(ValueError):
                    q.prepare(raw,kind=other)
        self.assertEqual(found,kinds)


if __name__=="__main__":
    unittest.main()
