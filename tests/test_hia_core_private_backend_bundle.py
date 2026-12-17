"""Portable bundle admission tests; all image bytes are read as data only.

Set HIA_CORE_BUILD_TEST_BUNDLE to a retained ordinary build's bundle directory
to run the complete positive and mutation controls. No native target runs.
"""
from __future__ import annotations

from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import unittest


ROOT = Path(__file__).absolute().parents[1]
SPEC = importlib.util.spec_from_file_location(
    'hia_private_bundle_under_test', ROOT / 'tools/check_hia_core_private_backend_bundle.py')
CHECK = importlib.util.module_from_spec(SPEC)
sys.modules[SPEC.name] = CHECK
SPEC.loader.exec_module(CHECK)


class BundlePathTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='hia-bundle-path-data-')
        self.addCleanup(self.temp.cleanup)
        self.directory = Path(self.temp.name)

    def test_missing_bundle_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'directory without symbolic links'):
            CHECK.check_bundle(ROOT, self.directory / 'missing')

    def test_symbolic_bundle_directory_is_refused(self):
        alias = self.directory / 'alias'
        alias.symlink_to(self.directory, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'without symbolic links'):
            CHECK.check_bundle(ROOT, alias)

    def test_parent_traversal_is_refused(self):
        with self.assertRaisesRegex(ValueError, 'must not traverse'):
            CHECK.check_bundle(ROOT, self.directory / 'child' / '..')

    def test_empty_manifest_has_no_completion_authority(self):
        (self.directory / 'manifest.json').write_bytes(b'{}')
        with self.assertRaisesRegex(ValueError, 'manifest field inventory'):
            CHECK.check_bundle(ROOT, self.directory)


@unittest.skipUnless(os.environ.get('HIA_CORE_BUILD_TEST_BUNDLE'), 'retained ordinary build bundle not supplied')
class ActualBundleDataTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix='hia-bundle-actual-data-')
        self.addCleanup(self.temp.cleanup)
        self.bundle = Path(self.temp.name) / 'bundle'
        shutil.copytree(Path(os.environ['HIA_CORE_BUILD_TEST_BUNDLE']), self.bundle)
        self.manifest_path = self.bundle / 'manifest.json'
        self.manifest = json.loads(self.manifest_path.read_bytes())

    def save_manifest(self):
        self.manifest_path.chmod(0o600)
        self.manifest_path.write_text(json.dumps(self.manifest, sort_keys=True), encoding='utf-8')

    def change_file(self, relative, raw, *, repin=False):
        path = self.bundle / relative
        path.chmod(0o600)
        path.write_bytes(raw)
        if repin:
            self.manifest['files'][relative].update(bytes=len(raw), sha256=sha256(raw).hexdigest())
            self.save_manifest()

    def test_complete_real_bundle_has_data_status_without_execution_authority(self):
        result = CHECK.check_bundle(ROOT, self.bundle)
        self.assertEqual(result['status'], 'BOUND_DATA_ONLY')
        self.assertEqual(result['portable_files'], 18)
        self.assertEqual(result['native_targets_executed'], 0)
        self.assertIs(result['execution_authorized'], False)
        self.assertIs(result['source_body_to_ISA_refinement_proved'], False)
        self.assertTrue(result['all_embedded_objects_match_exported_objects'])
        self.assertEqual(set(result['entries']), set(CHECK.LINK_MODULES))

    def test_mutated_image_cannot_be_accepted_by_rehashing_the_manifest(self):
        relative = 'images/core.hiacpb'
        raw = bytearray((self.bundle / relative).read_bytes())
        raw[256] ^= 1
        self.change_file(relative, raw, repin=True)
        with self.assertRaisesRegex(ValueError, 'complete bundle file or entry inventory'):
            CHECK.check_bundle(ROOT, self.bundle)

    def test_embedded_object_mutation_is_refused_even_after_link_rehash(self):
        relative = 'links/core-private-image.packet'
        raw = bytearray((self.bundle / relative).read_bytes())
        _, _, name_bytes, _ = struct.unpack_from('<8s3Q', raw)
        first_object = 32 + name_bytes + 8
        raw[first_object + 64] ^= 1
        self.change_file(relative, raw, repin=True)
        with self.assertRaisesRegex(ValueError, 'embedded link object differs'):
            CHECK.check_bundle(ROOT, self.bundle)

    def test_trailing_link_bytes_are_refused_after_link_rehash(self):
        relative = 'links/core-private-image.packet'
        self.change_file(relative, (self.bundle / relative).read_bytes() + b'\0', repin=True)
        with self.assertRaisesRegex(ValueError, 'trailing link data'):
            CHECK.check_bundle(ROOT, self.bundle)

    def test_manifest_entry_cannot_reset_or_reinterpret_budget(self):
        self.manifest['entries']['core-private-image']['initial_live_budget'] = 1
        self.save_manifest()
        with self.assertRaisesRegex(ValueError, 'entry differs from its complete decoded image'):
            CHECK.check_bundle(ROOT, self.bundle)

    def test_process_entry_cannot_claim_to_be_normal_sysv(self):
        self.manifest['os_entry'] = 'ordinary six-argument function'
        self.save_manifest()
        with self.assertRaisesRegex(ValueError, 'private entry contract differs'):
            CHECK.check_bundle(ROOT, self.bundle)

    def test_refinement_claim_is_refused(self):
        self.manifest['source_body_to_ISA_refinement_proved'] = True
        self.save_manifest()
        with self.assertRaisesRegex(ValueError, 'overstates qualification'):
            CHECK.check_bundle(ROOT, self.bundle)

    def test_additional_authority_field_is_refused(self):
        self.manifest['execution_authorized'] = True
        self.save_manifest()
        with self.assertRaisesRegex(ValueError, 'manifest field inventory'):
            CHECK.check_bundle(ROOT, self.bundle)

    def test_missing_product_is_refused(self):
        (self.bundle / 'objects/core-entry.o').unlink()
        with self.assertRaisesRegex(ValueError, 'missing or extra files'):
            CHECK.check_bundle(ROOT, self.bundle)

    def test_extra_file_is_refused(self):
        (self.bundle / 'unexpected.bin').write_bytes(b'not part of a bundle')
        with self.assertRaisesRegex(ValueError, 'missing or extra files'):
            CHECK.check_bundle(ROOT, self.bundle)

    def test_symlink_product_is_refused_even_with_identical_target_bytes(self):
        path = self.bundle / 'objects/core-entry.o'
        path.unlink()
        path.symlink_to(Path(os.environ['HIA_CORE_BUILD_TEST_BUNDLE']) / 'objects/core-entry.o')
        with self.assertRaisesRegex(ValueError, 'contains a symbolic link'):
            CHECK.check_bundle(ROOT, self.bundle)


if __name__ == '__main__':
    unittest.main()
