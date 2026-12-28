"""Check the exact HIA observer profile and all historical install-tool frames."""
from itertools import combinations
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.build_hia_controller_install_tools import build
from tools.generate_hia_controller_tools_build import AFTER, BEFORE, OUTPUT, ROLES, generate
from tools.hia_controller_tools_native_build import OBSERVER, check_frame, digest, validate


class ControllerToolsBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = assemble_program(OUTPUT.read_bytes())

    def invoke(self, request, expected=None, *, capacity=2048, code=0xffffffff):
        untouched = b'\xa5' * capacity
        owners = [_Owner(-1, bytearray(request)), _Owner(-2, bytearray(untouched)),
                  _Owner(-3, bytearray(b'\xa5' * 8))]
        vm = _Machine(self.program, 4_000_000, 64 << 20, None, 128)
        count, = vm.invoke(self.program.as_dict()['functions'][0],
                           [_View(owner, i != 0) for i, owner in enumerate(owners)])
        self.assertEqual(owners[0].data, request)
        self.assertEqual(count, code if expected is None else len(expected))
        value = expected or b''
        self.assertEqual(owners[1].data, value + untouched[len(value):])

    def test_observer_header_and_growth_are_exact(self):
        self.assertEqual(generate(), OUTPUT.read_bytes())
        self.invoke(b'P' + BEFORE + b'x', AFTER + b'x')
        self.invoke(b'P' + BEFORE + b'x', capacity=len(AFTER), code=0xfffffffe)
        for invalid in (b'', b'P', b'P' + BEFORE, b'P' + AFTER + b'x', b'X' + BEFORE + b'x'):
            self.invoke(invalid)
        for i in range(len(BEFORE)):
            bad = bytearray(BEFORE)
            bad[i] ^= 1
            self.invoke(b'P' + bytes(bad) + b'x')

    def test_frame_length_failures_never_write_partial_bytes(self):
        for tag, (_, magic, extents) in ROLES.items():
            parts = [bytes([1 + i]) * n for i, n in enumerate(extents)]
            records = b''.join(struct.pack('<Q', len(raw)) + raw for raw in parts)
            request = b'F' + tag.encode() + records
            for bad in (request[:-1], request + b'x', b'F?' + records, b'X' + request[1:]):
                self.invoke(bad)
            pos = 2
            for size in extents:
                damaged = bytearray(request)
                damaged[pos] ^= 1
                self.invoke(damaged)
                pos += size + 8
            frame = struct.pack('<' + 'Q' * (1 + len(extents)), magic, *extents) + b''.join(parts)
            self.invoke(request, capacity=len(frame) - 1, code=0xfffffffe)
            check_frame(frame, magic, parts)
            for bad in (frame[:-1], frame + b'x', frame[:-1] + b'x', b'x' + frame[1:],
                        frame[:8] + b'\0' * 8 + frame[16:]):
                with self.assertRaises(ValueError):
                    check_frame(bad, magic, parts)

    def test_partial_selection_fails_before_file_access(self):
        options = ('compiler', 'cold_report', 'source_builder_manifest', 'source_builder_manifest_sha256')
        for n in (1, 2, 3):
            for fields in combinations(options, n):
                with self.assertRaisesRegex(ValueError, 'compiler, cold report'):
                    build(None, **dict.fromkeys(fields, 'missing'))

    def test_strict_abi_observer_receipts_and_canary(self):
        source, image = b'a', b'b'
        valid = b'c' + b'\xa5' * ((1 << 20) - 1)
        output = digest(valid[:1])
        good = {'status': 'returned', 'abi_status': 0, 'source_unchanged': True, 'core_u32': 1,
                'forbidden_compiler_modules_loaded': [], 'input_sha256': digest(source), 'input_bytes': 1,
                'artifact_sha256': digest(image), 'format': 'flat-x86-64', 'runner_sha256': OBSERVER,
                'fresh_native_exec': True, 'successor_process_reuse': False,
                'limits': {'cpu_seconds': 10, 'address_bytes': 256 << 20, 'core_dumpable': False,
                           'stack_bytes': 8 << 20, 'output_capacity': 1 << 20, 'workspace_bytes': 0},
                'output_sha256': digest(valid)}
        validate(good, valid, source, image, 0, output)
        for key, bad in {'status': 'trapped', 'abi_status': False, 'core_u32': True,
                         'source_unchanged': 1, 'forbidden_compiler_modules_loaded': (),
                         'input_sha256': '', 'input_bytes': True, 'artifact_sha256': '', 'format': '',
                         'runner_sha256': '', 'fresh_native_exec': 1, 'successor_process_reuse': 0,
                         'limits': {'workspace_bytes': 1}, 'output_sha256': ''}.items():
            with self.subTest(key=key), self.assertRaises(ValueError):
                validate({**good, key: bad}, valid, source, image, 0, output)
        for bad in (valid[:-1], valid + b'x', valid[:-1] + b'x', b'x' + valid[1:]):
            with self.assertRaises(ValueError):
                validate({**good, 'output_sha256': digest(bad)}, bad, source, image, 0, output)
