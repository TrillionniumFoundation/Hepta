"""Source and execution-binding controls for the ordinary SQLite package.

These controls do not compile or execute SQLite's native products. Installed
default behavior remains a separate Linux qualification on a matching cold.
"""
from __future__ import annotations

import base64
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path
import py_compile
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_sqlite_default as default

ROOT = Path(__file__).resolve().parents[1]


class SqliteDefaultSourceTests(unittest.TestCase):
    def test_native_dependencies_are_in_the_actual_authority(self):
        authority = json.loads((ROOT / 'docs/HIA_NATIVE_SOURCE_AUTHORITY.json').read_bytes())
        paths = set(authority['paths'])
        native = {name for name in default.source_names()
                  if Path(name).suffix in ('.hepta', '.S', '.s', '.inc', '.hiastd')}
        self.assertTrue(native)
        self.assertFalse(native - paths)
        self.assertIn('docs/HIA_SQLITE_CONNECTION_CATALOG.json', paths)
        self.assertEqual(len(default.resource_names()), len(set(default.resource_names())))

    def test_actual_loaded_adapters_match_their_complete_sources(self):
        capture = object.__new__(default.PackageSqliteCapture)
        capture.value = {'sources': {name: {'sha256': sha256((ROOT / name).read_bytes()).hexdigest()}
                                    for name in default.source_names()}}
        capture._verify_executed()
        for name in default.EXECUTED_MODULES:
            self.assertIn('hepta/' + name, capture.value['sources'])

    def test_loaded_code_cannot_borrow_another_package_digest(self):
        capture = object.__new__(default.PackageSqliteCapture)
        capture.value = {'sources': {name: {'sha256': sha256((ROOT / name).read_bytes()).hexdigest()}
                                    for name in default.source_names()}}
        capture.value['sources']['hepta/hia_execution_budget.py']['sha256'] = '0' * 64
        with self.assertRaisesRegex(ValueError, 'executing adapters differ'):
            capture._verify_executed()

    def test_portable_source_without_a_native_declaration_is_explicit(self):
        self.assertIsNone(default.capture_default_package())

    def _installed(self, directory, *, record=None):
        package = directory / 'hepta'
        package.mkdir()
        if record is not None:
            path = default._record_path(package)
            path.parent.mkdir()
            path.write_bytes(record)
        return package

    def test_resource_directory_without_record_never_falls_back(self):
        with tempfile.TemporaryDirectory() as temporary:
            package = self._installed(Path(temporary))
            (package / default.DIRECTORY).mkdir(parents=True)
            with patch.object(default, 'SELF_PATH', package / 'hia_sqlite_default.py'):
                with self.assertRaisesRegex(ValueError, 'lack their installed RECORD'):
                    default.capture_default_package()

    def test_recorded_native_resource_without_bundle_never_falls_back(self):
        raw = ('hepta/' + default.BUNDLE_RESOURCE + ',sha256=invalid,1\n').encode()
        with tempfile.TemporaryDirectory() as temporary:
            package = self._installed(Path(temporary), record=raw)
            with patch.object(default, 'SELF_PATH', package / 'hia_sqlite_default.py'):
                with self.assertRaisesRegex(ValueError, 'declaration is missing'):
                    default.capture_default_package()

    def _code_case(self, stale_bytecode):
        with tempfile.TemporaryDirectory() as temporary:
            directory = Path(temporary).resolve()
            package = directory / 'sqlite_execution_probe'
            package.mkdir()
            (package / '__init__.py').write_bytes(b'')
            binding = ROOT / 'hepta/hia_loaded_source.py'
            (package / binding.name).write_bytes(binding.read_bytes())
            target = package / 'hia_execution_budget.py'
            original = (ROOT / 'hepta' / target.name).read_bytes()
            changed = original.replace(b'INSERT INTO contexts VALUES', b'INSERT INTO contexTs VALUES')
            self.assertNotEqual(original, changed)
            self.assertEqual(len(original), len(changed))
            target.write_bytes(original)
            before = target.stat()
            if stale_bytecode:
                py_compile.compile(str(target), doraise=True,
                                   invalidation_mode=py_compile.PycInvalidationMode.TIMESTAMP)
                target.write_bytes(changed)
                os.utime(target, ns=(before.st_atime_ns, before.st_mtime_ns))
            code = '''
import importlib,sys
from pathlib import Path
sys.path.insert(0,sys.argv[1])
name='sqlite_execution_probe.hia_execution_budget'
module=importlib.import_module(name)
identity=importlib.import_module('sqlite_execution_probe.hia_loaded_source')
path=Path(module.__file__)
if sys.argv[2]=='source':
 identity.loaded_source_identity(name,('hia_execution_budget.py',))
 path.write_bytes(path.read_bytes().replace(b'INSERT INTO contexts VALUES',b'INSERT INTO contexTs VALUES'))
try:
 identity.loaded_source_identity(name,('hia_execution_budget.py',))
except identity.VerifiedSourceRejected as error:
 text=str(error)
 expected='stale bytecode' if sys.argv[2]=='pyc' else 'loaded module source changed'
 assert expected in text,text
 print(text)
else:
 raise AssertionError('old executed code authorized changed source')
'''
            result = subprocess.run([sys.executable, '-I', '-B', '-c', code, str(directory),
                                     'pyc' if stale_bytecode else 'source'],
                                    capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)

    def test_an_already_loaded_module_rejects_new_source(self):
        self._code_case(False)

    def test_timestamp_valid_stale_bytecode_cannot_authorize_source(self):
        self._code_case(True)


if __name__ == '__main__':
    unittest.main()
