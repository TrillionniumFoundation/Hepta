"""Explicit experiment boundary controls; no default owner/profile activation."""
from __future__ import annotations

import json
import os
from pathlib import Path
import resource
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parent))
from workspace_v5 import HERE
from owned_compiler_adapter import OwnedCompiler, OwnedMutableRegion, require_disjoint_backings, validate_return
from native_transport_v5 import unpack_linked, public_entry_symbol, digest
from hepta.hia_json_preflight_native import NativeHiaJsonImage


class OwnedBoundaryTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix='v5-boundary-', dir=HERE)
        self.folder = Path(self.directory.name)

    def tearDown(self):
        self.directory.cleanup()

    def machine(self, body):
        # These tiny private test entries make no external calls. They expose
        # specific malformed return/write behaviors to the owned adapter.
        image = bytes(256) + body + bytes(max(0, 13 - len(body)))
        loaded = NativeHiaJsonImage(image, digest(image))
        return OwnedCompiler(self.folder, loaded, image, entry_offset=256)

    def test_full_RAX_status_high_word_is_observed(self):
        body = b'\x48\xb8' + struct.pack('<Q', 1 << 32) + b'\xc3'
        with self.assertRaisesRegex(ValueError, 'C wrapper status'):
            self.machine(body).invoke('high-status', b'', b'', b'')

    def test_incomplete_32bit_result_write_is_rejected(self):
        body = bytes.fromhex('c7060000000031c0c3')
        with self.assertRaisesRegex(ValueError, 'zero-extended u32'):
            self.machine(body).invoke('partial-result', b'', b'', b'')

    def test_full_width_u32_refusal_is_a_Core_result(self):
        body = b'\x48\xb8' + struct.pack('<Q', 0xffffffff) + bytes.fromhex('48890631c0c3')
        row, out, work = self.machine(body).invoke('Core-refusal', b'', b'', b'')
        self.assertEqual((row['C_status'], row['core_u32'], out, work), (0, 0xffffffff, b'', b''))

    def test_argument_slots_are_immutable(self):
        body = bytes.fromhex('48c7070000000048c7060000000031c0c3')
        with self.assertRaisesRegex(AssertionError, 'source/slots'):
            self.machine(body).invoke('changed-slots', b'', b'', b'')

    def test_result_redzone_is_checked(self):
        body = bytes.fromhex('c646ff0048c7060000000031c0c3')
        with self.assertRaisesRegex(AssertionError, 'result slot redzone'):
            self.machine(body).invoke('result-redzone', b'', b'', b'')

    def test_empty_mutable_region_keeps_actual_backing_identity(self):
        with OwnedMutableRegion(self.folder, 'owned-cfg-empty.bin', b'') as owner:
            with self.assertRaisesRegex(ValueError, 'overlap'):
                require_disjoint_backings([(owner.pointer - 16, owner.size, 'out'),
                                           (owner.pointer - 16, owner.size, 'work')])

    def test_partial_backing_overlap_is_rejected(self):
        with OwnedMutableRegion(self.folder, 'owned-cfg-overlap.bin', bytes(16)) as owner:
            with self.assertRaisesRegex(ValueError, 'overlap'):
                require_disjoint_backings([(owner.pointer - 16, owner.size, 'out'),
                                           (owner.pointer, 16, 'work_alias')])

    def test_noncanonical_python_status_is_not_authority(self):
        with self.assertRaises(ValueError): validate_return(False, 0)
        with self.assertRaises(ValueError): validate_return(0, True)


class DescriptorBoundaryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = Path(os.environ['HIA_V5_PIPELINE_OUTPUT'])
        record = json.loads((cls.folder / 'native-result.json').read_bytes())
        cls.objects = tuple((cls.folder / (row['module'] + '.native.o')).read_bytes() for row in record['modules'])
        cls.payload = (cls.folder / 'f0.native.linked').read_bytes()
        cls.record = record

    def test_actual_descriptor_binds_all_three_regions_and_u32(self):
        _image, _descriptor, abi = unpack_linked(self.payload, self.objects, public_entry_symbol('f0'))
        self.assertEqual(abi, self.record['entry'])
        self.assertEqual(abi['parameters'], ['readbuf', 'mutbuf', 'mutbuf'])
        self.assertEqual(abi['returns'], ['u32'])

    def test_result_and_resource_profile_changes_are_rejected(self):
        for word, value in ((1, 4), (8, 2), (10, 1), (14, 6)):
            with self.subTest(word=word):
                bad = bytearray(self.payload)
                struct.pack_into('<Q', bad, len(bad) - 256 + word * 8, value)
                with self.assertRaises(ValueError):
                    unpack_linked(bytes(bad), self.objects, public_entry_symbol('f0'))

    def test_changed_linked_wrapper_is_not_authorized_by_descriptor(self):
        bad = bytearray(self.payload); bad[self.record['entry']['callable_offset'] + 9] ^= 1
        with self.assertRaises(ValueError):
            unpack_linked(bytes(bad), self.objects, public_entry_symbol('f0'))


if __name__ == '__main__':
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    resource.setrlimit(resource.RLIMIT_CPU, (10, 10))
    resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))
    resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))
    if sys.argv[1:] == ['--owned-only']:
        suite = unittest.defaultTestLoader.loadTestsFromTestCase(OwnedBoundaryTests)
        raise SystemExit(not unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful())
    unittest.main(verbosity=2)
