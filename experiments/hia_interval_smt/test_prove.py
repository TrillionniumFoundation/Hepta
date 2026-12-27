"""Check provenance, decoding guards and query binding without executing a target."""
import json
from pathlib import Path
import sys
import unittest

if __package__ in (None,""):
    sys.path.insert(0, str(Path(__file__).resolve().parent))

    import isa
    import prove
    import subject as s
else:
    from . import isa, prove, subject as s


def check_bytes(abi, code):
    leaf = isa.Leaf(isa.Circuit("test"), abi)
    leaf.translate(bytes(code))
    return leaf


class TestIntervalProof(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.inputs = s.files()
        cls.texts = s.bodies(cls.inputs)
        cls.common, cls.tests = prove.cases()

    def test_coverage_and_abi(self):
        for name, (_,abi,count) in s.BODIES.items():
            raw = self.texts[name]
            leaf = check_bytes(abi, raw)
            self.assertEqual(len(leaf.trace),count)
            self.assertEqual([i for a,b,_ in leaf.trace for i in range(a,b)], list(range(len(raw))))
            self.assertIn(0, leaf.written)
            self.assertLessEqual(leaf.written, isa.ABI[abi][1])
            self.assertEqual(leaf.trace[-1][-1],"ret")

    def test_actual_nonvolatile_write(self):
        for name, (_,abi,_) in s.BODIES.items():
            raw = bytearray(self.texts[name])
            if abi=="arm":
                # Change only the MOVZ destination, including x18 and link register.
                for bad in (18,19,29,30,31):
                    raw[0] = raw[0] & 0xe0 | bad
                    with self.assertRaisesRegex(ValueError,"ABI write"):
                        check_bytes(abi,raw)
            else:
                self.assertEqual(raw[10], 0xb8)
                # MOV EAX,4 -> MOV EBX,4 or MOV ESP,4.
                for bad in (0xbb,0xbc):
                    raw[10] = bad
                    with self.assertRaisesRegex(ValueError,"ABI write"):
                        check_bytes(abi,raw)
                if abi=="win":
                    raw[10] = 0xbe  # RSI is nonvolatile on Windows.
                    with self.assertRaisesRegex(ValueError,"ABI write"):
                        check_bytes(abi,raw)

    def test_memory_flags_and_terminators(self):
        for name,(_,abi,_) in s.BODIES.items():
            raw = self.texts[name]
            leaf = check_bytes(abi,raw)
            for other in (raw[:-1], raw[:-4], raw+raw[-4:]):
                with self.assertRaises(ValueError):
                    check_bytes(abi,other)
            bad = bytearray(raw)
            if abi=="arm":
                bad[:4] = bytes.fromhex("000040f9")  # LDR
                op = "csel.11"
            else:
                pc = next(a for a,_,tag in leaf.trace if tag=="cmp")
                bad[pc+2] &= 0x3f
                op = "cmov.13"
            with self.assertRaises(ValueError):
                check_bytes(abi,bad)
            pos = next(a for a,_,tag in leaf.trace if tag==op)
            with self.assertRaisesRegex(ValueError, "undefined flags"):
                check_bytes(abi,raw[pos:])

    def test_input_receipt_and_core_binding(self):
        changed = self.inputs.copy()
        changed["choices/model.py"] = changed["choices/model.py"].replace(b"04fce7d2", b"05fce7d2", 1)
        with self.assertRaisesRegex(ValueError, "recorded body mismatch"):
            s.bodies(changed)
        changed = self.inputs.copy()
        changed["source/interval27.hepta"] = changed["source/interval27.hepta"].replace(
            b"compare.le", b"compare.lt", 1)
        with self.assertRaisesRegex(ValueError, "v2 bytes"):
            s.cores(changed)

    def test_no_assumptions_and_controls(self):
        self.assertEqual(sum(t[0]=="unsat" for t in self.tests.values()),7)
        self.assertEqual(sum(t[0]=="sat" for t in self.tests.values()),24)
        for name, (expected,_,_,row) in self.tests.items():
            raw = prove.render(self.common,self.tests,name)
            self.assertEqual(raw.count(b"(declare-fun "),3)
            self.assertEqual(raw.count(b"(assert "),1)
            self.assertEqual(raw.count(b"(check-sat)"),1)
            if expected=="unsat":
                self.assertIn(b"(assert (or (distinct ",raw)
            else:
                self.assertIn(b"(assert (and (= p ",raw)
                self.assertNotEqual(row["correct"],row["mutated"])

    def test_reject_incomplete_unknown_or_reordered_status(self):
        expected = [v[0] for v in self.tests.values()]
        for bad in (expected[:-1],expected+["sat"],["unknown"]+expected[1:],expected[::-1]):
            with self.assertRaises(ValueError):
                prove.check(self.tests,("\n".join(bad)+"\n").encode())

    def test_observation_describes_same_queries(self):
        actual = json.loads(Path(__file__).with_name("observed.json").read_bytes())
        self.assertTrue(actual.pop("standalone"))
        self.assertEqual(actual.pop("z3"),"4.15.4.0")
        self.assertEqual(actual.pop("cvc5"),"1.3.1")
        self.assertTrue(actual["solver_invoked"])
        actual["solver_invoked"] = False
        for row in actual["tests"]:
            self.assertEqual(row.pop("z3"),row["expected"])
            self.assertEqual(row.pop("cvc5"),row["expected"])
        self.assertEqual(actual, prove.index(self.common,self.tests))


if __name__=="__main__":
    unittest.main()
