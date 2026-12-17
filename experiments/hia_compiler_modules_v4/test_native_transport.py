"""Custody and actual-descriptor controls for the explicit compiler v4 path."""
from hashlib import sha256
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from workspace import HERE
import native_transport as native


class CompilerNativeTransportControls(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = HERE / 'native-transport-experiment'
        cls.objects = tuple((HERE / (name + '.reference.o')).read_bytes()
                            for name in ('compiler_state', 'compiler_types', 'compiler_names', 'compiler_exports'))
        cls.payload = (HERE / 'f121.reference.linked').read_bytes()
        cls.symbol = native.public_entry_symbol('f121')

    def test_actual_descriptor_rebinds_original_object_and_two_resources(self):
        image, descriptor, binding = native.unpack_linked(self.payload, self.objects, self.symbol)
        self.assertEqual(len(image), 20480)
        self.assertEqual(len(descriptor), 256)
        self.assertEqual(binding['parameters'], ['readbuf', 'mutbuf'])
        self.assertEqual(binding['object_index'], 3)
        self.assertEqual(binding['callable_offset'], 18940)
        self.assertFalse(binding['pointer_ownership_established'])

    def test_rejects_descriptor_memory_order_object_selection_and_extents(self):
        words = struct.unpack_from('<32Q', self.payload, len(self.payload) - 256)
        changes = {0: words[0] ^ 1, 1: 3, 2: words[2] + 1, 4: 232, 5: 14,
                   8: 3, 9: 8, 10: 2, 11: 6, 12: 7, 13: 6, 14: 1,
                   28: int.from_bytes(b'HBC3', 'little'), 29: 0, 30: 255, 31: 999}
        for index, value in changes.items():
            with self.subTest(word=index):
                payload = bytearray(self.payload)
                struct.pack_into('<Q', payload, len(payload) - 256 + index * 8, value)
                with self.assertRaises(ValueError):
                    native.unpack_linked(bytes(payload), self.objects, self.symbol)

    def test_rejects_final_wrapper_changed_even_with_same_descriptor(self):
        payload = bytearray(self.payload)
        payload[18940] ^= 1
        with self.assertRaisesRegex(ValueError, 'linked wrapper'):
            native.unpack_linked(bytes(payload), self.objects, self.symbol)

    def test_rejects_different_actual_object_or_public_symbol(self):
        obj = bytearray(self.objects[3])
        struct.pack_into('<I', obj, 48, int.from_bytes(b'HBC3', 'little'))
        with self.assertRaises(ValueError):
            native.unpack_linked(self.payload, self.objects[:3] + (bytes(obj),), self.symbol)
        with self.assertRaises(ValueError):
            native.unpack_linked(self.payload, self.objects, native.public_entry_symbol('other'))

    def test_packet_refuses_old_header_truncation_and_trailing_bytes(self):
        raw = (HERE / 'compiler_exports.packet').read_bytes()
        self.assertEqual(native.packet_assembly(raw), (HERE / 'compiler_exports.hepta').read_bytes())
        old = bytearray(raw)
        struct.pack_into('<Q', old, 8, 3)
        for invalid in (bytes(old), raw[:63], raw[:-1], raw + b'0'):
            with self.subTest(length=len(invalid)):
                with self.assertRaises(ValueError):
                    native.packet_assembly(invalid)

    def changed_manifest(self, update):
        value = json.loads((self.folder / 'object.selection.json').read_bytes())
        update(value)
        raw = json.dumps(value).encode()
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'manifest.json'
            path.write_bytes(raw)
            with self.assertRaises(ValueError):
                native.ExperimentalImageSelection('object', str(path), sha256(raw).hexdigest())

    def test_experiment_refuses_release_promotion_unknown_fields_and_wrong_role(self):
        for key, value in (('release_qualified', True), ('role', 'frontend'),
                           ('schema', 'hepta.hia.borrowed-cfg-module-object-native.v3'),
                           ('additional_permission', 'execute')):
            with self.subTest(field=key):
                self.changed_manifest(lambda data: data.update({key: value}))

    def test_experiment_refuses_source_image_receipt_or_compiler_identity_drift(self):
        for field in ('source_sha256', 'image_sha256', 'receipt_sha256', 'compiler_sha256'):
            with self.subTest(field=field):
                self.changed_manifest(lambda value: value.update({field: '0' * 64}))

    def test_refuses_before_image_selection_inside_existing_worker_scope(self):
        manifest = self.folder / 'object.selection.json'
        with patch('native_transport.native_helpers_scope_active', return_value=True):
            with self.assertRaisesRegex(ValueError, 'outside worker scopes'):
                native.ExperimentalImageSelection('object', str(manifest), sha256(manifest.read_bytes()).hexdigest())

    def test_manifest_hash_is_required_and_binds_exact_bytes(self):
        path = self.folder / 'object.selection.json'
        for bad in ('', '0' * 64, 'A' * 64, None):
            with self.subTest(value=bad):
                with self.assertRaises(ValueError):
                    native.ExperimentalImageSelection('object', str(path), bad)

    def test_receipt_rejects_boolean_status_truncated_result_or_foreign_execution(self):
        original = json.loads((self.folder / 'object.selection.json').read_bytes())
        receipt = json.loads(Path(original['receipt_path']).read_bytes())
        controls = (('abi_status', False), ('format', 'shared'),
                    ('result_u64', receipt['result_u64'] + (1 << 32)),
                    ('core_u32', 0), ('return_encoding', 'unchecked'),
                    ('source_sha256', '0' * 64), ('image_sha256', '0' * 64),
                    ('forbidden_compiler_modules_loaded', ['substituted.backend']))
        for field, value in controls:
            with self.subTest(field=field), tempfile.TemporaryDirectory() as tmp:
                observed = dict(receipt, **{field: value})
                raw = json.dumps(observed).encode()
                receipt_path = Path(tmp) / 'receipt.json'
                receipt_path.write_bytes(raw)
                manifest = dict(original, receipt_path=str(receipt_path), receipt_sha256=sha256(raw).hexdigest())
                manifest_raw = json.dumps(manifest).encode()
                manifest_path = Path(tmp) / 'manifest.json'
                manifest_path.write_bytes(manifest_raw)
                with self.assertRaisesRegex(ValueError, 'native-receipt binding'):
                    native.ExperimentalImageSelection('object', str(manifest_path), sha256(manifest_raw).hexdigest())


if __name__ == '__main__':
    unittest.main()
