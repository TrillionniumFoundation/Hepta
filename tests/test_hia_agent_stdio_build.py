"""Exercise Agent profile spelling and all four complete source-bound lengths."""
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.build_hia_agent_stdio import build
from tools.generate_hia_agent_stdio_build import AFTER, BEFORE, EXTENTS, OUTPUT, generate
from tools.hia_agent_stdio_native_build import check_frame, MAGIC, PROFILES


class AgentBuildTests(unittest.TestCase):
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

    def test_packer_header_and_growth_are_exact(self):
        self.assertEqual(generate(), OUTPUT.read_bytes())
        self.invoke(b'P' + BEFORE + b'x', AFTER + b'x')
        self.invoke(b'P' + BEFORE + b'x', capacity=len(AFTER), code=0xfffffffe)
        for invalid in (b'', b'P', b'P' + BEFORE, b'P' + AFTER + b'x', b'X' + BEFORE + b'x'):
            self.invoke(invalid)
        for i in range(len(BEFORE)):
            bad = bytearray(BEFORE)
            bad[i] ^= 1
            self.invoke(b'P' + bytes(bad) + b'x')

    def test_frame_rejects_crossed_lengths_before_copy_and_preserves_output(self):
        parts = [bytes([1 + i]) * n for i, n in enumerate(EXTENTS)]
        records = b''.join(struct.pack('<Q', len(raw)) + raw for raw in parts)
        request = b'F\0' + records
        for bad in (request[:-1], request+b'x', b'F\3'+records, b'X\0'+records):
            self.invoke(bad)
        pos = 2
        for size in EXTENTS:
            damaged = bytearray(request)
            damaged[pos] ^= 1
            self.invoke(damaged)
            pos += size + 8
        self.invoke(request, capacity=48+sum(EXTENTS)-1, code=0xfffffffe)
        for name, (mode, _) in PROFILES.items():
            raw = struct.pack('<6Q', MAGIC, *EXTENTS, mode) + b''.join(parts)
            check_frame(raw, name, parts)
            for bad in (raw[:-1], raw+b'x', raw[:-1]+b'x', b'x'+raw[1:],
                        raw[:40]+bytes([mode+1])+raw[41:]):
                with self.assertRaises(ValueError):
                    check_frame(bad, name, parts)

    def test_selection_requires_both_fields_before_opening_inputs(self):
        for options in (dict(source_builder_manifest='x'), dict(source_builder_manifest_sha256='0'*64),
                        dict(source_builder_manifest='x', source_builder_manifest_sha256='0'*64,
                             output_profile='unregistered')):
            with self.assertRaises(ValueError):
                build(None, None, None, **options)
