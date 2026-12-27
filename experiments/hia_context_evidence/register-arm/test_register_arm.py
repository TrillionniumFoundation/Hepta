"""Fail-closed register-plan controls. Changed instructions are never run."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import verify_register_arm as v

z = v.z


class RegisterArmTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program, obj, cls.text, cls.decoded, cls.listing, _ = v.subject(ROOT)
        cls.lines = [r["assembly"] for r in cls.listing]

    def test_source_specific_core(self):
        from hepta.hia_agent_assembly import assemble_program
        path = v.HERE.parent / "compact" / "choose_short.hepta"
        if not path.exists():
            path = v.HERE.parent / "release-evidence" / "compact" / "choose_short.hepta"
        changed = path.read_bytes().replace(b"use_leaf:u64 = const 2", b"use_leaf:u64 = const 3")
        with self.assertRaisesRegex(ValueError, "source-specific"):
            v.plan.lower(assemble_program(changed))

    def test_register_clobber(self):
        with patch.dict(v.plan.LOCATIONS, unknown=1):
            with self.assertRaisesRegex(ValueError, "overwritten"):
                v.plan.lower(self.program)
        with patch.dict(v.plan.LOCATIONS, unknown=18):
            with self.assertRaisesRegex(ValueError, "outside"):
                v.plan.lower(self.program)

    def test_no_untrusted_instruction_path(self):
        for changed in (self.text[:-1], b"\0" * 76, bytes([self.text[0] ^ 1]) + self.text[1:]):
            with self.assertRaisesRegex(ValueError, "unreviewed"):
                v.isa.decode(changed)
            with self.assertRaisesRegex(ValueError, "unreviewed"):
                v.emulate(changed)

    def test_closed_disassembly_subset(self):
        for index, replacement in ((0, "mov x18, #-1"), (0, "mov x19, #-1"),
                                   (1, "ldr x7, [x0]"), (1, "str x7, [sp]"),
                                   (1, "sub sp, sp, #16"), (1, "b #8"), (1, "ret"),
                                   (2, "cmp x0, x30"), (18, "ret x29")):
            altered = self.lines.copy()
            altered[index] = replacement
            with self.subTest(row=replacement), self.assertRaises(ValueError):
                v.isa.parse(altered)

    def test_unknown_data_or_flags(self):
        for instruction in ("sub x7, x0, x6", "cset x6, ls"):
            altered = [instruction, *self.lines[1:]]
            words = [z.BitVec(f"arg_{i}", 64) for i in range(6)]
            with self.assertRaisesRegex(ValueError, "read"):
                v.isa.evaluate(v.isa.parse(altered), words, z)

    def test_semantic_counterexamples(self):
        # Each wrong but individually supported instruction must admit a
        # concrete disagreement. Recheck the witness with Python integers.
        faults = {"remaining": "add x7, x0, x5", "bounded_gain": "ccmp x7, x0, #0, lo",
                  "p_score": "csel x1, x1, x6, ls", "p_enough": "ccmp x1, x7, #2, ls",
                  "fallback": "cset x0, lo", "action": "csel x0, x3, x0, lo"}
        words = [z.BitVec(f"arg_{i}", 64) for i in range(6)]
        reference = v.wide_objective(words)
        for label, replacement in faults.items():
            with self.subTest(label=label):
                rows = [replacement if r["ssa"] == label else r["assembly"] for r in self.listing]
                wrong = v.isa.evaluate(v.isa.parse(rows), words, z)
                solver = z.SolverFor("QF_BV")
                solver.set(timeout=10000)
                solver.add(wrong != reference)
                self.assertEqual(solver.check(), z.sat)
                model = solver.model()
                args = [model.eval(w, model_completion=True).as_long() for w in words]
                self.assertEqual(model.eval(reference).as_long(), v.corpus.oracle(args))
                self.assertNotEqual(model.eval(wrong).as_long(), v.corpus.oracle(args))

    def test_corpus_pin(self):
        with patch.object(v.corpus, "CORPUS_PIN", "0" * 64):
            with self.assertRaisesRegex(ValueError, "corpus"):
                v.corpus.corpus()


if __name__ == "__main__":
    ROOT = Path(sys.argv.pop(1)).resolve()
    unittest.main()
