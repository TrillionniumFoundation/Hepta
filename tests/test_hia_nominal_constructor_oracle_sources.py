"""Whole-source custody for the constructor's retained native oracle images."""
from hashlib import sha256
import json
from pathlib import Path
import unittest

ROOT = Path(__file__).resolve().parents[1]
FIXTURE = ROOT / 'tests/fixtures/hia_nominal_constructor_oracle_source_v1.json'


def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


class NominalConstructorOracleSourceTests(unittest.TestCase):
    def test_complete_standalone_source_inverse_and_forward_are_exact(self):
        value = json.loads(FIXTURE.read_bytes())
        self.assertEqual(value['schema'], 'hepta.hia.nominal-constructor-oracle-source.v1')
        raw = (ROOT / value['source']).read_bytes()
        self.assertEqual(pin(raw), value['current'])
        old = value['old_function'].encode()
        new = value['new_function'].encode()
        self.assertEqual(raw.count(new), 1)
        restored = raw.replace(new, old)
        self.assertEqual(pin(restored), value['predecessor'])
        self.assertEqual(restored.count(old), 1)
        self.assertEqual(restored.replace(old, new), raw)
        self.assertFalse(value['qualification_transferred'])

    def test_native_release_builder_and_complete_original_runtime_are_unchanged(self):
        value = json.loads(FIXTURE.read_bytes())
        for name, expected in value['unchanged_inputs'].items():
            with self.subTest(path=name):
                self.assertEqual(pin((ROOT / name).read_bytes()), expected)

    def test_all_original_constructor_roles_retain_the_original_source_paths(self):
        from tools.build_hia_nominal_constructor import COMPONENTS, CONSTRUCTOR_IMAGES
        value = json.loads(FIXTURE.read_bytes())
        self.assertEqual({role: COMPONENTS[role] for role in CONSTRUCTOR_IMAGES},
                         value['constructor_sources'])
        self.assertEqual(len(value['constructor_sources']), 20)
        self.assertEqual(value['runtime_oracle_roles'], ['owner', 'render', 'types'])
        for name in value['runtime_oracle_roles']:
            self.assertIn(name, value['constructor_sources'])

    def test_declared_source_and_archive_include_the_complete_relation(self):
        from tools.hia_selfhost_contract import SOURCE_FILES
        declared = (ROOT / 'MANIFEST.in').read_text().splitlines()
        for name in ('tests/test_hia_nominal_constructor_oracle_sources.py',
                     'tests/fixtures/hia_nominal_constructor_oracle_source_v1.json',
                     'docs/HIA_NOMINAL_CONSTRUCTOR_ORACLE_IMAGES.md'):
            with self.subTest(path=name):
                self.assertIn(name, SOURCE_FILES)
                self.assertIn('include ' + name, declared)


if __name__ == '__main__':
    unittest.main()
