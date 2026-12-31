"""Real source-author and exact-pair refusal controls; no MCP/native qualification."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

from experiments.hia_compiler_modules_v9_worker import catalog_binding as catalog
from hepta.hia_module_compiler_v9_producer import completed_owner
from tools.hia_selfhost_process_owner import run_owned


ROOT = Path(__file__).resolve().parents[1]


class ModuleMcpCatalogSourceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='hia-module-catalog-controls-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.core, self.runtime = self.root / 'core', self.root / 'runtime'
        self.core.mkdir()
        self.runtime.mkdir()
        for name in catalog.CORE_INPUTS:
            destination = self.core / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, destination)
        path = self.runtime / catalog.RUNTIME_CATALOG
        path.parent.mkdir(parents=True)
        path.write_bytes((self.core / catalog.CATALOG).read_bytes())
        self.git(self.core, 'init', '-q')
        self.git(self.runtime, 'init', '-q')
        self.core_commit = self.commit(self.core)
        self.runtime_commit = self.commit(self.runtime)
        self.record = {}

    @staticmethod
    def git(root, *arguments):
        return subprocess.check_output(['git', '--no-replace-objects', '-C', str(root),
            '-c', 'user.name=Source control fixture', '-c', 'user.email=source-control@example.invalid',
            *arguments], stderr=subprocess.PIPE, timeout=15).decode().strip()

    def commit(self, root):
        self.git(root, 'add', '--all')
        self.git(root, 'commit', '-q', '--allow-empty', '-m', 'Explicit catalog source fixture')
        return self.git(root, 'rev-parse', 'HEAD')

    def capture(self):
        return catalog.capture_catalog_sources(self.core, self.runtime,
                                               self.core_commit, self.runtime_commit)

    def add_original_author_imports(self):
        for name in ('hepta', 'tools'):
            shutil.copytree(ROOT / name, self.core / name, dirs_exist_ok=True,
                            ignore=shutil.ignore_patterns('__pycache__', '*.pyc', '*.pyo'))
        self.core_commit = self.commit(self.core)

    @staticmethod
    def snapshot(root):
        result = {}
        for path in sorted(root.rglob('*')):
            if '.git' in path.relative_to(root).parts or not path.is_file():
                continue
            info = path.lstat()
            result[path.relative_to(root).as_posix()] = {
                'sha256': sha256(path.read_bytes()).hexdigest(),
                'stat': [getattr(info, key) for key in ('st_dev', 'st_ino', 'st_mode',
                    'st_nlink', 'st_size', 'st_mtime_ns', 'st_ctime_ns')]}
        return result

    def check_author(self, binding=None, *, runner=run_owned):
        binding = self.capture() if binding is None else binding
        output = self.root / ('author-' + str(len(list(self.root.glob('author-*')))))
        output.mkdir()
        self.record = {}
        return catalog.check_catalog_author(binding, output,
            {'PATH': os.defpath, 'TMPDIR': str(self.root), 'PYTHONDONTWRITEBYTECODE': '1'},
            runner, completed_owner, self.record)

    def test_complete_current_catalog_and_worker_pin_bind_both_actual_git_sources(self):
        binding = self.capture()
        raw = (ROOT / catalog.CATALOG).read_bytes()
        self.assertEqual(binding.catalog_raw, raw)
        self.assertEqual(binding.evidence()['sources']['core']['identity']['commit'], self.core_commit)
        self.assertEqual(binding.evidence()['sources']['runtime']['identity']['commit'], self.runtime_commit)
        binding.check_installation({'catalog_sha256': sha256(raw).hexdigest()})
        self.assertFalse(binding.evidence()['source_check_is_runtime_or_native_qualification'])
        with self.assertRaisesRegex(RuntimeError, 'actual worker catalog differs'):
            binding.check_installation({'catalog_sha256': '0' * 64})

    def test_two_different_committed_catalogs_are_refused_before_author_or_transport(self):
        path = self.runtime / catalog.RUNTIME_CATALOG
        path.write_bytes(path.read_bytes() + b'\n')
        self.runtime_commit = self.commit(self.runtime)
        with self.assertRaisesRegex(RuntimeError, 'complete selected Core and Runtime catalog bytes differ'):
            self.capture()
        self.assertEqual(list(self.root.glob('author-*')), [])

    def test_uncommitted_equal_catalog_replacement_is_not_a_selected_source(self):
        for root, name in ((self.core, catalog.CATALOG), (self.runtime, catalog.RUNTIME_CATALOG)):
            path = root / name
            path.write_bytes(path.read_bytes() + b'\n')
        with self.assertRaisesRegex(RuntimeError, 'differs from its selected Git bytes or mode'):
            self.capture()

    def test_wrong_or_changed_head_is_not_recovered_from_matching_files(self):
        with self.assertRaisesRegex(RuntimeError, 'HEAD differs'):
            catalog.capture_catalog_sources(self.core, self.runtime, '0' * 40, self.runtime_commit)
        binding = self.capture()
        self.commit(self.core)
        with self.assertRaisesRegex(RuntimeError, 'HEAD differs'):
            binding.check()

    def test_same_bytes_replacement_changes_original_physical_capture(self):
        binding = self.capture()
        path = self.core / catalog.CATALOG
        replacement = path.with_suffix('.replacement')
        replacement.write_bytes(path.read_bytes())
        replacement.replace(path)
        with self.assertRaisesRegex(RuntimeError, 'changed after capture'):
            binding.check()

    def test_selected_source_cannot_omit_or_change_an_author_input(self):
        for name in catalog.CORE_INPUTS:
            with self.subTest(name=name):
                path = self.core / name
                raw = path.read_bytes()
                path.write_bytes(raw + b'\n')
                try:
                    with self.assertRaisesRegex(RuntimeError, 'differs from its selected Git bytes or mode'):
                        self.capture()
                finally:
                    path.write_bytes(raw)
        path = self.core / catalog.SCHEMA_REPORT
        path.unlink()
        self.core_commit = self.commit(self.core)
        with self.assertRaisesRegex(RuntimeError, 'omits a catalog author input'):
            self.capture()

    def test_complete_original_author_check_writes_no_source_path(self):
        self.add_original_author_imports()
        before = (self.snapshot(self.core), self.snapshot(self.runtime))
        owner = self.check_author()
        self.assertTrue(completed_owner(owner))
        self.assertEqual(owner['qualification_seconds'], 20)
        self.assertEqual(owner['cleanup_seconds'], 3)
        self.assertTrue(self.record['complete_original_author_replayed'])
        self.assertTrue(self.record['captured_source_inputs_unchanged'])
        self.assertFalse(self.record['runtime_or_native_qualification'])
        self.assertFalse(self.record['source_output_writes_permitted'])
        self.assertEqual((self.snapshot(self.core), self.snapshot(self.runtime)), before)
        self.assertEqual(self.record['result']['catalog_sha256'],
                         sha256((ROOT / catalog.CATALOG).read_bytes()).hexdigest())

    def test_co_rebound_both_catalogs_schema_report_and_pin_fail_actual_author(self):
        self.add_original_author_imports()
        value = json.loads((self.core / catalog.CATALOG).read_bytes())
        value['tools'][0]['description'] += ' replacement not emitted by the selected author'
        raw = (json.dumps(value, ensure_ascii=False, indent=2) + '\n').encode()
        (self.core / catalog.CATALOG).write_bytes(raw)
        (self.runtime / catalog.RUNTIME_CATALOG).write_bytes(raw)
        report = json.loads((self.core / catalog.SCHEMA_REPORT).read_bytes())
        report['catalog_sha256'] = sha256(raw).hexdigest()
        (self.core / catalog.SCHEMA_REPORT).write_text(json.dumps(report, indent=2) + '\n')
        self.core_commit, self.runtime_commit = self.commit(self.core), self.commit(self.runtime)
        binding = self.capture()
        binding.check_installation({'catalog_sha256': sha256(raw).hexdigest()})
        before = (self.snapshot(self.core), self.snapshot(self.runtime))
        with self.assertRaisesRegex(RuntimeError, 'catalog author did not complete'):
            self.check_author(binding)
        self.assertNotEqual(self.record['owner']['returncode'], 0)
        stderr = Path(self.record['stderr']).read_text()
        self.assertIn(catalog.CATALOG, stderr)
        self.assertIn(catalog.SCHEMA_REPORT, stderr)
        self.assertEqual((self.snapshot(self.core), self.snapshot(self.runtime)), before)
        self.assertTrue(self.record['captured_source_inputs_unchanged'])

    def test_schema_report_bytes_are_replayed_without_repairs(self):
        self.add_original_author_imports()
        path = self.core / catalog.SCHEMA_REPORT
        path.write_bytes(path.read_bytes() + b'\n')
        self.core_commit = self.commit(self.core)
        before = self.snapshot(self.core)
        with self.assertRaisesRegex(RuntimeError, 'catalog author did not complete'):
            self.check_author()
        self.assertIn(catalog.SCHEMA_REPORT, Path(self.record['stderr']).read_text())
        self.assertEqual(self.snapshot(self.core), before)

    def test_changed_author_with_rebound_generator_digest_still_replays_actual_output(self):
        self.add_original_author_imports()
        path = self.core / catalog.AUTHOR
        raw = path.read_bytes()
        marker = b'\ncatalog = {\n'
        self.assertEqual(raw.count(marker), 1)
        raw = raw.replace(marker,
            b"\ntools[0]['description'] += ' changed selected author output'\n" + marker)
        path.write_bytes(raw)
        report_path = self.core / catalog.SCHEMA_REPORT
        report = json.loads(report_path.read_bytes())
        report['generator_sha256'] = sha256(raw).hexdigest()
        report_path.write_text(json.dumps(report, indent=2) + '\n')
        self.core_commit = self.commit(self.core)
        before = self.snapshot(self.core)
        with self.assertRaisesRegex(RuntimeError, 'catalog author did not complete'):
            self.check_author()
        self.assertIn(catalog.CATALOG, Path(self.record['stderr']).read_text())
        self.assertEqual(self.snapshot(self.core), before)

    def test_explicit_mode_author_inputs_are_required_without_selecting_that_mode(self):
        from hepta import hia_macos_scalar_profile as profile

        mode_outputs = ('docs/' + profile.CATALOG_FILE, 'docs/' + profile.CATALOG_CHECK_FILE)
        for name in (*mode_outputs, 'hepta/hia_macos_scalar_profile.py'):
            self.assertIn(name, catalog.CORE_INPUTS)
        binding = self.capture()
        self.assertEqual(binding.catalog_raw, (ROOT / catalog.CATALOG).read_bytes())
        self.assertEqual(len(json.loads(binding.catalog_raw)['tools']), 12)
        self.assertFalse(binding.evidence()['source_check_is_runtime_or_native_qualification'])
        self.assertEqual(set(binding.evidence()['sources']['core']['files']),
                         set(catalog.CORE_INPUTS))
        for name in (*mode_outputs, 'hepta/hia_macos_scalar_profile.py'):
            with self.subTest(input=name):
                path = self.core / name
                original = path.read_bytes()
                path.unlink()
                self.core_commit = self.commit(self.core)
                with self.assertRaisesRegex(RuntimeError, 'omits a catalog author input'):
                    self.capture()
                self.assertEqual(list(self.root.glob('author-*')), [])
                path.write_bytes(original)
                self.core_commit = self.commit(self.core)

    def test_explicit_mode_author_outputs_are_replayed_without_source_repairs(self):
        from hepta import hia_macos_scalar_profile as profile

        self.add_original_author_imports()
        for name in ('docs/' + profile.CATALOG_FILE, 'docs/' + profile.CATALOG_CHECK_FILE):
            with self.subTest(output=name):
                path = self.core / name
                original = path.read_bytes()
                path.write_bytes(original + b'\n')
                self.core_commit = self.commit(self.core)
                binding = self.capture()
                before = (self.snapshot(self.core), self.snapshot(self.runtime))
                with self.assertRaisesRegex(RuntimeError, 'catalog author did not complete'):
                    self.check_author(binding)
                self.assertNotEqual(self.record['owner']['returncode'], 0)
                self.assertEqual(self.record['owner']['qualification_seconds'], 20)
                self.assertEqual(self.record['owner']['cleanup_seconds'], 3)
                self.assertIn(name, Path(self.record['stderr']).read_text())
                self.assertTrue(self.record['captured_source_inputs_unchanged'])
                self.assertFalse(self.record['runtime_or_native_qualification'])
                self.assertEqual((self.snapshot(self.core), self.snapshot(self.runtime)), before)
                path.write_bytes(original)
                self.core_commit = self.commit(self.core)

    def test_linux_owned_author_inputs_are_required_without_selecting_that_mode(self):
        from hepta import hia_linux_owned_profile as profile

        mode_inputs = ('docs/' + profile.CATALOG_FILE,
                       'docs/' + profile.CATALOG_CHECK_FILE,
                       'hepta/hia_linux_owned_profile.py')
        for name in mode_inputs:
            self.assertIn(name, catalog.CORE_INPUTS)
        binding = self.capture()
        self.assertEqual(binding.catalog_raw, (ROOT / catalog.CATALOG).read_bytes())
        self.assertEqual(len(json.loads(binding.catalog_raw)['tools']), 12)
        self.assertFalse(binding.evidence()['source_check_is_runtime_or_native_qualification'])
        self.assertEqual(set(binding.evidence()['sources']['core']['files']),
                         set(catalog.CORE_INPUTS))
        for name in mode_inputs:
            with self.subTest(input=name):
                path = self.core / name
                original = path.read_bytes()
                path.unlink()
                self.core_commit = self.commit(self.core)
                with self.assertRaisesRegex(RuntimeError, 'omits a catalog author input'):
                    self.capture()
                self.assertEqual(list(self.root.glob('author-*')), [])
                path.write_bytes(original)
                self.core_commit = self.commit(self.core)

    def test_linux_owned_author_outputs_are_replayed_without_source_repairs(self):
        from hepta import hia_linux_owned_profile as profile

        self.add_original_author_imports()
        for name in ('docs/' + profile.CATALOG_FILE, 'docs/' + profile.CATALOG_CHECK_FILE):
            with self.subTest(output=name):
                path = self.core / name
                original = path.read_bytes()
                path.write_bytes(original + b'\n')
                self.core_commit = self.commit(self.core)
                binding = self.capture()
                before = (self.snapshot(self.core), self.snapshot(self.runtime))
                with self.assertRaisesRegex(RuntimeError, 'catalog author did not complete'):
                    self.check_author(binding)
                self.assertNotEqual(self.record['owner']['returncode'], 0)
                self.assertEqual(self.record['owner']['qualification_seconds'], 20)
                self.assertEqual(self.record['owner']['cleanup_seconds'], 3)
                self.assertIn(name, Path(self.record['stderr']).read_text())
                self.assertTrue(self.record['captured_source_inputs_unchanged'])
                self.assertFalse(self.record['runtime_or_native_qualification'])
                self.assertEqual((self.snapshot(self.core), self.snapshot(self.runtime)), before)
                path.write_bytes(original)
                self.core_commit = self.commit(self.core)

    @staticmethod
    def owner():
        return {'status': 'OWNED_PROCESS_COMPLETED', 'returncode': 0, 'supervisor_returncode': 0,
            'timed_out': False, 'exit_observed_before_deadline': True, 'qualification_seconds': 20,
            'cleanup_seconds': 3, 'event_overflow': False, 'cleanup': {'complete': True,
            'observed_echild': True, 'leader_reaped': True, 'remaining_direct_children': [], 'errors': []}}

    def test_source_author_retains_exact_original_owner_and_cleanup_refusals(self):
        for name, value in (('qualification_seconds', 21), ('qualification_seconds', True),
                ('cleanup_seconds', 4), ('returncode', False), ('supervisor_returncode', False),
                ('timed_out', True), ('exit_observed_before_deadline', False), ('event_overflow', True)):
            owner = self.owner()
            owner[name] = value
            calls = []
            def runner(*args, **kwargs):
                calls.append((args, kwargs))
                return owner
            with self.subTest(field=name, value=value), self.assertRaisesRegex(RuntimeError, 'did not complete'):
                self.check_author(runner=runner)
            self.assertEqual(len(calls), 1)
            self.assertEqual(calls[0][1]['qualification_seconds'], 20)
            self.assertEqual(calls[0][1]['cleanup_seconds'], 3)
            self.assertIs(self.record['owner'], owner)
        for name, value in (('complete', False), ('observed_echild', False), ('leader_reaped', False),
                ('remaining_direct_children', [123]), ('errors', ['unconfirmed cleanup'])):
            owner = self.owner()
            owner['cleanup'][name] = value
            with self.subTest(field=name), self.assertRaisesRegex(RuntimeError, 'did not complete'):
                self.check_author(runner=lambda *args, **kwargs: owner)

    def test_timeout_and_final_source_failure_keep_the_original_exception_without_retry(self):
        binding = self.capture()
        original = subprocess.TimeoutExpired(['catalog-author-fixture'], 20, output=b'original partial')
        calls = []
        def runner(*args, **kwargs):
            calls.append(args)
            path = self.core / catalog.CATALOG
            path.write_bytes(path.read_bytes() + b'\n')
            raise original
        with self.assertRaises(subprocess.TimeoutExpired) as caught:
            self.check_author(binding, runner=runner)
        self.assertIs(caught.exception, original)
        self.assertEqual(caught.exception.output, b'original partial')
        self.assertEqual(len(calls), 1)
        self.assertFalse(self.record['captured_source_inputs_unchanged'])
        self.assertTrue(any('catalog source recheck failed' in note for note in original.__notes__))


if __name__ == '__main__':
    unittest.main()
