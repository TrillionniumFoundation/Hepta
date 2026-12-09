"""Complete assembly CLI history, unchanged old controls, and physical refusals."""
import ast
import base64
from hashlib import sha256
import json
from pathlib import Path
import unittest
import zlib

from tools import hia_cli_assembly_source_history as history
from tools.hia_frozen_component_sources import history_inverse

ROOT = Path(__file__).resolve().parents[1]


class CliAssemblySourceHistoryTests(unittest.TestCase):
    def test_both_complete_predecessors_and_composed_originals_replay_exactly(self):
        raw = (ROOT / history.DISCOVERY).read_bytes()
        self.assertEqual(history.pin(raw), history.DISCOVERY_PIN)
        frozen = json.loads(raw)
        for name in history.PATHS:
            with self.subTest(name=name):
                current = (ROOT / name).read_bytes()
                prior, composed = history.project(ROOT, name, current)
                self.assertEqual(history.pin(prior), history.PREDECESSORS[name])
                row = frozen['files'][name]
                relation_raw = zlib.decompress(base64.b64decode(row['relation_zlib_base64']))
                self.assertEqual(sha256(relation_raw).hexdigest(), row['relation_sha256'])
                relation = json.loads(relation_raw)
                original_pin = {'bytes': relation['old_bytes'], 'sha256': relation['old_sha256']}
                original = history_inverse(prior, relation, original_pin)
                self.assertEqual(history_inverse(current, composed, original_pin), original)
                self.assertEqual(history.predecessor(ROOT, name, current), prior)

    def test_added_assembly_test_retains_every_original_test_and_timeout(self):
        name = 'tests/test_hia_cli_native.py'
        raw = (ROOT / name).read_bytes()
        prior = history.predecessor(ROOT, name, raw)
        current_tree, prior_tree = ast.parse(raw), ast.parse(prior)
        added = 'test_explicit_assembly_source_matches_reference_without_import_step'
        found = []
        for node in ast.walk(current_tree):
            if isinstance(node, ast.ClassDef):
                found.extend(member for member in node.body
                             if isinstance(member, ast.FunctionDef) and member.name == added)
                node.body = [member for member in node.body
                             if not isinstance(member, ast.FunctionDef) or member.name != added]
        self.assertEqual(len(found), 1)
        self.assertEqual(ast.dump(current_tree, include_attributes=False),
                         ast.dump(prior_tree, include_attributes=False))
        self.assertIn(b'test_explicit_assembly_source_matches_reference_without_import_step', raw)

    def test_changed_complete_sources_and_mutable_data_are_refused(self):
        for name in history.PATHS:
            raw = (ROOT / name).read_bytes()
            for bad in (raw + b'\n', raw[:-1], b'!' + raw[1:], bytearray(raw)):
                with self.subTest(name=name, kind=type(bad).__name__), self.assertRaises(ValueError):
                    history.predecessor(ROOT, name, bad)

    def test_every_physical_dependency_is_bound_at_initial_and_terminal_capture(self):
        for name in history.PATHS:
            raw = (ROOT / name).read_bytes()
            for changed in (name, history.SOURCE, history.FIXTURE, history.DISCOVERY, history.ENGINE):
                for first in (True, False):
                    counts = {}
                    def take(path):
                        relative = path.relative_to(ROOT).as_posix()
                        value = path.read_bytes()
                        counts[relative] = counts.get(relative, 0) + 1
                        if relative == changed and (first or counts[relative] > 1):
                            return value + b'\n'
                        return value
                    with self.subTest(name=name, changed=changed, first=first), self.assertRaises(ValueError):
                        history.predecessor(ROOT, name, raw, take=take)

    def test_unrelated_sources_are_not_projected(self):
        raw = b'complete unrelated bytes\n'
        def forbidden(path):
            raise AssertionError('unrelated source must not read CLI history')
        self.assertIs(history.predecessor(ROOT, 'other.py', raw, take=forbidden), raw)
        with self.assertRaises(ValueError):
            history.project(ROOT, '../outside.py', raw, take=forbidden)

    def test_current_discovery_custody_stays_physical_while_old_views_are_exact(self):
        from tests import hia_distribution_fixture_mode_history as modes
        from tools.hia_cli_discovery_source_history import SourceHistory

        held = SourceHistory(ROOT)
        self.addCleanup(held.close)
        for name in (*history.PATHS, modes.TARGET):
            self.assertEqual(held.captured[name], (ROOT / name).read_bytes())
            self.assertNotEqual(held.prior(name), held.captured[name])
        self.assertEqual(history.pin(held.prior(modes.TARGET)), modes.PREVIOUS_TARGET)
        held.verify()


if __name__ == '__main__':
    unittest.main()
