"""Ordinary author selection and unchanged-file custody; no child execution."""
from __future__ import annotations

import ast
from contextlib import redirect_stdout
from copy import deepcopy
from io import StringIO
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import hia_native_final_worker_sources as authors
from tools import hia_native_final_native_prepare as native
from tools import hia_native_final_source_profile as domain


def identity(path):
    value = path.stat()
    return (value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
            value.st_uid, value.st_gid, value.st_size,
            value.st_mtime_ns, value.st_ctime_ns)


class NativeFinalIdempotentWriteTests(unittest.TestCase):
    def test_complete_worker_and_catalog_main_inverses(self):
        for role in ('worker', 'catalog'):
            with self.subTest(role=role):
                original, raw = authors.original_source(role)
                before = ast.Module(body=[node for node in ast.parse(raw).body
                    if isinstance(node, ast.FunctionDef) and node.name == 'main'],
                    type_ignores=[])
                selected = authors.selected_program(role)
                old, new = authors.WORKER_EDIT if role == 'worker' else authors.CATALOG_EDIT
                restored = deepcopy(selected)
                authors._replace_statements(restored, ast.parse(new).body,
                                             ast.parse(old).body, 1)
                self.assertEqual(ast.dump(restored, include_attributes=False),
                                 ast.dump(before, include_attributes=False))
                authors._replace_statements(restored, ast.parse(old).body,
                                             ast.parse(new).body, 1)
                self.assertEqual(ast.dump(restored, include_attributes=False),
                                 ast.dump(selected, include_attributes=False))
                self.assertEqual(Path(original.__file__).read_bytes(), raw)

    def test_whole_catalog_main_writes_changed_bytes_and_preserves_same_file(self):
        with tempfile.TemporaryDirectory(prefix='hia-final-catalog-positive-') as directory:
            root = Path(directory)
            target = root / 'ordinary-table.tsv'
            target.write_bytes(b'prior ordinary table\n')
            expected = b'current ordinary table\n'
            function = authors.author_function('catalog')
            calls = []
            overrides = {
                'ROOT': root, 'TABLE': target.name,
                'generated_table': lambda source: (expected, {'ordinary_fixture': True}),
                'release_dependencies': lambda source: {'required_sources': [target.name]},
                'check_source_files': lambda source, names: calls.append((source, names)),
            }
            with patch.dict(function.__globals__, overrides), redirect_stdout(StringIO()):
                with patch.object(sys, 'argv', ['catalog']):
                    function()
                    self.assertEqual(target.read_bytes(), expected)
                    os.utime(target, ns=(1600000000000000000, 1600000000000000000))
                    before = identity(target)
                    function()
                    self.assertEqual(identity(target), before)
                with patch.object(sys, 'argv', ['catalog', '--check']):
                    function()
                    self.assertEqual(identity(target), before)
            self.assertEqual(calls, [(root, [target.name])] * 3)

    def test_whole_worker_dispatch_retains_all_original_modules_and_check_mode(self):
        original_modules = authors.worker.MODULES
        with tempfile.TemporaryDirectory(prefix='hia-final-worker-positive-') as directory:
            root = Path(directory)
            authority = root / 'authority.json'
            authority.write_bytes((domain.ROOT / domain.AUTHORITY).read_bytes())
            before = identity(authority)
            for checking in (False, True):
                calls = []
                function = authors.author_function('worker')
                fake = SimpleNamespace(run=lambda argv, **kwargs: calls.append((argv, kwargs)))
                argv = ['worker', '--native-source-authority', str(authority)]
                if checking:
                    argv.append('--check')
                with patch.dict(function.__globals__, {'ROOT': root, 'subprocess': fake}), \
                        patch.object(sys, 'argv', argv), redirect_stdout(StringIO()):
                    function()
                expected = []
                for module in original_modules:
                    if module == 'tools.generate_hia_artifact_page_manifest':
                        command = [sys.executable, '-m', module, '--profile', 'legacy-scheduler-64k-v1']
                        expected.append(command + (['--check'] if checking else []))
                    command = [sys.executable, '-m', module]
                    if module == 'tools.generate_hia_release_extension_catalog':
                        command = [sys.executable, '-m', authors.MODULE, '--catalog']
                    if module == 'tools.generate_hia_artifact_page_manifest':
                        command += ['--profile', 'native-source-authority-v1']
                    if module in authors.worker.AUTHORITY_MODULES:
                        command += ['--native-source-authority', str(authority)]
                    expected.append(command + (['--check'] if checking else []))
                self.assertEqual([command for command, kwargs in calls], expected)
                self.assertTrue(all(kwargs == {'cwd': root, 'check': True} for command, kwargs in calls))
                self.assertEqual(identity(authority), before)
            self.assertEqual(authors.worker.MODULES, original_modules)

    def test_actual_cold_writer_fragment_preserves_identical_descriptor_identity(self):
        source = Path(native.__file__).read_bytes()
        selected = next(node for node in ast.parse(source).body
                        if isinstance(node, ast.FunctionDef) and node.name == 'select_main')
        assignment = next(node for node in selected.body if isinstance(node, ast.Assign)
                          and any(isinstance(target, ast.Name) and target.id == 'edits'
                                  for target in node.targets))
        edits = ast.literal_eval(assignment.value)
        fragments = [after for before, after, count in edits
                     if before == 'write_json(source / "docs/HIA_COLD_NATIVE_SOURCE_FILES.json", source_files)']
        self.assertEqual(len(fragments), 1)
        expected = (domain.ROOT / domain.COLD_FILES).read_bytes()
        value = json.loads(expected)
        with tempfile.TemporaryDirectory(prefix='hia-final-cold-positive-') as directory:
            root = Path(directory)
            target = root / domain.COLD_FILES
            target.parent.mkdir()
            target.write_bytes((json.dumps({'schema': value['schema'], 'mode': value['mode'],
                                           'files': value['files']}, indent=2) + '\n').encode())
            scope = {'source': root, 'source_files': value}
            program = compile(fragments[0], '<actual-final-cold-write-fragment>', 'exec')
            exec(program, scope)
            self.assertEqual(target.read_bytes(), expected)
            os.utime(target, ns=(1600000000000000000, 1600000000000000000))
            before = identity(target)
            exec(program, scope)
            self.assertEqual(identity(target), before)
            self.assertEqual(target.read_bytes(), expected)

    def test_complete_new_entrypoint_recovers_original_pinned_bytes(self):
        raw = Path(native.__file__).read_bytes()
        canonical = raw
        for before, after in reversed(native.release.IDEMPOTENT_WRITE_ENTRYPOINT_EDITS):
            self.assertEqual(canonical.count(after), 1)
            canonical = canonical.replace(after, before, 1)
        self.assertEqual(domain.pin(canonical), native.release.CANONICAL_COLD_ENTRYPOINT_PIN)
        replay = canonical
        for before, after in native.release.IDEMPOTENT_WRITE_ENTRYPOINT_EDITS:
            self.assertEqual(replay.count(before), 1)
            replay = replay.replace(before, after, 1)
        self.assertEqual(replay, raw)
        for endpoint in (canonical, raw):
            original = native.release.entrypoint_predecessor(native.SELF, endpoint)
            self.assertEqual(domain.pin(original), tuple(native.release.ENTRYPOINT_PINS[native.SELF]))
        self.assertTrue(set(authors.SOURCES) <= set(native.TYPED_SOURCES))
        self.assertTrue(set(authors.SOURCES) <= set(native.SOURCES))


if __name__ == '__main__':
    unittest.main()
