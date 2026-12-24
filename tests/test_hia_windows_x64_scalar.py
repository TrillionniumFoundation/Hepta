"""Bounded direct Windows x64 COFF object tests (not Windows execution)."""
from hashlib import sha256
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_api import build_core, build_windows_x64_scalar_object, validate_windows_x64_scalar_object
from hepta.hia_windows_x64_scalar import TARGET, WindowsX64ScalarRejected, emit_windows_x64_scalar_object
from hepta.hia_windows_x64_scalar_validation import bind_windows_x64_scalar_object


def core(name, params, operations, result):
    source = (f"hia-asm.v1 hepta.hia.program.v8 windows_scalar\n"
              f"fn {name}({params}) -> (u64) effects() entry(entry)\n"
              f"block entry({params})\n"
              + "".join("  " + op + "\n" for op in operations)
              + f"  ret({result})\nend\n")
    return assemble_program(source).canonical_bytes


def sample(name="win_add"):
    return core(name, "x:u64,y:u64", ["sum:u64 = int.add.wrap(x,y)"], "sum")


def fixture_cores():
    return [
        core("constant_return_long", "", ['c:u64 = const() {"value":18446744073709551615}'], "c"),
        core("identity", "x:u64", [], "x"),
        sample(),
        core("sub_leaf", "x:u64,y:u64", ["r:u64 = int.sub.wrap(x,y)"], "r"),
        core("mul_leaf", "x:u64,y:u64", ["r:u64 = int.mul.wrap(x,y)"], "r"),
        core("quad_leaf_long", "a:u64,b:u64,c:u64,d:u64",
             ["v:u64 = int.add.wrap(a,b)", "w:u64 = int.sub.wrap(c,d)",
              "r:u64 = int.mul.wrap(v,w)"], "r"),
        core("literal_chain", "a:u64,b:u64",
             ['v:u64 = const() {"value":17293822569102704640}',
              "w:u64 = int.mul.wrap(v,a)", "r:u64 = int.add.wrap(w,b)"], "r"),
    ]


