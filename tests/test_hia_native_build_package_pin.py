"""Physical package-pin admission controls, separate from a compiled wheel gate.

The resource payloads here are inert bytes.  These controls exercise the real
RECORD and complete data-pin readers; they do not claim that a native image was
compiled, installed, or executed.  The original ArtifactRead installed child
provides that independent production check with an official current wheel.
"""
from __future__ import annotations

import base64
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta import __version__
from hepta import hia_default_native as default
from hepta import hia_default_native_pin


class NativeBuildPackagePinTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-native-build-package-pin-')
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.package = self.root / 'hepta'
        self.package.mkdir()
        self.pin_module = self.package / 'hia_default_native_pin.py'
        self.pin_module.write_bytes(default.render_pin(None))
        self.record = self.root / ('hia_core-' + __version__ + '.dist-info/RECORD')
        self.record.parent.mkdir()
        self.resource_names = (
            default.BUNDLE_RESOURCE,
            str(Path(default.BUNDLE_RESOURCE).with_name('cold-report.json')),
            default.PROOF_BUNDLE_RESOURCE, default.CLI_BUNDLE_RESOURCE,
            default.BINDER_RESOURCE, default.INTEGER_BUNDLE_RESOURCE,
            default.LEDGER_BUNDLE_RESOURCE, default.GRAPH_BUNDLE_RESOURCE,
            default.OWNED_VM_RESOURCE, default.ADMISSION_BUNDLE_RESOURCE,
            default.ASSEMBLY_RENDER_RESOURCE, default.ASSEMBLY_SYNTAX_RESOURCE,
            default.ASSEMBLY_DIAGNOSTIC_RESOURCE, default.ASSEMBLY_CANONICAL_RESOURCE,
            default.ASSEMBLY_CORE_JSON_RESOURCE, default.NATIVE_BUILD_BUNDLE_RESOURCE,
        )
        for index, name in enumerate(self.resource_names):
            path = self.package / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(('inert package-pin control resource %d\n' % index).encode())
        contract_name = 'docs/HIA_SELFHOST_CORE_SUPPORT.json'
        contract = self.package / '_data' / contract_name
        contract.parent.mkdir(parents=True, exist_ok=True)
        contract_raw = json.dumps({'source_identity': {'files': {
            'examples/physical-pin-control.hepta': sha256(b'inert source').hexdigest(),
        }}}, sort_keys=True).encode()
        contract.write_bytes(contract_raw)
        files = {**json.loads(contract_raw)['source_identity']['files'],
                 contract_name: sha256(contract_raw).hexdigest()}
        source_identity = sha256((json.dumps(files, ensure_ascii=False, sort_keys=True,
                                            separators=(',', ':')) + '\n').encode()).hexdigest()
        digests = [sha256((self.package / name).read_bytes()).hexdigest()
                   for name in self.resource_names]
        self.value = (default.PIN_SCHEMA, default.TARGET, default.BUNDLE_RESOURCE,
                      digests[0], default.SCOPES[0], digests[1], source_identity,
                      *digests[2:])
        self.assertEqual(len(self.value), 21)
        self.write_pin(self.value)
        self.file_patch = patch.object(default, '__file__',
                                       str(self.package / 'hia_default_native.py'))
        self.value_patch = patch.object(hia_default_native_pin, 'RELEASE_PIN', None)
        self.file_patch.start(); self.addCleanup(self.file_patch.stop)
        self.value_patch.start(); self.addCleanup(self.value_patch.stop)

    def write_pin(self, value):
        path = self.package / default.PIN_RESOURCE
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(default.render_pin_data(value))
        output = io.StringIO(newline='')
        writer = csv.writer(output, lineterminator='\n')
        for source in sorted(self.package.rglob('*')):
            if source.is_file():
                raw = source.read_bytes()
                writer.writerow((source.relative_to(self.root).as_posix(),
                                 'sha256=' + base64.urlsafe_b64encode(
                                     sha256(raw).digest()).rstrip(b'=').decode(), len(raw)))
        writer.writerow((self.record.relative_to(self.root).as_posix(), '', ''))
        self.record.write_text(output.getvalue())

    def test_complete_physical_twenty_one_field_pin_is_admitted(self):
        directory, value, captured = default._capture_package()
        self.assertEqual(directory, self.package)
        self.assertEqual(value, self.value)
        self.assertTrue(captured)

    def test_original_twenty_field_pin_remains_admitted(self):
        (self.package / default.NATIVE_BUILD_BUNDLE_RESOURCE).unlink()
        self.write_pin(self.value[:-1])
        directory, value, captured = default._capture_package()
        self.assertEqual(directory, self.package)
        self.assertEqual(value, self.value[:-1])
        self.assertTrue(captured)

    def test_missing_native_build_resource_is_rejected(self):
        (self.package / default.NATIVE_BUILD_BUNDLE_RESOURCE).unlink()
        with self.assertRaises((ValueError, OSError)):
            default._capture_package()

    def test_changed_native_build_resource_is_rejected(self):
        resource = self.package / default.NATIVE_BUILD_BUNDLE_RESOURCE
        resource.write_bytes(resource.read_bytes() + b'changed')
        with self.assertRaises(ValueError):
            default._capture_package()

    def test_mixed_predecessor_and_native_build_pins_are_rejected(self):
        value = list(self.value)
        value[19], value[20] = value[20], value[19]
        self.write_pin(tuple(value))
        with self.assertRaises(ValueError):
            default._capture_package()

    def test_unknown_extra_pin_is_rejected(self):
        self.write_pin((*self.value, 'a' * 64))
        with self.assertRaises(ValueError):
            default._capture_package()

    def test_pin_data_must_match_actual_record(self):
        path = self.package / default.PIN_RESOURCE
        value = list(self.value); value[20] = '0' * 64
        path.write_bytes(default.render_pin_data(value))
        with self.assertRaises(ValueError):
            default._capture_package()

    def test_native_build_resource_symlink_is_rejected(self):
        resource = self.package / default.NATIVE_BUILD_BUNDLE_RESOURCE
        moved = resource.with_suffix('.held')
        resource.rename(moved)
        resource.symlink_to(moved.name)
        with self.assertRaises((ValueError, OSError)):
            default._capture_package()


if __name__ == '__main__':
    unittest.main()
