"""Independent tests for the three source-bound Core application transports."""
import json
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools import build_hia_core_patch_cli, build_hia_core_patch_result_cli, build_hia_core_workspace_cli
from tools.generate_hia_core_pair_build import FRAMER, BRIDGE, EXTENTS, ROLES, MANIFESTS, generate
from tools.hia_core_pair_native_build import PROFILES, check_frame


class CorePairBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.framer = assemble_program(FRAMER.read_bytes())
        cls.bridge = assemble_program(BRIDGE.read_bytes())

    def invoke(self, program, request, expected=None, *, capacity=2048, code=0xffffffff):
        untouched = b'\xa5' * capacity
        owners = [_Owner(-1, bytearray(request)), _Owner(-2, bytearray(untouched)),
                  _Owner(-3, bytearray(b'\xa5' * 8))]
        vm = _Machine(program, 4_000_000, 64 << 20, None, 128)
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
            self.invoke(self.bridge, b'F' + (b'P' if tag == 'F' else b'F') + payload)

    def test_all_component_extents_checked_before_writing(self):
        for tag, header in EXTENTS.items():
            left, right = header[1:3]
            a, b = (struct.pack('<Q', n) + bytes(n) for n in (left, right))
            raw = tag.encode() + a + b
            self.invoke(self.framer, raw, capacity=len(header)*8+left+right-1, code=0xfffffffe)
            for bad in (b'', raw[:-1], raw+b'x', tag.encode()+b+a, b'?'+raw[1:]):
                self.invoke(self.framer, bad)
            for pos in (1, 9+left):
                self.invoke(self.framer, raw[:pos]+b'\xff'*8+raw[pos+8:])

    def test_role_specific_manifest_bytes_and_output_canaries(self):
        request = bytes(range(96))
        for tag, (path, schema) in MANIFESTS.items():
            data = tag.encode() + request
            value = {'schema': 'hepta.hia.'+schema+'-native.v1', 'image_path': path+'.image.bin',
                     'compiler_sha256': request[:32].hex(), 'image_sha256': request[32:64].hex(),
                     'source_sha256': request[64:].hex()}
            expected = (json.dumps(value, sort_keys=True, indent=2)+'\n').encode()
            self.invoke(self.framer, data, expected)
            self.invoke(self.framer, data, capacity=len(expected)-1, code=0xfffffffe)
            for bad in (b'X'+request, data[:-1], data+b'x'):
                self.invoke(self.framer, bad)

    def test_independent_frame_and_selection_checks(self):
        first, second = b'ab', b'\x80x'
        for kind, profile in PROFILES.items():
            raw = struct.pack('<3Q', profile.magic, 2, 2)
            if kind == 'workspace':
                raw += struct.pack('<Q', 1)
            raw += first + second
            check_frame(kind, raw, first, second)
            for i in range(len(raw)):
                with self.assertRaises(ValueError):
                    check_frame(kind, raw[:i] + bytes([raw[i]^1]) + raw[i+1:], first, second)
            for left in (b'', bytes((1<<20)+1), second):
                with self.assertRaises(ValueError):
                    check_frame(kind, raw, left, second)
        for builder in (build_hia_core_patch_cli, build_hia_core_patch_result_cli, build_hia_core_workspace_cli):
            for options in (dict(source_builder_manifest='builder'), dict(source_builder_manifest_sha256='a' * 64)):
                with self.assertRaises(ValueError):
                    builder.build(None, None, None, **options)
