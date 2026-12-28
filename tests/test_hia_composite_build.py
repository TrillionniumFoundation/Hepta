"""VM and exact-serialization controls for the three HIA composite owner manifests."""
from importlib import import_module
import json
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.generate_hia_composite_build import OUTPUT, generate
from tools.hia_composite_native_build import GROUPS, verify


class CompositeBuildTests(unittest.TestCase):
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

    def test_three_groups_and_no_partial_outputs(self):
        self.assertEqual(generate(), OUTPUT.read_bytes())
        for group, (tag, _, names, deps) in GROUPS.items():
            hashes = {name: bytes((i + j) % 256 for j in range(32)) for i, name in enumerate(deps, 1)}
            request = tag + b''.join(hashes.values())
            expected = {'schema': 'hepta.hia.composite-' + group + '-native.v1',
                        'kernels': {name: name + '/manifest.json' for name in names},
                        'types_source_sha256': hashes['types'].hex()}
            if 'helpers' in deps:
                expected['helpers_source_sha256'] = hashes['helpers'].hex()
            if group == 'outer':
                expected['function_sources_sha256'] = {
                    k[9:]: raw.hex() for k, raw in hashes.items() if k.startswith('function_')}
            wire = (json.dumps(expected, indent=2, sort_keys=True) + '\n').encode()
            self.invoke(request, wire, capacity=len(wire))
            verify(wire, expected)
            self.invoke(request, capacity=len(wire)-1, code=0xfffffffe)
            for bad in (b'', b'X' + request[1:], request[:-1], request + b'x'):
                self.invoke(bad)
            for other, *_ in GROUPS.values():
                if tag != other:
                    self.invoke(other + request[1:])
            for bad in (wire[::-1], wire[:-1], wire + b'\n', wire.replace(b'  "schema"', b'   "schema"'),
                        wire.replace(b'    "', b'  "', 1), wire.replace(b'manifest.json', b'other.json'),
                        wire.replace(b'"kernels": {', b'"kernels":{'),
                        wire.replace(b'  },', b' },'), wire.replace(b'.v1"', b'.v2"')):
                with self.assertRaises(ValueError):
                    verify(bad, expected)

    def test_unpaired_arguments_are_rejected_before_any_filesystem_access(self):
        for group in GROUPS:
            build = import_module('tools.build_hia_composite_' + group).build
            for kwargs in (dict(source_builder_manifest='builder'), dict(source_builder_manifest_sha256='a' * 64)):
                with self.assertRaises(ValueError):
                    build(None, None, None, **kwargs)
