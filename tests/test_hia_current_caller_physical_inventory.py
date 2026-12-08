"""Complete physical caller observation, separate from contract construction."""
from contextlib import contextmanager
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_selfhost_contract as contract
from tools import read_hia_store_file_capture_callers as reader

ROOT = Path(__file__).resolve().parents[1]


class CurrentCallerPhysicalInventoryTests(unittest.TestCase):
    @contextmanager
    def source_fixture(self):
        with tempfile.TemporaryDirectory(prefix='hia-caller-physical-inventory-') as temporary:
            root = Path(temporary)
            for name, raw in {
                'source.txt': b'physical source\n',
                contract.CONTRACT_PATH: b'generated contract v1\n',
                'rust/hia-core-shadow/Cargo.toml': b'[package]\nname="fixture"\n',
                'rust/hia-core-shadow/Cargo.lock': b'version=4\n',
            }.items():
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
            with patch.object(contract, 'SOURCE_FILES', ('source.txt',)):
                yield root

    def test_generated_contract_is_observed_but_not_its_own_construction_source(self):
        with self.source_fixture() as root:
            observed = contract.file_digests(root)
            self.assertIn(contract.CONTRACT_PATH, observed)
            self.assertEqual(observed[contract.CONTRACT_PATH],
                             sha256((root / contract.CONTRACT_PATH).read_bytes()).hexdigest())
            constructed = contract.source_file_digests(root)
            self.assertNotIn(contract.CONTRACT_PATH, constructed)
            self.assertEqual({name: value for name, value in observed.items()
                              if name != contract.CONTRACT_PATH}, constructed)

    def test_physical_observation_tracks_and_requires_generated_contract_bytes(self):
        with self.source_fixture() as root:
            before = contract.file_digests(root)
            target = root / contract.CONTRACT_PATH
            target.write_bytes(b'generated contract v2\n')
            after = contract.file_digests(root)
            self.assertNotEqual(before, after)
            self.assertEqual({name for name in before if before[name] != after[name]},
                             {contract.CONTRACT_PATH})
            target.unlink()
            with self.assertRaises(FileNotFoundError):
                contract.file_digests(root)
            self.assertNotIn(contract.CONTRACT_PATH, contract.source_file_digests(root))

    def test_complete_hosted_constructor_keeps_generated_contract_out_of_identity(self):
        self.assertNotIn(contract.CONTRACT_PATH,
                         contract.support_contract(ROOT)['source_identity']['files'])

    @contextmanager
    def reader_fixture(self):
        with tempfile.TemporaryDirectory(prefix='hia-caller-independent-inventory-') as temporary:
            base = Path(temporary)
            root = base / 'source'
            declared = (reader.READER, reader.QUALIFIER, reader.SOURCE)
            files = {name: b'fixture source\n' for name in (
                *declared, reader.FIXTURE, reader.CONTRACT, 'tools/qualify_hia_emission_callers.py',
                'tests/caller.py', 'reviewed/late-input.txt',
                'rust/hia-core-shadow/Cargo.toml', 'rust/hia-core-shadow/Cargo.lock')}
            files['tools/hia_selfhost_contract.py'] = (
                'SOURCE_FILES = ' + repr(declared) + '\n').encode()
            files['reports/unrelated.json'] = b'{"not_a_source":true}\n'
            for name, raw in files.items():
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(raw)
            outside = base / 'outside-report.json'
            outside.write_bytes(b'{"external":true}\n')
            original = {'callers': {'tests.caller': {'path': 'tests/caller.py'}}}
            captures = reader.Captures()
            captures.take(root / 'reports/unrelated.json')
            captures.take(outside)
            with patch.object(reader, 'builder_inputs', return_value=()):
                yield root, outside, original, captures

    def test_independent_reader_includes_reviewed_inputs_without_unrelated_reports(self):
        with self.reader_fixture() as (root, outside, original, captures):
            def admitted(repository, own, *, terminal_evidence=None):
                self.assertEqual(repository, root)
                own.take(root / 'reviewed/late-input.txt')
                return original, [], {}, []
            with patch.object(reader, 'original_callers', side_effect=admitted):
                observed = reader.hosted_source_map(root, captures, original)
            self.assertIn('reviewed/late-input.txt', observed)
            self.assertEqual(observed['reviewed/late-input.txt'],
                             sha256((root / 'reviewed/late-input.txt').read_bytes()).hexdigest())
            self.assertNotIn('reports/unrelated.json', observed)
            self.assertNotIn(str(outside), observed)
            captures.unchanged()

    def test_independent_reader_refuses_changed_reviewed_bytes_before_return(self):
        with self.reader_fixture() as (root, _, original, captures):
            def changed(repository, own, *, terminal_evidence=None):
                target = root / 'reviewed/late-input.txt'
                own.take(target)
                target.write_bytes(b'changed after admission\n')
                return original, [], {}, []
            with patch.object(reader, 'original_callers', side_effect=changed):
                with self.assertRaises(ValueError):
                    reader.hosted_source_map(root, captures, original)

    def test_independent_reader_refuses_different_inventory_and_external_source(self):
        for fault in ('different-inventory', 'external-source'):
            with self.subTest(fault=fault), self.reader_fixture() as (root, outside, original, captures):
                def unbound(repository, own, *, terminal_evidence=None):
                    own.take(outside if fault == 'external-source'
                             else root / 'reviewed/late-input.txt')
                    return ({'callers': {}} if fault == 'different-inventory' else original), [], {}, []
                with patch.object(reader, 'original_callers', side_effect=unbound):
                    with self.assertRaises(ValueError):
                        reader.hosted_source_map(root, captures, original)


if __name__ == '__main__':
    unittest.main()
