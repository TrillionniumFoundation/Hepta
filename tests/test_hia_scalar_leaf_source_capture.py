"""Current authority selection and unchanged physical source-custody controls."""
from pathlib import Path
import json
import os
import tempfile
import unittest
from unittest.mock import patch

from tools import capture_hia_native_source_manifest as original
from tools import capture_hia_scalar_leaf_source_manifest as current


class ScalarLeafSourceCaptureTests(unittest.TestCase):
    def test_complete_current_authority_is_explicit_and_original_domain_still_refuses(self):
        raw = (current.ROOT / current.leaf.AUTHORITY).read_bytes()
        expected = json.loads(raw)['paths']
        self.assertEqual(current.selected_authority_paths(raw, current.PROFILE), expected)
        self.assertEqual(len(expected), 1890)
        with self.assertRaises(ValueError):
            original.selected_authority_paths(raw, original.COMMON_AUTHORITY_PROFILE)
        with self.assertRaises(ValueError):
            current.selected_authority_paths(raw, original.COMMON_AUTHORITY_PROFILE)

    def test_same_extent_authority_mutation_is_refused(self):
        raw = (current.ROOT / current.leaf.AUTHORITY).read_bytes()
        changed = raw.replace(b'agent_discovery.hepta', b'agent_discoverx.hepta', 1)
        self.assertNotEqual(raw, changed)
        self.assertEqual(len(raw), len(changed))
        with self.assertRaises(ValueError):
            current.selected_authority_paths(changed, current.PROFILE)

    def test_mutated_executing_selector_is_refused_before_capture(self):
        with patch.object(current, 'selected_authority_paths', lambda *_: []):
            with self.assertRaisesRegex(ValueError, 'loaded complete original function differs'):
                current.capture_function()

    def test_complete_observer_is_not_taken_from_a_mutable_imported_callback(self):
        with patch.object(original, 'capture', lambda *_args, **_kw: {'passed': True}):
            entry = current.capture_function()
        self.assertIsNot(entry, original.capture)
        self.assertEqual(entry.__globals__['selected_authority_paths'], current.selected_authority_paths)
        self.assertEqual(entry.__globals__['COMMON_AUTHORITY_PROFILE'], current.PROFILE)
        self.assertEqual(entry.__globals__['MAXIMUM_SOURCE_BYTES'], 67108864)

    def test_original_descriptor_reader_rejects_symlink_and_hardlink(self):
        reader = current.capture_function().__globals__['SourceTree']
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            path = root / 'source.hepta'
            path.write_bytes(b'unchanged source\n')
            (root / 'redirect.hepta').symlink_to(path.name)
            with reader(root) as opened:
                self.assertEqual(opened.read(path.name)[0], path.read_bytes())
                with self.assertRaises(ValueError):
                    opened.read('redirect.hepta')
                os.link(path, root / 'second.hepta')
                with self.assertRaises(ValueError):
                    opened.read(path.name)

    def test_another_checkout_is_refused_before_output(self):
        with tempfile.TemporaryDirectory() as folder:
            output = Path(folder) / 'not-created'
            with self.assertRaisesRegex(ValueError, 'executing checkout'):
                current.capture(Path(folder), 'a' * 40, 'b' * 40, output,
                                authority_profile=current.PROFILE)
            self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
