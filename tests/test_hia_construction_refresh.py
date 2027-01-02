"""Complete construction-author admission and failure-before-publication controls."""
from pathlib import Path
import shutil
import tempfile
import unittest
from unittest.mock import patch

from tools import refresh_hia_derived as refresh

ROOT = Path(__file__).resolve().parents[1]


class CurrentConstructionSourceRefreshTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='hia-construction-derived-controls-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve() / 'checkout'
        self.rows = {}
        for name in sorted(refresh.CONSTRUCTION_OUTPUTS):
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            raw = ('captured construction source: ' + name + '\n').encode()
            path.write_bytes(raw)
            path.chmod(0o644)
            self.rows[name] = (raw, refresh.stamp(path))

    def original(self):
        for name, (raw, identity) in self.rows.items():
            self.assertEqual((self.root / name).read_bytes(), raw)
            self.assertEqual(refresh.stamp(self.root / name), identity)

    def expected(self, stage, stamps):
        with (patch.object(refresh, 'DERIVED_DOCUMENTS', frozenset()),
              patch.object(refresh, 'DERIVED_CODE', frozenset())):
            return refresh.expected_outputs(stage, self.rows, stamps)

    def test_closed_construction_domain_and_original_stage_subsequence(self):
        self.assertEqual(refresh.CONSTRUCTION_AUTHORS,
                         ('direct_load_plan', 'release_build_entry', 'worker_install_entry', 'worker_config_bind'))
        self.assertEqual(refresh.CONSTRUCTION_OUTPUTS, frozenset(
            'examples/hia_bootstrap/' + name + '.hepta' for name in (
                'direct_load_plan', 'direct_call_packer',
                'release_build_entry', 'release_build_entry_bind', 'release_build_entry_packer',
                'worker_install_entry', 'worker_install_entry_bind', 'worker_install_entry_packer',
                'worker_config_bind', 'worker_config_json', 'worker_config_bind_packer')))
        self.assertEqual(len(refresh.CONSTRUCTION_AUTHORS), 4)
        self.assertEqual(len(refresh.CONSTRUCTION_OUTPUTS), 11)
        complete = tuple(refresh.maintenance_commands())
        expected = []
        for label, arguments in refresh.commands():
            if label == 'mcp:64-roles-and-http':
                expected.extend(refresh.current_source_commands())
            if label == 'selfhost:semantic-contract':
                expected.extend(refresh.authority_commands())
            if label == 'selfhost:source-contract':
                expected.extend(refresh.installation_commands())
                expected.extend(refresh.current_inventory_commands())
            expected.append((label, arguments))
        self.assertEqual(tuple(row for row in complete if not row[0].startswith('construction:')),
                         tuple(expected))
        added = tuple(refresh.construction_commands())
        self.assertEqual(len(added), 8)
        for index, author in enumerate(refresh.CONSTRUCTION_AUTHORS):
            self.assertEqual(added[index * 2],
                             ('construction:' + author, ('-m', 'tools.generate_hia_' + author)))
            self.assertEqual(added[index * 2 + 1],
                             ('construction:' + author + ':check',
                              ('-m', 'tools.generate_hia_' + author, '--check')))
        self.assertFalse(refresh.CONSTRUCTION_OUTPUTS.intersection(refresh.INSTALLATION_OUTPUTS))
        refresh.check_author_domain(ROOT)

    def test_all_declared_outputs_are_captured_without_bootstrap_rows(self):
        with patch('tools.hia_selfhost_contract.bootstrap_source_files', return_value=()):
            self.assertTrue(refresh.CONSTRUCTION_OUTPUTS <= set(refresh.input_paths(self.root)))
        self.assertTrue(all(refresh.generated(name) for name in refresh.CONSTRUCTION_OUTPUTS))

    def test_missing_primary_sources_refuse_before_any_author(self):
        self.assertEqual(refresh.PRIMARY_RELEASE_SOURCES, frozenset(
            'examples/hia_bootstrap/' + name + '.hepta' for name in (
                'source_release_kit', 'source_release_member_plan',
                'source_release_stage_plan', 'source_compiler_manifest')))
        for name in sorted(refresh.PRIMARY_RELEASE_SOURCES):
            with self.subTest(primary=name):
                self.assertFalse(refresh.generated(name))
                with patch.object(refresh, 'input_paths', return_value=(name,)):
                    with self.assertRaisesRegex(ValueError, 'required author input missing'):
                        refresh.capture(self.root)
                self.assertFalse((self.root / name).exists())
                self.original()

    def test_primary_source_cannot_be_rewritten_by_construction_authors(self):
        primary = 'examples/hia_bootstrap/source_release_kit.hepta'
        original = b'primary HIA source\n'
        (self.root / primary).write_bytes(original)
        (self.root / primary).chmod(0o644)
        self.rows[primary] = (original, refresh.stamp(self.root / primary))
        stage = Path(self.temporary.name) / 'stage'
        shutil.copytree(self.root, stage)
        stamps = {name: refresh.stamp(stage / name) for name in self.rows}
        for name in refresh.CONSTRUCTION_OUTPUTS:
            (stage / name).write_bytes(self.rows[name][0] + b'replayed\n')
        self.assertEqual(set(self.expected(stage, stamps)), set(refresh.CONSTRUCTION_OUTPUTS))
        replacement = (stage / primary).with_suffix('.replacement')
        replacement.write_bytes(original)
        replacement.chmod(0o644)
        replacement.replace(stage / primary)
        with self.assertRaisesRegex(ValueError, 'author changed a non-generated input'):
            self.expected(stage, stamps)
        self.original()

    def test_changed_ci_construction_domain_refuses_before_capture(self):
        raw = (ROOT / '.github/workflows/hia-core.yml').read_text()
        header = 'for construction_component in direct_load_plan release_build_entry worker_install_entry worker_config_bind; do'
        self.assertEqual(raw.count(header), 1)
        changed = (
            raw.replace(header, 'for construction_component in release_build_entry worker_install_entry worker_config_bind; do', 1),
            raw.replace(header, 'for construction_component in worker_install_entry release_build_entry direct_load_plan worker_config_bind; do', 1),
            raw.replace(header, 'for construction_component in direct_load_plan direct_load_plan release_build_entry worker_install_entry worker_config_bind; do', 1),
            raw.replace(header, 'for construction_component in direct_load_plan release_build_entry worker_install_entry; do', 1),
            raw.replace(header, 'for construction_component in direct_load_plan release_build_entry worker_install_entry worker_config_bind worker_config_bind; do', 1),
            raw.replace('"tools.generate_hia_$construction_component" --check',
                        '"tools.generate_hia_$construction_component"', 1),
        )
        workflow = self.root / '.github/workflows/hia-core.yml'
        workflow.parent.mkdir(parents=True)
        for candidate in changed:
            workflow.write_text(candidate)
            workflow.chmod(0o644)
            for check in (True, False):
                with (patch.object(refresh, 'capture') as capture,
                      patch.object(refresh, 'run_stage') as run):
                    with self.assertRaisesRegex(ValueError, 'construction CI author domain differs'):
                        refresh.refresh(self.root, check=check, records=[])
                    capture.assert_not_called()
                    run.assert_not_called()
            self.original()

    def test_each_captured_output_requires_complete_replay(self):
        for index, omitted in enumerate(sorted(self.rows)):
            with self.subTest(omitted=omitted):
                stage = Path(self.temporary.name) / ('stage-' + str(index))
                shutil.copytree(self.root, stage)
                stamps = {name: refresh.stamp(stage / name) for name in self.rows}
                for name, (raw, _) in self.rows.items():
                    if name != omitted:
                        (stage / name).write_bytes(raw + b'replayed\n')
                with self.assertRaisesRegex(ValueError, 'construction author did not replay'):
                    self.expected(stage, stamps)
                (stage / omitted).write_bytes(b'')
                with self.assertRaisesRegex(ValueError, 'construction author did not replay'):
                    self.expected(stage, stamps)
                (stage / omitted).write_bytes(self.rows[omitted][0] + b'replayed\n')
                self.assertEqual(set(self.expected(stage, stamps)), set(self.rows))
                self.original()

    def test_equal_replayed_bytes_keep_check_readonly(self):
        stage = Path(self.temporary.name) / 'stage'
        shutil.copytree(self.root, stage)
        stamps = {name: refresh.stamp(stage / name) for name in self.rows}
        for name, (raw, _) in self.rows.items():
            temporary = (stage / name).with_suffix('.replacement')
            temporary.write_bytes(raw)
            temporary.chmod(0o644)
            temporary.replace(stage / name)
        outputs = self.expected(stage, stamps)
        self.assertEqual(outputs, {name: value[0] for name, value in self.rows.items()})
        with patch.object(refresh, 'input_paths', return_value=tuple(self.rows)):
            self.assertEqual(refresh.publish(self.root, self.rows, outputs, check=True), [])
        self.original()

    def test_failed_check_prevents_later_authors_and_publication(self):
        records, calls = [], []

        def child(arguments, **kwargs):
            calls.append(tuple(arguments))
            if arguments[-1] == '--check':
                return refresh.subprocess.CompletedProcess(arguments, 1, b'', b'controlled stale construction')
            self.assertEqual(arguments[-1], 'tools.generate_hia_direct_load_plan')
            for name, (raw, _) in self.rows.items():
                (kwargs['cwd'] / name).write_bytes(raw + b'replayed\n')
            return refresh.subprocess.CompletedProcess(arguments, 0, b'generated\n', b'')

        with (patch.object(refresh, 'check_author_domain'),
              patch.object(refresh, 'check_ci_dependencies'),
              patch.object(refresh, 'check_staged_ci_dependencies'),
              patch.object(refresh, 'input_paths', return_value=tuple(self.rows)),
              patch.object(refresh, 'commands', return_value=(
                  ('selfhost:source-contract', ('tools/generate_hia_selfhost_contract.py',)),)),
              patch.object(refresh.subprocess, 'run', side_effect=child)):
            with self.assertRaisesRegex(ValueError, 'original author failed: construction:direct_load_plan:check'):
                refresh.refresh(self.root, check=False, records=records)
        self.assertEqual([record['returncode'] for record in records], [0, 1])
        self.assertEqual(len(calls), 2)
        self.assertTrue(all('tools.generate_hia_worker_install_sources' not in row and
                            'tools/generate_hia_selfhost_contract.py' not in row for row in calls))
        self.original()


if __name__ == '__main__':
    unittest.main()
