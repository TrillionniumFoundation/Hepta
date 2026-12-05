"""Core build refusals retain the existing public diagnostic and exit contracts.

The VM checks execute the original public report and the private reachable
projection on complete buffers. The Linux probe executes the production status
labels with a small explicitly labelled report stub; it is not an installed
build, a native Core checker, or a release qualification.
"""
from __future__ import annotations

import ast
from hashlib import sha256
import os
from pathlib import Path
import platform
import resource
import shutil
import struct
import subprocess
import tempfile
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools import generate_hia_nominal_build_hash as generator
from tools.generate_hia_core_inspect_json import document, source_program as public_source
from tools.generate_hia_core_admission import ERRORS

ROOT = Path(__file__).resolve().parents[1]
ADAPTER = ROOT / 'tools/hia_core_edit_build_object.S'
HASH = int.from_bytes(b'HIAONH01', 'little')
DRIVER = int.from_bytes(b'HIAODR01', 'little')
ABI = 0xfffffffd
CFG_MESSAGE = b'''{\n  "diagnostics": [\n    {\n      "code": "E_DRIVER",\n      "message": "E_HIA_CFG: nominal entry parameters differ from signature",\n      "phase": "driver"\n    }\n  ],\n  "ok": false,\n  "status": "error"\n}\n'''


def frame(mode, status=0, *, source=b'', capacity=4096, extent=9280):
    state = bytearray((i * 19 + 71) & 255 for i in range(extent))
    if extent >= 16:
        struct.pack_into('<QQ', state, extent - 16, status, mode)
    return source, b'\xa5' * capacity, bytes(state)


def observe(program, buffers):
    roots = [_Owner(i + 1, bytearray(raw)) for i, raw in enumerate(buffers)]
    vm = _Machine(program, 2_000_000, 32 << 20, None, 128)
    result = vm.invoke(vm.functions['f0'],
                      [_View(root, i != 0) for i, root in enumerate(roots)])[0]
    return result, *(bytes(root.data) for root in roots)


def programs():
    private_text = generator.source_program()
    public_text = public_source(nominal=True)
    return (assemble_program(render_assembly(document(private_text, 'core_nominal_report_json'))),
            assemble_program(render_assembly(document(public_text, 'core_nominal_report_json'))))


class CoreBuildReportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.private, cls.public = programs()

    def test_absent_nominal_entry_preserves_actual_function_refusal(self):
        # Function admission's absent-block branch emits 15; the retained
        # outer-function report adds PRESENTATION_FUNCTION_DETAIL = 65700.
        original = observe(self.public, frame(DRIVER, 65715))
        actual = observe(self.private, frame(DRIVER, 65715))
        self.assertEqual(original[0], len(CFG_MESSAGE))
        self.assertEqual(original[2][:original[0]], CFG_MESSAGE)
        self.assertEqual(actual, original)

    def test_declared_driver_statuses_preserve_full_public_buffers(self):
        from tools.generate_hia_core_inspect_json import (
            CONSTRUCTOR_DIAGNOSTICS, FUNCTION_DIAGNOSTICS, TYPE_DIAGNOSTICS,
            HELPER_DIAGNOSTICS, TYPE_FORMAT_CONTEXTS, TYPE_NAME_CONTEXTS,
            PUBLIC_DIAGNOSTICS, SYNTAX_REASONS)
        values = {0, 0xfffffffc, 0xfffffffe, 0xffffffff, 1, 65567, 0xffffffffffffffff}
        values.update(code for code, _ in PUBLIC_DIAGNOSTICS.values())
        for base, table in ((65568, CONSTRUCTOR_DIAGNOSTICS), (65600, TYPE_DIAGNOSTICS),
                            (65700, FUNCTION_DIAGNOSTICS), (66000, HELPER_DIAGNOSTICS),
                            (66300, TYPE_FORMAT_CONTEXTS)):
            values.update(base + code for code in table)
        values.update(base + i for base in (66100, 66132)
                      for i in range(1, len(TYPE_NAME_CONTEXTS) + 1))
        values.update(65800 + code for code in SYNTAX_REASONS if code != 20)
        values.update((65800, 65821, 65822, 100004301, 108388608, 108388609))
        for status in sorted(values):
            with self.subTest(status=status):
                buffers = frame(DRIVER, status)
                self.assertEqual(observe(self.private, buffers), observe(self.public, buffers))

    def test_hash_padding_and_empty_input_preserve_public_full_buffers(self):
        for size in (0, 1, 55, 56, 63, 64, 65, 120, 129):
            with self.subTest(size=size):
                wire = bytes((i * 137 + 29) & 255 for i in range(size))
                buffers = frame(HASH, source=wire)
                actual = observe(self.private, buffers)
                self.assertEqual(actual, observe(self.public, buffers))
                if size:
                    self.assertEqual(actual[0], 64)
                    words = struct.unpack('<8Q', actual[2][:64])
                    self.assertTrue(all(word <= 0xffffffff for word in words))
                    self.assertEqual(b''.join(word.to_bytes(4, 'big') for word in words), sha256(wire).digest())
                else:
                    self.assertEqual(actual, (ABI, *buffers))

    def test_capacity_guards_refuse_before_any_write(self):
        for mode in (HASH, DRIVER):
            for capacity, extent in ((0, 0), (127, 9280), (128, 9279), (4096, 15)):
                with self.subTest(mode=mode, capacity=capacity, extent=extent):
                    buffers = frame(mode, 65715, source=b'abc', capacity=capacity, extent=extent)
                    self.assertEqual(observe(self.private, buffers), (ABI, *buffers))

    def test_unregistered_report_modes_refuse_before_any_write(self):
        for mode in (0, HASH ^ 1, DRIVER ^ 1, 0xffffffffffffffff,
                     int.from_bytes(b'HIAODR02', 'little'), int.from_bytes(b'HIAOQS01', 'little'),
                     int.from_bytes(b'HIAONJ01', 'little'), int.from_bytes(b'HIAOSC01', 'little')):
            with self.subTest(mode=mode):
                buffers = frame(mode, 65715, source=b'abc')
                self.assertEqual(observe(self.private, buffers), (ABI, *buffers))

    def test_original_hash_helper_bodies_and_public_tables_are_reused(self):
        old_entry = '''def hash_nominal_input(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(o) < 128 or length(w) < 9280:
        return 4294967293
    if get(w, length(w) - 8) != NOMINAL_HASH:
        return 4294967293
    return hash_canonical_input(s, o, w)
'''
        from tools.generate_hia_agent_inspection import reachable_source
        old = reachable_source(public_source(nominal=True, compact=True, entry=old_entry),
                               entry='hash_nominal_input')
        old_functions = {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(old).body}
        current = {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(generator.source_program()).body}
        public = {n.name: ast.dump(n, include_attributes=False) for n in ast.parse(public_source(nominal=True)).body}
        for name, body in old_functions.items():
            if name != 'hash_nominal_input':
                self.assertEqual(current[name], body, name)
        for name, body in current.items():
            if name != 'hash_nominal_input':
                self.assertEqual(body, public[name], name)


