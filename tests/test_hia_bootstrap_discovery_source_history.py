"""Current source custody without replacing the original Bootstrap evidence."""
from __future__ import annotations
import ast
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
from pathlib import Path
import stat
from tempfile import TemporaryDirectory
import unittest

from tools import hia_bootstrap_discovery_source_history as history
from tools import hia_bootstrap_source_history as fixed

ROOT = Path(__file__).resolve().parents[1]


class BootstrapDiscoverySourceHistoryTests(unittest.TestCase):
    def stage(self):
        _, _, saved = history.capture(ROOT)
        temporary = TemporaryDirectory(prefix='hia-bootstrap-discovery-source-')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name).resolve()
        for name, raw in saved.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(stat.S_IMODE((ROOT / name).stat().st_mode))
        history.unchanged(ROOT, saved)
        return root

    def test_complete_current_capture_retains_fixed_reader_and_original_methods(self):
        from tests.test_hia_bootstrap_current_service_history import prior_files
        from tests import hia_service_bootstrap_support as support
        from tools import generate_hia_bootstrap_discovery_history_v2 as generator
        old, proof, saved = history.capture(ROOT)
        self.assertEqual(sha256((ROOT / fixed.HELPER).read_bytes()).hexdigest(),
                         history.FIXED_READER_SHA256)
        self.assertEqual(fixed.CURRENT_SERVICE['sha256'],
                         '7351b80e8f8d46c6cf1988a56b5eb0d2acb5c31727e3d5e63bf5b6355d1e4525')
        self.assertEqual(history.identity(old), history.HISTORICAL)
        self.assertEqual(history.identity(saved[history.SOURCE]), history.CURRENT_SERVICE)
        self.assertEqual(history.identity(history.current_service_predecessor(saved)), history.LIVE_CURRENT)
        self.assertEqual(history.graph_bindings(saved[history.SOURCE], old)['import_port_count'], 40)
        self.assertEqual(proof['source_successor']['fixed_reader']['path'], fixed.HELPER)
        self.assertTrue(proof['source_successor']['complete_fixed_prior_group_admitted'])
        self.assertTrue(proof['source_successor']['complete_inverse_verified'])
        self.assertTrue(proof['source_successor']['complete_forward_replay_verified'])
        self.assertFalse(proof['source_successor']['current_semantics_qualified'])
        self.assertFalse(proof['source_successor']['whole_native_stack_qualified'])
        self.assertGreater(len(saved), 500)
        declared = support.source_snapshot()
        for name, raw in saved.items():
            self.assertEqual(raw, (ROOT / name).read_bytes())
            self.assertEqual(declared[name], {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()})
        previous = prior_files()
        test_name = 'tests/test_hia_bootstrap_source_history.py'
        def methods(raw):
            tree = ast.parse(raw)
            cls = next(n for n in tree.body if isinstance(n, ast.ClassDef)
                       and n.name == 'BootstrapSourceHistoryTests')
            return {n.name: ast.dump(n, include_attributes=False) for n in cls.body
                    if isinstance(n, ast.FunctionDef) and n.name.startswith('test_')}
        self.assertEqual(len(methods(previous[test_name])), 13)
        self.assertEqual(methods(previous[test_name]), methods((ROOT / test_name).read_bytes()))
        relation = json.loads((ROOT / history.RELATION).read_bytes())
        with TemporaryDirectory() as directory:
            prior_root = Path(directory)
            for name, row in relation['entries'].items():
                path = prior_root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(fixed._record(saved[name], row['record']))
            self.assertEqual(generator.document(prior_root), relation)
        history.unchanged(ROOT, saved)

    def test_missing_changed_and_symlinked_inputs_cannot_use_ambient_files(self):
        root = self.stage()
        names = (history.SELF, history.RELATION, history.HELPER, history.SOURCE,
                 history.ADAPTER, history.BEHAVIOR_READER, history.BEHAVIOR_FIXTURE,
                 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json')
        for name in names:
            path = root / name
            raw, mode = path.read_bytes(), stat.S_IMODE(path.stat().st_mode)
            try:
                path.unlink()
                with self.subTest(path=name, mutation='missing'), self.assertRaises((ValueError, FileNotFoundError)):
                    history.capture(root)
                path.symlink_to(ROOT / name)
                with self.subTest(path=name, mutation='same-bytes-symlink'), self.assertRaises(ValueError):
                    history.capture(root)
                path.unlink()
                path.write_bytes(raw + b'\n# unrelated current source drift\n')
                path.chmod(mode)
                with self.subTest(path=name, mutation='comment'), self.assertRaises(ValueError):
                    history.capture(root)
            finally:
                if path.is_symlink():
                    path.unlink()
                path.write_bytes(raw)
                path.chmod(mode)
        history.capture(root)

    def test_terminal_bytes_modes_and_cached_callbacks_cannot_rebind_sources(self):
        root = self.stage()
        _, _, saved = history.capture(root)
        for name in (history.SOURCE, history.ADAPTER, history.SELF, history.RELATION,
                     history.HELPER, 'hepta/hia_agent_discovery_native.py'):
            path = root / name
            raw, mode = path.read_bytes(), stat.S_IMODE(path.stat().st_mode)
            try:
                path.write_bytes(raw + b'\n')
                with self.subTest(path=name, mutation='bytes'), self.assertRaises(ValueError):
                    history.unchanged(root, saved)
                with self.subTest(path=name, mutation='cached'), self.assertRaises(ValueError):
                    history.unchanged(root, saved, take=lambda p: saved[p.relative_to(root).as_posix()])
                path.write_bytes(raw)
                path.chmod(mode ^ 0o100)
                with self.subTest(path=name, mutation='mode'), self.assertRaises(ValueError):
                    history.unchanged(root, saved)
            finally:
                path.write_bytes(raw)
                path.chmod(mode)
        history.unchanged(root, saved)

    def test_last_callback_cannot_mutate_an_already_checked_physical_member(self):
        root = self.stage()
        _, _, saved = history.capture(root)
        target = root / history.SOURCE
        raw = target.read_bytes()
        final = root / list(saved)[-1]
        triggered = False
        def take(path):
            nonlocal triggered
            value = path.read_bytes()
            if path == final:
                triggered = True
                target.write_bytes(raw + b'\n')
            return value
        try:
            with self.assertRaises(ValueError):
                history.unchanged(root, saved, take=take)
            self.assertTrue(triggered)
        finally:
            target.write_bytes(raw)
        history.unchanged(root, saved)

    def test_executed_reader_and_concrete_capture_are_bound_to_the_selected_root(self):
        root = self.stage()
        path = root / history.SELF
        spec = importlib.util.spec_from_file_location('bootstrap_discovery_reader_control', path)
        module = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(module)
        raw = path.read_bytes()
        path.write_bytes(raw + b'\n# after import\n')
        try:
            with self.assertRaisesRegex(ValueError, 'after import'):
                module.capture(root)
        finally:
            path.write_bytes(raw)
        _, _, saved = module.capture(root)
        with self.assertRaises(ValueError):
            module.unchanged(root, dict(saved))
        with self.assertRaises(ValueError):
            module.unchanged(ROOT, saved)
        for name in (module.SELF, module.HELPER, module.SOURCE, module.RELATION):
            raw = saved.pop(name)
            try:
                with self.subTest(path=name), self.assertRaises((ValueError, KeyError)):
                    module.unchanged(root, saved)
            finally:
                saved[name] = raw
        module.unchanged(root, saved)

    def test_last_callback_cannot_coordinate_physical_and_capture_metadata_changes(self):
        root = self.stage()
        _, _, saved = history.capture(root)
        name = history.SOURCE
        target, final = root / name, root / list(saved)[-1]
        raw, mode = saved.rows[name]
        triggered = False
        def take(path):
            nonlocal triggered
            value = path.read_bytes()
            if path == final:
                triggered = True
                changed = raw + b'\n# coordinated physical and expected-row replacement\n'
                target.write_bytes(changed)
                saved.rows[name] = (changed, mode)
            return value
        try:
            with self.assertRaises(ValueError):
                history.unchanged(root, saved, take=take)
            self.assertTrue(triggered)
        finally:
            target.write_bytes(raw)
            saved.rows[name] = (raw, mode)
        history.unchanged(root, saved)

    def test_current_endpoints_reject_coordinated_physical_and_all_metadata_relabeling(self):
        root = self.stage()
        _, _, saved = history.capture(root)
        for name in (history.SOURCE, history.ADAPTER, history.PREPARATION):
            path = root / name
            raw, mode = saved.rows[name]
            changed = raw + b'\n# coordinated current-endpoint relabeling\n'
            try:
                path.write_bytes(changed)
                saved[name] = saved.initial[name] = changed
                saved.rows[name] = (changed, mode)
                with self.subTest(path=name), self.assertRaises(ValueError):
                    history.unchanged(root, saved)
            finally:
                path.write_bytes(raw)
                saved[name] = saved.initial[name] = raw
                saved.rows[name] = (raw, mode)
            history.unchanged(root, saved)

    def test_exact_inverse_and_forward_splices_reject_changed_records(self):
        relation = json.loads((ROOT / history.RELATION).read_bytes())
        for name, row in relation['entries'].items():
            raw = (ROOT / name).read_bytes()
            self.assertEqual(history.identity(fixed._record(raw, row['record'])), row['prior'])
            for mutation in ('old-sha', 'new-sha', 'coordinate', 'removed-hunk'):
                record = deepcopy(row['record'])
                if mutation == 'old-sha':
                    record['old_sha256'] = '0' * 64
                elif mutation == 'new-sha':
                    record['new_sha256'] = '0' * 64
                elif mutation == 'coordinate':
                    record['hunks'][0]['new_offset'] += 1
                else:
                    record['hunks'].pop()
                with self.subTest(path=name, mutation=mutation), self.assertRaises(ValueError):
                    fixed._record(raw, record)


class BootstrapFixedControlViewTests(unittest.TestCase):
    def stage(self):
        from tests import hia_bootstrap_fixed_controls as controls
        rows = controls._physical_rows(ROOT)
        temporary = TemporaryDirectory(prefix='hia-bootstrap-fixed-actual-')
        self.addCleanup(temporary.cleanup)
        root = Path(temporary.name).resolve()
        for name, (raw, mode) in rows.items():
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(mode)
        controls._verify(ROOT, rows)
        return root

    def test_authenticated_fixed_view_keeps_current_files_and_original_pins_distinct(self):
        from tests.hia_bootstrap_fixed_controls import fixed_source_view
        before = {name: (ROOT / name).read_bytes() for name in (history.SOURCE, history.ADAPTER)}
        with fixed_source_view(ROOT) as stage:
            self.assertNotEqual(stage, ROOT)
            self.assertEqual(fixed.identity((stage / history.SOURCE).read_bytes()), fixed.CURRENT_SERVICE)
            self.assertEqual(fixed.identity((stage / history.ADAPTER).read_bytes()), history.PRIOR_ADAPTER)
            self.assertEqual({name: (ROOT / name).read_bytes() for name in before}, before)
            _, proof, saved = fixed.capture(stage)
            self.assertFalse(proof['current_source_preparation']['current_semantics_qualified'])
            self.assertFalse(proof['current_source_preparation']['whole_native_stack_qualified'])
            fixed.unchanged(stage, saved)
        self.assertFalse(stage.exists())
        self.assertEqual({name: (ROOT / name).read_bytes() for name in before}, before)

    def test_fixed_view_late_bytes_modes_links_and_extra_files_are_rejected(self):
        from tests.hia_bootstrap_fixed_controls import fixed_source_view
        for action in ('bytes', 'mode', 'symlink', 'extra'):
            with self.subTest(action=action), self.assertRaises(ValueError):
                with fixed_source_view(ROOT) as stage:
                    path = stage / history.SOURCE
                    if action == 'bytes':
                        path.write_bytes(path.read_bytes() + b'\n# unapproved projected bytes\n')
                    elif action == 'mode':
                        path.chmod(stat.S_IMODE(path.stat().st_mode) ^ 0o100)
                    elif action == 'symlink':
                        path.unlink()
                        path.symlink_to(ROOT / history.SOURCE)
                    else:
                        (stage / 'unlisted.py').write_bytes(b'# extra member\n')
            self.assertFalse(stage.exists())

    def test_current_files_cannot_change_while_the_fixed_view_runs(self):
        from tests.hia_bootstrap_fixed_controls import fixed_source_view
        root = self.stage()
        path = root / history.SOURCE
        raw, mode = path.read_bytes(), stat.S_IMODE(path.stat().st_mode)
        for action in ('bytes', 'mode', 'missing', 'symlink'):
            try:
                with self.subTest(action=action), self.assertRaises((ValueError, FileNotFoundError)):
                    with fixed_source_view(root) as stage:
                        if action == 'bytes':
                            path.write_bytes(raw + b'\n# late current-file change\n')
                        elif action == 'mode':
                            path.chmod(mode ^ 0o100)
                        else:
                            path.unlink()
                            if action == 'symlink':
                                path.symlink_to(ROOT / history.SOURCE)
                self.assertFalse(stage.exists())
            finally:
                if path.is_symlink():
                    path.unlink()
                path.write_bytes(raw)
                path.chmod(mode)
        with fixed_source_view(root):
            pass


if __name__ == '__main__':
    unittest.main()
