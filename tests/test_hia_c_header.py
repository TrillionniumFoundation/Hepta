"""Compile independent C callers against the actual HIA direct-native ELF."""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import unittest

from hepta.hia_program import verify_program
from hepta.hia_program_native import build_program_machine, emit_program_machine
from tests.test_hia_native_byte_abi import byte_program
from tests.test_hia_program import b, c, f, i, ret
from tools.hia_c_header import describe_abi, generate_header


ROOT = Path(__file__).resolve().parents[1]
BORROWED = (("read_at", 8), ("write_at", 8), ("mixed", 8))


def caller_program():
    document = byte_program()
    functions = document["functions"]
    for name, typ in (("signed_identity", "i8"), ("wide_identity", "u64"),
                      ("boolean_identity", "bool")):
        params = [("val", typ)]
        functions.append(f(name, params, [typ], [], [b("entry", params, [], ret("val"))]))
    functions.append(f("finish", [], [], [], [b("entry", [], [], ret())]))

    reads = [("input", "readbuf"), ("offset", "usize")]
    functions.append(f("read_at", reads, ["u32"], ["read", "trap"], [
        b("entry", reads, [i("buffer.load", ["input", "offset"], [("val", "u8")]),
                           i("int.cast", ["val"], [("result", "u32")], mode="wrap")],
          ret("result"))]))
    writes = [("output", "mutbuf"), ("offset", "usize"), ("value", "u8")]
    functions.append(f("write_at", writes, ["u32"], ["write", "trap"], [
        b("entry", writes, [i("buffer.store", ["output", "offset", "value"]),
                            c("result", "u32", 4294967295)], ret("result"))]))
    return document


# The function pointer types and expected results below are the caller's ABI
# oracle. They are intentionally independent of the header/JSON generator.
C_CALLER = r"""
#include <stdint.h>
#include <string.h>
#include "hia.h"
#include "hia.h"

typedef int8_t (*signed_sig)(int8_t);
typedef uint64_t (*wide_sig)(uint64_t);
typedef uint8_t (*bool_sig)(uint8_t);
typedef void (*void_sig)(void);
typedef uint64_t (*read_sig)(const uint8_t *, uint64_t, uint64_t);
typedef uint64_t (*write_sig)(uint8_t *, uint64_t, uint64_t, uint8_t);
typedef uint64_t (*mixed_sig)(uint8_t, int16_t, uint32_t, uint8_t,
                              const uint8_t *, uint64_t, uint8_t,
                              uint8_t *, uint64_t, uint32_t);
#define HAS_SIG(name, sig) _Static_assert(_Generic(&(name), sig: 1, default: 0), #name)
HAS_SIG(signed_identity, signed_sig);
HAS_SIG(wide_identity, wide_sig);
HAS_SIG(boolean_identity, bool_sig);
HAS_SIG(finish, void_sig);
HAS_SIG(read_at, read_sig);
HAS_SIG(write_at, write_sig);
HAS_SIG(mixed, mixed_sig);

int main(int argc, char **argv) {
    uint8_t input[] = {0xe3, 0x41, 0x85, 0xc3};
    const uint8_t original[] = {0xe3, 0x41, 0x85, 0xc3};
    uint8_t output[] = {0x7a, 0x11, 0x22, 0x7b};
    uint64_t result;
    if (argc != 2) return 80;
    if (strcmp(argv[1], "scalar") == 0) {
        finish();
        if (signed_identity(-121) != -121 || signed_identity(127) != 127) return 1;
        if (wide_identity(UINT64_C(0xfedcba9876543210)) != UINT64_C(0xfedcba9876543210)) return 2;
        if (boolean_identity(1) != 1 || boolean_identity(0) != 0) return 3;
    } else if (strcmp(argv[1], "readonly") == 0) {
        if (read_at(input + 1, 2, 1) != UINT64_C(0x85)) return 4;
    } else if (strcmp(argv[1], "mutable") == 0) {
        const uint8_t expected[] = {0x7a, 0x11, 0xef, 0x7b};
        uint8_t over_extent[9] = {0};
        result = write_at(output + 1, 2, 1, 0xef);
        if ((result >> 32) != 0 || (uint32_t)result != UINT32_MAX) return 5;
        if (memcmp(output, expected, sizeof(output)) != 0) return 6;
        result = write_at(over_extent, sizeof(over_extent), 0, 0x11);
        if (result != (UINT64_C(1) << 32) || over_extent[0] != 0) return 7;
    } else if (strcmp(argv[1], "mixed") == 0) {
        const uint8_t expected[] = {0x7a, 0xc7, 0x22, 0x7b};
        result = mixed(250, -10, 70000, 1, input + 1, 2, 199, output + 1, 2, 300);
        if (result != 70540 || memcmp(output, expected, sizeof(output)) != 0) return 8;
    } else {
        return 81;
    }
    return memcmp(input, original, sizeof(input)) != 0 ? 9 : 0;
}
"""


