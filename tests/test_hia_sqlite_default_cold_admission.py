"""Data-only full-admission controls; no synthetic vector qualifies a product."""
from __future__ import annotations
import ast
import copy
from hashlib import sha256
import json
from pathlib import Path
import unittest

from hepta import hia_sqlite_cold_admission as admission

ROOT = Path(__file__).resolve().parents[1]


def encode(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':')) + '\n').encode()


class SqliteDefaultColdAdmissionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.metadata_raw = (ROOT / admission.METADATA_SOURCE).read_bytes()
        cls.authority_raw = (ROOT / admission.AUTHORITY_SOURCE).read_bytes()
        metadata = json.loads(cls.metadata_raw)
        paths = json.loads(cls.authority_raw)['paths']
        pins = {name: 'a' * 64 for name in paths if name != admission.CONTRACT_SOURCE}
        pins[admission.METADATA_SOURCE] = sha256(cls.metadata_raw).hexdigest()
        pins[admission.AUTHORITY_SOURCE] = sha256(cls.authority_raw).hexdigest()
        metadata['source_identity']['files'] = pins
        cls.contract_raw = encode(metadata)
        cls.sources = {**pins, admission.CONTRACT_SOURCE: sha256(cls.contract_raw).hexdigest()}
        cls.compiler = b'explicit synthetic compiler bytes for parser controls only'
        cls.report = {
            'schema': admission.SCHEMA, 'status': admission.STATUS, 'returncode': 0,
            'profile': metadata['profile'], 'source_manifest': cls.sources,
            'checks': {name: True for name in metadata['native_cold_qualification']['checks']},
            'qualification_wall_limit_seconds': 180, 'cleanup_wall_limit_seconds': 3,
            'nested_wall_elapsed_ns': 1, 'cleanup_wall_elapsed_ns': 0,
            'generation_sha256': [sha256(cls.compiler).hexdigest()] * 3,
            'modified_generation_sha256': ['b' * 64, 'c' * 64, 'c' * 64],
            'seed_sha256': 'd' * 64,
            'native_flat_observer_hex': admission.reference_image().hex(),
            'scheduler': {'phase_workers': 2, 'archive_workers': 1,
                'max_pending_archives': 2, 'max_unsealed_phases': 4,
                'peak_phase_workers': 2, 'peak_archive_workers': 1,
                'peak_pending_archives': 2, 'peak_unsealed_phases': 4},
            'qualification_families': {
                name: {'original': True, 'modified': True}
                for name in ('capacity', 'cfg', 'elf', 'chain', 'owned', 'bulk', 'loan',
                    'resource', 'tail', 'select', 'effects', 'multi', 'keyword',
                    'signed', 'scalar-casts', 'explicit-traps', 'cli', 'names', 'exports')},
            'phases': [{**row, 'nodes_retained': row['node_count'], 'returncode': 0,
                       'cleanup_complete': True, 'sealed': True,
                       'journal_sha256': 'e' * 64, 'archive_sha256': 'f' * 64}
                      for row in metadata['native_cold_qualification']['phase_plan_catalog']],
        }

    def admit(self, raw=None, **overrides):
        arguments = {'contract_bytes': self.contract_raw,
                     'metadata_bytes': self.metadata_raw, 'authority_bytes': self.authority_raw}
        arguments.update(overrides)
        return admission.admit_installed_cold(self.compiler,
            encode(self.report) if raw is None else raw, **arguments)

    def test_complete_original_reader_and_observer_are_retained(self):
        original = (ROOT / 'tools/hia_native_cold_admission.py').read_bytes()
        current = (ROOT / 'hepta/hia_sqlite_cold_admission.py').read_bytes()
        self.assertTrue(current.startswith(original))
        self.assertEqual(sha256(original).hexdigest(), admission.ORIGINAL_ADMISSION_SHA256)
        observer = (ROOT / 'tools/generate_hia_native_observer.py').read_bytes()
        self.assertEqual(sha256(observer).hexdigest(), admission.ORIGINAL_OBSERVER_SHA256)
        old = ast.parse(observer)
        new = ast.parse(current)
        for name in ('reference_image',):
            a = next(n for n in old.body if isinstance(n, ast.FunctionDef) and n.name == name)
            b = next(n for n in new.body if isinstance(n, ast.FunctionDef) and n.name == name)
            self.assertEqual(ast.dump(a), ast.dump(b))
        self.assertEqual(sha256(admission.reference_image()).hexdigest(),
                         '830b80e8b1acf852cb7cb103abe453cfdd800b34d6f992e5396769cb6c7f8e30')

    def test_complete_synthetic_parser_vector(self):
        self.assertEqual(self.admit(), self.sources)

    def test_full_report_failures_do_not_borrow_compiler_hash(self):
        changes = [
            lambda r: r.update(status='FAIL'),
            lambda r: r.update(returncode=124),
            lambda r: r['checks'].__setitem__(next(iter(r['checks'])), False),
            lambda r: r.update(qualification_wall_limit_seconds=181),
            lambda r: r.update(cleanup_wall_limit_seconds=4),
            lambda r: r.update(nested_wall_elapsed_ns=180000000001),
            lambda r: r.update(cleanup_wall_elapsed_ns=3000000001),
            lambda r: r['generation_sha256'].__setitem__(0, '0' * 64),
            lambda r: r.update(native_flat_observer_hex='00' * 1107),
            lambda r: r['scheduler'].update(max_pending_archives=3),
            lambda r: r['qualification_families']['capacity'].update(modified=False),
            lambda r: r['phases'].pop(),
            lambda r: r['phases'][0].update(archive_sha256='0' * 64),
            lambda r: r['phases'][0].update(nodes_retained=0),
            lambda r: r['source_manifest'].pop(next(iter(r['source_manifest']))),
        ]
        for number, change in enumerate(changes):
            with self.subTest(number=number):
                report = copy.deepcopy(self.report)
                change(report)
                with self.assertRaises(ValueError):
                    self.admit(encode(report))

    def test_fixed_metadata_cannot_choose_a_weaker_profile(self):
        value = json.loads(self.metadata_raw)
        value['native_cold_qualification']['qualification_wall_limit_seconds'] = 181
        with self.assertRaisesRegex(ValueError, 'fixed package profile'):
            self.admit(metadata_bytes=encode(value))
        value = json.loads(self.contract_raw)
        value['native_cold_qualification']['checks'] = []
        with self.assertRaisesRegex(ValueError, 'fixed full metadata'):
            self.admit(contract_bytes=encode(value))

    def test_complete_authority_cannot_be_projected_or_rebound(self):
        value = json.loads(self.authority_raw)
        value['paths'].pop()
        with self.assertRaisesRegex(ValueError, 'complete authority'):
            self.admit(authority_bytes=encode(value))
        value = json.loads(self.contract_raw)
        value['source_identity']['files'][admission.METADATA_SOURCE] = '0' * 64
        with self.assertRaises(ValueError):
            self.admit(contract_bytes=encode(value))

    def test_unsigned_resource_tokens_keep_original_negative_zero_refusal(self):
        raw = encode(self.report)
        raw = raw.replace(b'"cleanup_wall_elapsed_ns":0', b'"cleanup_wall_elapsed_ns":-0')
        self.assertNotEqual(raw, encode(self.report))
        with self.assertRaises(ValueError):
            self.admit(raw)

    def test_duplicate_cold_fields_remain_rejected(self):
        raw = encode(self.report)
        raw = b'{"schema":"different",' + raw[1:]
        with self.assertRaisesRegex(ValueError, 'duplicate native cold field'):
            self.admit(raw)


if __name__ == '__main__':
    unittest.main()
