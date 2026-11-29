"""Real-image controls for the current HIA build coordinator admission.

The fixture image must be constructed from the current HIA source.  These
controls exercise component and Worker binding custody; they do not grant a
whole cold or installed wheel qualification.
"""
from __future__ import annotations

from contextlib import contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_program_native as public
from hepta import hia_native_build_selection as selected
from hepta import hia_native_helpers as helpers
from hepta.hia_current_checker_sources import SourceSnapshot


def _encoded(value):
    return (json.dumps(value, sort_keys=True, indent=2) + '\n').encode()


@contextmanager
def _selector_environment(values):
    previous = {key: value for key, value in os.environ.items()
                if key.startswith('HEPTA_HIA_') and key.endswith('_MANIFEST')}
    try:
        for key in previous:
            os.environ.pop(key)
        os.environ.update(values)
        yield
    finally:
        for key in tuple(os.environ):
            if key.startswith('HEPTA_HIA_') and key.endswith('_MANIFEST'):
                os.environ.pop(key)
        os.environ.update(previous)


class CurrentNativeBuildSelectionTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        path = os.environ.get(selected.SELECTOR)
        if not path:
            raise AssertionError('current native-build controls require a real current component manifest')
        cls.input_path = Path(path).absolute()
        cls.input_record = selected.read_source_record(cls.input_path)
        cls.manifest = json.loads(cls.input_record[0])
        cls.image_path = cls.input_path.parent / cls.manifest['image_path']
        cls.image_record = selected.read_source_record(cls.image_path)
        cls.source_record = selected.read_source_record(selected.SOURCE)
        if sha256(cls.image_record[0]).hexdigest() != cls.manifest['image_sha256']:
            raise AssertionError('control image identity differs')
        if sha256(cls.source_record[0]).hexdigest() != cls.manifest['source_sha256']:
            raise AssertionError('control source identity differs')
        cls.sources = SourceSnapshot(selected.SOURCE_FILES)
        cls.source_layout = {name: Path(path).relative_to(cls.sources.root)
                             for path, name in cls.sources.physical.items()}
        cls.marker_path = cls.sources.root / 'pyproject.toml'
        cls.marker_record = (selected.read_source_record(cls.marker_path)
                             if cls.marker_path.exists() else None)

    @classmethod
    def tearDownClass(cls):
        if selected.read_source_record(cls.input_path) != cls.input_record:
            raise AssertionError('original manifest changed during controls')
        if selected.read_source_record(cls.image_path) != cls.image_record:
            raise AssertionError('original image changed during controls')
        if selected.read_source_record(selected.SOURCE) != cls.source_record:
            raise AssertionError('original HIA source changed during controls')
        marker = (selected.read_source_record(cls.marker_path)
                  if cls.marker_path.exists() else None)
        if marker != cls.marker_record:
            raise AssertionError('source/installed resource-layout predicate changed')
        cls.sources.check()

    def setUp(self):
        self.directory = tempfile.TemporaryDirectory(prefix='hia-native-build-custody-')
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        self.image = self.root / 'image.bin'
        self.image.write_bytes(self.image_record[0])
        self.image.chmod(0o600)
        self.manifest_path = self.root / 'manifest.json'
        self.value = {**self.manifest, 'image_path': self.image.name}
        self.manifest_path.write_bytes(_encoded(self.value))
        self.manifest_path.chmod(0o600)
        self.environment = _selector_environment({selected.SELECTOR: str(self.manifest_path)})
        self.environment.__enter__()
        self.addCleanup(self.environment.__exit__, None, None, None)
        self.assertIsNone(selected.active_native_build())

    def tearDown(self):
        self.assertIsNone(selected.active_native_build())

    def test_real_public_entry_and_native_identity(self):
        value = public._host()
        self.assertEqual(set(value), {'system', 'machine', 'byteorder', 'pointer_bits',
                                     'long_bits', 'size_t_bits'})
        self.assertEqual(value['machine'], public.platform.machine())
        digest = public._implementation_hash()
        self.assertEqual(len(digest), 64)
        self.assertTrue(all(char in '0123456789abcdef' for char in digest))

    def test_explicit_empty_selection_does_not_acquire_package_default(self):
        from hepta import hia_default_native
        with patch.dict(os.environ, {selected.SELECTOR: ''}), patch.object(
                hia_default_native, 'default_native_build_image', side_effect=AssertionError('default entered')):
            with self.assertRaises(selected.NativeBuildUnavailable):
                public._host()

    def test_nested_call_keeps_original_owner_and_restores_context(self):
        with selected.native_build_scope() as outer:
            with patch.dict(os.environ, {selected.SELECTOR: str(self.root / 'absent.json')}):
                with selected.native_build_scope() as inner:
                    self.assertIs(inner, outer)
                    self.assertIs(selected.active_native_build(), outer)
                    self.assertEqual(public._host()['byteorder'], sys.byteorder)
            self.assertIs(selected.active_native_build(), outer)

    def test_foreign_exception_identity_survives_and_context_resets(self):
        error = LookupError('actual callback exception')
        with patch.object(public.platform, 'machine', side_effect=error):
            with self.assertRaises(LookupError) as caught:
                public._host()
        self.assertIs(caught.exception, error)

    def test_invalid_manifests_reject_before_host_callback(self):
        variants = [
            {key: value for key, value in self.value.items() if key != 'compiler_sha256'},
            {**self.value, 'extra': 1},
            {**self.value, 'source_sha256': '0' * 64},
            {**self.value, 'image_sha256': '0' * 64},
            {**self.value, 'compiler_sha256': 'A' * 64},
            {**self.value, 'image_path': '../image.bin'},
        ]
        for value in variants:
            with self.subTest(value=value):
                self.manifest_path.write_bytes(_encoded(value))
                with patch.object(public.platform, 'machine', side_effect=AssertionError('host entered')):
                    with self.assertRaises(ValueError):
                        public._host()

    def test_duplicate_manifest_key_and_symlink_inputs_reject(self):
        raw = _encoded(self.value)
        self.manifest_path.write_bytes(raw[:-2] + b',"schema":"duplicate"}\n')
        with self.assertRaises(ValueError):
            public._host()
        self.manifest_path.write_bytes(raw)
        for name in ('manifest', 'image'):
            with self.subTest(name=name):
                path = self.manifest_path if name == 'manifest' else self.image
                moved = path.with_suffix('.held')
                path.rename(moved)
                path.symlink_to(moved.name)
                try:
                    with self.assertRaises((OSError, ValueError)):
                        public._host()
                finally:
                    path.unlink()
                    moved.rename(path)

    def test_late_manifest_and_image_bytes_and_modes_reject(self):
        for path in (self.manifest_path, self.image):
            for kind in ('bytes', 'mode'):
                with self.subTest(path=path.name, kind=kind):
                    raw, mode = selected.read_source_record(path)
                    def changed():
                        if kind == 'bytes':
                            path.write_bytes(raw + b'\n')
                        else:
                            path.chmod(mode ^ 0o040)
                        return 'x86_64'
                    try:
                        with patch.object(public.platform, 'machine', side_effect=changed):
                            with self.assertRaises(ValueError):
                                public._host()
                    finally:
                        path.write_bytes(raw)
                        path.chmod(mode)

    def test_late_native_entry_and_mapping_replacement_reject(self):
        for attribute in ('_entry', '_mapping'):
            with self.subTest(attribute=attribute):
                owner = previous = None
                try:
                    with self.assertRaises(ValueError):
                        with selected.native_build_scope() as owner:
                            public._host()
                            previous = getattr(owner, attribute)
                            setattr(owner, attribute, object())
                finally:
                    if owner is not None and previous is not None:
                        setattr(owner, attribute, previous)

    def test_late_selector_change_rejects_and_resets_context(self):
        before = os.environ[selected.SELECTOR]
        try:
            with self.assertRaises(ValueError):
                with selected.native_build_scope():
                    public._host()
                    os.environ[selected.SELECTOR] = str(self.root / 'other.json')
        finally:
            os.environ[selected.SELECTOR] = before

    def _bundle(self):
        value = {'schema': helpers.SCHEMA, 'target': helpers.TARGET, 'abi': helpers.ABI,
                 'helpers': [{'selector': selected.SELECTOR,
                              'manifest_path': self.manifest_path.name,
                              'manifest_sha256': sha256(self.manifest_path.read_bytes()).hexdigest()}]}
        raw = _encoded(value)
        path = self.root / 'bundle.json'
        path.write_bytes(raw)
        path.chmod(0o600)
        return path, sha256(raw).hexdigest()

    def test_real_worker_bundle_consumes_exact_native_owner(self):
        path, digest = self._bundle()
        with _selector_environment({}):
            with helpers.native_helpers_scope(str(path), digest) as binding:
                with selected.native_build_scope() as owner:
                    self.assertIs(owner, next(iter(binding.images.values())))
                    self.assertEqual(public._host()['machine'], public.platform.machine())
                    self.assertEqual(set(binding.selections), {selected.SELECTOR})
                binding.check()
        self.assertIsNone(helpers._ACTIVE)
        self.assertIsNone(helpers._SCOPE_OWNER)

    def test_worker_scope_cannot_borrow_an_unowned_package_component(self):
        from hepta import hia_default_native
        with _selector_environment({}):
            with helpers.native_helpers_scope():
                with patch.object(hia_default_native, '_capture_package',
                                  side_effect=AssertionError('unowned package entered')):
                    with self.assertRaises(selected.NativeBuildUnavailable):
                        public._host()

    def _private_source_child(self, action):
        private = self.root / ('source-' + action)
        for name, raw in self.sources.raw.items():
            path = private / self.source_layout[name]
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(self.sources.modes[name])
        if self.marker_record is not None:
            marker = private / 'pyproject.toml'
            marker.write_bytes(self.marker_record[0])
            marker.chmod(self.marker_record[1])
        script = r'''
from pathlib import Path
import json, os, sys
private=Path(sys.argv[1]); action=sys.argv[2]; sys.path.insert(0,str(private))
from hepta import hia_program_native as public
from hepta import hia_native_build_selection as selected
target=private/'hepta/hia_native_build_selection.py'
if action=='before-source': target.write_bytes(target.read_bytes()+b'\n# initial drift\n')
if action=='before-origin': selected.__file__=str(private/'elsewhere.py')
rejected=False
try:
 with selected.native_build_scope():
  value=public._host()
  if action=='late-source': target.write_bytes(target.read_bytes()+b'\n# terminal drift\n')
  if action=='late-mode': target.chmod(target.stat().st_mode ^ 0o040)
except ValueError:
 rejected=True
assert selected.active_native_build() is None
assert rejected is (action!='clean'), (action,rejected)
print(json.dumps({'action':action,'rejected':rejected,'context_reset':True}))
'''
        run = subprocess.run([sys.executable, '-I', '-B', '-c', script, str(private), action],
                             cwd=private, capture_output=True, timeout=30)
        self.assertEqual(run.returncode, 0, run.stderr.decode('utf-8', 'replace'))
        result = json.loads(run.stdout)
        self.assertEqual(result, {'action': action, 'rejected': action != 'clean',
                                  'context_reset': True})

    def test_private_source_copy_has_a_real_successful_baseline(self):
        self._private_source_child('clean')

    def test_loaded_source_and_origin_drift_before_first_use_reject(self):
        for action in ('before-source', 'before-origin'):
            with self.subTest(action=action):
                self._private_source_child(action)

    def test_source_bytes_and_modes_drift_after_real_call_reject(self):
        for action in ('late-source', 'late-mode'):
            with self.subTest(action=action):
                self._private_source_child(action)


if __name__ == '__main__':
    unittest.main()
