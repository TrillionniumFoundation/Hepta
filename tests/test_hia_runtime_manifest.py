"""Independent runtime JSON, HIA digest, admission and rejection checks."""
from hashlib import sha256
import json
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.build_hia_source_build import build
from tools.generate_hia_runtime_manifest import DIGEST, OUTPUT, generate, generate_digest
from tools.hia_runtime_manifest import ORIGINAL, ROOT, verify


class RuntimeManifestTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.render = assemble_program(OUTPUT.read_bytes())
        cls.digest = assemble_program(DIGEST.read_bytes())

    def invoke(self, program, data, expected=None, capacity=512, status=0xffffffff):
        before = b'\xa5' * capacity
        owners = [_Owner(-1, bytearray(data)), _Owner(-2, bytearray(before)), _Owner(-3, bytearray(1088))]
        machine = _Machine(program, 2_000_000, 64 << 20, None, 128)
        count, = machine.invoke(program.as_dict()['functions'][0],
                                [_View(item, i != 0) for i, item in enumerate(owners)])
        self.assertEqual(owners[0].data, data)
        self.assertEqual(count, status if expected is None else len(expected))
        value = expected or b''
        self.assertEqual(owners[1].data, value + before[len(value):])

    def test_regenerate_and_hash_with_original_body(self):
        self.assertEqual(OUTPUT.read_bytes(), generate())
        self.assertEqual(DIGEST.read_bytes(), generate_digest())
        self.assertEqual(DIGEST.read_bytes().split(b'\n', 1)[1], (ROOT / ORIGINAL).read_bytes().split(b'\n', 1)[1])
        for data in (b'a', bytes(range(55)), bytes(range(56)), bytes(range(64)), bytes(range(65))):
            self.invoke(self.digest, data, sha256(data).digest(), capacity=32)

    def test_four_wire_oracles_and_short_buffer_refusals(self):
        first, second, third = bytes(range(32)), bytes(range(224, 256)), bytes(reversed(range(32)))
        cases = []
        for tag, name, schema in ((b'C', 'cli-control', 'hepta.hia.cli-control-native.v1'),
                                  (b'F', 'cli-format', 'hepta.hia.cli-format-native.v1'),
                                  (b'E', 'machine-encoding', 'hepta.hia.machine-encoding-native.v2')):
            cases.append((tag + first + second + third, {
                'schema': schema, 'image_path': name + '.image.bin', 'source_sha256': third.hex(),
                'compiler_sha256': first.hex(), 'image_sha256': second.hex()}))
        cases.append((b'B' + second + first, {
            'schema': 'hepta.hia.cli-native-bundle.v1', 'control_manifest': 'control/manifest.json',
            'format_manifest': 'format/manifest.json', 'control_manifest_sha256': second.hex(),
            'format_manifest_sha256': first.hex()}))
        for request, fields in cases:
            wire = (json.dumps(fields, sort_keys=True, indent=2) + '\n').encode()
            self.invoke(self.render, request, wire, capacity=len(wire))
            self.invoke(self.render, request, capacity=len(wire) - 1, status=0xfffffffe)
            self.invoke(self.render, request[:-1])
            self.invoke(self.render, request + b'!')
            verify(wire, fields)
            for bad in (wire[:-1], wire + b'\n', wire.replace(b': ', b':', 1),
                        wire.replace(b'hepta', b'Hepta'), wire.replace(b'/', b'//', 1)
                        if b'/' in wire else wire.replace(b'bin', b'BIN'),
                        (json.dumps(fields, indent=2) + '\n').encode()):
                with self.assertRaises(ValueError):
                    verify(bad, fields)

    def test_bad_operation_types_and_incomplete_selection(self):
        for raw in (b'', b'!', b'C', b'X' + bytes(96), b'B' + bytes(96)):
            self.invoke(self.render, raw)
        for option in (True, 1, None):
            with self.assertRaisesRegex(ValueError, 'native source envelopes'):
                build(None, None, None, native_runtime_manifest=option)
