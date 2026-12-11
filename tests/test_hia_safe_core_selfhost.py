"""Supplied-byte proofs for the separate scalar selfhost/no-import profile.

The byte fixture is the small ceebe selfhost affine body and wrapper, not a
compiler correctness oracle. Mutations affect BOTH object and final image to
exercise the independent semantics after byte binding has already succeeded.
"""
from __future__ import annotations

from copy import deepcopy
import ctypes
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import platform
import shutil
import struct
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from hepta.hia_machine_elf import write_elf_object
from hepta.hia_program import verify_program
import hepta.hia_safe_core as checker
from hepta.hia_safe_core import (SafeCoreRejected, validate_safe_core_artifact,
    validate_selfhost_scalar_artifact, SELFHOST_SCALAR_ARTIFACT_PROFILE)
from hepta.hia_safe_core_elf import _ELF, SafeCoreELFRejected
from hepta.hia_safe_core_selfhost_elf import bind_selfhost_scalar_artifact
from hepta.hia_safe_core_x64 import (decode, SafeCoreMachineRejected,
    SELFHOST_SCALAR_DECODER_PROFILE, Executor)

ROOT = Path(__file__).resolve().parents[1]
AVAILABLE = (platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"}
             and shutil.which("ld") is not None and importlib.util.find_spec("z3") is not None)
AFFINE_ENTRY = 154
AFFINE_TEXT = bytes.fromhex(
    "554889e54881eca0020000488b04244889b5f8ffffff488b8700000000488985e0ffffff"
    "48b80300000000000000488985d0ffffff488b85e0ffffff488b8dd0ffffff480fafc1"
    "4825ff000000488985c0ffffff48b80100000000000000488985b0ffffff488b85c0ffffff"
    "488b8db0ffffff4801c84825ff000000488985a0ffffff488b85a0ffffff488b95f8ffffff"
    "48898200000000c9c3554889e54881ec500000004889f84825ff000000488985b0ffffff"
    "488dbdb0ffffff488db5c0ffffffe838ffffff488b85c0ffffff4825ff000000c9c3")


def affine_document(typ="u8"):
    def result(name):
        return [{"name": name, "type": typ}]
    parameters = result("x")
    operations = [
        {"op": "const", "args": [], "out": result("factor"), "attrs": {"value": 3}},
        {"op": "int.mul.wrap", "args": ["x", "factor"], "out": result("product"), "attrs": {}},
        {"op": "const", "args": [], "out": result("one"), "attrs": {"value": 1}},
        {"op": "int.add.wrap", "args": ["product", "one"], "out": result("answer"), "attrs": {}},
    ]
    return {"schema": "hepta.hia.program.v8", "module": "affine_proof",
            "functions": [{"name": "affine", "params": parameters, "returns": [typ],
                "effects": [], "entry": "entry", "blocks": [{"id": "entry", "params": parameters,
                    "ops": operations, "term": {"op": "ret", "values": ["answer"]}}]}]}


class SelfhostDecoderTests(unittest.TestCase):
    def test_new_forms_require_the_explicit_profile_and_exact_prefix(self):
        cases = [("488b0424", "load", (0, 4, 0)),
                 ("89c0", "zero_extend_eax", ()),
                 ("482500000000", "immediate_alu", ("and", 0, 0)),
                 ("4825ffffff7f", "immediate_alu", ("and", 0, 0x7fffffff)),
                 ("482500000080", "immediate_alu", ("and", 0, -0x80000000)),
                 ("4825ffffffff", "immediate_alu", ("and", 0, -1))]
        for encoded, operation, args in cases:
            data = bytes.fromhex(encoded)
            with self.subTest(encoded=encoded):
                instruction = decode(data, profile=SELFHOST_SCALAR_DECODER_PROFILE)[0]
                self.assertEqual((instruction.op, instruction.args, instruction.size),
                                 (operation, args, len(data)))
                with self.assertRaises(SafeCoreMachineRejected):
                    decode(data)
        for encoded in ("8b0424", "4c8b0424", "498b0424", "488b0c24", "488b0425",
                        "488b042400", "488b04", "4825", "25ffffffff", "4925ffffffff",
                        "4c25ffffffff", "6625ffff", "f04825ffffffff", "484825ffffffff",
                        "c3488b0425", "c34925ffffffff", "89", "89c1", "89c8", "89c9",
                        "4189c0", "4089c0", "4489c0", "6689c0", "8bc0", "c389c9"):
            with self.subTest(rejected=encoded), self.assertRaises(SafeCoreMachineRejected):
                decode(bytes.fromhex(encoded), profile=SELFHOST_SCALAR_DECODER_PROFILE)
        for profile in (None, True, 1, {}, [], "future"):
            with self.subTest(profile=profile), self.assertRaises(SafeCoreMachineRejected):
                decode(b"\xc3", profile=profile)

    def test_mutable_inputs_reject_before_any_core_admission(self):
        class Derived(bytes):
            pass
        for value in (bytearray(b"ELF"), memoryview(b"ELF"), Derived(b"ELF")):
            for obj, final in ((value, b"ELF"), (b"ELF", value)):
                with self.subTest(kind=type(value)), patch.object(checker, "verify_program",
                        side_effect=AssertionError("Core admission must not run")):
                    with self.assertRaisesRegex(SafeCoreRejected, "immutable bytes"):
                        validate_selfhost_scalar_artifact({}, obj, final)


