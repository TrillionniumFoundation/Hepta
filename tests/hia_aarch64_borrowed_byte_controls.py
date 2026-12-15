"""AAPCS64 borrowed-byte development controls; never a hardware receipt."""
from __future__ import annotations

from dataclasses import replace
from copy import deepcopy
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from unicorn import UC_HOOK_CODE
from hepta.hia_program import verify_program
from hepta.hia_program_aarch64_direct import (
    TARGET, emit_program_aarch64_direct_with_native_inputs, compile_program_aarch64_direct_with_native_inputs,
    build_program_aarch64_direct_with_native_inputs,
)
from hepta.hia_native_aarch64_byte_abi import (
    NATIVE_INPUT_PROFILE as PROFILE, MAX_EXTENT, ABI_EXTENT, ABI_NULL, ABI_ADDRESS, ABI_ALIAS,
)
from tests.hia_aarch64_direct_emulator import A64Emulator
from tests.test_hia_program import b, branch, c, f, i, jump, ret

ROOT = Path(__file__).resolve().parents[1]


def byte_program():
    params = [("source", "readbuf"), ("destination", "mutbuf")]
    copy = f("copy_bytes", params, ["u32"], ["read", "write", "trap"], [
        b("entry", params, [
            i("buffer.len", ["source"], [("size", "usize")]),
            i("buffer.len", ["destination"], [("capacity", "usize")]),
            i("compare.le", ["size", "capacity"], [("fits", "bool")]),
            c("zero", "usize", 0),
        ], branch("fits", ("loop", "source", "destination", "size", "zero"), ("short",))),
        b("short", [], [c("error", "u32", 7)], ret("error")),
        b("loop", [("s", "readbuf"), ("d", "mutbuf"), ("n", "usize"), ("at", "usize")], [
            i("compare.lt", ["at", "n"], [("more", "bool")]),
        ], branch("more", ("body", "s", "d", "n", "at"), ("done",))),
        b("body", [("bs", "readbuf"), ("bd", "mutbuf"), ("bn", "usize"), ("ba", "usize")], [
            i("call", ["bs", "ba"], [("byte", "u8")], function="read_byte"),
            i("buffer.store", ["bd", "ba", "byte"]),
            c("one", "usize", 1), i("int.add.checked", ["ba", "one"], [("next", "usize")]),
        ], jump("loop", "bs", "bd", "bn", "next")),
        b("done", [], [c("ok", "u32", 0)], ret("ok")),
    ])
    reader = f("read_byte", [("input", "readbuf"), ("index", "usize")], ["u8"], ["read", "trap"], [
        b("entry", [("input", "readbuf"), ("index", "usize")], [
            i("buffer.load", ["input", "index"], [("v", "u8")]),
        ], ret("v"))])
    status_params = params + [("status", "u32")]
    status = f("echo_status", status_params, ["u32"], [], [b("entry", status_params, [], ret("status"))])
    reads = [("a", "readbuf"), ("z", "readbuf")]
    readonly = f("readonly", reads, ["u32"], [], [b("entry", reads, [c("answer", "u32", 11)], ret("answer"))])
    mixed_params = [("a", "u8"), ("b", "i16"), ("c", "u32"), ("d", "bool"),
                    ("source", "readbuf"), ("e", "u8"), ("destination", "mutbuf"), ("last", "u32")]
    mixed = f("mixed", mixed_params, ["u32"], ["write", "trap"], [
        b("entry", mixed_params, [c("at", "usize", 0), i("buffer.store", ["destination", "at", "e"]),
            i("int.cast", ["a"], [("aa", "u32")], mode="wrap"),
            i("int.cast", ["b"], [("bb", "u32")], mode="wrap"),
            i("int.add.wrap", ["aa", "bb"], [("ab", "u32")]),
            i("int.add.wrap", ["ab", "c"], [("abc", "u32")]),
            i("int.add.wrap", ["abc", "last"], [("sum", "u32")]),
            c("no", "u32", 0), i("select", ["d", "sum", "no"], [("answer", "u32")]),
        ], ret("answer"))])
    return {"schema": "hepta.hia.program.v8", "module": "direct_borrowed_bytes", "functions": [copy, reader, status, readonly, mixed]}


