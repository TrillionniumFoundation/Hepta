"""HIA VM checks for all single-image CLI roles and their rejection boundaries."""
import importlib
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.generate_hia_filter_build import AFTER, OUTPUT, ROLES, generate
from tools.hia_filter_native_build import PROFILES, check_frame

MODULES = ('agent_slice', 'elf_linker', 'agent_snapshot_json',
           'core_admission_cli', 'core_workspace_facts', 'core_workspace_json_cli')


class FilterBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = assemble_program(OUTPUT.read_bytes())

    def invoke(self, request, expected=None, *, capacity=2048, code=0xffffffff):
        untouched = b'\xa5' * capacity
        owners = [_Owner(-1, bytearray(request)), _Owner(-2, bytearray(untouched)),
                  _Owner(-3, bytearray(b'\xa5' * 8))]
        vm = _Machine(self.program, 2_000_000, 64 << 20, None, 128)
        count, = vm.invoke(self.program.as_dict()['functions'][0],
                           [_View(owner, i != 0) for i, owner in enumerate(owners)])
        self.assertEqual(owners[0].data, request)
        self.assertEqual(count, code if expected is None else len(expected))
        value = expected or b''
        self.assertEqual(owners[1].data, value + untouched[len(value):])

    def test_packer_identity_and_body(self):
        self.assertEqual(generate(), OUTPUT.read_bytes())
        self.assertEqual({p.tag.decode(): (p.packer, p.magic) for p in PROFILES.values()},
                         {t: row[:2] for t, row in ROLES.items()})
        data = b'\xff\0demo'
        for tag, (module, _, _) in ROLES.items():
            op = b'P' + tag.encode()
            before = f'hia-asm.v1 hepta.hia.program.v8 {module}\n'.encode()
            self.invoke(op + before + data, AFTER + data, capacity=len(AFTER + data))
            self.invoke(op + before + data, capacity=len(AFTER + data)-1, code=0xfffffffe)
            for bad in (op, op + before, op + before.replace(b'v8', b'v9') + data, op + AFTER + data):
                self.invoke(bad)
            for other, (owner, _, _) in ROLES.items():
                if owner != module:
                    self.invoke(b'P' + other.encode() + before + data)

    def test_frame_capacity_and_wrong_role(self):
        for tag, (_, _, extent) in ROLES.items():
            op = b'F' + tag.encode()
            raw = struct.pack('<Q', extent) + bytes(extent)
            self.invoke(op + raw, capacity=extent + 15, code=0xfffffffe)
            for bad in (op + raw[:-1], op + raw + b'!', op + b'\xff' * 8 + raw[8:]):
                self.invoke(bad)
            for other in ROLES:
                if other != tag:
                    self.invoke(b'F' + other.encode() + raw)
        for bad in (b'', b'P', b'X?', b'XF', b'F?', b'P?', b'FS' + bytes(1 << 20)):
            self.invoke(bad)

    def test_shared_name_and_magic_never_select_the_role(self):
        first, second = 'core-workspace-facts', 'core-workspace-json'
        a, b = PROFILES[first], PROFILES[second]
        self.assertEqual((a.magic, a.name), (b.magic, b.name))
        for field in ('tag', 'packer', 'command', 'image', 'executable'):
            self.assertNotEqual(getattr(a, field), getattr(b, field))
        for role in PROFILES:
            frame = struct.pack('<8sQ', PROFILES[role].magic, 3) + b'abc'
            with self.assertRaises(ValueError):
                check_frame(frame, b'abc', role)

    def test_unpaired_selection_refused_before_build(self):
        for module in MODULES:
            build = importlib.import_module('tools.build_hia_' + module).build
            for options in (dict(source_builder_manifest='builder'), dict(source_builder_manifest_sha256='a' * 64)):
                with self.assertRaises(ValueError):
                    build(None, None, None, **options)
