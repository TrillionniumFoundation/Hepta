"""Closed Darwin object, external-ABI and actual-Mac data-reader controls.

The physical fixture records a prior execution component. Replaying its reader
controls on Linux is not a new native Mac/iOS execution or budget qualification.
"""
from __future__ import annotations

import base64
import copy
from dataclasses import replace
from hashlib import sha256
import json
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_program import HIAProgramRejected, verify_program
from hepta.hia_machine_aarch64_macho import (
    AArch64MachORejected, write_object, inspect_object, BEGIN, END,
)
from hepta.hia_program_aarch64_darwin import (
    emit_aarch64_darwin_object, MACOS_TARGET, IOS_TARGET,
)
from hepta.hia_program_aarch64_native import DirectAArch64Rejected, emit_aarch64_executable
from tests.test_hia_program import b, f, m, ret
from tests.test_hia_program_aarch64_native import simple
from tests.test_hia_core_workspace_pipeline import sha256_project
from tools.qualify_hia_direct_aarch64_darwin import validate_loaded_payload, refusal_controls

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / "evidence/hia-direct-aarch64-darwin-20261202/physical-mac-reader.json"


def physical_fixture():
    value = json.loads(FIXTURE.read_bytes())
    def checked(field, pin):
        raw = base64.b64decode(value[field], validate=True)
        if sha256(raw).hexdigest() != value[pin]:
            raise AssertionError("historical fixture identity differs: " + field)
        return raw
    return (checked("final_macho_base64", "final_macho_sha256"),
            checked("original_object_base64", "original_object_sha256"),
            value["metadata"],
            json.loads(checked("observation_json_base64", "observation_sha256")))