def child_limits():
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))


def status_probe(source):
    """Keep the production status/diagnostic/exit block literally unchanged."""
    block = source[source.index('require_native_zero:\n'):]
    entry = '''.intel_syntax noprefix
.text
.global _start
_start:
 sub rsp,8192
 mov rbp,rsp
 lea rbx,[rbp+4096]
 mov QWORD PTR [rbp+120],1
 mov QWORD PTR [rbx+56],32768
 xor edi,edi
 mov rsi,rbp
 mov edx,16
 xor eax,eax
 syscall
 cmp eax,16
 jne usage
 mov rax,[rbp]
 cmp QWORD PTR [rbp+8],1
 je source_stat_refused
 call require_native_zero
 xor edi,edi
 jmp exit
allocate:
 lea rax,[rbp+6144]
 ret
build_shared_report_start:
 # Neutral diagnostic stub records only the actual phase argument. The
 # real HIA report owner is independently compared by CoreBuildReportTests.
 mov rax,[rdi+8]
 add eax,48
 mov [rdx],al
 mov eax,1
 ret
'''
    return entry + block


@unittest.skipUnless(platform.system() == 'Linux' and platform.machine() == 'x86_64'
                     and shutil.which('as') and shutil.which('ld'), 'Linux x86-64 GNU assembler probe')
class CoreBuildNativeStatusTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.temporary = tempfile.TemporaryDirectory(prefix='hia-build-refusal-labels-')
        root = Path(cls.temporary.name)
        source = root / 'probe.S'
        source.write_text(status_probe(ADAPTER.read_text()))
        cls.program = root / 'probe'
        subprocess.run(['as', '--64', '-o', str(root / 'probe.o'), str(source)],
                       check=True, capture_output=True, timeout=20, preexec_fn=child_limits)
        subprocess.run(['ld', '-o', str(cls.program), str(root / 'probe.o')],
                       check=True, capture_output=True, timeout=20, preexec_fn=child_limits)

    @classmethod
    def tearDownClass(cls):
        cls.temporary.cleanup()

    def observe(self, status, direct_stat=False):
        result = subprocess.run([str(self.program)], input=struct.pack('<QQ', status, int(direct_stat)),
                                capture_output=True, timeout=20, preexec_fn=child_limits)
        return result.returncode, result.stdout, result.stderr

    def test_semantic_refusals_use_exit_two(self):
        statuses = {1, 2, 3, 4, 4096, 0xffffffff}
        statuses.update(value for name, value in ERRORS.items() if name not in ('NONE', 'ABI'))
        for status in sorted(statuses):
            with self.subTest(status=status):
                self.assertEqual(self.observe(status), (2, b'', b''))

    def test_success_capacity_and_abi_status_keep_distinct_exits(self):
        for status, expected in ((0, 0), (0xfffffffe, 3), (0xfffffffd, 4),
                                 (1 << 32, 4), (0xffffffffffffffff, 4)):
            with self.subTest(status=status):
                self.assertEqual(self.observe(status), (expected, b'', b''))

    def test_source_stat_statuses_keep_their_original_diagnostic_entry(self):
        for status, expected in ((2, (2, b'2', b'')), (3, (2, b'2', b'')),
                                 (4, (2, b'1', b'')), (1, (4, b'', b'')), (5, (4, b'', b''))):
            with self.subTest(status=status):
                self.assertEqual(self.observe(status, True), expected)


if __name__ == '__main__':
    unittest.main()
