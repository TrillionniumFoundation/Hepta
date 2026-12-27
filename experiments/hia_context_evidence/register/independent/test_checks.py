# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Verify retained bytes, structural refusals and a positive symbolic control."""
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def model_suite(plan, policy):
    import independent as m
    text, source, obj = m.read_inputs(plan, policy)
    decoded = m.decode(text)

    class ModelTests(unittest.TestCase):
        def test_00_reproduce_smt_and_report(self):
            report, queries = m.prove(text, source, obj)
            self.assertEqual(report, json.loads((HERE/"z3.json").read_bytes()))
            for name, query in queries.items():
                self.assertEqual(query, (HERE/(name+".smt2")).read_bytes())
                self.assertEqual(query.count(b"(declare-fun "), 6)
            self.assertEqual(report["abi"]["stack_frame_bytes"], 0)
            self.assertEqual(report["abi"]["ret_reads_caller_address_bytes"], 8)
            self.assertEqual(report["abi"]["written"],
                             ["r10","r11","r8","rax","rcx","rdx","rsi"])

        def test_input_and_source_pins(self):
            for h in (text.hex().upper(), text.hex()+" ", text[1:].hex(), "00"*len(text), None):
                with self.assertRaises(ValueError):
                    m.parse_record(json.dumps({"text_hex":h}).encode())
            with self.assertRaisesRegex(ValueError, "duplicate member"):
                m.parse_record(b'{"text_hex":"","text_hex":""}')
            with self.assertRaisesRegex(ValueError, "source identity"):
                m.source_value(source+b"\n", [])
            with patch.object(m, "tool", side_effect=AssertionError("unexpected disassembler")):
                for at in range(len(text)):
                    changed = bytearray(text)
                    changed[at] ^= 1
                    with self.assertRaisesRegex(ValueError, "text identity"):
                        m.decode(changed)

        def test_elf_and_metadata(self):
            self.assertEqual(m.digest(obj), m.OBJECT_PIN)
            with self.assertRaisesRegex(ValueError, "object identity"):
                m.check_container(obj[:-1],text)
            with self.assertRaisesRegex(ValueError, "object text differs"):
                m.check_container(obj,bytes(m.SIZE))
            for field, val in (("object_hex","00"*744),("text_bytes",85),("result","rbx")):
                data = json.loads(Path(plan).read_bytes())
                data[field] = val
                with self.assertRaises(ValueError):
                    m.parse_record(json.dumps(data).encode())

        def test_missing_or_changed_disassembly(self):
            for response in ("", "0:\t00\tret\n", "0:\t49 c7 c3 ff ff ff ff\tmov r11,0xffffffffffffffff\n"):
                with patch.object(m, "tool", return_value=response), self.assertRaises(ValueError):
                    m.decode(text)

        def test_invalid_operands_and_control_flow(self):
            words = [m.z.BitVec(k,64) for k in m.ARGS]
            for op, operands in [
                ("mov",("rax","QWORD PTR [rsp]")), ("mov",("QWORD PTR [rsp]","rax")),
                ("mov",("rbx","rdi")), ("mov",("rbp","rdi")), ("sub",("rsp","rcx")),
                ("mov",("r12","rdx")), ("mov",("rdi","r11")), ("cmp",("r10","r8")),
                ("mov",("eax","0x3")), ("add",("eax","edi")), ("cmova",("rsi","rdi")),
                ("push",("rbp",)), ("ret",()), ("jmp",("0x10",)), ("call",("0x0",)),
            ]:
                with self.subTest(op=op,args=operands), self.assertRaises(ValueError):
                    m.machine([(0,op,operands),*decoded[1:]], words)
            with self.assertRaisesRegex(ValueError, "final ret"):
                m.machine(decoded[:-1], words)

        def test_concrete_boundaries_and_counterexample(self):
            words = [m.z.BitVec(k,64) for k in m.ARGS]
            def concrete(expr, args):
                pairs = [(w, m.z.BitVecVal(v,64)) for w,v in zip(words,args,strict=True)]
                return m.z.simplify(m.z.substitute(expr, *pairs)).as_long()
            result, _ = m.machine(decoded,words)
            high = m.MAX
            for inputs, target in [
                (m.WITNESS,1), ((100,0,90,0,0,10),2), ((100,90,90,0,0,10),0),
                ((100,1,2,high,high,1),0), ((100,high-1,20,5,0,1),2),
                ((100,10,1,0,0,0),0), ((100,10,1,0,0,101),0),
                ((high,1,2,0,0,1),0), ((high-1,1,2,high-4,0,1),2),
            ]:
                self.assertEqual(concrete(result,inputs),target)
            pos,op,args = decoded[-2]
            self.assertEqual((pos,op,args), (81,"cmovbe",("rax","rcx")))
            faulty,_ = m.machine([*decoded[:-2],(pos,"cmovb",args),decoded[-1]],words)
            self.assertEqual(concrete(faulty,m.WITNESS),0)

    return ModelTests


def solver_suite():
    import replay as c

    class SolverTests(unittest.TestCase):
        def test_replay_and_cross_solver_agreement(self):
            report = c.replay(HERE)
            self.assertEqual(report,json.loads((HERE/"cvc5.json").read_bytes()))
            self.assertEqual(report["queries"],json.loads((HERE/"z3.json").read_bytes())["queries"])
            self.assertEqual({k:v["result"] for k,v in report["queries"].items()},
                             {"register":"unsat","compact":"unsat","counterexample":"sat"})

        def test_digest_rejection(self):
            for name in c.PINS:
                data = (HERE/(name+".smt2")).read_bytes()
                with self.assertRaisesRegex(ValueError, "identity mismatch"):
                    c.checked(name,data+b"\n")

        def test_forbidden_or_incomplete_commands(self):
            data = (HERE/"register.smt2").read_text()
            for query in (data.partition("(check-sat)")[0], data+"(exit)\n", data+"(check-sat)\n"):
                with self.assertRaises(ValueError):
                    c.solve(query)
    return SolverTests


if __name__ == "__main__":
    if len(sys.argv)==4 and sys.argv[1]=="model":
        tests = model_suite(*sys.argv[2:])
    elif sys.argv[1:]==["solver"]:
        tests = solver_suite()
    else:
        raise SystemExit("test_checks.py model PLAN_JSON POLICY_SOURCE | solver")
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(tests)
    sys.exit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1)