class DirectAArch64DarwinSourceTests(unittest.TestCase):
    def test_same_shipping_core_has_same_macos_ios_business_text(self):
        identities = ("35543618e7c184bd77b017c8eb8c465439939faa848e0139555861be40257e8e",
                      "fdb35ac9cef2c712bb74cce47a76fbabf3d3523bf17d91fee2b52bed7789c4cd")
        for version, expected in zip((8, 9), identities):
            workspace, core = sha256_project(word_memory=version == 9)
            self.assertEqual(core.sha256, expected)
            mac = emit_aarch64_darwin_object(core, target=MACOS_TARGET)
            ios = emit_aarch64_darwin_object(core, target=IOS_TARGET)
            self.assertEqual(mac, emit_aarch64_darwin_object(verify_program(core.canonical_bytes)))
            self.assertEqual(mac.core_sha256, ios.core_sha256)
            self.assertEqual(mac.text_bytes, ios.text_bytes)
            self.assertNotEqual(mac.object_bytes, ios.object_bytes)
            self.assertEqual(mac.relocations, ios.relocations)
            self.assertEqual([name for _, name in mac.relocations].count("mmap"), 3)
            self.assertEqual([name for _, name in mac.relocations].count("munmap"), 3)
            self.assertEqual([name for _, name in mac.relocations].count("abort"), 1)
            for image, platform in ((mac, 1), (ios, 2)):
                parsed = inspect_object(image.object_bytes, target=image.target)
                self.assertEqual(parsed["platform"], platform)
                self.assertEqual(parsed["imports"], ("abort", "mmap", "munmap"))
                self.assertEqual(image.sha256, sha256(image.object_bytes).hexdigest())
                words = struct.unpack("<" + "I" * (len(image.text_bytes) // 4), image.text_bytes)
                self.assertFalse(any(word & 0xFFE0001F == 0xD4000001 for word in words),
                                 "Linux/Darwin SVC is outside this C-ABI profile")

    def test_generation_forbids_llvm_external_tools_and_core_execution(self):
        script = r'''
import builtins, subprocess, sys
original = builtins.__import__
def guarded(name, *args, **kwargs):
    if "llvm" in name.lower(): raise AssertionError("LLVM import")
    return original(name, *args, **kwargs)
builtins.__import__ = guarded
def forbidden(*args, **kwargs): raise AssertionError("host codegen/execution fallback")
subprocess.Popen = forbidden
import hepta.hia_program_runtime as vm
vm.execute_program = forbidden
from tests.test_hia_core_workspace_pipeline import sha256_project
from hepta.hia_program_aarch64_darwin import emit_aarch64_darwin_object, MACOS_TARGET, IOS_TARGET
for word in (False, True):
    _, core = sha256_project(word_memory=word)
    for target in (MACOS_TARGET, IOS_TARGET):
        obj = emit_aarch64_darwin_object(core, target=target)
        assert obj.object_bytes[:4] == b"\xcf\xfa\xed\xfe"
assert not any("llvm" in name.lower() for name in sys.modules)
print("four direct shipping objects")
'''
        result = subprocess.run([sys.executable, "-B", "-c", script], cwd=ROOT,
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_darwin_signature_and_symbol_boundary_retains_linux_profile(self):
        core = verify_program(simple())
        for target in ("aarch64-unknown-linux-gnu", "arm64-apple-ios", "arm64e-apple-ios16.0", None):
            with self.subTest(target=target), self.assertRaises(DirectAArch64Rejected):
                emit_aarch64_darwin_object(core, target=target)
        with self.assertRaises(DirectAArch64Rejected):
            emit_aarch64_darwin_object(core.as_dict())
        with self.assertRaises(ValueError):
            emit_aarch64_darwin_object(replace(core, canonical_bytes=b"{}"))
        for name in ("main", "mmap", "munmap", "abort", BEGIN, END):
            doc = m(f(name, [("x", "u64")], ["u64"], [],
                      [b("entry", [("x", "u64")], [], ret("x"))]))
            if name in {"abort", BEGIN, END}:
                # The Core name gate rejects these before a target emitter is reached.
                with self.subTest(name=name), self.assertRaises(HIAProgramRejected):
                    verify_program(doc)
            else:
                with self.subTest(name=name), self.assertRaisesRegex(DirectAArch64Rejected, "reserved"):
                    emit_aarch64_darwin_object(verify_program(doc))
        for count in (8, 9, 16):
            params = [("p" + str(n), "u64") for n in range(count)]
            core = verify_program(m(f("wide", params, ["u64"], [],
                                      [b("entry", params, [], ret("p0"))])))
            linux = emit_aarch64_executable(core, entrypoint="wide", arguments=tuple(range(count)))
            self.assertEqual(linux.elf_bytes[:4], b"\x7fELF")
            if count == 8:
                emit_aarch64_darwin_object(core)
            else:
                with self.assertRaisesRegex(DirectAArch64Rejected, "eight register"):
                    emit_aarch64_darwin_object(core)

    def test_closed_macho_refuses_foreign_headers_symbols_and_relocations(self):
        text = struct.pack("<3I", 0xD2800020, 0x94000000, 0xD65F03C0)
        obj = write_object(text, (("answer", 0, 12, True),), ((4, "mmap"),), target=MACOS_TARGET)
        self.assertEqual(inspect_object(obj, target=MACOS_TARGET)["relocations"], ((4, "mmap"),))
        parsed = inspect_object(obj, target=MACOS_TARGET)
        reloff = struct.unpack_from("<I", obj, 160)[0]
        symoff, count, stroff, strsize = struct.unpack_from("<4I", obj, 216)
        controls = []
        def changed(offset, fmt, value):
            raw = bytearray(obj); struct.pack_into(fmt, raw, offset, value); return bytes(raw)
        controls += [("ISA", changed(4, "<I", 0x01000007)),
                     ("filetype", changed(12, "<I", 2)),
                     ("unreviewed-load-command", changed(16, "<I", 5)),
                     ("subsections-via-symbols", changed(24, "<I", 0x2000)),
                     ("platform", changed(192, "<I", 2)),
                     ("text-offset", changed(152, "<I", 316)),
                     ("relocation-kind", changed(reloff + 4, "<I", 0x3D000003)),
                     ("relocation-site", changed(reloff, "<i", 8)),
                     ("relocation-addend", changed(parsed["text_offset"] + 4, "<I", 0x94000001)),
                     ("out-of-range-symbols", changed(220, "<I", 0xFFFFFF)),
                     ("nonzero-padding", changed(parsed["text_offset"] + len(text), "<B", 1)),
                     ("trailing-data", obj + b"\0"), ("truncated", obj[:-1])]
        raw = bytearray(obj)
        imported = raw.find(b"_mmap\0", stroff)
        self.assertGreaterEqual(imported, stroff); raw[imported:imported + 6] = b"_open\0"
        controls.append(("foreign-import", bytes(raw)))
        raw = bytearray(obj); struct.pack_into("<I", raw, symoff, 0)
        controls.append(("symbol-string-index", bytes(raw)))
        for name, raw in controls:
            with self.subTest(name=name), self.assertRaises(AArch64MachORejected):
                inspect_object(raw, target=MACOS_TARGET)
        for symbols, relocations in (
            ((("mmap", 0, 12, True),), ((4, "mmap"),)),
            ((("answer", 0, 12, True), ("answer", 0, 12, True)), ((4, "mmap"),)),
            ((("answer", 0, 12, True),), ((4, "mmap"), (4, "munmap"))),
            ((("answer", 0, 12, True),), ((4, "system"),)),
            ((("answer", 0, 12, True),), ((0, "mmap"),)),
        ):
            with self.subTest(symbols=symbols, relocations=relocations), self.assertRaises(AArch64MachORejected):
                write_object(text, symbols, relocations, target=MACOS_TARGET)

    def test_external_branch26_matches_independent_apple_object_assembler(self):
        clang = shutil.which("clang")
        self.assertIsNotNone(clang, "independent AArch64 Mach-O assembler is a required control")
        with tempfile.TemporaryDirectory() as temp:
            source, output = Path(temp) / "oracle.s", Path(temp) / "oracle.o"
            source.write_text(".text\n.globl _answer\n.p2align 2\n_answer:\n"
                              "mov x0, #1\nbl _mmap\nret\n")
            result = subprocess.run([clang, "--target=arm64-apple-macos13.0", "-c", str(source),
                                     "-o", str(output)], capture_output=True, timeout=20)
            self.assertEqual(result.returncode, 0, result.stderr.decode(errors="replace"))
            raw = output.read_bytes()
        header = struct.unpack_from("<IiiIIIII", raw)
        self.assertEqual(header[:4], (0xFEEDFACF, 0x0100000C, 0, 1))
        cursor, text_section, sym = 32, None, None
        for _ in range(header[4]):
            command, size = struct.unpack_from("<II", raw, cursor)
            if command == 0x19:
                segment = struct.unpack_from("<II16sQQQQiiII", raw, cursor)
                for n in range(segment[9]):
                    row = struct.unpack_from("<16s16sQQIIIIIIII", raw, cursor + 72 + n * 80)
                    if row[0].rstrip(b"\0") == b"__text": text_section = row
            elif command == 2:
                sym = struct.unpack_from("<6I", raw, cursor)[2:]
            cursor += size
        self.assertIsNotNone(text_section); self.assertIsNotNone(sym)
        words = raw[text_section[4]:text_section[4] + text_section[3]]
        expected = struct.pack("<3I", 0xD2800020, 0x94000000, 0xD65F03C0)
        self.assertEqual(words, expected)
        self.assertEqual(text_section[7], 1)
        site, info = struct.unpack_from("<iI", raw, text_section[6])
        self.assertEqual(site, 4); self.assertEqual(info & 0xFF000000, 0x2D000000)
        symoff, count, stroff, strsize = sym
        self.assertLess(info & 0xFFFFFF, count)
        string_index, typ, sect, desc, value = struct.unpack_from("<IBBHQ", raw,
                                                                  symoff + (info & 0xFFFFFF) * 16)
        self.assertEqual((typ, sect, value), (1, 0, 0))
        self.assertEqual(raw[stroff + string_index:raw.index(b"\0", stroff + string_index)], b"_mmap")
        ours = write_object(expected, (("answer", 0, 12, True),), ((4, "mmap"),), target=MACOS_TARGET)
        self.assertEqual(inspect_object(ours, target=MACOS_TARGET)["relocations"], ((site, "mmap"),))

    def test_actual_physical_fixture_complete_reader_and_six_counterexamples(self):
        binary, obj, metadata, observed = physical_fixture()
        positive = validate_loaded_payload(binary, obj, metadata, observed)
        self.assertTrue(positive["complete_loaded_bytes_equal_final_file"])
        self.assertTrue(positive["non_relocation_bytes_unchanged"])
        self.assertEqual(len(positive["resolved_imports"]), 7)
        self.assertEqual(positive["loaded_payload_sha256"],
                         "b4b5f2ac57373f6774a236f23ef421ec25e89e71c4b954463b417538a8629438")
        self.assertEqual(len(refusal_controls(binary, obj, metadata, observed)), 6)
        file_only = validate_loaded_payload(binary, obj, metadata)
        self.assertFalse(file_only["complete_loaded_bytes_equal_final_file"])

    def test_final_reader_rejects_platform_permissions_and_incomplete_imports(self):
        binary, obj, metadata, observed = physical_fixture()
        offsets, cursor = {}, 32
        for _ in range(struct.unpack_from("<I", binary, 16)[0]):
            command, size = struct.unpack_from("<II", binary, cursor)
            if command == 0x32: offsets["platform"] = cursor + 8
            if command == 0x19 and binary[cursor + 8:cursor + 24].rstrip(b"\0") == b"__TEXT":
                offsets["permissions"] = cursor + 60
            cursor += size
        self.assertEqual(set(offsets), {"platform", "permissions"})
        for name, value in (("platform", 2), ("permissions", 7)):
            raw = bytearray(binary); struct.pack_into("<I", raw, offsets[name], value)
            with self.subTest(name=name), self.assertRaises(ValueError):
                validate_loaded_payload(bytes(raw), obj, metadata, observed)
        wrong = copy.deepcopy(metadata); wrong["relocations"] = wrong["relocations"][:-1]
        with self.assertRaises(ValueError):
            validate_loaded_payload(binary, obj, wrong, observed)
        wrong = copy.deepcopy(metadata); wrong["relocations"].append([len(binary), "mmap"])
        with self.assertRaises(ValueError):
            validate_loaded_payload(binary, obj, wrong, observed)


    def test_ios_packager_refuses_unpinned_code_before_import(self):
        from tools.build_hia_direct_ios_app import build
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp); bundle = root / "bundle"; bundle.mkdir()
            marker = root / "untrusted-executed"
            code = ("from pathlib import Path\nPath(" + repr(str(marker)) +
                    ").write_text('unexpected')\n").encode()
            helper = bundle / "run_darwin.py"; helper.write_bytes(code)
            trusted = b"# a different prepared helper\n"
            manifest = json.dumps({"files": {"run_darwin.py": {
                "bytes": len(trusted), "sha256": sha256(trusted).hexdigest()}}}).encode()
            (bundle / "manifest.json").write_bytes(manifest)
            with patch("tools.build_hia_direct_ios_app.platform.system", return_value="Darwin"):
                for pin in ("0" * 64, sha256(manifest).hexdigest()):
                    with self.subTest(pin=pin), self.assertRaisesRegex(ValueError, "before .*import"):
                        build(bundle, pin, root / "output")
            self.assertFalse(marker.exists())
            self.assertFalse((root / "output").exists())


if __name__ == "__main__":
    unittest.main()
