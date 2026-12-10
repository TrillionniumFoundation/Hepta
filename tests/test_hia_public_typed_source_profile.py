"""Closed-domain, exact predecessor and complete native observer controls."""
from __future__ import annotations
import ast
from copy import deepcopy
import json
from pathlib import Path
import struct
import unittest

from tools import hia_public_typed_source_profile as domain
from tools import hia_public_typed_native_prepare as preparation
from tools import hia_public_typed_source_derivation as derivation
from tools import hia_public_typed_source_history as history
from tools import derive_hia_public_typed_publication as publication
from tools import export_hia_public_typed_bootstrap as export

ROOT = Path(__file__).resolve().parents[1]


class PublicTypedSourceDomainTests(unittest.TestCase):
    def catalogs(self):
        authority = (ROOT / domain.AUTHORITY).read_bytes()
        cold = (ROOT / domain.COLD_FILES).read_bytes()
        parent = authority if domain.pin(authority) == domain.PARENT_AUTHORITY_PIN else domain.inverse_authority(authority)
        old_cold = cold if domain.pin(cold) == domain.PARENT_COLD_PIN else domain.inverse_cold(cold)
        return parent, old_cold, domain.compose_authority(parent), domain.compose_cold(old_cold)

    def test_full_catalogs_recover_every_predecessor_byte(self):
        parent, old_cold, authority, cold = self.catalogs()
        self.assertEqual(domain.inverse_authority(authority), parent)
        self.assertEqual(domain.inverse_cold(cold), old_cold)
        self.assertEqual(domain.pin(domain.previous.inverse_authority(parent)),
                         domain.previous.PARENT_AUTHORITY_PIN)
        paths, files = json.loads(authority)['paths'], json.loads(cold)['files']
        self.assertEqual(len(paths), domain.SOURCE_COUNT)
        self.assertEqual(len(files), domain.SOURCE_COUNT - 1)
        self.assertEqual(set(paths), set(files) | {domain.CONTRACT})
        self.assertEqual(set(paths) - set(json.loads(parent)['paths']), set(domain.ADDITIONS))
        self.assertEqual(domain.compose_authority(authority), authority)
        self.assertEqual(domain.compose_cold(cold), cold)

    def test_unknown_missing_duplicate_reordered_catalogs_are_refused(self):
        _, _, authority, cold = self.catalogs()
        for raw, field, reader in ((authority, 'paths', domain.inverse_authority),
                                   (cold, 'files', domain.inverse_cold)):
            base = json.loads(raw)
            variants = []
            for kind in ('extra', 'missing', 'duplicate', 'order'):
                value = deepcopy(base)
                if kind == 'extra':
                    value[field].append('examples/hia_bootstrap/unregistered_public_owner.hepta')
                    value[field].sort()
                elif kind == 'missing':
                    value[field].remove(domain.ADDITIONS[0])
                elif kind == 'duplicate':
                    value[field].append(value[field][0])
                    value[field].sort()
                else:
                    value[field][0], value[field][1] = value[field][1], value[field][0]
                variants.append(domain.encoded(value))
            variants.extend((raw + b' ', raw[:-1]))
            for variant in variants:
                with self.subTest(field=field, bytes=len(variant)), self.assertRaises(ValueError):
                    reader(variant)

    def test_complete_old_readers_keep_their_original_domains(self):
        parent, _, authority, _ = self.catalogs()
        domain.previous.inverse_authority(parent)
        with self.assertRaises(ValueError):
            domain.previous.inverse_authority(authority)
        with self.assertRaises(ValueError):
            domain.inverse_authority(parent)
        self.assertNotEqual(domain.PROFILE, domain.previous.PROFILE)

    def test_complete_original_observer_factories_construct(self):
        original = Path(preparation.previous.previous.previous.borrowed.retained.__file__).read_bytes()
        self.assertIsInstance(preparation.select_main(original), ast.Module)
        self.assertTrue(callable(preparation.preparation_function()))
        self.assertTrue(callable(derivation.capture_function()))
        self.assertTrue(callable(derivation.preparation_validator()))
        self.assertTrue(callable(derivation.generation_preparation_validator()))
        self.assertTrue(callable(derivation.bridge_preparation_validator()))
        self.assertTrue(callable(export.export_function()))
        self.assertEqual(len(publication.observation_classes()), 2)
        self.assertIsInstance(publication.preparation_program(), ast.Module)
        self.assertIsInstance(publication.derivation_program(), ast.Module)

    def test_complete_native_packet_domain_and_original_refusals(self):
        _, _, authority, _ = self.catalogs()
        paths = json.loads(authority)['paths']
        metadata = (ROOT / domain.METADATA).read_bytes()
        inventory = b'HIASPI01' + struct.pack('<Q', len(paths)) + b''.join(
            struct.pack('<Q', len(name.encode())) + b'\0' * 32 + name.encode() for name in paths)
        packet = b'HIASCG01' + struct.pack('<3Q', len(metadata), len(inventory), 0) + metadata + inventory
        after = {name: {'bytes': 1, 'sha256': '00' * 32}
                 for name in (*paths, *publication.original.DEVELOPMENT_PLANS)}
        before = deepcopy(after)
        result = publication.check_producer_input(packet, metadata, before, after)
        self.assertEqual(result['source_count'], domain.SOURCE_COUNT)
        self.assertTrue(result['contract_input_is_actual_preparation_predecessor'])
        wrong_count = bytearray(packet)
        struct.pack_into('<Q', wrong_count, 32 + len(metadata) + 8, len(paths) - 1)
        changed_digest = bytearray(packet)
        changed_digest[32 + len(metadata) + 16 + 8] ^= 1
        for raw in (packet[:-1], packet + b'\0', bytes(wrong_count), bytes(changed_digest)):
            with self.subTest(bytes=len(raw)), self.assertRaises(ValueError):
                publication.check_producer_input(raw, metadata, before, after)
        with self.assertRaises(ValueError):
            publication.typed.check_producer_input(packet, metadata, before, after)

    def test_complete_current_source_relations_and_gate_alias(self):
        relation = history.load_relation()
        rows = history.validate_current()
        self.assertEqual(set(rows), set(history.RELATION_PATHS))
        self.assertEqual(len(rows), 6)
        self.assertEqual((ROOT / history.GATE_ALIAS).read_bytes(),
                         (ROOT / history.GATE_PRODUCT).read_bytes())
        self.assertFalse(relation['physical_capture_rewritten'])
        self.assertFalse(relation['native_execution_claimed'])

    def test_complete_relation_endpoint_corruption_is_refused(self):
        relation = history.load_relation()
        for role, name in history.WORKER_PATHS.items():
            raw = (ROOT / name).read_bytes()
            altered = bytearray(raw)
            altered[len(altered) // 2] ^= 1
            with self.subTest(role=role), self.assertRaises(ValueError):
                history.worker_predecessor(role, bytes(altered), relation=relation)
        raw = (ROOT / history.OWNER).read_bytes()
        with self.assertRaises(ValueError):
            history.owner_original_predecessor(raw + b'\n', relation=relation)


if __name__ == '__main__':
    unittest.main()
