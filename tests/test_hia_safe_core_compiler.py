"""Static controls on the complete pinned ELF. No compiler code is loaded or called."""
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

import z3

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import verify_program
from hepta.hia_program_native import compile_program_machine, emit_program_machine
from hepta.hia_safe_core import (ARTIFACT_OBLIGATIONS, SafeCoreRejected, WIDTHS_V2, _Theory,
    _scalar_call_profile, validate_safe_core_artifact)
from hepta.hia_safe_core_compiler import (ENTRIES, FOREIGN, LAYOUT, PROFILE, SOURCE_SHA256,
    CORE_SHA256, OBJECT_SHA256, IMAGE_SHA256)
from hepta.hia_safe_core_elf import _ELF, SafeCoreELFRejected
from hepta.hia_safe_core_x64 import Executor, SafeCoreMachineRejected, decode, _decode_compiler_ranges
from tools.qualify_hia_selfhost_scalar_fragments import inventory


class CompilerDecoderTests(unittest.TestCase):
    def test_original_decoder_stays_closed_and_ranges_reject_partial_instructions(self):
        with self.assertRaises(SafeCoreMachineRejected):
            decode(b"\x48\xd3\xe8")
        for data in (b"\x48\xd3\xe9", b"\x49\xd3\xe8", b"\xd3\xe8", b"\x48\xd3\xe0"):
            with self.subTest(data=data), self.assertRaises(SafeCoreMachineRejected):
                decode(data, _compiler_shift=True)
        for data, spans in ((b"\xc3\xc3", ((0, 1), (0, 2))),
                (b"\x90\xc3", ((0, 1), (1, 2))),
                (b"\x48\xd3\xe8\xc3", ((0, 2), (2, 4))),
                (b"\xe9\0\0\0\0\xc3", ((0, 5), (5, 6)))):
            with self.subTest(data=data), self.assertRaises(SafeCoreMachineRejected):
                _decode_compiler_ranges(data, spans)

    def test_shift_result_and_branch_flags_for_every_masked_count(self):
        # Independent bit slices for all effective counts. The other bits
        # of RCX, initial flags and every bit of RAX remain symbolic.
        for flag, observe in ((None, b""), ("cf", b"\x40\x0f\x92\xc0"), ("zf", b"\x40\x0f\x94\xc0")):
            text = b"\x48\xd3\xe8" + observe + b"\xc3\xc3"
            t = _Theory(z3, 15000, widths=WIDTHS_V2)
            machine = Executor(t, {"text": text, "entry": 0, "calls": {}}, [], None, acyclic_scalar_calls=True,
                               _compiler_ranges=((0, len(text) - 1), (len(text) - 1, len(text))))
            out, = machine.run()
            self.assertEqual(out["kind"], "return")
            old, rcx = machine.initial[0], machine.initial[1]
            for n in range(64):
                shifted = old if n == 0 else z3.ZeroExt(n, z3.Extract(63, n, old))
                if flag:
                    bit = (z3.Bool("initial_" + flag, ctx=t.ctx) if n == 0 else
                           shifted == 0 if flag == "zf" else z3.Extract(n - 1, n - 1, old) == 1)
                    expected = z3.Concat(z3.Extract(63, 8, shifted),
                        z3.If(bit, z3.BitVecVal(1, 8, ctx=t.ctx), z3.BitVecVal(0, 8, ctx=t.ctx)))
                else:
                    expected = shifted
                solver = z3.Solver(ctx=t.ctx)
                solver.set(timeout=5000)
                solver.add(z3.Extract(5, 0, rcx) == n, out["value"] != expected)
                self.assertEqual(str(solver.check()), "unsat", (flag, n))


class ActualCompilerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = (Path(__file__).resolve().parents[1] / "examples/hia_bootstrap/selfhost.hepta").read_bytes()
        if sha256(raw).hexdigest() != SOURCE_SHA256:
            raise AssertionError("unexpected compiler source")
        cls.program = assemble_program(raw.decode("ascii"))
        image = emit_program_machine(cls.program, foreign_buffer_exports=FOREIGN)
        cls.obj = image.object_bytes
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "compiler.so"
            compile_program_machine(image, program=cls.program, output=path, linker="ld")
            cls.final = path.read_bytes()

    def check_entry(self, entry, **options):
        opts = {"foreign_buffer_exports": FOREIGN, "profile_version": 2,
                "artifact_layout": LAYOUT, "compiler_entry": entry, **options}
        return validate_safe_core_artifact(self.program, self.obj, self.final, **opts)

    def test_original_symbols_and_compiler_call_graph(self):
        self.assertEqual(self.program.sha256, CORE_SHA256)
        self.assertEqual(sha256(self.obj).hexdigest(), OBJECT_SHA256)
        self.assertEqual(sha256(self.final).hexdigest(), IMAGE_SHA256)
        with self.assertRaises(SafeCoreELFRejected):
            _ELF(self.final, 3).symbols(".symtab")
        profile = inventory(self.program)["summary"]
        self.assertEqual((profile["functions"], profile["blocks"], profile["operations"], profile["call_sites"]),
                         (126, 1520, 8057, 1815))
        self.assertEqual(profile["recursive_function_components"], [["f45"]])
        self.assertEqual(profile["selected_entries_reachable_from_f0"], list(ENTRIES))
        self.assertEqual(profile["selected_unique_source_operations"], 151)

    def test_all_eight_actual_wrappers_and_original_call_closures(self):
        with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("unexpected emitter")), \
             patch("hepta.hia_program_native.compile_program_machine", side_effect=AssertionError("unexpected linker")):
            for entry in ENTRIES:
                result = self.check_entry(entry)
                self.assertEqual(result["profile"], PROFILE)
                self.assertTrue(result["ok"] and result["complete"] and result["claims"]["all_selected_inputs_return"])
                self.assertFalse(result["claims"]["f0_refinement_proved"])
                self.assertFalse(result["claims"]["execution_authority_granted"])
                self.assertEqual(tuple((o["name"], o["result"]) for o in result["obligations"]),
                                 (*ARTIFACT_OBLIGATIONS, ("compiler_scalar_entry_always_returns", "unsat")))
                image = result["image_binding"]
                self.assertEqual(image["relocations_checked"], 1956)
                for row in image["selected_spans"]:
                    offset = row["linked_file_offset"]
                    self.assertEqual(row["linked_sha256"], sha256(self.final[offset:offset + row["bytes"]]).hexdigest())
                if entry == "f98":
                    self.assertEqual(result["subject"]["compiler_fragment"]["call_graph"], {"f96": [], "f98": ["f96"]})
                    self.assertTrue(any(row["caller"] == "__hia_native_fn_98" and row["symbol"] == "__hia_native_fn_96"
                                        for row in image["selected_call_relocations"]))

    def test_unknown_entry_or_changed_profile_not_admitted(self):
        for entry in ("f0", "f37", "f45", "f126", None):
            with self.subTest(entry=entry), self.assertRaises(SafeCoreRejected):
                self.check_entry(entry)
        for options in ({"artifact_layout": None}, {"foreign_buffer_exports": ()},
                        {"foreign_buffer_exports": (("f0", 1048576.0),)}, {"profile_version": 3}):
            with self.subTest(options=options), self.assertRaises(SafeCoreRejected):
                self.check_entry("f98", **options)
        with self.assertRaises(SafeCoreRejected):
            validate_safe_core_artifact(self.program, self.obj, self.final, foreign_buffer_exports=FOREIGN, profile_version=3)

    def test_preserved_effects_do_not_enter_legacy_scalar_profile(self):
        document = self.program.as_dict()
        document["functions"] = [fn for fn in document["functions"] if fn["name"] in ("f96", "f98")]
        document["exports"] = ["f98"]
        with self.assertRaisesRegex(SafeCoreRejected, "only trap effects"):
            _scalar_call_profile(verify_program(document))
        with self.assertRaisesRegex(SafeCoreRejected, "complete pinned primitive Core"):
            validate_safe_core_artifact(document, self.obj, self.final, compiler_entry="f98",
                artifact_layout=LAYOUT, profile_version=2, foreign_buffer_exports=FOREIGN)

    def test_every_input_digest_counts_including_unselected_bytes(self):
        for obj, final in ((self.obj + b"x", self.final), (self.obj, self.final + b"x")):
            with self.assertRaises(SafeCoreELFRejected):
                validate_safe_core_artifact(self.program, obj, final, compiler_entry="f96",
                    artifact_layout=LAYOUT, profile_version=2, foreign_buffer_exports=FOREIGN)
        changed = self.program.as_dict()
        changed["module"] = "different"
        with self.assertRaisesRegex(SafeCoreRejected, "complete pinned primitive Core"):
            validate_safe_core_artifact(changed, self.obj, self.final, compiler_entry="f96",
                artifact_layout=LAYOUT, profile_version=2, foreign_buffer_exports=FOREIGN)

    def test_identical_hashes_cannot_substitute_for_machine_refinement(self):
        # Negative model control only. All actual image bytes stay immutable.
        original = _Theory.reference

        def wrong_value(theory, *args):
            outcomes = original(theory, *args)
            return [dict(row, value=row["value"] + 1) for row in outcomes]

        with patch.object(_Theory, "reference", wrong_value), self.assertRaises(SafeCoreRejected) as caught:
            self.check_entry("f98")
        self.assertEqual(caught.exception.validation["status"], "refuted")
        self.assertEqual(caught.exception.counterexample["obligation"], ARTIFACT_OBLIGATIONS[-1][0])
        self.assertFalse(caught.exception.validation["complete"])
        self.assertEqual(caught.exception.validation["claims"], {})
