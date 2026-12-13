"""Physical current CLI custody and exact, explicitly historical source inputs."""
from contextlib import contextmanager
from copy import deepcopy
import base64
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from tools import hia_cli_discovery_platform_history as history
from tools import hia_cli_discovery_compat as compat
from tools import generate_hia_cli_discovery_platform_history as author
from tools import generate_hia_cli_discovery_json as current_author

ROOT = Path(__file__).resolve().parents[1]


class PlatformCliHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.held = history.PlatformHistory(ROOT)

    def tearDown(self):
        self.held.verify()

    @contextmanager
    def physical_copy(self):
        with tempfile.TemporaryDirectory(prefix='hia-cli-platform-history-') as directory:
            root = Path(directory)
            for name, (raw, mode, _) in self.held._fixed_rows.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                path.chmod(mode)
            yield root

    def test_actual_base_commit_and_each_immutable_reader_remain_exact(self):
        for name in history.PATHS:
            with self.subTest(path=name):
                self.assertEqual(self.held.current[name], (ROOT / name).read_bytes())
                source = self.held.predecessor(name, domain='base')
                self.assertEqual(history.blob(source),
                                 history.git_inputs(self.held.fixture['git']['base'], history.BASE_COMMIT)[name])
        for name in history.IMMUTABLE:
            with self.subTest(immutable=name):
                self.assertEqual(history.blob((ROOT / name).read_bytes()),
                    history.git_inputs(self.held.fixture['git']['base'], history.BASE_COMMIT)[name])
        self.assertEqual(set(self.held.original), set(history.PATHS))
        self.assertTrue(all(value is False for value in self.held.report()['qualification'].values()))

    def test_fixture_regenerates_from_complete_retained_blobs(self):
        with tempfile.TemporaryDirectory(prefix='hia-cli-platform-author-input-') as directory:
            root = Path(directory)
            for name, raw in self.held.retained.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                path.chmod(0o644)
            self.assertEqual(author.generation(root, base=self.held.base, proofs=self.held.fixture['git']), (ROOT / history.FIXTURE).read_bytes())
            path = root / 'hepta/cli.py'
            path.write_bytes(path.read_bytes() + b'\n')
            with self.assertRaises(ValueError):
                author.generation(root, base=self.held.base, proofs=self.held.fixture['git'])

    def test_each_exact_inverse_and_forward_relation_refuses_changed_current_bytes(self):
        for name, rows in self.held.fixture['files'].items():
            for domain in ('base', 'retained'):
                with self.subTest(path=name, domain=domain):
                    row = rows['to_' + domain]
                    raw = self.held.current[name]
                    self.assertEqual(history.inverse(raw, row), self.held.predecessor(name, domain=domain))
                    for bad in (raw + b'\n', raw[:-1], bytearray(raw)):
                        with self.assertRaises(ValueError):
                            history.inverse(bad, row)
        for domain in ('', 'current', 'production'):
            with self.assertRaises(ValueError):
                self.held.predecessor(history.PATHS[0], domain=domain)

    def test_both_complete_historical_authors_regenerate_their_exact_hia_inputs(self):
        for domain in ('retained', 'original'):
            with self.subTest(domain=domain), tempfile.TemporaryDirectory(
                    prefix='hia-cli-platform-author-view-') as directory:
                root = Path(directory)
                selected = getattr(self.held, domain)
                for name in current_author.DEPENDENCIES:
                    path = root / name
                    path.parent.mkdir(parents=True, exist_ok=True)
                    path.write_bytes(selected.get(name, (ROOT / name).read_bytes()))
                name = history.previous.WORD_AUTHOR
                target = root / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_bytes(selected[name])
                namespace = {'__name__': 'tools._retained_platform_discovery_author',
                             '__package__': 'tools', '__file__': str(target)}
                exec(compile(target.read_bytes(), str(target), 'exec'), namespace)
                generated, report = namespace['generation']()
                self.assertEqual(generated, selected['examples/hia_bootstrap/cli_discovery_json.hepta'])
                expected = (history.previous.CURRENT_GENERATION if domain == 'retained'
                            else compat.CURRENT_DISCOVERY_GENERATION)
                self.assertEqual({key: report[key] for key in expected}, expected)
                if domain == 'retained':
                    self.assertEqual(namespace['standalone_capabilities_source'](),
                                     selected['examples/hia_bootstrap/core_cli/capabilities.hepta'])

    def test_all_physical_sources_refuse_changed_missing_and_partially_reverted_bytes(self):
        with self.physical_copy() as root:
            for name, (raw, mode, _) in self.held._fixed_rows.items():
                path = root / name
                for kind in ('changed', 'missing'):
                    with self.subTest(path=name, kind=kind):
                        if kind == 'changed':
                            path.write_bytes(raw + b'\n')
                        else:
                            path.unlink()
                        try:
                            with self.assertRaises((OSError, ValueError)):
                                history.PlatformHistory(root)
                        finally:
                            path.write_bytes(raw)
                            path.chmod(mode)
            for name, raw in self.held.retained.items():
                with self.subTest(partially_reverted=name):
                    path = root / name
                    current = path.read_bytes()
                    path.write_bytes(raw)
                    try:
                        with self.assertRaises(ValueError):
                            history.PlatformHistory(root)
                    finally:
                        path.write_bytes(current)

    def test_physical_links_modes_and_same_byte_replacement_are_refused(self):
        for kind in ('hardlink', 'symlink', 'mode', 'replacement'):
            with self.subTest(kind=kind), self.physical_copy() as root:
                held = history.PlatformHistory(root)
                path = root / 'hepta/cli.py'
                sibling = path.with_name('cli-owned-copy.py')
                if kind == 'hardlink':
                    os.link(path, sibling)
                elif kind == 'symlink':
                    path.rename(sibling)
                    path.symlink_to(sibling.name)
                elif kind == 'mode':
                    path.chmod(0o755)
                else:
                    sibling.write_bytes(path.read_bytes())
                    sibling.chmod(0o644)
                    sibling.replace(path)
                with self.assertRaises((OSError, ValueError)):
                    held.verify()
                if kind != 'replacement':
                    with self.assertRaises((OSError, ValueError)):
                        history.PlatformHistory(root)

    def test_callbacks_cannot_substitute_retained_bytes_or_drift_after_capture(self):
        with self.physical_copy() as root:
            selected = root / 'hepta/cli.py'
            def substitute(path):
                return self.held.retained['hepta/cli.py'] if path == selected else path.read_bytes()
            with self.assertRaises(ValueError):
                history.PlatformHistory(root, take=substitute)
            armed = [False]
            trigger = [None]
            def drift(path):
                raw = path.read_bytes()
                if armed[0] and path == trigger[0]:
                    replacement = selected.with_name('cli-current-copy.py')
                    replacement.write_bytes(selected.read_bytes())
                    replacement.chmod(0o644)
                    replacement.replace(selected)
                return raw
            held = history.PlatformHistory(root, take=drift)
            trigger[0] = root / next(reversed(held._fixed_rows))
            self.assertNotEqual(trigger[0], selected)
            armed[0] = True
            with self.assertRaises(ValueError):
                held.verify()

    def test_git_source_authority_is_portable_and_rejects_modified_objects(self):
        with mock.patch('subprocess.check_output', side_effect=AssertionError('runtime must not invoke Git')):
            held = history.PlatformHistory(ROOT)
            held.verify()
            for name in history.PATHS:
                self.assertEqual(held.predecessor(name, domain='base'), self.held.base[name])
        for domain, commit in (('base', history.BASE_COMMIT), ('product', history.PRODUCT_COMMIT)):
            original = self.held.fixture['git'][domain]
            changed = deepcopy(original)
            raw = base64.b64decode(changed['commit_base64']) + b'\n'
            changed['commit_base64'] = base64.b64encode(raw).decode()
            with self.subTest(domain=domain, part='commit'), self.assertRaises(ValueError):
                history.git_inputs(changed, commit)
            changed = deepcopy(original)
            first = next(iter(changed['trees']))
            changed['trees'][first]['sha256'] = '0' * 64
            with self.subTest(domain=domain, part='tree'), self.assertRaises(ValueError):
                history.git_inputs(changed, commit)
            changed = deepcopy(original)
            changed['trees']['0' * 40] = changed['trees'][first]
            with self.subTest(domain=domain, part='unused tree'), self.assertRaises(ValueError):
                history.git_inputs(changed, commit)

    def test_relation_and_projected_state_cannot_change_after_admission(self):
        with self.physical_copy() as root:
            for attribute in ('fixture', 'current', 'base', 'retained', 'original'):
                held = history.PlatformHistory(root)
                value = getattr(held, attribute)
                before = deepcopy(value)
                if attribute == 'fixture':
                    value['qualification']['native_execution_claimed'] = True
                else:
                    value[history.PATHS[0]] += b'\n'
                with self.subTest(attribute=attribute), self.assertRaises(ValueError):
                    held.verify()
                value.clear()
                value.update(before)
                held.verify()


if __name__ == '__main__':
    unittest.main()
