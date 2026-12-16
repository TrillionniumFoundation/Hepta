"""Data-only binding controls for ordinary current-Core component production.

The fixture uses the existing custody test's explicit builder/process doubles.
All byte parsers and this consumer are real; no fixture image is executable,
no native selection is constructed and no completed cold run is claimed.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tests import test_hia_current_core_component_custody as fixture_module
from tools import hia_current_core_component_custody as custody
from tools import hia_current_core_component_inputs as inputs


class CurrentCoreComponentInputDataTests(unittest.TestCase):
    def setUp(self):
        self.fixture = fixture_module.CurrentCoreComponentCustodyDataTests()
        self.fixture.setUp()
        self.addCleanup(self.fixture.doCleanups)
        self.output = self.fixture.root / 'ordinary-components'
        self.fixture.bootstrap = self.output / 'bootstrap'
        self.fixture.retained = self.output / 'bootstrap-batch-originals'
        self.source = self.fixture.root / 'current-source'
        self.source_map = {}
        for name, raw in self.fixture.sources.items():
            path = self.source / 'examples/hia_bootstrap' / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o600)
            self.source_map[path.relative_to(self.source).as_posix()] = sha256(raw).hexdigest()
        for mocked in (
                patch.object(custody.normal, 'ROOT', self.source),
                patch.object(custody.normal, 'admit_cold_build', return_value=self.source_map),
                patch.object(custody.normal, 'current_sources', return_value=self.source_map)):
            mocked.start()
            self.addCleanup(mocked.stop)
        with patch.object(custody, '_build_captured', side_effect=self.fixture.prepare_stub), \
                patch.object(custody, '_run_captured', return_value=SimpleNamespace(
                    returncode=0, stdout=self.fixture.bundle(), stderr=b'')) as run:
            self.manifests, self.production_path = custody.build_current_components(
                self.output, self.fixture.compiler, self.fixture.cold)
        self.assertEqual(run.call_count, 1)
        self.batch_path = self.output / 'bootstrap-batch-originals/BATCH_RECORD.json'

    def select(self):
        return inputs.NormalCoreComponentInputs(
            self.production_path, sha256(self.production_path.read_bytes()).hexdigest())

    def rewrite(self, path, raw):
        path.chmod(0o600)
        path.write_bytes(raw)

    def refresh(self, *, original=None, raw=None, change_batch=None, change_production=None):
        """Rebind all affected data hashes, so equality checks are substantive."""
        batch = json.loads(self.batch_path.read_bytes())
        if original is not None:
            self.rewrite(self.batch_path.parent / original, raw)
            batch['retained_files'][original] = custody.pin(raw)
        if change_batch is not None:
            change_batch(batch)
        batch_raw = custody.wire(batch)
        self.rewrite(self.batch_path, batch_raw)
        production = json.loads(self.production_path.read_bytes())
        production['batch_record'] = {'path': inputs.BATCH_RECORD, **custody.pin(batch_raw)}
        if change_production is not None:
            change_production(production)
        self.rewrite(self.production_path, custody.wire(production))

    def test_actual_writer_frame_reply_and_three_roles_are_bound(self):
        selected = self.select()
        self.assertEqual(set(selected.roles()), set(custody.CANDIDATES))
        self.assertEqual(set(selected.build_roles()), {'frontend', 'object', 'linker'})
        for role, row in selected.roles().items():
            self.assertEqual(row['manifest']['path'], str(self.manifests[role]))
            name = custody.normal.CANDIDATES[role][0] + '.hepta'
            self.assertEqual(row['image_pin'], custody.pin(self.fixture.images[name]))
            self.assertEqual(row['compiler_pin'], custody.pin(self.fixture.compiler.read_bytes()))
            self.assertEqual(row['producer_label'], 'normal-sources:' + name)
        self.assertFalse(selected.identity['component_images_mapped_or_invoked'])
        self.assertFalse(selected.identity['historical_batch_descendant_cleanup_proved_here'])
        self.assertFalse(selected.identity['manifest_establishes_compiler_correctness'])
        self.assertEqual(len(selected.paths()), 24)
        selected.check()

    def test_current_cold_rejection_precedes_complete_reply_selection(self):
        with patch.object(inputs.normal, 'admit_cold_build',
                          side_effect=ValueError('actual current cold source mismatch')), \
                patch.object(inputs, '_compiled_sources') as decode:
            with self.assertRaisesRegex(ValueError, 'actual current cold source mismatch'):
                self.select()
        decode.assert_not_called()

    def test_rebound_changed_source_in_reply_is_not_current_source(self):
        changed = dict(self.fixture.sources)
        changed[next(iter(changed))] = b'different source fixture'
        self.refresh(original='stdout.bin', raw=self.fixture.bundle(changed))
        with self.assertRaisesRegex(ValueError, 'exact supplied sources'):
            self.select()

    def test_rebound_role_image_cannot_differ_from_actual_batch_reply(self):
        role = custody.CANDIDATES[1]
        image_path = self.output / role / (role + '.image.bin')
        image = b'unrelated non-executable image data'
        self.rewrite(image_path, image)
        manifest_path = self.manifests[role]
        manifest = json.loads(manifest_path.read_bytes())
        manifest['image_sha256'] = sha256(image).hexdigest()
        manifest_raw = (json.dumps(manifest, indent=2, sort_keys=True) + '\n').encode()
        self.rewrite(manifest_path, manifest_raw)
        def changed(production):
            row = production['manifests'][role]
            row.update(custody.pin(manifest_raw))
            row['image'].update(custody.pin(image))
        self.refresh(change_production=changed)
        with self.assertRaisesRegex(ValueError, 'exact ordinary batch product'):
            self.select()

    def test_success_label_does_not_replace_a_missing_original(self):
        (self.batch_path.parent / 'bootstrap-sourcekit.bin').unlink()
        with self.assertRaises(FileNotFoundError):
            self.select()

    def test_retained_and_live_bootstrap_copies_must_be_identical(self):
        kit_path = self.fixture.bootstrap / 'sourcekit.bin'
        kit = b'different complete sourcekit fixture'
        self.rewrite(kit_path, kit)
        report_path = self.fixture.bootstrap / 'build.json'
        report = json.loads(report_path.read_bytes())
        report['sourcekit_sha256'] = sha256(kit).hexdigest()
        self.rewrite(report_path, custody.wire(report))
        with self.assertRaisesRegex(ValueError, 'copies differ from the actual normal builder'):
            self.select()

    def test_equal_bytes_replacement_invalidates_current_physical_capture(self):
        selected = self.select()
        path = self.batch_path.parent / 'request.bin'
        raw = path.read_bytes()
        path.rename(path.with_name('retained-original-request.bin'))
        path.write_bytes(raw)
        path.chmod(0o600)
        with self.assertRaisesRegex(ValueError, 'inputs changed'):
            selected.check()

    def test_record_paths_cannot_change_a_fixed_role_member(self):
        role = custody.CANDIDATES[0]
        def changed(production):
            production['manifests'][role]['image']['path'] = '../other/image.bin'
        self.refresh(change_production=changed)
        with self.assertRaisesRegex(ValueError, 'unexpected role manifest or image path'):
            self.select()


if __name__ == '__main__':
    unittest.main()
