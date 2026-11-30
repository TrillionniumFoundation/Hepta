"""Reference selector, archive integrity, and actual hosted entry controls.

These are component controls. They do not claim a full cold wheel, installed
distribution campaign, or production qualification.
"""
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch
import zipfile

from tools import build_hia_reference_release as reference
from tools import hia_wheel_backend as backend

ROOT = Path(__file__).resolve().parents[1]


class ReferenceWheelSelectionTests(unittest.TestCase):
    def test_default_and_false_select_the_complete_native_distribution(self):
        from tools import build_hia_native_distribution as ordinary
        for settings in (None, {}, {'hia.reference-wheel': 'false'},
                         {'hia.reference-wheel': ['false']}):
            with self.subTest(settings=settings), TemporaryDirectory() as temporary:
                work = Path(temporary)
                source = work / 'selection-control.whl'
                source.write_bytes(b'selection control, not a qualified artifact')
                target = work / 'wheels'
                target.mkdir()
                with patch.object(backend, '_select_cold_inputs', return_value=(work / 'B3', work / 'cold')) as cold, \
                        patch.object(ordinary, 'build', return_value=source) as default, \
                        patch.object(reference, 'build', side_effect=AssertionError('reference selected by default')):
                    self.assertEqual(backend.build_wheel(target, settings), source.name)
                    default.assert_called_once()
                    self.assertEqual(default.call_args.args[1:], (work / 'B3', work / 'cold'))
                    cold.assert_called_once()
                    self.assertEqual((target / source.name).read_bytes(), source.read_bytes())

    def test_only_explicit_true_selects_the_reference_execution_adapter(self):
        from tools import build_hia_native_distribution as ordinary
        for value in ('true', ['true']):
            with self.subTest(value=value), TemporaryDirectory() as temporary:
                work = Path(temporary)
                source = work / 'selection-control.whl'
                source.write_bytes(b'selection control, not a qualified artifact')
                target = work / 'wheels'
                target.mkdir()
                with patch.object(backend, '_select_cold_inputs', return_value=(work / 'B3', work / 'cold')), \
                        patch.object(ordinary, 'build', side_effect=AssertionError('ordinary builder selected')), \
                        patch.object(reference, 'build', return_value=source) as selected:
                    backend.build_wheel(target, {'hia.reference-wheel': value})
                    selected.assert_called_once()
                    self.assertEqual(selected.call_args.args[1:], (work / 'B3', work / 'cold'))

    def test_invalid_selector_fails_before_any_cold_work_or_metadata(self):
        for value in ('TRUE', 'False', True, False, 1, [], ['true', 'false'], None):
            with self.subTest(value=value), patch.object(backend, '_select_cold_inputs') as cold, \
                    patch.object(backend, 'prepare_python_metadata_for_build_wheel') as metadata:
                settings = {'hia.reference-wheel': value}
                with self.assertRaises(ValueError):
                    backend.build_wheel('/unused', settings)
                with self.assertRaises(ValueError):
                    backend.prepare_metadata_for_build_wheel('/unused', settings)
                cold.assert_not_called()
                metadata.assert_not_called()

    def test_editable_cannot_silently_ignore_reference_selection(self):
        with self.assertRaises(ValueError):
            backend.build_editable('/unused', {'hia.reference-wheel': 'true'})

    def test_actual_source_python_entry_is_observed_without_native_worker_substitution(self):
        """A source entry control only; the build gate repeats it after pip install."""
        worker = ROOT / 'hepta/hia_agent_worker.py'
        environment = reference._clean_environment()
        result = subprocess.run([sys.executable, '-I', '-S', '-c', reference.PROBE,
                                 str(ROOT), sha256(worker.read_bytes()).hexdigest()],
                                env=environment, capture_output=True, timeout=90)
        self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
        report = json.loads(result.stdout)
        self.assertEqual(report['python_module'], str(worker))
        self.assertEqual(report['python_module_sha256'], sha256(worker.read_bytes()).hexdigest())
        self.assertEqual(report['reference_entry'], 'hepta.hia_agent_worker._reference_run')
        self.assertEqual(report['reference_entry_calls'], 1)
        self.assertIsInstance(report['manifest'], dict)


class ReferenceWheelArchiveTests(unittest.TestCase):
    def archive(self, root, *, changed=False, duplicate=False, escape=False):
        distribution = 'reference_control-0.dist-info'
        files = {
            'hepta/control.py': b'CONTROL = "archive format test only"\n',
            distribution + '/METADATA': b'Metadata-Version: 2.1\nName: reference-control\nVersion: 0\n',
            distribution + '/WHEEL': b'Wheel-Version: 1.0\nBuild: 1control\nTag: py3-none-any\n',
        }
        files[distribution + '/RECORD'] = reference._record(files, distribution)
        path = root / 'control.whl'
        with zipfile.ZipFile(path, 'w') as archive:
            for name, raw in files.items():
                archive.writestr(name, raw + b'changed' if changed and name.endswith('control.py') else raw)
            if duplicate:
                with self.assertWarns(UserWarning):
                    archive.writestr('hepta/control.py', files['hepta/control.py'])
            if escape:
                archive.writestr('../escape', b'bad')
        return path, distribution, files

    def test_record_checks_every_byte_and_rejects_duplicate_or_escaping_members(self):
        with TemporaryDirectory() as temporary:
            path, distribution, files = self.archive(Path(temporary))
            _, observed, _, got_distribution = reference._read_archive(path)
            self.assertEqual(got_distribution, distribution)
            self.assertEqual(observed, files)
        for field in ('changed', 'duplicate', 'escape'):
            with self.subTest(field=field), TemporaryDirectory() as temporary:
                path, _, _ = self.archive(Path(temporary), **{field: True})
                with self.assertRaises(ValueError):
                    reference._read_archive(path)

    def test_ordinary_archive_cannot_acquire_reference_status_from_filename(self):
        with TemporaryDirectory() as temporary:
            path, _, _ = self.archive(Path(temporary))
            with self.assertRaisesRegex(ValueError, 'no explicit reference execution receipt'):
                reference.verify_reference_wheel(path, {})

    def test_archive_metadata_transformation_is_one_explicit_build_tag(self):
        original = b'Wheel-Version: 1.0\nBuild: 1control\nTag: py3-none-any\n'
        self.assertEqual(reference._reference_metadata(original, '1control'),
                         b'Wheel-Version: 1.0\nBuild: 1hiareference\nTag: py3-none-any\n')
        for invalid in (original.replace(b'1control', b'other'), original + b'Build: 1control\n'):
            with self.assertRaises(ValueError):
                reference._reference_metadata(invalid, '1control')


# Retain this complete original method in its explicit source domain.
from tests.hia_native_distribution_source_fixture import install_source_fixture as _install_source_fixture
_install_source_fixture(__import__("sys").modules[__name__], 'worker-reference')
del _install_source_fixture

if __name__ == '__main__':
    unittest.main()