@unittest.skipUnless(AVAILABLE, "Linux x86-64, GNU ld and pinned z3-solver are required")
class SelfhostScalarProofTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix="hia-selfhost-proof-")
        cls.addClassCleanup(cls.temporary.cleanup)
        cls.root = Path(cls.temporary.name)
        cls.object_bytes, cls.final_bytes, cls.final_path = cls.link(AFFINE_TEXT, "original")

    @classmethod
    def link(cls, text, label):
        folder = cls.root / label
        folder.mkdir()
        obj = write_elf_object(text, [{"name": "affine", "offset": AFFINE_ENTRY,
            "size": len(text) - AFFINE_ENTRY, "global": True}], [])
        object_path, final_path = folder / "program.o", folder / "program.so"
        object_path.write_bytes(obj)
        result = subprocess.run(["ld", "-m", "elf_x86_64", "-shared", "-z", "defs",
            "-z", "noexecstack", "-z", "relro", "-z", "now", "--hash-style=both",
            "--build-id=none", str(object_path), "-o", str(final_path)], capture_output=True, timeout=30)
        if result.returncode:
            raise AssertionError(result.stderr.decode(errors="replace"))
        return obj, final_path.read_bytes(), final_path

    def mutate_pair(self, offset, replacement):
        result = []
        for raw, kind in ((self.object_bytes, 1), (self.final_bytes, 3)):
            elf = _ELF(raw, kind)
            data = bytearray(raw)
            at = elf.section(".text")["offset"] + offset
            data[at:at + len(replacement)] = replacement
            result.append(bytes(data))
        return result

    def test_exact_no_import_bytes_are_proved_for_arbitrary_high_abi_bits(self):
        for typ, mask in (("u8", 255), ("u16", 65535), ("u32", (1 << 32) - 1),
                          ("u64", (1 << 64) - 1)):
            normalize = (b"\x89\xc0" + b"\x90" * 4 if typ == "u32" else
                         b"\x48\x25" + struct.pack("<I", mask & 0xffffffff))
            text = AFFINE_TEXT.replace(b"\x48\x25\xff\x00\x00\x00",
                                       normalize)
            obj, final, path = self.link(text, self._testMethodName + "-" + typ)
            proof = validate_selfhost_scalar_artifact(affine_document(typ), obj, final)
            self.assertEqual(proof["profile"], SELFHOST_SCALAR_ARTIFACT_PROFILE)
            self.assertEqual([r["result"] for r in proof["obligations"]],
                             ["sat", "unsat", "unsat", "unsat", "unsat"])
            self.assertFalse(proof["checker"]["producer_reemission_used"])
            self.assertFalse(proof["claims"]["service_evaluation_or_slot_lifecycle_qualified"])
            self.assertFalse(proof["claims"]["machine_checked_isa_refinement_proved"])
            self.assertEqual(proof["image_binding"]["imports"], [])
            self.assertEqual(proof["image_binding"]["relocations"], [])
            self.assertEqual(proof["subject"]["object_sha256"], sha256(obj).hexdigest())
            self.assertGreaterEqual(proof["total_wall_seconds"], proof["model_elapsed_seconds"])
            self.assertEqual(proof["wall_budget_ms"], 15000)
            function = ctypes.CDLL(str(path)).affine
            function.argtypes, function.restype = [ctypes.c_uint64], ctypes.c_uint64
            values = list(range(256)) if typ == "u8" else [0, 1, 2, mask, mask - 1, 1 << 63]
            values += [((1 << 64) - 1) ^ value for value in values[:256]]
            for value in values:
                self.assertEqual(function(value), ((value & mask) * 3 + 1) & mask)

    def test_eax_zero_extension_preserves_flags_and_existing_wide_move(self):
        import z3
        for condition, flag in ((None, None), (4, "zf"), (2, "cf")):
            with self.subTest(condition=condition):
                theory = checker._Theory(z3, 15000)
                theory.arguments({"params": [{"name": "x", "type": "u64"}]})
                suffix = b"" if condition is None else bytes((0x40, 0x0f, 0x90 + condition, 0xc0))
                text = bytes.fromhex("4889f889c0") + suffix + b"\xc3"
                binding = {"text": text, "entry": 0, "calls": {},
                           "decoder_profile": SELFHOST_SCALAR_DECODER_PROFILE}
                outcomes = Executor(theory, binding, theory.words, None).run()
                self.assertEqual(len(outcomes), 1)
                normalized = z3.ZeroExt(32, z3.Extract(31, 0, theory.words[0]))
                expected = normalized if flag is None else ((normalized & theory.bv(~255)) |
                    z3.If(z3.Bool("initial_" + flag, ctx=theory.ctx), theory.bv(1), theory.bv(0)))
                solver = z3.Solver(ctx=theory.ctx)
                solver.add(outcomes[0]["value"] != expected)
                self.assertEqual(str(solver.check()), "unsat")
                if flag is None:
                    wrong = z3.Solver(ctx=theory.ctx)
                    wrong.add(outcomes[0]["value"] != theory.words[0])
                    self.assertEqual(str(wrong.check()), "sat")
        # The existing REX.W MOV RAX,RAX remains a full-width identity in
        # both profiles. It must not inherit the new EAX normalization.
        for profile in (None, SELFHOST_SCALAR_DECODER_PROFILE):
            theory = checker._Theory(z3, 15000)
            theory.arguments({"params": [{"name": "x", "type": "u64"}]})
            binding = {"text": bytes.fromhex("4889f84889c0c3"), "entry": 0, "calls": {}}
            if profile is not None:
                binding["decoder_profile"] = profile
            outcomes = Executor(theory, binding, theory.words, None).run()
            solver = z3.Solver(ctx=theory.ctx)
            solver.add(outcomes[0]["value"] != theory.words[0])
            self.assertEqual(str(solver.check()), "unsat")

    def test_accumulator_negative_immediate_has_full_64_bit_semantics(self):
        import z3
        for immediate in (0x80000000, 0xffffffff):
            theory = checker._Theory(z3, 15000)
            function = {"params": [{"name": "x", "type": "u64"}]}
            theory.arguments(function)
            text = bytes.fromhex("4889f8") + b"\x48\x25" + struct.pack("<I", immediate) + b"\xc3"
            binding = {"text": text, "entry": 0, "calls": {},
                       "decoder_profile": SELFHOST_SCALAR_DECODER_PROFILE}
            machine = Executor(theory, binding, theory.words, None)
            outcomes = machine.run()
            self.assertEqual(len(outcomes), 1)
            signed = immediate - (1 << 32)
            solver = z3.Solver(ctx=theory.ctx)
            solver.add(outcomes[0]["value"] != (theory.words[0] & theory.bv(signed)))
            self.assertEqual(str(solver.check()), "unsat")
            wrong = z3.Solver(ctx=theory.ctx)
            wrong.add(outcomes[0]["value"] != (theory.words[0] & theory.bv(immediate)))
            self.assertEqual(str(wrong.check()), "sat")

    def test_joint_arithmetic_mutations_are_semantically_refuted(self):
        mutations = [
            (AFFINE_TEXT.index(bytes.fromhex("4801c8")), bytes.fromhex("4829c8")),
            (AFFINE_TEXT.index(bytes.fromhex("48b80300000000000000")) + 2, struct.pack("<Q", 5)),
        ]
        for offset, replacement in mutations:
            with self.subTest(offset=offset):
                obj, final = self.mutate_pair(offset, replacement)
                bind_selfhost_scalar_artifact(obj, final, "affine")
                with self.assertRaises(SafeCoreRejected) as caught:
                    validate_selfhost_scalar_artifact(affine_document(), obj, final)
                self.assertEqual(caught.exception.validation["status"], "refuted")
                self.assertEqual(caught.exception.counterexample["obligation"],
                                 "core_to_final_image_return_abort_and_caller_bytes")
                self.assertEqual(caught.exception.validation["claims"], {})
        with self.subTest(mutation="missing_u32_normalization"):
            # Change both supplied files consistently to preserve 64-bit RAX
            # where a u32 value must be normalized. ELF equality still holds.
            text = AFFINE_TEXT.replace(b"\x48\x25\xff\x00\x00\x00",
                                       b"\x48\x89\xc0\x90\x90\x90")
            obj, final, _ = self.link(text, self._testMethodName + "-u32")
            bind_selfhost_scalar_artifact(obj, final, "affine")
            with self.assertRaises(SafeCoreRejected) as caught:
                validate_selfhost_scalar_artifact(affine_document("u32"), obj, final)
            self.assertEqual(caught.exception.validation["status"], "refuted")
            self.assertEqual(caught.exception.counterexample["obligation"],
                             "core_to_final_image_return_abort_and_caller_bytes")
            self.assertEqual(caught.exception.validation["claims"], {})

    def test_joint_stack_store_rejects_and_saved_register_mutation_is_refuted(self):
        mutations = [
            (AFFINE_TEXT.index(bytes.fromhex("48898200000000")) + 3, struct.pack("<i", 65536),
             "machine_memory_access_bounds"),
            (AFFINE_TEXT.index(bytes.fromhex("48b80300000000000000")) + 1, b"\xbb",
             "sysv_stack_alignment_and_preservation"),
        ]
        for offset, replacement, obligation in mutations:
            with self.subTest(obligation=obligation):
                obj, final = self.mutate_pair(offset, replacement)
                bind_selfhost_scalar_artifact(obj, final, "affine")
                with self.assertRaises(SafeCoreRejected) as caught:
                    validate_selfhost_scalar_artifact(affine_document(), obj, final)
                if obligation == "machine_memory_access_bounds":
                    # An unconditional invalid stack write eliminates every
                    # machine path before terminal-state merging. It must not
                    # manufacture a completed proof or an SMT counterexample.
                    self.assertIn("no terminal outcome", str(caught.exception))
                    self.assertIsNone(caught.exception.validation)
                else:
                    self.assertEqual(caught.exception.counterexample["obligation"], obligation)
                    self.assertFalse(caught.exception.validation["complete"])

    def test_loader_redirects_permissions_lookup_and_relocations_fail_closed(self):
        final_elf, object_elf = _ELF(self.final_bytes, 3), _ELF(self.object_bytes, 1)
        dynamic = final_elf.section(".dynamic")
        tags = {struct.unpack_from("<Q", dynamic["data"], at)[0]: dynamic["offset"] + at
                for at in range(0, dynamic["size"], 16)
                if struct.unpack_from("<Q", dynamic["data"], at)[0]}
        changes = []
        for tag in (4, 5, 6, 10, 11, 0x6ffffef5):
            old = struct.unpack_from("<Q", self.final_bytes, tags[tag] + 8)[0]
            changes.append((False, tags[tag] + 8, "<Q", old + 1))
        for name in (".hash", ".gnu.hash", ".dynsym", ".dynamic"):
            shoff = struct.unpack_from("<Q", self.final_bytes, 40)[0]
            changes.append((False, shoff + 64 * final_elf.section(name)["index"] + 8, "<Q", 0))
        changes.extend([
            (False, final_elf.section(".hash")["offset"] + 8, "<I", 0),
            (False, final_elf.section(".gnu.hash")["offset"] + 16, "<Q", 0),
            (False, final_elf.section(".dynsym")["offset"] + 24 + 8, "<Q",
             final_elf.section(".text")["addr"] + AFFINE_ENTRY + 1),
            (False, tags[30], "<Q", 1),
        ])
        null_at = next(at for at in range(0, dynamic["size"], 16)
                       if struct.unpack_from("<Q", dynamic["data"], at)[0] == 0)
        changes.append((False, dynamic["offset"] + null_at + 16, "<Q", 1))
        phoff = struct.unpack_from("<Q", self.final_bytes, 32)[0]
        for index, segment in enumerate(final_elf.segments):
            if segment["type"] == 0x6474e551:
                changes.append((False, phoff + 56 * index + 4, "<I", 7))
            elif segment["type"] == 0x6474e552:
                changes.append((False, phoff + 56 * index + 16, "<Q", segment["addr"] + 1))
            elif segment["type"] == 1 and segment["flags"] == 5:
                changes.append((False, phoff + 56 * index + 4, "<I", 7))
            elif segment["type"] == 2:
                changes.append((False, phoff + 56 * index + 8, "<Q", segment["offset"] + 16))
        shoff = struct.unpack_from("<Q", self.object_bytes, 40)[0]
        changes.append((True, shoff + 64 * object_elf.section(".rela.text")["index"] + 32, "<Q", 24))
        self.assertEqual(len(changes), 20)
        for object_side, offset, fmt, value in changes:
            with self.subTest(object=object_side, offset=offset, value=value):
                source = bytearray(self.object_bytes if object_side else self.final_bytes)
                struct.pack_into(fmt, source, offset, value)
                obj, final = ((bytes(source), self.final_bytes) if object_side else
                              (self.object_bytes, bytes(source)))
                with patch.object(checker, "_solver_identity", side_effect=AssertionError("solver must not run")):
                    with self.assertRaises(ValueError):
                        validate_selfhost_scalar_artifact(affine_document(), obj, final)

    def test_call_targets_cross_image_text_and_old_layout_are_not_substitutes(self):
        call = next(at for at, instruction in decode(AFFINE_TEXT,
            profile=SELFHOST_SCALAR_DECODER_PROFILE).items() if instruction.op == "call")
        obj, final = self.mutate_pair(call + 1, struct.pack("<i", 1 - (call + 5)))
        with self.assertRaises(SafeCoreELFRejected):
            bind_selfhost_scalar_artifact(obj, final, "affine")
        obj, final = self.mutate_pair(0, b"\x90")
        with self.assertRaises(SafeCoreELFRejected):
            bind_selfhost_scalar_artifact(self.object_bytes, final, "affine")
        with self.assertRaises(SafeCoreELFRejected):
            validate_safe_core_artifact(affine_document(), self.object_bytes, self.final_bytes)

    def test_scope_preflight_rejects_unsigned_scalar_profile_expansions(self):
        documents = []
        legacy = affine_document(); legacy["schema"] = "hepta.hia.program.v1"; documents.append(legacy)
        documents.append(affine_document("i8"))
        effects = affine_document(); effects["functions"][0]["effects"] = ["trap"]; documents.append(effects)
        checked = affine_document(); checked["functions"][0]["effects"] = ["trap"]
        checked["functions"][0]["blocks"][0]["ops"][-1]["op"] = "int.add.checked"; documents.append(checked)
        many = affine_document(); function = many["functions"][0]
        function["params"] = [{"name": "x" if i == 0 else "p" + str(i), "type": "u8"} for i in range(7)]
        function["blocks"][0]["params"] = deepcopy(function["params"]); documents.append(many)
        multiple = affine_document(); extra = deepcopy(multiple["functions"][0]); extra["name"] = "extra"
        multiple["functions"].append(extra); documents.append(multiple)
        for document in documents:
            with self.subTest(document=document), patch("hepta.hia_safe_core_selfhost_elf.bind_selfhost_scalar_artifact",
                    side_effect=AssertionError("ELF parsing must not run for unsupported Core")):
                with self.assertRaises(ValueError):
                    validate_selfhost_scalar_artifact(document, self.object_bytes, self.final_bytes)

    def test_preparation_deadline_is_fixed_at_entry(self):
        real_clock = time.monotonic
        for phase in ("verify_program", "_selfhost_scalar_checker_source_identity", "_solver_identity"):
            expired = [False]
            original = getattr(checker, phase)
            def delayed(*args, **kwargs):
                result = original(*args, **kwargs)
                expired[0] = True
                return result
            def clock():
                return real_clock() + (16 if expired[0] else 0)
            with self.subTest(phase=phase), patch.object(checker, phase, side_effect=delayed), \
                    patch.object(checker.time, "monotonic", side_effect=clock):
                with self.assertRaises(SafeCoreRejected) as caught:
                    validate_selfhost_scalar_artifact(affine_document(), self.object_bytes, self.final_bytes)
                self.assertEqual(caught.exception.validation["status"], "unknown")
                self.assertFalse(caught.exception.validation["complete"])
                self.assertEqual(caught.exception.validation["claims"], {})

    def test_query_materialization_cannot_start_solver_after_deadline(self):
        import z3
        real_clock, original = time.monotonic, z3.Solver.sexpr
        expired = [False]
        def serialize(solver):
            result = original(solver)
            expired[0] = True
            return result
        def clock():
            return real_clock() + (16 if expired[0] else 0)
        with patch.object(z3.Solver, "sexpr", serialize), \
                patch.object(z3.Solver, "check", side_effect=AssertionError("expired solver must not run")), \
                patch.object(checker.time, "monotonic", side_effect=clock):
            with self.assertRaises(SafeCoreRejected) as caught:
                validate_selfhost_scalar_artifact(affine_document(), self.object_bytes, self.final_bytes)
        self.assertEqual(caught.exception.validation["status"], "unknown")
        self.assertEqual(caught.exception.validation["claims"], {})
        self.assertEqual(caught.exception.validation["obligations"], [])

    def test_report_construction_is_inside_the_entry_budget(self):
        real_clock = time.monotonic
        expired = [False]
        original = checker.SELFHOST_SCALAR_ASSUMPTIONS
        class DelayedAssumptions:
            def __iter__(self):
                expired[0] = True
                return iter(original)
        def clock():
            return real_clock() + (16 if expired[0] else 0)
        with patch.object(checker, "SELFHOST_SCALAR_ASSUMPTIONS", DelayedAssumptions()), \
                patch.object(checker.time, "monotonic", side_effect=clock):
            with self.assertRaises(SafeCoreRejected) as caught:
                validate_selfhost_scalar_artifact(affine_document(), self.object_bytes, self.final_bytes)
        self.assertEqual(caught.exception.validation["status"], "unknown")
        self.assertFalse(caught.exception.validation["complete"])
        self.assertEqual(caught.exception.validation["claims"], {})
        self.assertEqual(len(caught.exception.validation["obligations"]), 5)

    def test_fresh_consumer_proves_without_importing_or_executing_a_producer(self):
        source = self.root / "fresh-core.json"
        source.write_text(json.dumps(affine_document()))
        script = '''
import importlib.abc,json,pathlib,sys
class NoProducer(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname in {"hepta.hia_machine_x64","hepta.hia_machine_elf","hepta.hia_program_native",
                        "hepta.hia_program_selfhost","hepta.hia_selfhost_link"}:
            raise AssertionError("producer import forbidden: " + fullname)
sys.meta_path.insert(0,NoProducer())
import subprocess
def forbidden(*args,**kwargs): raise AssertionError("producer execution forbidden")
subprocess.Popen=forbidden
from hepta.hia_safe_core import validate_selfhost_scalar_artifact
report=validate_selfhost_scalar_artifact(json.loads(pathlib.Path(sys.argv[1]).read_text()),
    pathlib.Path(sys.argv[2]).read_bytes(),pathlib.Path(sys.argv[3]).read_bytes())
assert report["ok"] and report["complete"] and report["checker"]["producer_reemission_used"] is False
print(report["status"])
'''
        result = subprocess.run([sys.executable, "-B", "-c", script, str(source),
            str(self.final_path.with_name("program.o")), str(self.final_path)], cwd=ROOT,
            capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        self.assertEqual(result.stdout.strip(), "smt_validated")


if __name__ == "__main__":
    unittest.main()
