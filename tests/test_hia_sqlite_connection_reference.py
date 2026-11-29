"""Full-source and refusal controls for the explicit ordinary SQLite successor."""
from __future__ import annotations

from contextlib import contextmanager
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tests import hia_sqlite_connection_reference as successor
from tests import hia_sqlite_current_reference as previous


class ConnectionReferenceTests(unittest.TestCase):
    @contextmanager
    def copied(self):
        with tempfile.TemporaryDirectory(prefix='sqlite-connection-reference-') as directory:
            root = Path(directory)
            fixture = json.loads((successor.ROOT / successor.FIXTURE).read_bytes())
            names = {*fixture['required_sources'], successor.FIXTURE, successor.SELF}
            for name in names:
                source = successor.ROOT / name
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(source.read_bytes())
                path.chmod(source.stat().st_mode & 0o777)
            yield root

    def test_complete_current_and_prior_whole_files_are_distinct_and_exact(self):
        capture = successor.SourceCapture()
        self.assertEqual(len(capture.required), 47)
        self.assertEqual(len(capture.captured), 49)
        self.assertEqual(set(capture.prior), set(successor.PRIOR))
        for name, old in capture.prior.items():
            self.assertEqual(sha256(old).hexdigest(), successor.PRIOR[name])
            self.assertNotEqual(old, capture.captured[name][0])
        self.assertEqual(previous.CURRENT_STORE_SHA, successor.PRIOR['hepta/hia_agent_store.py'])
        capture.verify()
        self.assertTrue(capture.review['terminal_sources_unchanged'])

    def test_each_required_path_is_required_even_when_other_inputs_are_valid(self):
        with self.copied() as root:
            fixture = json.loads((root / successor.FIXTURE).read_bytes())
            for name in fixture['required_sources']:
                with self.subTest(path=name):
                    path = root / name
                    saved = path.with_name(path.name + '.saved')
                    path.rename(saved)
                    try:
                        with self.assertRaises((ValueError, FileNotFoundError)):
                            successor.SourceCapture(root)
                    finally:
                        saved.rename(path)

    def test_modified_current_bytes_and_modified_relation_are_rejected(self):
        with self.copied() as root:
            for name in (*successor.PRIOR, successor.FIXTURE, successor.PREVIOUS, successor.SELF):
                with self.subTest(path=name):
                    path = root / name
                    original = path.read_bytes()
                    path.write_bytes(original + b'\n')
                    try:
                        with self.assertRaises(ValueError):
                            successor.SourceCapture(root)
                    finally:
                        path.write_bytes(original)

    def test_late_current_and_late_dependency_changes_are_rejected(self):
        with self.copied() as root:
            for name in ('hepta/hia_agent_store.py', 'hepta/hia_execution_budget_native.py',
                         'examples/hia_bootstrap/sqlite_connection.hepta',
                         'hepta/hia_sqlite_connection_selection.py', successor.FIXTURE, successor.SELF):
                with self.subTest(path=name):
                    captured = successor.SourceCapture(root)
                    path = root / name
                    original = path.read_bytes()
                    path.write_bytes(original + b'\n')
                    try:
                        with self.assertRaises(ValueError):
                            captured.verify()
                    finally:
                        path.write_bytes(original)

    def test_foreign_root_and_replaced_predecessor_code_cannot_delegate(self):
        with self.copied() as root:
            captured = successor.SourceCapture(root)
            with self.assertRaises(ValueError):
                successor._delegate(captured, previous)
        captured = successor.SourceCapture()
        with patch.object(previous, '_capture', lambda *args, **kwargs: (b'', ())):
            with self.assertRaises(ValueError):
                successor._delegate(captured, previous)

    def test_scope_restores_the_exact_predecessor_on_original_exception(self):
        original = previous.original_metadata_reference
        marker = RuntimeError('original marker')
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaises(RuntimeError) as caught:
                with successor.current_connection_reference(evidence=Path(directory) / 'scope') as record:
                    self.assertIsNot(previous.original_metadata_reference, original)
                    raise marker
            self.assertIs(caught.exception, marker)
            self.assertIs(previous.original_metadata_reference, original)
            self.assertTrue(record['old_api_restored'])
            self.assertTrue(record['capture']['terminal_sources_unchanged'])
            self.assertEqual(record['status'], 'FAIL')

    def test_owned_git_source_modes_are_explicit_and_terminal_mode_is_binding(self):
        with self.copied() as root:
            fixture = json.loads((root / successor.FIXTURE).read_bytes())
            names = tuple(fixture['required_sources'])
            for mode in (0o600, 0o644):
                for name in names:
                    (root / name).chmod(mode)
                capture = successor.SourceCapture(root)
                capture.verify()
                self.assertTrue(all(row['mode'] == mode
                                    for name, row in capture.review['actual_current_sources'].items()
                                    if name in names))
            path = root / names[0]
            capture = successor.SourceCapture(root)
            path.chmod(0o600)
            with self.assertRaises(ValueError):
                capture.verify()
            for mode in (0o400, 0o640, 0o666, 0o755):
                path.chmod(mode)
                with self.assertRaises(ValueError):
                    successor.SourceCapture(root)
            path.chmod(0o644)
            successor.SourceCapture(root).verify()



if __name__ == '__main__':
    unittest.main()
