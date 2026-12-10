"""Control the exact new production domain without claiming an observed production."""
from pathlib import Path
from hashlib import sha256
import ast
import json
import struct
import unittest
from unittest.mock import patch

from tools import hia_public_typed_native_contract_production as production
from tools import hia_public_typed_source_profile as profile


def frame(names):
    raw = bytearray(struct.pack('<8s3Q', b'HIASXM01', len(names), 1, 0))
    for name in names:
        encoded = name.encode()
        raw.extend(struct.pack('<2Q', len(encoded), 17))
        raw.extend(sha256(encoded).digest())
        raw.extend(encoded)
    return bytes(raw)


class PublicTypedNativeProductionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        raw = (profile.ROOT / profile.AUTHORITY).read_bytes()
        cls.authority = profile.compose_authority(raw)
        cls.names = json.loads(cls.authority)['paths']
        cls.old_names = json.loads(profile.inverse_authority(cls.authority))['paths']

    def test_complete_cp_validator_and_helper_inverse(self):
        raw = Path(production.original.__file__).read_bytes()
        tree = production.selected_program(raw)
        self.assertEqual([node.name for node in tree.body], ['git_source', 'validate'])
        for name in ('manifest', 'producer_packet'):
            self.assertEqual([node.name for node in production.helper_program(name).body], [name])
        self.assertEqual(raw, Path(production.original.__file__).read_bytes())

    def test_manifest_requires_exact_new_domain(self):
        old = frame(self.old_names)
        new = frame(self.names)
        self.assertEqual(set(production.original.manifest(old)), set(self.old_names))
        self.assertEqual(set(production.manifest(new)), set(self.names))
        for broken in (old, new[:-1], new + b'\0',
                       struct.pack('<8s3Q', b'HIASXM01', 1933, 1, 0) + new[32:]):
            with self.assertRaises((ValueError, AssertionError)):
                production.manifest(broken)

    def test_producer_packet_keeps_complete_inventory_and_actual_contract_predecessor(self):
        metadata = b'complete-native-metadata-protocol-control'
        after = {name: {'bytes': 17, 'sha256': sha256(name.encode()).hexdigest()}
                 for name in self.names}
        after.update({name: {'bytes': 3, 'sha256': sha256(name.encode()).hexdigest()}
                      for name in production.PLANS})
        before = dict(after)
        before[production.CONTRACT] = {'bytes': 21, 'sha256': sha256(b'actual-predecessor').hexdigest()}

        def packet(names, wrong_contract=False):
            inventory = bytearray(struct.pack('<8sQ', b'HIASPI01', len(names)))
            for name in names:
                digest = (after if wrong_contract or name != production.CONTRACT else before)[name]['sha256']
                encoded = name.encode()
                inventory.extend(struct.pack('<Q', len(encoded)) + bytes.fromhex(digest) + encoded)
            return struct.pack('<8s3Q', b'HIASCG01', len(metadata), len(inventory), 0) + metadata + inventory

        good = packet(self.names)
        result = production.producer_packet(good, metadata, before, after)
        self.assertEqual(result['source_count'], profile.SOURCE_COUNT)
        self.assertTrue(result['contract_input_is_actual_preparation_predecessor'])
        for broken in (packet(self.old_names), packet(self.names, True), good[:-1],
                       packet([*self.names[:-1], self.names[-2]])):
            with self.assertRaises((ValueError, AssertionError)):
                production.producer_packet(broken, metadata, before, after)

    def test_unbound_template_cannot_claim_native_production(self):
        with patch.object(production, 'SOURCE_HEAD', None):
            with self.assertRaises((ValueError, AssertionError)):
                production.functions()
            with self.assertRaises((ValueError, AssertionError)):
                production.validate({}, lambda _: b'', lambda _: b'', {})


if __name__ == '__main__':
    unittest.main()
