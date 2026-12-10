"""The generated contract is a release dependency, not its own cold input."""
import json
from pathlib import Path
import tempfile
import unittest

from tools.hia_native_release_dependencies import (
    AUTHORITY, COLD_FILES, SOURCE_CONTRACT,
    check_authorities, synchronize_authorities,
)


class NativeReleaseContractDomainTests(unittest.TestCase):
    def setUp(self):
        self.directory = tempfile.TemporaryDirectory()
        self.addCleanup(self.directory.cleanup)
        self.root = Path(self.directory.name)
        (self.root / 'docs').mkdir()
        self.source = 'examples/hia_bootstrap/selfhost.hepta'
        self.new_source = 'examples/hia_bootstrap/typed_native_coordinator_manifest.hepta'
        self.authority([self.source, SOURCE_CONTRACT])
        self.cold([self.source])

    def authority(self, paths):
        (self.root / AUTHORITY).write_text(json.dumps({
            'schema': 'hepta.hia.native-source-authority.v1', 'paths': sorted(paths)}))

    def cold(self, paths):
        (self.root / COLD_FILES).write_text(json.dumps({
            'schema': 'hepta.hia.native-source-files.v1', 'mode': 'native_only',
            'files': sorted(paths)}))

    def test_complete_release_capture_excludes_only_generated_cold_input(self):
        required = [self.source, self.new_source, SOURCE_CONTRACT]
        synchronize_authorities(self.root, required)
        report = check_authorities(self.root, required)
        self.assertEqual(report, {'native_source_paths': 3, 'cold_source_paths': 2})
        cold = json.loads((self.root / COLD_FILES).read_bytes())['files']
        self.assertEqual(cold, sorted([self.source, self.new_source]))

    def test_source_contract_still_requires_native_authority(self):
        self.authority([self.source])
        with self.assertRaisesRegex(ValueError, 'absent from authority'):
            check_authorities(self.root, [self.source, SOURCE_CONTRACT])

    def test_other_missing_cold_source_is_refused(self):
        self.authority([self.source, self.new_source, SOURCE_CONTRACT])
        with self.assertRaisesRegex(ValueError, 'absent from authority'):
            check_authorities(self.root, [self.source, self.new_source, SOURCE_CONTRACT])

    def test_self_referential_cold_input_refused_without_rewriting_catalogs(self):
        self.cold([self.source, SOURCE_CONTRACT])
        before = {name: (self.root / name).read_bytes() for name in (AUTHORITY, COLD_FILES)}
        for operation in (check_authorities, synchronize_authorities):
            with self.assertRaisesRegex(ValueError, 'its own cold input'):
                operation(self.root, [self.source, SOURCE_CONTRACT])
            self.assertEqual(before, {name: (self.root / name).read_bytes() for name in before})


if __name__ == '__main__':
    unittest.main()