class CHeaderTests(unittest.TestCase):
    def test_export_inventory_and_object_identity(self):
        program = verify_program(caller_program())
        expected = emit_program_machine(program, foreign_buffer_exports=BORROWED)
        description = describe_abi(program, foreign_buffer_exports=BORROWED)
        self.assertEqual(description["core_sha256"], program.sha256)
        self.assertEqual(description["object_sha256"], sha256(expected.object_bytes).hexdigest())
        exports = {entry["name"]: entry for entry in description["exports"]}
        self.assertEqual(set(exports), set(expected.exports))
        self.assertEqual({name: entry["max_extent"] for name, entry in exports.items()
                          if entry["abi"] == "borrowed-bytes"}, dict(BORROWED))
        self.assertEqual([param["type"] for param in exports["read_at"]["parameters"]],
                         ["const uint8_t *", "uint64_t", "uint64_t"])
        self.assertEqual(description["borrowed_result"]["status_shift"], 32)
        header = generate_header(program, foreign_buffer_exports=BORROWED)
        self.assertEqual(header, generate_header(program, foreign_buffer_exports=BORROWED))
        after = emit_program_machine(program, foreign_buffer_exports=BORROWED)
        self.assertEqual(after.object_bytes, expected.object_bytes)

    def test_invalid_target_bounds_and_c_identifiers(self):
        program = verify_program(byte_program())
        for manifest in ((), (("mixed", 0),), (("mixed", 8), ("mixed", 8)),
                         (("missing", 8),), (("mixed", True),)):
            with self.subTest(manifest=manifest), self.assertRaises(ValueError):
                generate_header(program, foreign_buffer_exports=manifest)
        with self.assertRaises(ValueError):
            generate_header(program, target="aarch64-unknown-linux-gnu", foreign_buffer_exports=(("mixed", 8),))
        document = caller_program()
        scalar = next(fn for fn in document["functions"] if fn["name"] == "signed_identity")
        for reserved in ("switch", "uint32_t", "main"):
            scalar["name"] = reserved
            with self.subTest(name=reserved), self.assertRaises(ValueError):
                generate_header(verify_program(document), foreign_buffer_exports=BORROWED)

    def test_standard_library_symbols_and_math_variants(self):
        params = [("value", "i8")]
        fn = f("hia_sqrtf", params, ["i8"], [], [b("entry", params, [], ret("value"))])
        document = {"schema": "hepta.hia.program.v8", "module": "caller_names", "functions": [fn]}
        # These valid HIA names would conflict with declarations available to
        # hosted C callers, even when the HIA-only function types differ.
        reserved = ("log", "sqrt", "abs", "printf", "strlen", "logf", "logl",
                    "sqrtf", "sqrtl", "fmodf", "fmodl", "powl", "atan2f")
        for name in reserved:
            with self.subTest(name=name):
                fn["name"] = name
                verified = verify_program(document)
                with self.assertRaisesRegex(ValueError, name):
                    generate_header(verified)
        for name in ("hia_sqrtf", "log_score"):
            with self.subTest(name=name):
                fn["name"] = name
                self.assertIn(f"int8_t {name}(", generate_header(verify_program(document)))

    def test_cli_file_matches_library_api(self):
        with tempfile.TemporaryDirectory() as directory:
            directory = Path(directory)
            source, output = directory / "inputs.hepta", directory / "hia.h"
            source.write_text(json.dumps(caller_program()), encoding="utf-8")
            args = [sys.executable, "-B", str(ROOT / "tools/hia_c_header.py"),
                    "--source", str(source), "--output", str(output)]
            for name, extent in BORROWED:
                args.extend(("--borrowed", f"{name}={extent}"))
            result = subprocess.run(args, cwd=directory, capture_output=True, text=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertEqual(output.read_text(), generate_header(verify_program(source.read_bytes()),
                                                                  foreign_buffer_exports=BORROWED))
            output.write_text("prior caller artifact\n", encoding="utf-8")
            existing = subprocess.run(args, cwd=directory, capture_output=True, text=True, timeout=30)
            self.assertNotEqual(existing.returncode, 0)
            self.assertEqual(output.read_text(), "prior caller artifact\n")


@unittest.skipUnless(platform.system() == "Linux" and platform.machine().lower() in {"x86_64", "amd64"}
                     and shutil.which("ld"), "Linux x86-64 with GNU ld required")
class CHeaderNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = tempfile.TemporaryDirectory(prefix="hia-c-header-")
        cls.addClassCleanup(directory.cleanup)
        cls.workspace = Path(directory.name)
        document = caller_program()
        cls.library = cls.workspace / "program.so"
        build_program_machine(document, cls.library, linker="ld", foreign_buffer_exports=BORROWED)
        cls.original_elf = cls.library.read_bytes()
        header = generate_header(verify_program(document), foreign_buffer_exports=BORROWED)
        (cls.workspace / "hia.h").write_text(header, encoding="utf-8")
        (cls.workspace / "caller.c").write_text(C_CALLER, encoding="utf-8")

    def compile_and_call(self, compiler):
        executable = shutil.which(compiler)
        if executable is None:
            self.skipTest(f"{compiler} unavailable")
        binary = self.workspace / ("caller-" + compiler)
        build = subprocess.run([executable, "-std=c11", "-Werror", "-Wall", "-Wextra", "-pedantic",
                                "-O2", "caller.c", str(self.library), "-o", str(binary)],
                               cwd=self.workspace, capture_output=True, text=True, timeout=30)
        self.assertEqual(build.returncode, 0, build.stderr)
        for case in ("scalar", "readonly", "mutable", "mixed"):
            with self.subTest(compiler=compiler, case=case):
                result = subprocess.run([str(binary), case], cwd=self.workspace,
                                        capture_output=True, text=True, timeout=10)
                self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.library.read_bytes(), self.original_elf)

    def test_gcc_real_native_calls(self):
        self.compile_and_call("gcc")

    def test_clang_real_native_calls(self):
        self.compile_and_call("clang")
