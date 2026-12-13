"""Current package selection surrounds the complete original installed group."""
from contextlib import contextmanager
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from tools import hia_current_encoder_caller as current
from tools import qualify_hia_cli_discovery_current as qualifier


class CliDiscoveryInstalledScopeTests(unittest.TestCase):
    def request(self, root, group):
        path = root / (group + '.json')
        path.write_text(json.dumps({'group': group}))
        return path

    def test_installed_group_enters_and_restores_current_package_scope(self):
        events, selected = [], object()
        @contextmanager
        def scope(root):
            self.assertEqual(root, qualifier.ROOT)
            events.append('enter')
            try:
                yield selected
            finally:
                events.append('leave')
        with tempfile.TemporaryDirectory() as folder, patch.object(current, 'current_scope', scope):
            request = self.request(Path(folder), 'installed')
            with qualifier.installed_source_scope(request) as value:
                self.assertIs(value, selected)
                self.assertEqual(events, ['enter'])
            self.assertEqual(events, ['enter', 'leave'])

    def test_original_child_failure_is_propagated_after_scope_restoration(self):
        events = []
        @contextmanager
        def scope(root):
            try:
                yield object()
            finally:
                events.append('restored')
        with tempfile.TemporaryDirectory() as folder, patch.object(current, 'current_scope', scope):
            request = self.request(Path(folder), 'installed')
            with self.assertRaisesRegex(RuntimeError, 'original installation assertion'):
                with qualifier.installed_source_scope(request):
                    raise RuntimeError('original installation assertion')
            self.assertEqual(events, ['restored'])

    def test_other_groups_preserve_the_original_child_admission(self):
        with tempfile.TemporaryDirectory() as folder:
            for group in ('native', 'vm', 'runtime', 'undeclared'):
                with self.subTest(group=group), patch.object(current, 'current_scope') as scope:
                    with qualifier.installed_source_scope(self.request(Path(folder), group)) as value:
                        self.assertIsNone(value)
                    scope.assert_not_called()

    def test_caller_driver_keeps_its_original_request_path(self):
        with patch.object(current, 'current_scope') as scope:
            with qualifier.installed_source_scope('/nonexistent/original-caller-request', callers=True) as value:
                self.assertIsNone(value)
            scope.assert_not_called()


if __name__ == '__main__':
    unittest.main()
