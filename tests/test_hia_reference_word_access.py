"""Complete source inverses and independent finite reference-access semantics."""
import ast
import copy
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from hepta.hia_agent_assembly import render_assembly
from tools.hia_reference_word_access import (
    ORIGINALS, PROFILES, TARGETS, compose, helper_source, parent_document,
    rendered, restore,
)
from tools.hia_reference_word_controls import Case, MASK, Observer, Shift, cases, checked_shift, oracle

ROOT = Path(__file__).resolve().parents[1]


class ReferenceWordAccessTests(unittest.TestCase):
    def test_complete_original_profiles_inverse_and_physical_author_products(self):
        for profile, spec in PROFILES.items():
            parent = parent_document(profile)
            current = compose(profile)
            self.assertEqual(restore(current, profile), parent)
            self.assertEqual((ROOT / spec["output"]).read_bytes(), rendered(profile))
            self.assertEqual(render_assembly(restore(current, profile)),
                             render_assembly(parent))
            unchanged = copy.deepcopy(current)
            unchanged["module"] = parent["module"]
            for index, fn in enumerate(unchanged["functions"]):
                if fn["name"] in TARGETS.values():
                    unchanged["functions"][index] = parent["functions"][index]
            self.assertEqual(unchanged, parent)
            self.assertEqual(len(current["functions"]), 86)

    def test_every_original_fallback_statement_is_exactly_preserved(self):
        for name, source in ORIGINALS.items():
            old = ast.parse(source).body[0]
            new = ast.parse(helper_source(name)).body[0]
            self.assertIsInstance(new.body[0], ast.If)
            self.assertEqual(ast.dump(ast.Module(body=new.body[1:], type_ignores=[])),
                             ast.dump(ast.Module(body=old.body, type_ignores=[])))

    def test_inverse_rejects_target_retained_and_metadata_mutations(self):
        for profile in PROFILES:
            current = compose(profile)
            changed = copy.deepcopy(current)
            changed["module"] += "_tampered"
            with self.assertRaisesRegex(ValueError, "complete current"):
                restore(changed, profile)
            changed = copy.deepcopy(current)
            changed["functions"][0]["params"][0]["type"] = "mutbuf"
            with self.assertRaisesRegex(ValueError, "complete current"):
                restore(changed, profile)
            changed = copy.deepcopy(current)
            fn = next(f for f in changed["functions"] if f["name"] == TARGETS["uint"])
            op = next(op for block in fn["blocks"] for op in block["ops"]
                      if op["op"] == "buffer.load.u64.le")
            op["op"] = "buffer.load.u64.be"
            with self.assertRaisesRegex(ValueError, "complete current"):
                restore(changed, profile)
            changed = copy.deepcopy(current)
            changed["functions"].reverse()
            with self.assertRaisesRegex(ValueError, "complete current"):
                restore(changed, profile)

    def test_changed_complete_parent_bytes_refuse(self):
        for profile, spec in PROFILES.items():
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                path = root / spec["parent"]
                path.parent.mkdir(parents=True)
                path.write_bytes((ROOT / spec["parent"]).read_bytes() + b"\n")
                with self.assertRaisesRegex(ValueError, "complete fixed reference"):
                    parent_document(profile, root=root)

    def test_finite_exact_byte_oracle_and_partial_write_traps(self):
        original = {name: Observer(name) for name in ORIGINALS}
        current = {name: Observer(name, current=True) for name in ORIGINALS}
        counts = {"return": 0, "trap": 0, "shift": 0, "word": 0}
        for case in cases():
            expected = oracle(case)
            before = original[case.name].observe(case)
            after = current[case.name].observe(case)
            self.assertEqual(before, expected, case.identity())
            self.assertEqual(after, expected, case.identity())
            should_word = int((case.name == "get" or case.size == 8)
                              and case.at <= len(case.data)
                              and len(case.data) - case.at >= 8)
            self.assertEqual(current[case.name].word_calls, should_word, case.identity())
            counts[expected[0]] += 1
            counts["word"] += should_word
        self.assertGreater(counts["return"], 0)
        self.assertGreater(counts["trap"], 0)
        self.assertGreater(counts["word"], 0)
        self.assertEqual({name: counts[name] for name in ("return", "trap", "shift")},
                         {"return": 2242, "trap": 6780, "shift": 1170})

    def test_original_core_checked_shift_rule_and_ninth_byte_order(self):
        from hepta.hia_agent_assembly import assemble_program
        from hepta.hia_program_runtime import HIAProgramTrap, _Machine
        from tools.generate_hia_worker_config_json import document
        authority = ROOT / "hepta/hia_program_runtime.py"
        self.assertEqual(sha256(authority.read_bytes()).hexdigest(),
                         "639eb998926598a5af1268098667c419591c3b5da983f008d30e6f9c01f226ca")
        for left, operator in ((True, "<<"), (False, ">>")):
            source = "def checked(value:u64, count:u64) -> u64:\n    return value " + operator + " count\n"
            checked = assemble_program(render_assembly(document(source, "original_shift_rule")).encode())
            fn = checked.as_dict()["functions"][0]
            expected_opcode = "int.shl.checked" if left else "int.shr.checked"
            self.assertEqual([op["op"] for block in fn["blocks"] for op in block["ops"]],
                             [expected_opcode])
            for value in (0, 1, MASK, 1 << 63):
                for count in (0, 1, 7, 8, 56, 63, 64, MASK):
                    machine = _Machine(checked, 100, 0, None, 8)
                    # Explicit observer choice: exercise the unchanged original
                    # Python Core rule; no production selector is modified.
                    machine.scalar_reference = None
                    machine._package_integer = None
                    if count < 64:
                        self.assertEqual(machine.invoke(fn, [value, count]),
                                         [checked_shift(value, count, left)])
                    else:
                        with self.assertRaises(HIAProgramTrap) as original:
                            machine.invoke(fn, [value, count])
                        self.assertEqual(original.exception.code, "overflow")
                        with self.assertRaises(Shift):
                            checked_shift(value, count, left)
        full = bytes(range(9))
        self.assertEqual(oracle(Case("uint", full, 0, 9, 0)), ("shift", 64, full))
        self.assertEqual(oracle(Case("write", full, 0, 9, MASK)),
                         ("shift", 64, b"\xff" * 8 + b"\x08"))
        # At the ninth byte a read first checks its source, while a write
        # computes its value before checking the store's destination.
        short = bytes(range(8))
        self.assertEqual(oracle(Case("uint", short, 0, 9, 0)), ("trap", 8, short))
        self.assertEqual(oracle(Case("write", short, 0, 9, MASK)), ("shift", 64, b"\xff" * 8))

    def test_guard_and_byte_order_mutants_have_independent_witnesses(self):
        partial = Case("write", bytes(range(16)), 13, 8, MASK)
        expected = oracle(partial)
        self.assertEqual(expected, ("trap", 16, bytes(range(13)) + b"\xff" * 3))
        self.assertNotEqual(Observer("write", current=True, unsafe_extent=True).observe(partial),
                            expected)
        ordered = Case("get", bytes(range(1, 9)), 0, 8, 0)
        self.assertEqual(oracle(ordered)[1], 0x0807060504030201)
        self.assertNotEqual(Observer("get", current=True, big_endian=True).observe(ordered),
                            oracle(ordered))


if __name__ == "__main__":
    unittest.main()
