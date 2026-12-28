"""Independent tests for the workspace framing and transport roles."""
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.build_hia_core_workspace_pipeline import build
from tools.generate_hia_core_workspace_pipeline import MAGIC
from tools.generate_hia_workspace_build import FRAMER, BRIDGE, EXTENTS, ROLES, generate
from tools.hia_workspace_native_build import check_frame


class WorkspaceBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.framer = assemble_program(FRAMER.read_bytes())
        cls.bridge = assemble_program(BRIDGE.read_bytes())

    def invoke(self, program, request, expected=None, *, capacity=2048, code=0xffffffff):
        untouched = b'\xa5' * capacity
        owners = [_Owner(-1, bytearray(request)), _Owner(-2, bytearray(untouched)),
                  _Owner(-3, bytearray(b'\xa5' * 8))]
        vm = _Machine(program, 2_000_000, 64 << 20, None, 128)
        count, = vm.invoke(program.as_dict()['functions'][0],
                           [_View(owner, i != 0) for i, owner in enumerate(owners)])
        self.assertEqual(owners[0].data, request)
        self.assertEqual(count, code if expected is None else len(expected))
        value = expected or b''
        self.assertEqual(owners[1].data, value + untouched[len(value):])

    def test_frozen_transports_and_separate_roles(self):
        self.assertEqual(generate(), (FRAMER.read_bytes(), BRIDGE.read_bytes()))
        before = b'hia-asm.v1 hepta.hia.program.v8 native_filter_packer\n'
        after = b'hia-asm.v1 hepta.hia.program.v8 selfhost_exec\n'
        for tag, (_, magic, size) in ROLES.items():
            label = tag.encode()
            self.invoke(self.bridge, b'P' + label + before + b'x', after + b'x')
            self.invoke(self.bridge, b'P' + label + after + b'x')
            payload = struct.pack('<Q', size) + bytes(size)
            self.invoke(self.bridge, b'F' + label + payload, magic + payload, capacity=size + 16)
            self.invoke(self.bridge, b'F' + label + payload, capacity=size + 15, code=0xfffffffe)
            self.invoke(self.bridge, b'F' + (b'M' if tag == 'B' else b'B') + payload)

    def test_all_component_extents_checked_before_writing(self):
        records = [struct.pack('<Q', n) + bytes(n) for n in EXTENTS]
        raw = b''.join(records)
        self.invoke(self.framer, raw, capacity=48+sum(EXTENTS)-1, code=0xfffffffe)
        for bad in (b'', raw[:-1], raw + b'x', b''.join(reversed(records)), raw + bytes(542)):
            self.invoke(self.framer, bad)
        offset = 0
        for record in records:
            self.invoke(self.framer, raw[:offset] + b'\xff'*8 + raw[offset+8:])
            offset += len(record)

    def test_independent_host_frame_check(self):
        parts = [b'ab', b'\0', b'def', b'\xff']
        raw = struct.pack('<6Q', MAGIC, *map(len, parts), 1) + b''.join(parts)
        check_frame(raw, parts)
        for i in (0, 8, 16, 24, 32, 40, 48, 50, 51, 54):
            changed = bytearray(raw)
            changed[i] ^= 1
            with self.assertRaises(ValueError):
                check_frame(bytes(changed), parts)
        for values in (parts[:-1], parts + [b'z'], [b''] + parts[1:], [bytes((1<<20)+1)] + parts[1:]):
            with self.assertRaises(ValueError):
                check_frame(raw, values)

    def test_explicit_selection_required(self):
        for options in (dict(source_builder_manifest='builder'), dict(source_builder_manifest_sha256='a' * 64)):
            with self.assertRaises(ValueError):
                build(None, None, None, **options)
