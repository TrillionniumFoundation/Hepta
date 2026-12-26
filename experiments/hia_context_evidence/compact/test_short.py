# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Positive and negative controls. No object file is linked, loaded or called."""
import io
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))


def model_tests(path):
    import independent_short as model
    with path.open("rb") as record:
        obj = model.read_object(record)

    class ModelTests(unittest.TestCase):
        def test_exact_object_matches_published_query_and_report(self):
            report, query = model.check(obj)
            self.assertEqual(query, (HERE / "short-direct.smt2").read_bytes())
            self.assertEqual(report, json.loads((HERE / "short-z3.json").read_bytes()))
            self.assertEqual(report["disagreement"], "unsat")
            self.assertEqual(query.count(b"(declare-fun "), 6)
            self.assertNotIn(b"arbitrary_probe", query)

        def test_pin_precedes_binutils(self):
            with patch.object(model, "tool", side_effect=AssertionError("unexpected tool")):
                for at in (0, 64, 64 + 693, len(obj)-1):
                    altered = bytearray(obj)
                    altered[at] ^= 1
                    with self.assertRaisesRegex(ValueError, "object pin"):
                        model.disassemble(bytes(altered))
                    with self.assertRaisesRegex(ValueError, "object pin"):
                        data = json.dumps({"object_hex": altered.hex()}).encode()
                        model.read_object(io.BytesIO(data))

        def test_ambiguous_or_incomplete_input(self):
            for record in (b'{"object_hex":"00","object_hex":"ff"}', b'{}',
                           b'{"object_hex":null}', b' ' * 16385):
                with self.assertRaises(ValueError):
                    model.read_object(io.BytesIO(record))

        def test_frame_return_and_memory_controls(self):
            decoded = model.disassemble(obj)
            for pc, replacement, expected in (
                (4, (11, "sub", ["rsp", "0x410"]), "frame allocation"),
                (0x30A, (0x30E, "call", ["0"]), "private ABI"),
                (0x2AC, (0x2B3, "mov", ["QWORD PTR [rdx+0x8]", "rax"]), "result pointer"),
                (0x2C3, (0x2CA, "mov", ["QWORD PTR [rbp+0x8]", "rax"]), "data overlaps"),
                (0x2C0, (0x2C3, "mov", ["rbx", "rdi"]), "register write"),
            ):
                with self.subTest(pc=pc), self.assertRaisesRegex(ValueError, expected):
                    model.problem({**decoded, pc:replacement})

        def test_too_strict_threshold_has_a_concrete_counterexample(self):
            # Change only the in-memory symbolic comparison: '<=' becomes '<'.
            decoded = model.disassemble(obj)
            nxt, op, operands = decoded[0x1F3]
            self.assertEqual(op, "setbe")
            decoded[0x1F3] = (nxt, "setb", operands)
            solver, _ = model.problem(decoded)
            for name, value in zip(("d","p","l","pfee","lfee","gain"),
                                   (100, 90, 0, 0, 0, 10), strict=True):
                solver.add(model.z.BitVec(name, 64) == value)
            self.assertEqual(solver.check(), model.z.sat)

    return ModelTests


def replay_tests():
    import replay_short as replay
    query = (HERE / "short-direct.smt2").read_bytes()

    class ReplayTests(unittest.TestCase):
        def test_pinned_replay(self):
            outcome = replay.replay(query)
            self.assertEqual(outcome, json.loads((HERE / "short-cvc5.json").read_bytes()))
            self.assertEqual(outcome["query_sha256"],
                             json.loads((HERE / "short-z3.json").read_bytes())["query_sha256"])
            self.assertEqual(outcome["disagreement"], "unsat")

        def test_refuse_changed_bytes_or_missing_command(self):
            with self.assertRaisesRegex(ValueError, "identity mismatch"):
                replay.replay(query + b"\n")
            text = query.decode("ascii")
            for altered in (text.partition("(check-sat)")[0], text+"(check-sat)\n", text+"(exit)\n"):
                with self.assertRaises(ValueError):
                    replay.solve(altered)

        def test_positive_satisfiable_control(self):
            source = "".join(f"(declare-fun w{i} () (_ BitVec 64))\n" for i in range(6))
            self.assertEqual(replay.solve(source+"(assert (= w1 w0))\n(check-sat)\n"), "sat")

    return ReplayTests


if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "model":
        tests = model_tests(Path(sys.argv[2]))
    elif sys.argv[1:] == ["solver"]:
        tests = replay_tests()
    else:
        raise SystemExit("test_short.py model OBJECT_JSON | solver")
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(tests)
    sys.exit(0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1)