class A64ByteAdmissionControls(unittest.TestCase):
    def test_manifest_is_explicit_and_scalar_admission_remains_closed(self):
        program = verify_program(byte_program())
        with self.assertRaisesRegex(ValueError, "entrypoints"):
            emit_program_aarch64_direct_with_native_inputs(program)
        image = emit_program_aarch64_direct_with_native_inputs(program, foreign_buffer_exports=(("copy_bytes", 4096),))
        self.assertEqual(image.exports, ("copy_bytes",))
        self.assertEqual(image.foreign_buffer_exports, (("copy_bytes", 4096),))
        self.assertEqual((image.profile, image.target), (PROFILE, TARGET))
        self.assertEqual(image.object_bytes[18:20], b"\xb7\x00")

    def test_mutable_or_ambiguous_manifest_values_are_refused(self):
        program = verify_program(byte_program())
        for manifest in ([], (("copy_bytes", True),), (("copy_bytes", 0),),
                         (("copy_bytes", MAX_EXTENT + 1),), (("missing", 32),),
                         (("copy_bytes", 32), ("copy_bytes", 32)),
                         (("copy_bytes", 32, 7),), (["copy_bytes", 32],)):
            with self.subTest(manifest=manifest), self.assertRaisesRegex(ValueError, "E_HIA_BYTE_ABI"):
                emit_program_aarch64_direct_with_native_inputs(program, foreign_buffer_exports=manifest)

    def test_existing_export_contract_cannot_be_extended(self):
        source = byte_program()
        source["exports"] = []
        with self.assertRaisesRegex(ValueError, "scalar export contract"):
            emit_program_aarch64_direct_with_native_inputs(verify_program(source),
                                       foreign_buffer_exports=(("copy_bytes", 32),))

    def test_owned_resources_and_loader_hook_exports_are_refused(self):
        source = byte_program()
        source["functions"] = [f("owner", [("x", "buffer")], ["u32"], ["alloc"], [
            b("entry", [("x", "buffer")], [i("owner.drop", ["x"]), c("v", "u32", 0)], ret("v"))])]
        with self.assertRaisesRegex(ValueError, "requires loans"):
            emit_program_aarch64_direct_with_native_inputs(verify_program(source), foreign_buffer_exports=(("owner", 32),))
        for name in ("_init", "_fini"):
            source = byte_program()
            source["functions"][2]["name"] = name
            with self.subTest(name=name), self.assertRaisesRegex(ValueError, "closed native ABI"):
                emit_program_aarch64_direct_with_native_inputs(verify_program(source), foreign_buffer_exports=((name, 32),))
        source = byte_program()
        source["functions"][2]["name"] = "__hia_borrowed"
        with self.assertRaisesRegex(ValueError, "E_HIA_NAME"):
            verify_program(source)

    def test_range_count_eight_is_admitted_and_nine_is_refused(self):
        for count in (8, 9):
            params = [("p" + str(index), "readbuf") for index in range(count)]
            document = {"schema": "hepta.hia.program.v8", "module": "range_count", "functions": [
                f("ranges", params, ["u32"], [], [b("entry", params, [c("v", "u32", 13)], ret("v"))])]}
            program = verify_program(document)
            if count == 9:
                with self.assertRaisesRegex(ValueError, "requires loans"):
                    emit_program_aarch64_direct_with_native_inputs(program, foreign_buffer_exports=(("ranges", 32),))
            else:
                image = emit_program_aarch64_direct_with_native_inputs(program, foreign_buffer_exports=(("ranges", 32),))
                runner = A64Emulator(image.object_bytes)
                self.assertEqual(runner.call("ranges", [0, 0] * 8, "u64")["result"], 13)
                words = [runner.HEAP, 1] * 8
                self.assertEqual(runner.call("ranges", words, "u64")["result"], 13)
                words[-1] = 33
                self.assertEqual(runner.call("ranges", words, "u64")["result"], ABI_EXTENT << 32)

    def test_manifest_profile_text_and_object_mutations_fail_before_publication(self):
        program = verify_program(byte_program())
        image = emit_program_aarch64_direct_with_native_inputs(program, foreign_buffer_exports=(("copy_bytes", 4096),))
        mutations = [replace(image, foreign_buffer_exports=(("copy_bytes", 4097),)),
                     replace(image, foreign_buffer_exports=()), replace(image, profile="other"),
                     replace(image, text_bytes=image.text_bytes[:-4] + bytes(4)),
                     replace(image, object_bytes=image.object_bytes[:-1] + bytes(1))]
        with tempfile.TemporaryDirectory() as directory:
            for index, changed in enumerate(mutations):
                if changed == image:
                    changed = replace(image, object_bytes=image.object_bytes[:-1] + b"\xff")
                with self.subTest(index=index), self.assertRaises(ValueError):
                    compile_program_aarch64_direct_with_native_inputs(changed, program=program,
                                                  output=Path(directory) / str(index))
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_object_publication_binds_manifest_and_caller_obligations(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "bytes.o"
            report = build_program_aarch64_direct_with_native_inputs(byte_program(), output,
                                                   foreign_buffer_exports=(("copy_bytes", 4096),))
            self.assertEqual(report["foreign_buffer_exports"], [["copy_bytes", 4096]])
            self.assertEqual(report["profile"], PROFILE)
            self.assertTrue(report["claims"]["foreign_buffer_entrypoints_exposed"])
            self.assertFalse(report["claims"]["native_execution_qualified"])
            self.assertFalse(report["claims"]["self_hosted"])
            self.assertIn("provenance", " ".join(report["runtime_assumptions"]))
            self.assertIn("status << 32", report["external_abi"])
            before = output.read_bytes()
            with self.assertRaises(ValueError):
                build_program_aarch64_direct_with_native_inputs(byte_program(), output,
                                             foreign_buffer_exports=(("copy_bytes", 4096),))
            self.assertEqual(output.read_bytes(), before)

    def test_fresh_process_forbids_x86_llvm_and_process_codegen(self):
        script = r'''
import builtins,json,subprocess,sys
original=builtins.__import__
def admitted(name,*args,**kwargs):
    if any(part in name for part in ("llvm","hia_program_native","hia_machine_x64","hia_native_byte_abi")):
        raise AssertionError("forbidden backend import: "+name)
    return original(name,*args,**kwargs)
builtins.__import__=admitted
def forbidden(*args,**kwargs):raise AssertionError("external process launched")
subprocess.Popen=forbidden
from hepta.hia_program_aarch64_direct import build_program_aarch64_direct_with_native_inputs
report=build_program_aarch64_direct_with_native_inputs(json.loads(sys.argv[1]),sys.argv[2],foreign_buffer_exports=(("copy_bytes",4096),))
assert report["claims"]["foreign_buffer_entrypoints_exposed"]
assert not any("llvm" in name for name in sys.modules)
'''
        with tempfile.TemporaryDirectory() as directory:
            result = subprocess.run([sys.executable, "-B", "-c", script, json.dumps(byte_program()),
                                     str(Path(directory) / "p.o")], cwd=ROOT,
                                    capture_output=True, text=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_loaded_a64_byte_helper_source_drift_fails_closed(self):
        script = r'''
import json,pathlib,sys
sys.path.insert(0,sys.argv[1])
from hepta.hia_program import verify_program
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct_with_native_inputs
from hepta.hia_loaded_source import VerifiedSourceRejected
program=verify_program(json.loads(sys.argv[2]))
emit_program_aarch64_direct_with_native_inputs(program,foreign_buffer_exports=(("copy_bytes",32),))
path=pathlib.Path(sys.argv[1])/"hepta/hia_native_aarch64_byte_abi.py"
with path.open("ab")as stream:stream.write(b"\n# actual drift after load\n")
try:emit_program_aarch64_direct_with_native_inputs(program,foreign_buffer_exports=(("copy_bytes",32),))
except VerifiedSourceRejected as error:assert "source changed" in str(error)
else:raise AssertionError("mutated loaded A64 byte ABI was admitted")
'''
        with tempfile.TemporaryDirectory() as directory:
            copied = Path(directory) / "checkout"
            copied.mkdir()
            shutil.copytree(ROOT / "hepta", copied / "hepta",
                            ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
            shutil.copy2(ROOT / "pyproject.toml", copied / "pyproject.toml")
            result = subprocess.run([sys.executable, "-B", "-c", script, str(copied),
                                     json.dumps(byte_program())], capture_output=True,
                                    text=True, timeout=30, cwd=copied)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)


class A64ByteExecutionControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.image = emit_program_aarch64_direct_with_native_inputs(verify_program(byte_program()), foreign_buffer_exports=(
            ("copy_bytes", MAX_EXTENT), ("echo_status", MAX_EXTENT),
            ("readonly", MAX_EXTENT), ("mixed", MAX_EXTENT)))

    def runner(self):
        runner = A64Emulator(self.image.object_bytes)
        runner.core_entries = []
        core = {address: name for name, address in runner.entries.items() if name.startswith("__hia_")}
        def entered(_uc, address, _size, _user):
            if address in core:
                runner.core_entries.append(core[address])
        runner.uc.hook_add(UC_HOOK_CODE, entered, begin=runner.BASE,
                          end=runner.BASE + len(self.image.text_bytes) - 1)
        return runner

    def test_copy_loops_internal_calls_and_caller_canaries(self):
        for length in (0, 1, 255, 4097):
            runner = self.runner()
            source, output = runner.HEAP + 16, runner.HEAP + 8192
            raw = bytes((index * 137 + 23) % 256 for index in range(length))
            runner.uc.mem_write(source - 1, b"S" + raw + b"s")
            runner.uc.mem_write(output - 1, b"D" + bytes(length) + b"d")
            result = runner.call("copy_bytes", [source, length, output, length], "u64")["result"]
            self.assertEqual(result, 0)
            self.assertEqual(bytes(runner.uc.mem_read(source - 1, length + 2)), b"S" + raw + b"s")
            self.assertEqual(bytes(runner.uc.mem_read(output - 1, length + 2)), b"D" + raw + b"d")
            self.assertTrue(runner.core_entries)
            self.assertFalse(runner.events)

    def test_all_u32_core_status_values_do_not_alias_abi_errors(self):
        runner = self.runner()
        for status in (0, 1, 0x7fffffff, 0x80000000, 0xffffffff):
            result = runner.call("echo_status", [0, 0, 0, 0, (0xdeadbeef << 32) | status], "u64")
            self.assertEqual(result["result"], status)
        source, output = runner.HEAP + 16, runner.HEAP + 64
        runner.uc.mem_write(source, b"abcd")
        runner.uc.mem_write(output, b"XYZ")
        self.assertEqual(runner.call("copy_bytes", [source, 4, output, 3], "u64")["result"], 7)
        self.assertEqual(bytes(runner.uc.mem_read(output, 3)), b"XYZ")

    def test_each_guard_rejects_before_core_and_leaves_memory_untouched(self):
        for label, words, status in (
            ("extent", [1, MAX_EXTENT + 1, 0, 0], ABI_EXTENT),
            ("null_read", [0, 1, 0, 0], ABI_NULL),
            ("null_write", [0, 0, 0, 1], ABI_NULL),
            ("address_end", [(1 << 64) - 1, 1, 0, 0], ABI_ADDRESS),
            ("address_wrap", [(1 << 64) - 4, 8, 0, 0], ABI_ADDRESS),
            ("write_address", [0, 0, (1 << 64) - 1, 1], ABI_ADDRESS),
            ("alias_same", [0x3000010, 4, 0x3000010, 4], ABI_ALIAS),
            ("alias_tail", [0x3000010, 4, 0x3000013, 4], ABI_ALIAS),
            ("alias_head", [0x3000013, 4, 0x3000010, 4], ABI_ALIAS),
        ):
            with self.subTest(label=label):
                runner = self.runner()
                sentinel = bytes(range(128))
                runner.uc.mem_write(runner.HEAP, sentinel)
                result = runner.call("copy_bytes", words, "u64")
                self.assertEqual(result["result"], status << 32)
                self.assertEqual(runner.core_entries, [])
                self.assertEqual(result["events"], ())
                self.assertEqual(bytes(runner.uc.mem_read(runner.HEAP, len(sentinel))), sentinel)

    def test_empty_adjacent_and_readonly_alias_ranges_follow_exact_policy(self):
        runner = self.runner()
        pointer = runner.HEAP + 16
        self.assertEqual(runner.call("readonly", [pointer, 4, pointer + 1, 4], "u64")["result"], 11)
        for words in ([0, 0, 0, 0, 91], [pointer, 4, pointer + 4, 4, 91],
                      [pointer + 4, 4, pointer, 4, 91], [pointer, 0, pointer, 4, 91],
                      [(1 << 64) - 1, 0, 0, 0, 91],
                      [(1 << 64) - 2, 1, 0, 0, 91],
                      [pointer, MAX_EXTENT, 0, 0, 91]):
            self.assertEqual(runner.call("echo_status", words, "u64")["result"], 91)

    def test_mixed_scalar_normalization_and_ten_word_aapcs64_layout(self):
        runner = self.runner()
        source, output = runner.HEAP + 16, runner.HEAP + 128
        # destination pointer is x7; its length and final scalar are stack args.
        arguments = [0xabcdef00000000ff, 0xffff00000000fffe,
                     0xdeadbeef00000005, 0xffffffffffffffff,
                     source, 1, 0x1234000000000081, output, 1, 0x9876000000000007]
        self.assertEqual(runner.call("mixed", arguments, "u64")["result"], 265)
        self.assertEqual(bytes(runner.uc.mem_read(output, 1)), b"\x81")
        arguments[3] = 0xfffffffffffffffe
        self.assertEqual(runner.call("mixed", arguments, "u64")["result"], 0)
        arguments[8] = MAX_EXTENT + 1
        self.assertEqual(runner.call("mixed", arguments, "u64")["result"], ABI_EXTENT << 32)


if __name__ == "__main__":
    unittest.main()
