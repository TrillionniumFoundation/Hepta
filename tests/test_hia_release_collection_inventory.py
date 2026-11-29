"""Explicit collection inventory admission with the legacy boundary retained."""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import struct
import unittest

from hepta.hia_agent_assembly import assemble_program, render_assembly
from tools.generate_hia_artifact_publication import document
from tools import generate_hia_release_collection as collection
from tools import generate_hia_release_collection_finalize as finalizer
from tools import generate_hia_source_build as author
from tools.generate_hia_release_install import MAX_RELEASE_MEMBERS, WIRE_LIMIT
from tests import test_hia_source_build as original

ROOT = Path(__file__).resolve().parents[1]
ACTUAL_COLLECTION_BYTES = 297959011


def inventory(rows, size):
    data = bytearray(struct.pack('<8sQQ', b'HIAINV01', len(rows), size))
    for name, digest in rows:
        data += struct.pack('<QQ', len(name), len(digest)) + name + digest
    return bytes(data)


def attestation(rows, size):
    return b''.join(bytes([len(name)]) + name + bytes.fromhex(digest.decode('ascii'))
                    for name, digest in sorted(rows)) + struct.pack('<Q8s', size, b'HIAATT01')


class CollectionInventorySourceTests(unittest.TestCase):
    def test_complete_current_authors_equal_physical_hia(self):
        self.assertEqual((ROOT / 'examples/hia_bootstrap/source_build_policy.hepta').read_text(),
                         render_assembly(document(author.policy_source(), 'source_build_policy')))
        source, _ = finalizer.program()
        self.assertEqual((ROOT / 'examples/hia_bootstrap/release_collection_finalize.hepta').read_text(),
                         render_assembly(source))

    def test_collection_selector_preserves_original_finalizer_domain(self):
        path = ROOT / 'examples/hia_bootstrap/release_finalize.hepta'
        before = path.read_bytes()
        original_program = assemble_program(before.decode()).as_dict()
        source, contract = finalizer.program()
        self.assertEqual(path.read_bytes(), before)
        self.assertEqual(contract['legacy_sha256'], sha256(before).hexdigest())
        self.assertEqual(contract['changed_functions'], ['f17', 'f18', 'f24', 'f37', 'f6', 'f9'])
        self.assertEqual(contract['appended_functions'], ['f38'])
        self.assertFalse(contract['legacy_reader_changed'])
        self.assertEqual(finalizer.TEXT[20104], b'inventory-set\0')
        self.assertLessEqual(20104 + len(finalizer.TEXT[20104]), 20120)
        old = next(f for f in original_program['functions'] if f['name'] == 'f9')
        new = next(f for f in source['functions'] if f['name'] == 'f9')
        def operand(function):
            block = next(b for b in function['blocks'] if b['id'] == 'b3')
            return next(o for o in block['ops'] if o['out'][0]['name'] == 'v135')
        self.assertEqual(operand(old)['attrs'], {'value': 9})
        self.assertEqual(operand(new)['attrs'], {'value': 13})
        changed = deepcopy(old)
        operand(changed)['attrs']['value'] = 8
        with self.assertRaisesRegex(ValueError, 'legacy finalizer patch site changed'):
            finalizer.patch_constant(changed, 'b3', 'v135', 9, 13)

    def test_legacy_and_collection_limits_stay_independent(self):
        self.assertEqual(WIRE_LIMIT, 268435456)
        self.assertEqual(MAX_RELEASE_MEMBERS, 384)
        self.assertEqual(collection.CONSTANTS['SET_LIMIT'], 1073872896)
        self.assertEqual(collection.CONSTANTS['MEMBER_LIMIT'], 384)
        self.assertEqual(author.WIRE_LIMIT, 64 << 20)
        self.assertEqual(author.IMAGE_LIMIT, 1 << 20)
        self.assertGreater(ACTUAL_COLLECTION_BYTES, WIRE_LIMIT)
        self.assertLess(ACTUAL_COLLECTION_BYTES, collection.CONSTANTS['SET_LIMIT'])


