"""VM and exact-serialization controls for the HIA machine and execution manifests."""
from importlib import import_module
import json
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.generate_hia_machine_build import BACKEND_OUTPUT, OUTPUT, generate
from tools.hia_machine_native_build import BACKEND_OWNERS, BACKEND_TAGS, OWNERS, TAGS, verify_bundle
from tools.hia_runtime_manifest import verify


class MachineBuildTests(unittest.TestCase):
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

    def test_unit_and_bundle_manifests_and_no_partial_outputs(self):
        self.assertEqual(generate(), OUTPUT.read_bytes())
        self.assertEqual(len(TAGS), 25)
        self.check_cases(OWNERS, TAGS, 'machine_state', 'machine_object')

    def test_core_backend_manifests_and_no_partial_outputs(self):
        self.assertEqual(generate(backend=True), BACKEND_OUTPUT.read_bytes())
        self.assertEqual(len(BACKEND_TAGS), 54)
        self.assertFalse(set(TAGS.values()) & set(BACKEND_TAGS.values()))
        self.program = assemble_program(BACKEND_OUTPUT.read_bytes())
        self.check_cases(BACKEND_OWNERS, BACKEND_TAGS, 'core_lowering_pool', 'core_lowering')

    def check_cases(self, owners, tags, unit_name, bundle_name):
        a, b, c = (bytes(range(32 * i, 32 * (i + 1))) for i in range(3))
        for owner, members in owners.items():
            bundle = len(members) > 1
            family = owner.replace('_', '-')
            for name in (*members, *((owner,) if bundle else ())):
                with self.subTest(name=name):
                    if bundle and name == owner:
                        check = verify_bundle
                        request = tags[name] + a + b
                        expected = {'schema': 'hepta.hia.' + family + '-native.v1',
                                    'abi_sha256': a.hex(), 'compiler_sha256': b.hex(),
                                    'unit_manifests': {k: k + '/manifest.json' for k in members}}
                    else:
                        check = verify
                        request = tags[name] + a + b + c
                        expected = {'schema': 'hepta.hia.' + family + ('-unit' if bundle else '') + '-native.v1',
                                    'compiler_sha256': a.hex(), 'image_sha256': b.hex(), 'source_sha256': c.hex(),
                                    'image_path': (name if bundle else family) + '.image.bin'}
                    wire = (json.dumps(expected, indent=2, sort_keys=True) + '\n').encode()
                    self.invoke(request, wire, capacity=len(wire))
                    check(wire, expected)
                    self.invoke(request, capacity=len(wire)-1, code=0xfffffffe)
                    for bad in (b'', b'\xff' + request[1:], request[:-1], request + b'x',
                                tags[unit_name if len(request) == 65 else bundle_name] + request[1:]):
                        self.invoke(bad)
                    invalid = [wire[::-1], wire[:-1], wire + b'\n', wire.replace(b'  "schema"', b'   "schema"'),
                               wire.replace(b'.v1"', b'.v2"'), wire.replace(a.hex().encode(), b'b' * 64)]
                    if check is verify_bundle:
                        invalid.extend([wire.replace(b'    "', b'  "', 1), wire.replace(b'manifest.json', b'other.json'),
                                        wire.replace(b'"unit_manifests": {', b'"unit_manifests":{'),
                                        wire.replace(b'  }', b' }'), wire.replace(b'": {', b'": {}, "unit_manifests": {')])
                    for bad in invalid:
                        with self.assertRaises(ValueError):
                            check(bad, expected)

    def test_unpaired_arguments_are_rejected_before_any_filesystem_access(self):
        for owner in (*OWNERS, *BACKEND_OWNERS):
            build = import_module('tools.build_hia_' + owner).build
            for kwargs in (dict(source_builder_manifest='builder'), dict(source_builder_manifest_sha256='a' * 64)):
                with self.assertRaises(ValueError):
                    build(None, None, None, **kwargs)
