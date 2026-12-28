"""Closed production scan opt-in and publication rejection cases."""
import ctypes as ct
from dataclasses import replace
import itertools
import json
from pathlib import Path
import platform
import shutil
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_native import (HIAProgramNativeRejected, build_program_machine,
                                      compile_program_machine, emit_program_machine)
from hepta.hia_scan_encoding import encode
from hepta.hia_scan_shape import Scan, classify, witness
from hepta.hia_scan_simd import (FLAGS, check_flags, install_scan_library, inspect_image,
                                 verify_body, verify_scan_library, require_host)

ROOT = Path(__file__).resolve().parents[1]
SOURCE = (ROOT / "benchmarks/hia_source_scan_plan/scan128.hepta").read_text()
EXPORTS = (("count_lf", 1048576), ("count_starts", 1048576))
OPTS = {"scan_simd": "sse2", "foreign_buffer_exports": EXPORTS}


def source(text=SOURCE):
    return assemble_program(text, source_name="scan.hepta")


def equal_program(value):
    text = SOURCE.split("fn count_starts")[0].replace("count_lf", "count_byte")
    text = text.replace("723401728380766730}", str(0x0101010101010101 * value) + "}")
    text = text.replace('lf:u8 = const() {"value":10}', 'lf:u8 = const() {"value":' + str(value) + "}")
    return source(text.replace("mixed_0", "renamed"))


class ShapeTests(unittest.TestCase):
    def test_verifier_valid_counterexamples(self):
        # These are type-correct Core programs. The ordinary verifier admits
        # them, but their accesses, transport or semantics differ from the idiom.
        cases = [
            ('stride:usize = const() {"value":128}', 'stride:usize = const() {"value":64}'),
            ('distance_15:usize = const() {"value":120}', 'distance_15:usize = const() {"value":112}'),
            ('int.add.checked(at,distance_0)', 'int.add.wrap(at,distance_0)'),
            ('bit.or(high_when_nonzero_0,mixed_0)', 'bit.xor(high_when_nonzero_0,mixed_0)'),
            ('lane_0:u64 = const() {"value":0}', 'lane_0:u64 = const() {"value":1}'),
            ('compare.ge(remaining,stride)', 'compare.gt(remaining,stride)'),
            ('int.add.wrap(acc,delta)', 'int.add.checked(acc,delta)'),
            ('int.add.wrap(w_0,w_0)', 'int.sub.wrap(w_0,w_0)'),
            ('lf:u8 = const() {"value":10}', 'lf:u8 = const() {"value":11}'),
            ('mask:u8 = const() {"value":192}', 'mask:u8 = const() {"value":128}'),
            ('continuation:u8 = const() {"value":128}', 'continuation:u8 = const() {"value":192}'),
            ('compare.ne(tag,continuation)', 'compare.eq(tag,continuation)'),
            ('scan(chunk,next,inc) scan(chunk,next,total)', 'scan(chunk,next,total) scan(chunk,next,inc)'),
            ('jump batch(source,after,new_total)', 'jump batch(source,after,acc)'),
        ]
        for old, new in cases:
            with self.subTest(old=old):
                self.assertIn(old, SOURCE)
                program = source(SOURCE.replace(old, new, 1))
                with self.assertRaises(HIAProgramNativeRejected):
                    classify(program, EXPORTS)

    def test_operand_checks_and_every_byte(self):
        for isa in FLAGS:
            for literal in [None, *range(256)]:
                scan = Scan("custom", 4193, literal)
                self.assertEqual(witness(scan, isa)["predicate_cases"], 512)
                verify_body(encode(scan, isa), scan, isa)
            for literal in (10, None):
                scan = Scan("test", 1048576, literal)
                raw = encode(scan, isa)
                for i in range(len(raw)):
                    changed = raw[:i] + bytes([raw[i] ^ 1]) + raw[i+1:]
                    with self.assertRaises(HIAProgramNativeRejected):
                        verify_body(changed, scan, isa)

    def test_cpu_gate(self):
        all_flags = sorted(FLAGS["avx512"])
        for bits in itertools.product((False, True), repeat=len(all_flags)):
            enabled = set(itertools.compress(all_flags, bits))
            for mode, needs in FLAGS.items():
                if needs <= enabled:
                    check_flags(mode, {1: enabled}, {1})
                else:
                    with self.assertRaises(HIAProgramNativeRejected):
                        check_flags(mode, {0: set(all_flags), 1: enabled}, {0})
        for mode, cpu, affinity in (("sse2", {}, {1}), ("sse2", {1: {"sse2"}}, {2}),
                                    ("auto", {1: set(all_flags)}, {1})):
            with self.assertRaises(HIAProgramNativeRejected):
                check_flags(mode, cpu, affinity)


@unittest.skipUnless(platform.system() == "Linux" and platform.machine() == "x86_64" and
                     shutil.which("ld"), "Linux x86-64 with GNU ld required")
class NativeTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        self.release, self.installed = self.base / "release.so", self.base / "installed.so"
        self.program = source()

    def build(self):
        return build_program_machine(self.program, self.release, linker="ld", **OPTS)

    def test_explicit_on_both_steps(self):
        image = emit_program_machine(self.program, **OPTS)
        baseline = emit_program_machine(self.program, foreign_buffer_exports=EXPORTS)
        self.assertEqual(baseline, emit_program_machine(self.program, foreign_buffer_exports=EXPORTS, scan_simd=None))
        self.assertNotEqual(image.sha256, baseline.sha256)
        for request in ({"scan_simd": "sse2"}, dict(OPTS, scan_simd="auto"), dict(OPTS, machine_plan={}),
                        dict(OPTS, foreign_buffer_exports=EXPORTS[:1])):
            with self.assertRaises(ValueError):
                emit_program_machine(self.program, **request)
        for candidate, selection in ((image, None), (baseline, "sse2"),
                                     (replace(image, object_bytes=image.object_bytes+b"x"), "sse2")):
            with self.assertRaises(ValueError):
                compile_program_machine(candidate, program=self.program, output=self.release,
                                        linker="ld", scan_simd=selection)
            self.assertFalse(self.release.exists())
        with patch("hepta.hia_core_emitter_selection.active_core_emitter", return_value=object()):
            with self.assertRaisesRegex(HIAProgramNativeRejected, "incompatible selected owner"):
                emit_program_machine(self.program, **OPTS)

    def test_new_literals_names_and_extents(self):
        for isa in FLAGS:
            try:
                require_host(isa)
            except HIAProgramNativeRejected:
                continue
            for value in (0, 13, 127, 128, 224, 255):
                program = equal_program(value)
                path = self.base / f"eq-{isa}-{value}.so"
                opts = dict(scan_simd=isa, foreign_buffer_exports=(("count_byte", 4193),))
                record = build_program_machine(program, path, linker="ld", **opts)
                verify_scan_library(program, library=path, receipt=record, **opts)
                fn = ct.CDLL(str(path)).count_byte
                fn.argtypes = (ct.c_void_p, ct.c_uint64)
                fn.restype = ct.c_uint64
                for n in (0, 1, 127, 128, 129, 4193):
                    data = bytes([value])*n
                    self.assertEqual(fn(data, n), n)
                data = bytes(range(256))*16 + bytes([value])
                self.assertEqual(fn(data, len(data)), 17)
                self.assertEqual(fn(None, 4194), 1 << 32)

    def test_object_and_final_text(self):
        image = emit_program_machine(self.program, **OPTS)
        compile_program_machine(image, program=self.program, output=self.release,
                                kind="object", scan_simd="sse2")
        self.assertEqual(self.release.read_bytes(), image.object_bytes)
        self.release.unlink()
        self.build()
        for raw, kind in ((image.object_bytes, "object"), (self.release.read_bytes(), "shared")):
            at = raw.index(image.text_bytes)
            changed = raw[:at] + bytes([raw[at] ^ 1]) + raw[at+1:]
            with self.assertRaises(HIAProgramNativeRejected):
                inspect_image(changed, image, self.program, "sse2", kind)

    def test_install_reverify_no_replace_or_substitution(self):
        release = json.loads(json.dumps(self.build()))
        kwargs = dict(library=self.release, receipt=release, destination=self.installed, **OPTS)
        installed = install_scan_library(self.program, **kwargs)
        self.assertEqual(installed["artifact_sha256"], release["artifact_sha256"])
        with self.assertRaises(ValueError):
            install_scan_library(self.program, **kwargs)
        verify_scan_library(self.program, library=self.installed, receipt=installed, **OPTS)
        modified = json.loads(json.dumps(installed))
        modified["scan_simd"]["scans"][0]["equal_byte"] = 9
        with self.assertRaises(HIAProgramNativeRejected):
            verify_scan_library(self.program, library=self.installed, receipt=modified, **OPTS)
        with patch("hepta.hia_scan_simd.require_host", side_effect=HIAProgramNativeRejected("ISA")):
            with self.assertRaises(HIAProgramNativeRejected):
                verify_scan_library(self.program, library=self.installed, receipt=installed, **OPTS)
        self.installed.write_bytes(self.installed.read_bytes() + b"x")
        with self.assertRaises(HIAProgramNativeRejected):
            verify_scan_library(self.program, library=self.installed, receipt=installed, **OPTS)

    def test_post_install_failure_withdraws_only_own_link(self):
        release = self.build()
        with patch("hepta.hia_scan_simd.verify_scan_library", side_effect=[release, ValueError("late")]):
            with self.assertRaisesRegex(ValueError, "late"):
                install_scan_library(self.program, library=self.release, receipt=release,
                                     destination=self.installed, **OPTS)
        self.assertFalse(self.installed.exists())
        self.assertTrue(self.release.is_file())
