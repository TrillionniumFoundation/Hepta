"""Complete assembly CLI history, unchanged old controls, and physical refusals."""
import ast
import base64
from contextlib import contextmanager
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import tempfile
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


class NativeCliAssemblySourceHistoryTests(unittest.TestCase):
    DEPENDENCIES = (history.NATIVE_SOURCE, history.SOURCE, history.ENGINE,
                    history.NATIVE_CAPTURE)

    @contextmanager
    def physical_copy(self, *, profiles=False):
        from tools import hia_cli_discovery_compat as compat
        names = self.DEPENDENCIES
        if profiles:
            names += (compat.DEFAULT_SUCCESSOR.relative_to(ROOT).as_posix(),
                      compat.PROFILE_3123_SUCCESSOR.relative_to(ROOT).as_posix())
        with tempfile.TemporaryDirectory(prefix='hia-cli-native-assembly-history-') as temporary:
            root = Path(temporary)
            for name in names:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((ROOT / name).read_bytes())
                path.chmod(0o644)
            yield root

    def test_complete_bridge_restores_the_actual_parent_git_blob_and_replays(self):
        current = (ROOT / history.NATIVE_SOURCE).read_bytes()
        prior, captured = history.native_bridge_predecessor(ROOT, current)
        self.assertEqual(history.pin(current), history.NATIVE_CURRENT)
        self.assertEqual(history.pin(prior), history.NATIVE_PREDECESSOR)
        self.assertEqual(history.NATIVE_SOURCE_COMMITS, {
            'current': 'c1cc9bb4e2d4a27932845d0785bfa2b2a394bf66',
            'previous': 'b8e40d98a4ac40d71456b58b33f6d861cc65c77c'})
        blob = lambda raw: sha1(b'blob ' + str(len(raw)).encode() + b'\0' + raw).hexdigest()
        self.assertEqual(blob(current), '5c6e593bb87b02c048f0c70ee4fab62d6cb8dbbf')
        self.assertEqual(blob(prior), '6f3b8d3712542c25af779a0104ee7fae139d48f9')
        self.assertEqual(prior.count(history.NATIVE_OLD_EFFECT), 1)
        self.assertEqual(prior.replace(history.NATIVE_OLD_EFFECT, history.NATIVE_NEW_EFFECT, 1),
                         current)
        self.assertEqual(set(captured.rows), set(self.DEPENDENCIES))
        captured.verify()

    def test_default_composition_keeps_the_original_3123_and_default_endpoints(self):
        from tools import hia_cli_discovery_compat as compat
        current = (ROOT / history.NATIVE_SOURCE).read_bytes()
        prior, captured = history.native_bridge_predecessor(ROOT, current)
        profile = compat.PROFILE_3123_SUCCESSOR.read_bytes()
        default = compat.DEFAULT_SUCCESSOR.read_bytes()
        self.assertEqual(sha256(profile).hexdigest(),
                         '754ee74a576b3ea7c2309ec9cf39a255bf5590373077c12606789fa09c7d4d6b')
        self.assertEqual(sha256(default).hexdigest(),
                         'e033a6674560cbdf044082e06f1f85163f425d5afd3ad51c21fdb580015ff39f')
        intermediate = compat._undo_cli_delta(history.NATIVE_SOURCE, prior.decode(), json.loads(profile))
        self.assertEqual(sha256(intermediate.encode()).hexdigest(),
                         'd2fc5262e1475ea41fa492ed0d43934ed1ed054747fce23ef29c777949b55a2e')
        original = compat._undo_cli_delta(history.NATIVE_SOURCE, intermediate,
                                         json.loads(default)['files'][history.NATIVE_SOURCE])
        self.assertEqual(sha256(original.encode()).hexdigest(),
                         'd78f27f0c6bcf4b338d9f72270e9d00449108c7794897d71a1090709370a3f8b')
        from tools.hia_cli_discovery_source_history import SourceHistory
        held = SourceHistory(ROOT)
        self.addCleanup(held.close)
        self.assertEqual(held.captured[history.NATIVE_SOURCE], current)
        self.assertEqual(held.prior(history.NATIVE_SOURCE), prior)
        for name in self.DEPENDENCIES:
            self.assertEqual(held.captured[name], (ROOT / name).read_bytes())
        with self.physical_copy(profiles=True) as retained_root:
            (retained_root / history.NATIVE_SOURCE).write_bytes(prior)
            restored, proof = compat.before_default_cli(history.NATIVE_SOURCE,
                prior.decode(), root=retained_root, with_source_admission=True)
        self.assertEqual(restored, original)
        self.assertEqual(proof['physical_current'], history.NATIVE_PREDECESSOR)
        self.assertTrue(proof['terminal_reread_identical'])
        self.assertFalse(proof['whole_native_delivery_qualified'])
        self.assertEqual((ROOT / history.NATIVE_SOURCE).read_bytes(), current)
        held.verify()
        captured.verify()

    def test_unknown_partial_old_and_mutable_bridge_inputs_are_refused(self):
        from tools import hia_cli_discovery_compat as compat
        current = (ROOT / history.NATIVE_SOURCE).read_bytes()
        prior, captured = history.native_bridge_predecessor(ROOT, current)
        partial = current.replace(b'            from .hia_program_tools import verify_program_input\n', b'', 1)
        for bad in (current + b'\n', current[:-1], prior, partial, bytearray(current)):
            with self.subTest(kind=type(bad).__name__, length=len(bad)), self.assertRaises(ValueError):
                history.native_bridge_predecessor(ROOT, bad)
        for bad in (current + b'\n', partial):
            with self.assertRaisesRegex(ValueError, 'pinned default CLI successor'):
                compat.before_default_cli(history.NATIVE_SOURCE, bad.decode(), root=ROOT)
        captured.verify()

    def test_each_physical_dependency_refuses_missing_changed_and_late_callbacks(self):
        current = (ROOT / history.NATIVE_SOURCE).read_bytes()
        for name in self.DEPENDENCIES:
            for kind in ('missing', 'changed', 'late'):
                counts = {}
                def take(path):
                    relative = path.relative_to(ROOT).as_posix()
                    counts[relative] = counts.get(relative, 0) + 1
                    raw = path.read_bytes()
                    if relative == name:
                        if kind == 'missing':
                            raise FileNotFoundError(str(path))
                        if kind == 'changed' or counts[relative] > 1:
                            return raw + b'\n'
                    return raw
                with self.subTest(path=name, kind=kind), self.assertRaises((ValueError, OSError)):
                    history.native_bridge_predecessor(ROOT, current, take=take)

    def test_terminal_guard_refuses_same_bytes_replacements_modes_and_links(self):
        for name in self.DEPENDENCIES:
            for kind in ('mode', 'replacement', 'hardlink', 'symlink'):
                with self.subTest(path=name, kind=kind), self.physical_copy() as root:
                    current = (root / history.NATIVE_SOURCE).read_bytes()
                    _, captured = history.native_bridge_predecessor(root, current)
                    path = root / name
                    if kind == 'mode':
                        path.chmod(0o600)
                    else:
                        sibling = path.with_name(path.name + '.owned-copy')
                        if kind == 'hardlink':
                            os.link(path, sibling)
                        else:
                            sibling.write_bytes(path.read_bytes())
                            sibling.chmod(0o644)
                            if kind == 'replacement':
                                sibling.replace(path)
                            else:
                                path.unlink()
                                path.symlink_to(sibling.name)
                    with self.assertRaises((ValueError, OSError)):
                        captured.verify()

    def test_initial_source_and_helper_links_are_not_admitted(self):
        for name in self.DEPENDENCIES:
            for kind in ('hardlink', 'symlink'):
                with self.subTest(path=name, kind=kind), self.physical_copy() as root:
                    current = (root / history.NATIVE_SOURCE).read_bytes()
                    path = root / name
                    sibling = path.with_name(path.name + '.owned-copy')
                    if kind == 'hardlink':
                        os.link(path, sibling)
                    else:
                        path.rename(sibling)
                        path.symlink_to(sibling.name)
                    with self.assertRaises((ValueError, OSError)):
                        history.native_bridge_predecessor(root, current)

    def test_discovery_custody_rechecks_same_bytes_bridge_identity_and_modes(self):
        from tools.hia_cli_discovery_source_history import SourceHistory
        original = SourceHistory(ROOT)
        self.addCleanup(original.close)
        for kind in ('mode', 'replacement'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory(
                    prefix='hia-cli-native-discovery-terminal-') as temporary:
                root = Path(temporary)
                for name, (raw, mode) in original._rows.items():
                    target = root / name
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(raw)
                    target.chmod(mode)
                held = SourceHistory(root)
                path = root / history.NATIVE_SOURCE
                current = path.read_bytes()
                self.assertNotEqual(held.prior(history.NATIVE_SOURCE), current)
                if kind == 'mode':
                    path.chmod(path.stat().st_mode ^ 0o100)
                else:
                    replacement = path.with_name(path.name + '.replacement')
                    replacement.write_bytes(current)
                    replacement.chmod(path.stat().st_mode & 0o7777)
                    replacement.replace(path)
                with self.assertRaises(ValueError):
                    held.verify()
                with self.assertRaises(ValueError):
                    held.close()

    def test_current_argument_cannot_substitute_for_the_physical_old_bridge(self):
        with self.physical_copy(profiles=True) as root:
            path = root / history.NATIVE_SOURCE
            current = path.read_bytes()
            prior, captured = history.native_bridge_predecessor(root, current)
            captured.verify()
            path.write_bytes(prior)
            with self.assertRaises(ValueError):
                history.native_bridge_predecessor(root, current)


if __name__ == '__main__':
    unittest.main()