class WindowsCoffTests(unittest.TestCase):
    def setUp(self):
        env = patch.dict(os.environ, {k: v for k, v in os.environ.items()
                                      if not k.startswith("HEPTA_HIA_")}, clear=True)
        env.start()
        self.addCleanup(env.stop)
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name).resolve()

    def assert_proof(self, raw, obj):
        with patch("hepta.hia_windows_x64_scalar.emit_windows_x64_scalar_object",
                   side_effect=AssertionError("independent checker must not emit")):
            proof = validate_windows_x64_scalar_object(raw, obj)
        self.assertTrue(proof["ok"], proof.get("error"))
        self.assertEqual(proof["status"], "smt_validated_not_executed")
        self.assertEqual(proof["object_sha256"], sha256(obj).hexdigest())
        self.assertEqual(proof["input_sha256"], sha256(raw).hexdigest())
        self.assertEqual(proof["checker_before"], proof["checker_after"])
        self.assertEqual(proof["solver_before"], proof["solver_after"])
        self.assertEqual([row["result"] for row in proof["obligations"]], ["unsat", "unsat"])
        for row in proof["obligations"]:
            self.assertEqual(row["smt2_sha256"], sha256(row["smt2"].encode()).hexdigest())
        for key in ("re_emission_used", "execution_authorized", "native_windows_execution_observed",
                    "final_image_checked", "whole_abi_proved", "whole_isa_proved"):
            self.assertFalse(proof["scope"][key])
        return proof

    def test_register_arguments_and_each_wrapping_operation(self):
        for raw in fixture_cores():
            with self.subTest(raw=raw):
                image = emit_windows_x64_scalar_object(raw)
                self.assertEqual(emit_windows_x64_scalar_object(raw).object_bytes, image.object_bytes)
                proof = self.assert_proof(raw, image.object_bytes)
                bound, binding = bind_windows_x64_scalar_object(image.object_bytes, export=image.export)
                self.assertEqual(bound, image.text_bytes)
                self.assertEqual(binding, proof["object_binding"])

    def test_direction_and_wrong_argument_or_operation_refuted(self):
        raw = sample()
        obj = emit_windows_x64_scalar_object(raw).object_bytes
        self.assertEqual(obj[60:67].hex(), "4889c84801d0c3")
        for offset, value in ((64, 0x29), (62, 0xd0), (65, 0xc8)):
            bad = bytearray(obj)
            bad[offset] = value
            proof = validate_windows_x64_scalar_object(raw, bytes(bad))
            self.assertFalse(proof["ok"])
            self.assertEqual(proof["status"], "refuted", proof)
            self.assertTrue(proof["counterexample_gprs"])

    def test_byte_decoder_refuses_memory_nonvolatile_stack_and_extra_prefix(self):
        raw = sample()
        obj = emit_windows_x64_scalar_object(raw).object_bytes
        for offset, value in ((62, 0x08), (62, 0xcb), (62, 0xcc),
                              (60, 0x4a), (66, 0x90), (60, 0xc3), (64, 0xe8)):
            bad = bytearray(obj)
            bad[offset] = value
            self.assertFalse(validate_windows_x64_scalar_object(raw, bytes(bad))["ok"])

    def test_exact_object_layout_mutations_refuse(self):
        raw = sample("longer_than_eight")
        obj = emit_windows_x64_scalar_object(raw).object_bytes
        symbols = struct.unpack_from("<I", obj, 8)[0]
        for offset in (0, 2, 4, 8, 12, 16, 18, 20, 28, 32, 36, 40, 44, 48, 52, 54, 56,
                       67, symbols + 4, symbols + 8, symbols + 12, symbols + 14, symbols + 16,
                       symbols + 17, symbols + 18, len(obj) - 1):
            with self.subTest(offset=offset):
                bad = bytearray(obj)
                bad[offset] ^= 1
                self.assertFalse(validate_windows_x64_scalar_object(raw, bytes(bad))["ok"])
        for bad in (obj + b"\0", obj[:-1], obj[:60], bytearray(obj)):
            self.assertFalse(validate_windows_x64_scalar_object(raw, bad)["ok"])

    def test_input_profile_and_native_selection_refuse(self):
        raw = sample()
        for bad in (bytearray(raw), raw.decode(), raw[:-1],
                    core("too_many", "a:u64,b:u64,c:u64,d:u64,e:u64", [], "e"),
                    core("too_many_ops", "a:u64,b:u64",
                         ["r:u64 = int.add.wrap(a,b)", "s:u64 = int.add.wrap(r,b)",
                          "t:u64 = int.add.wrap(s,b)", "u:u64 = int.add.wrap(t,b)"], "u"),
                    core("main", "a:u64", [], "a")):
            with self.assertRaises(ValueError):
                emit_windows_x64_scalar_object(bad)
        with self.assertRaises(ValueError):
            emit_windows_x64_scalar_object(raw, target="x86_64-unknown-linux-gnu")
        with patch.dict(os.environ, {"HEPTA_HIA_UNKNOWN_MANIFEST": "/not/selected"}):
            with self.assertRaises(ValueError):
                emit_windows_x64_scalar_object(raw)
            self.assertFalse(validate_windows_x64_scalar_object(raw, bytes(128))["ok"])

    def test_public_explicit_api_atomic_published_receipt_and_no_default_fallback(self):
        raw = sample()
        path = self.root / "program.obj"
        with self.assertRaises(ValueError):
            build_core(raw, path, target=TARGET)
        self.assertFalse(path.exists())
        receipt = build_windows_x64_scalar_object(raw, path)
        self.assertTrue(receipt["ok"])
        self.assertEqual(receipt["artifact_sha256"], sha256(path.read_bytes()).hexdigest())
        self.assertTrue(receipt["validation"]["ok"])
        original = path.read_bytes()
        with self.assertRaises(WindowsX64ScalarRejected):
            build_windows_x64_scalar_object(raw, path)
        self.assertEqual(path.read_bytes(), original)
        absent = self.root / "refused.obj"
        with patch("hepta.hia_windows_x64_scalar_validation._solver_identity",
                   side_effect=RuntimeError("test proof unavailable")):
            with self.assertRaises(WindowsX64ScalarRejected):
                build_windows_x64_scalar_object(raw, absent)
        self.assertFalse(absent.exists())
        self.assertEqual(list(self.root.iterdir()), [path])

    def test_unsupported_link_options_and_symlink_parent_do_not_publish(self):
        raw = sample()
        for kwargs in ({"kind":"shared"}, {"linker":"ld"}, {"machine_plan":{}}):
            with self.assertRaises(TypeError):
                build_windows_x64_scalar_object(raw, self.root / "bad.obj", **kwargs)
        real = self.root / "real"
        real.mkdir()
        alias = self.root / "alias"
        alias.symlink_to(real, target_is_directory=True)
        with self.assertRaises(WindowsX64ScalarRejected):
            build_windows_x64_scalar_object(raw, alias / "bad.obj")
        self.assertEqual(list(real.iterdir()), [])