class CollectionInventoryNativeTests(unittest.TestCase):
    """Use the original complete source-builder fixture and native observer."""
    @classmethod
    def setUpClass(cls):
        original.SourceBuilderNativeTests.setUpClass.__func__(cls)

    @classmethod
    def tearDownClass(cls):
        original.SourceBuilderNativeTests.tearDownClass.__func__(cls)

    setUp = original.SourceBuilderNativeTests.setUp
    run_app = original.SourceBuilderNativeTests.run_app

    def test_original_inventory_byte_boundary_is_unchanged(self):
        rows = [(b'z', b'1' * 64), (b'a', b'0' * 64)]
        for size in (24, 64, WIRE_LIMIT):
            with self.subTest(size=size):
                self.assertEqual(self.run_app(inventory(rows, size), 'inventory'), attestation(rows, size))
        for size in (0, 23, WIRE_LIMIT + 1, ACTUAL_COLLECTION_BYTES, collection.CONSTANTS['SET_LIMIT']):
            with self.subTest(size=size):
                self.assertEqual(self.run_app(inventory(rows, size), 'inventory', code=16), b'')

    def test_collection_inventory_exact_size_domain_and_output(self):
        rows = [(b'abc', b'0123456789abcdef' * 4), (b'a', b'1' * 64)]
        for size in (64, WIRE_LIMIT, WIRE_LIMIT + 1, ACTUAL_COLLECTION_BYTES, collection.CONSTANTS['SET_LIMIT']):
            for order in (rows, rows[::-1]):
                with self.subTest(size=size, order=order):
                    self.assertEqual(self.run_app(inventory(order, size), 'inventory-set'), attestation(rows, size))
        for size in (0, 23, 24, 63, collection.CONSTANTS['SET_LIMIT'] + 1, (1 << 64) - 1):
            with self.subTest(size=size):
                self.assertEqual(self.run_app(inventory(rows, size), 'inventory-set', code=16), b'')

    def test_collection_inventory_rejects_every_malformed_row_domain(self):
        rows = [(('member-%03d' % i).encode(), ('%064x' % i).encode()) for i in range(384)]
        size = ACTUAL_COLLECTION_BYTES
        self.assertEqual(self.run_app(inventory(rows[::-1], size), 'inventory-set'), attestation(rows, size))
        one = [(b'a', b'0' * 64)]
        valid = inventory(one, size)
        bad = [inventory([], size), inventory(rows + [(b'overflow', b'0' * 64)], size),
               inventory(one * 2, size), inventory([(b'.file', b'0' * 64)], size),
               inventory([(b'a/b', b'0' * 64)], size), inventory([(b'a\0b', b'0' * 64)], size),
               inventory([(b'a' * 128, b'0' * 64)], size), inventory([(b'a', b'A' * 64)], size),
               inventory([(b'a', b'g' * 64)], size), inventory([(b'a', b'1' * 63)], size),
               inventory([(b'a', b'1' * 65)], size), valid + b'x', b'HIASET01' + valid[8:],
               valid[:8] + struct.pack('<Q', 2) + valid[16:]]
        bad.extend(valid[:extent] for extent in (0, 7, 8, 16, 23, 24, 31, 39, 40, len(valid) - 1))
        for wire in bad:
            with self.subTest(bytes=len(wire), sha256=sha256(wire).hexdigest()):
                self.assertEqual(self.run_app(wire, 'inventory-set', code=16), b'')

    def test_collection_selector_requires_exact_arguments(self):
        wire = inventory([(b'a', b'0' * 64)], ACTUAL_COLLECTION_BYTES)
        for args in ([], ['inventory_set'], ['inventory-setx'], ['inventory-se'], ['set-inventory'],
                     ['inventory-set', 'extra'], ['inventory'], ['INVENTORY-SET']):
            with self.subTest(args=args):
                self.assertEqual(self.run_app(wire, args=args, code=16), b'')


if __name__ == '__main__':
    unittest.main()
