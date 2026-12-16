"""Data controls: every command is an explicit test double; no image is run."""
from pathlib import Path
import ast
import copy
import json
import os
import tempfile
import unittest
from unittest.mock import patch
from tools import hia_owned_native_input_stage as subject
from tools import hia_owned_native_input_inventory as inventory
from tests.test_hia_owned_native_input_inventory import fixture, encoded, identity

def write(path, raw, mode=0o400):
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    path.write_bytes(raw)
    path.chmod(mode)

class NormalDataFixture:
    def __init__(self, root):
        self.root, self.data = root, fixture()
        self.normal, self.build, self.preparation = (
            root / 'normal', root / 'construction', root / 'preparation')
        self.source, self.native_source = root / 'full-source', root / 'native-source'
        for directory in (self.normal, self.build, self.preparation, self.source, self.native_source):
            directory.mkdir(mode=0o700)
        self.package = self.normal / 'release/store.hiapack'
        self.cold = self.normal / 'cold/final-cold.json'
        self.compiler = self.cold.parent / 'qualification/base/B3.flat'
        self.exporter = self.build / 'toolchain/hia-cold-source-export'
        self.chain_path, self.construction_path = (
            self.normal / 'qualification.json', self.build / 'qualification.json')
        self.output = self.normal / 'owned-input-stage'
        self.members, collection = subject.chain.collection_members(
            self.data['package_raw'], identity(self.data['package_raw'])['sha256'])
        self.digest = identity(self.data['package_raw'])['sha256']
        self.installed = self.normal / 'depot' / self.digest
        self.baseline = encoded(dict(schema='hepta.hia.release-set-finalize.v1',
            **identity(self.data['package_raw']), files=len(self.members),
            volumes=collection['volumes'], published=True, source_attested=True))
        preparation_raw = encoded({'passed': True, 'scope': 'synthetic-data-control'})
        basis, construction = map(json.loads, (self.data['chain_raw'], self.data['construction_raw']))
        basis.update(source=str(self.source), native_source=str(self.native_source),
            installed_rebuild={'receipt': identity(self.baseline)})
        basis['cold']['path'] = str(self.cold)
        basis['ordinary_release']['path'] = str(self.package)
        basis['installation']['root'] = str(self.installed)
        construction['preparation'] = identity(preparation_raw)
        self.data.update(chain_raw=encoded(basis), construction_raw=encoded(construction))
        self.data['chain_sha256'] = identity(self.data['chain_raw'])['sha256']
        self.data['construction_sha256'] = identity(self.data['construction_raw'])['sha256']
        for path, raw, mode in (
            (self.chain_path, self.data['chain_raw'], 0o600),
            (self.construction_path, self.data['construction_raw'], 0o600),
            (self.preparation / 'report.json', preparation_raw, 0o400),
            (self.preparation / 'source-manifest.hiasxm', self.data['source_manifest_raw'], 0o400),
            (self.build / 'toolchain/source.manifest.hiasxm', self.data['source_manifest_raw'], 0o400),
            (self.cold, self.data['cold_raw'], 0o400),
            (self.compiler, self.data['compiler_raw'], 0o400),
            (self.exporter, self.data['exporter_raw'], 0o500),
            (self.package, self.data['package_raw'], 0o400),
            (self.normal / 'installed-source-rebuild.stdout', self.baseline, 0o400),
        ):
            write(path, raw, mode)
        for name, raw in self.data['source_bytes'].items():
            write(self.native_source / name, raw)
        for name, row in self.members.items():
            write(self.installed / name,
                  self.data['package_raw'][row['offset']:row['offset'] + row['bytes']], row['mode'])
        self.installed.chmod(0o500)
        self.original = {str(p): (p.read_bytes(), subject._physical(p.lstat()))
                         for p in (self.chain_path, self.construction_path)}
        self.calls = []

    def arguments(self):
        return dict(chain_path=self.chain_path, chain_sha256=self.data['chain_sha256'],
            construction_path=self.construction_path,
            construction_sha256=self.data['construction_sha256'],
            preparation=self.preparation, output=self.output)

    def command_double(self, test, *, fail_rebuild=False, missing_after=()):
        def command(label, argv, output, report, save, *, timeout, packet_path=None):
            # No delegation or fallback to the real process/entry owner exists.
            test.assertEqual(output, self.output)
            argv = list(map(str, argv))
            self.calls.append(dict(label=label, argv=argv, timeout=timeout))
            report['commands'].append(dict(data_test_double=True, label=label, argv=argv))
            save()
            owned = self.output / 'owned'
            if label == 'owned-source-export':
                test.assertEqual(timeout, 180)
                test.assertIsNone(packet_path)
                script = ast.parse(argv[-1])
                assignments = [node for node in script.body if isinstance(node, ast.Assign)
                    and isinstance(node.targets[0], ast.Attribute)
                    and node.targets[0].attr == 'argv']
                test.assertEqual(len(assignments), 1)
                export_argv = ast.literal_eval(assignments[0].value)
                test.assertEqual(export_argv[0], 'tools.hia_native_cold_export')
                options = dict(zip(export_argv[1::2], export_argv[2::2]))
                test.assertEqual(options['--source'], str(self.native_source))
                test.assertEqual(options['--owned-exporter'], str(owned / inventory.CONTROL_PATHS['exporter']))
                target = Path(options['--output'])
                for name, raw in self.data['source_bytes'].items():
                    write(target / 'run/source' / name, raw)
                receipt = dict(passed=True, source_head='a' * 40,
                    current_source_count=len(self.data['source_bytes']),
                    manifest=identity(self.data['source_manifest_raw']), exporter=identity(self.data['exporter_raw']),
                    owned_exporter_path=options['--owned-exporter'],
                    all_exported_files_exact=True, no_legacy_language_files=True,
                    no_compiled_images=True, construction_input_sources_unchanged=True,
                    cases=[{'mode': n, 'passed': True} for n in (0, 1)],
                    native_only_copy=str(target / 'run/source'))
                write(target / 'qualification.json', encoded(receipt))
                return b'synthetic source-export transcript\n'
            if label in ('owned-depot-install', 'owned-depot-verify'):
                test.assertEqual(timeout, 360)
                test.assertEqual(packet_path, self.package)
                operation = label.rsplit('-', 1)[1]
                expected_entry = (self.installed if operation == 'install' else owned / 'depot' / self.digest) / 'hia-release-set'
                test.assertEqual(argv, [str(expected_entry), operation, str(owned / 'depot'), self.digest])
                if operation == 'install':
                    for name, row in self.members.items():
                        write(owned / 'depot' / self.digest / name,
                              self.data['package_raw'][row['offset']:row['offset'] + row['bytes']], row['mode'])
                    (owned / 'depot' / self.digest).chmod(0o500)
                return encoded(dict(schema='hepta.hia.release-set-install.v1',
                    **identity(self.data['package_raw']), files=len(self.members), volumes=1,
                    published=operation == 'install'))
            test.assertEqual(label, 'owned-input-rebuild')
            test.assertEqual(timeout, 1830)
            test.assertIsNone(packet_path)
            for position in (0, 4, 6, 8):
                test.assertTrue(Path(argv[position]).is_relative_to(owned))
            test.assertEqual(Path(argv[4]).read_bytes(), self.data['compiler_raw'])
            test.assertEqual(Path(argv[6]).read_bytes(), self.data['cold_raw'])
            test.assertEqual(argv[9:], ['--timeout-seconds', '1800'])
            for name, raw in self.data['source_bytes'].items():
                test.assertEqual((Path(argv[8]) / name).read_bytes(), raw)
            if fail_rebuild:
                raise ValueError('synthetic normal-command failure')
            write(Path(argv[2]) / 'store.hiapack', self.data['package_raw'])
            for name in missing_after:
                (owned / name).unlink()
            return self.baseline
        return command

class OwnedNativeInputStageDataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='hia-owned-stage-data-')
        self.root = Path(self.temp.name).resolve()
        self.case = NormalDataFixture(self.root)

    def tearDown(self):
        for directory, dirs, unused in os.walk(self.root):
            Path(directory).chmod(0o700)
            for name in dirs:
                (Path(directory) / name).chmod(0o700)
        self.temp.cleanup()

    def assert_originals(self):
        for name, (raw, stamp) in self.case.original.items():
            path = Path(name)
            self.assertEqual(path.read_bytes(), raw)
            self.assertEqual(subject._physical(path.lstat()), stamp)

    def test_normal_data_handoff_binds_owned_argv_and_unchanged_receipts(self):
        with patch.object(subject, '_command', self.case.command_double(self)):
            result = subject.run_owned_stage(**self.case.arguments())
        self.assertEqual([r['label'] for r in self.case.calls],
            ['owned-source-export', 'owned-depot-install', 'owned-depot-verify', 'owned-input-rebuild'])
        self.assertEqual([r['timeout'] for r in self.case.calls], [180, 360, 360, 1830])
        self.assertTrue(result['passed'] and result['owned_tree_unchanged'])
        self.assertTrue(result['all_original_inputs_reobserved'])
        self.assertFalse(result['original_chain_rewritten'])
        self.assertFalse(result['origin_unavailability_observed'])
        self.assertFalse(result['isolated_independence_qualified'])
        self.assertFalse(result['execution_code_attested'])
        self.assert_originals()

    def test_failed_added_command_preserves_successful_original_receipts(self):
        with patch.object(subject, '_command', self.case.command_double(self, fail_rebuild=True)):
            with self.assertRaisesRegex(ValueError, 'original chain and all new evidence retained'):
                subject.run_owned_stage(**self.case.arguments())
        result = json.loads((self.case.output / 'qualification.json').read_bytes())
        self.assertFalse(result['passed'])
        self.assertFalse(result['native_input_rebuild_passed'])
        self.assertIn('synthetic normal-command failure', result['error'])
        self.assertTrue(result['owned_tree_unchanged'])
        self.assertTrue(result['original_chain_unchanged'])
        self.assert_originals()

    def test_final_observation_records_each_missing_owned_input(self):
        missing = (inventory.CONTROL_PATHS['compiler'], inventory.CONTROL_PATHS['cold'])
        with patch.object(subject, '_command', self.case.command_double(self, missing_after=missing)):
            with self.assertRaises(ValueError):
                subject.run_owned_stage(**self.case.arguments())
        result = json.loads((self.case.output / 'qualification.json').read_bytes())
        after = json.loads((self.case.output / 'OWNED_AFTER.json').read_bytes())
        self.assertTrue(set(missing).issubset(after['errors']))
        self.assertFalse(result['passed'])
        self.assertFalse(result['owned_tree_unchanged'])
        self.assertTrue(result['all_original_inputs_reobserved'])
        self.assert_originals()

    def test_bad_original_commitment_rejects_before_any_materialization(self):
        arguments = self.case.arguments()
        arguments['chain_sha256'] = '0' * 64
        with patch.object(subject, '_command', side_effect=AssertionError('no commands permitted')):
            with self.assertRaisesRegex(ValueError, 'before output creation'):
                subject.run_owned_stage(**arguments)
        self.assertFalse(self.case.output.exists())
        self.assert_originals()

    def test_closed_layout_and_disjoint_output_remain_required(self):
        bound = json.loads(inventory.bind_inventory(**self.case.data))
        owned, result = self.case.output / 'owned', self.case.output / 'rebuilt'
        for change in ('source', 'compiler', 'depot', 'inside-output', 'ancestor-output', 'relative-owned'):
            with self.subTest(change=change):
                value, actual_owned, actual_result = copy.deepcopy(bound), owned, result
                if change == 'source': value['source_root'] = str(self.case.native_source)
                elif change == 'compiler': value['controls']['compiler'] = str(self.case.compiler)
                elif change == 'depot': value['native_root'] = 'depot/../outside'
                elif change == 'inside-output': actual_result = owned / 'rebuilt'
                elif change == 'ancestor-output': actual_result = owned.parent
                else: actual_owned = Path('relative-owned')
                with self.assertRaises(ValueError):
                    subject._rebuild_argv(actual_owned, actual_result, value)

if __name__ == '__main__':
    unittest.main(verbosity=2)
