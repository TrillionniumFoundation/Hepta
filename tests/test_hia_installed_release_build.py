"""Native installed-release ledger source and manifest oracle checks."""
from hashlib import sha256
import json
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import _Machine, _Owner, _View
from tools.build_hia_installed_release_ledger import build
from tools.generate_hia_installed_release_build import OUTPUT, generate
from tools.hia_installed_release_build import _source, verify_manifest


class LedgerBuildTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.program = assemble_program(OUTPUT.read_bytes())

    def invoke(self, data, expected=None, capacity=512, status=0xffffffff):
        before = b'\xa5' * capacity
        owners = [_Owner(-1, bytearray(data)), _Owner(-2, bytearray(before)), _Owner(-3, bytearray(8))]
        machine = _Machine(self.program, 2_000_000, 64 << 20, None, 128)
        count, = machine.invoke(self.program.as_dict()['functions'][0],
                                [_View(item, i != 0) for i, item in enumerate(owners)])
        self.assertEqual(owners[0].data, data)
        self.assertEqual(count, status if expected is None else len(expected))
        value = expected or b''
        self.assertEqual(owners[1].data, value + before[len(value):])

    def test_ledger_source_command_and_complete_pair(self):
        self.assertEqual(generate(), OUTPUT.read_bytes())
        source = b'hia-asm.v1 hepta.hia.program.v8 installed_release_ledger\nfn test'
        name = b'installed_release_ledger.hepta'
        wire = struct.pack('<8s5Q', b'HIAREL01', 1, 0, len(name), 0o400, len(source)) + name + source
        self.invoke(b'W' + source, wire, capacity=len(wire))
        self.invoke(b'W' + source, capacity=len(wire) - 1, status=0xfffffffe)
        _source(wire, source, 1)
        binary = name + b'.bin'
        pair = bytearray(wire + struct.pack('<3Q', len(binary), 0o400, 3) + binary + b'abc')
        pair[8] = 2
        self.assertEqual(_source(bytes(pair), source, 2), b'abc')
        for at in (0, 8, 16, 24, 32, 40, 48, len(wire)-1, len(wire), len(wire)+8,
                   len(wire)+16, len(wire)+24):
            changed = bytearray(pair)
            changed[at] ^= 1
            with self.assertRaises(ValueError):
                _source(bytes(changed), source, 2)
        for bad in (b'', b'Xx', b'W', b'W' + source.replace(b'v8', b'v9'),
                    b'W' + source.replace(b'ledger', b'helper'), b'M' + bytes(96)):
            self.invoke(bad)
        for bad in (wire + b'!', wire[:-1]):
            with self.assertRaises(ValueError):
                _source(bad, source, 1)

    def test_canonical_numeric_extent_without_partial_writes(self):
        for n in (1, 9, 10, 99, 100, 1000, 10001, 99429, 100000, 1000000, (1 << 20) - 97):
            raw = bytes(n)
            keys = [sha256(x).digest() for x in (b'compiler', raw, b'source')]
            fields = {'schema': 'hepta.hia.installed-release-ledger-native.v1',
                      'image_path': 'installed-release-ledger.image.bin', 'image_bytes': n,
                      'compiler_sha256': keys[0].hex(), 'image_sha256': keys[1].hex(),
                      'source_sha256': keys[2].hex()}
            request = b'M' + b''.join(keys) + raw
            wire = (json.dumps(fields, sort_keys=True, indent=2) + '\n').encode()
            self.invoke(request, wire, capacity=len(wire))
            self.invoke(request, capacity=len(wire) - 1, status=0xfffffffe)
            verify_manifest(wire, fields)
            for bad in (wire + b'!', wire.replace(b'"image_bytes": ', b'"image_bytes": 0'),
                        wire.replace(b'.bin', b'.BIN'), wire.replace(b'hepta', b'Hepta')):
                with self.assertRaises(ValueError):
                    verify_manifest(bad, fields)
        self.invoke(request + b'!')

    def test_manifest_pin_pair_before_io(self):
        for kw in ({'source_builder_manifest': 'ignored'}, {'source_builder_manifest_sha256': '0' * 64}):
            with self.assertRaisesRegex(ValueError, 'selected together'):
                build(None, None, None, **kw)
