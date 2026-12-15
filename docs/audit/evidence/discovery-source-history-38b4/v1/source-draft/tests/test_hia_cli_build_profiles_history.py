"""Current discovery generation and strict complete historical-input controls."""
from contextlib import contextmanager
from hashlib import sha256
import ast
import copy
import json
from pathlib import Path
import tempfile
import unittest
from tools import hia_cli_build_profiles_history as current
from tools import hia_cli_discovery_source_history as retained

ROOT = Path(__file__).resolve().parents[1]


class BuildProfilesHistoryTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.original = current.BuildProfilesSourceHistory(ROOT)
        cls.inputs = dict(cls.original._rows)

    @classmethod
    def tearDownClass(cls):
        cls.original.close()

    @contextmanager
    def copy_root(self):
        with tempfile.TemporaryDirectory(prefix='hia-build-profiles-history-') as directory:
            root = Path(directory)
            for name, (raw, mode) in self.inputs.items():
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(raw)
                path.chmod(mode)
            yield root

    def test_current_generation_matches_public_capabilities_and_hia(self):
        from hepta import cli
        from tools import generate_hia_cli_discovery_json as generator
        history = self.original
        self.assertEqual(history.current_capabilities(), cli.agent_capabilities())
        raw, report = generator.generation()
        self.assertEqual(raw, (ROOT / 'examples/hia_bootstrap/cli_discovery_json.hepta').read_bytes())
        self.assertEqual({k: report[k] for k in history.fixture['current_generation']}, history.fixture['current_generation'])
        self.assertEqual(report['sources'], history.fixture['generation_sources'])
        self.assertEqual(len(report['sources']), 19)
        self.assertEqual(generator.identities(standalone=True), history.fixture['standalone_generation_sources'])
        self.assertEqual(history.current_capabilities()['implementation'], 'python_host_bridge')
        self.assertEqual(history.fixture['standalone_capabilities']['implementation'], 'hia_native')
        self.assertEqual(generator.standalone_capabilities_source(),
                         (ROOT / 'examples/hia_bootstrap/core_cli/capabilities.hepta').read_bytes())
        history.verify()

    def test_final_author_preserves_actual_legacy_v8_and_v9_outputs(self):
        from tools import generate_hia_cli_discovery_json as generator
        from tools import hia_cli_discovery_compat as compat
        expected = {8: (257672, '8e14590337e501c2315befe8dea1df9f6e7b02dbda28ca82d54b2f20959ed543'),
                    9: (267154, '63a49512dd1fbb328feac7e301f43b34f6483f85028f0255d4c688116fafc114')}
        for version, (size, digest) in expected.items():
            with self.subTest(version=version):
                raw, report = generator.generation(capabilities=compat.fixture()['legacy_capabilities'], schema_version=version)
                self.assertEqual((len(raw), sha256(raw).hexdigest()), (size, digest))
                self.assertEqual(len(report['sources']), 12)
                self.assertEqual(report['metadata_domain'], 'explicit_regression_input')
        self.original.verify()

    def test_complete_originals_author_intermediates_and_old_domain(self):
        history = self.original
        old = json.loads(history.captured[retained.FIXTURE])
        self.assertEqual(set(history._views), set(old['files']) | {current.DISTRIBUTION, current.NATIVE_BRIDGE})
        for name, row in old['files'].items():
            self.assertEqual(current.identity(history.prior(name))['git_blob'], row['old_git_blob'])
        self.assertEqual(current.identity(history.word_author_predecessor())['git_blob'], 'a4667e706f4b174fc01193f9fab5e5e902c0cd37')
        self.assertEqual(current.identity(history.portable_ast_predecessor())['git_blob'], '0ec62ada7eba6c1cc08dc03f3431bf85245e52f0')
        self.assertFalse(history.report()['cold_qualification_transferred'])
        self.assertFalse(history.report()['whole_native_delivery_qualified'])
        with self.assertRaises(ValueError):
            retained.SourceHistory(ROOT)

    def test_complete_control_and_test_ast_inverse(self):
        _control, control_proof = self.original.control_selection()
        selected, test_proof = self.original.test_selection()
        self.assertTrue(control_proof['complete_inverse_identical'])
        self.assertTrue(test_proof['complete_inverse_identical'])
        self.assertEqual(control_proof['fixture_statement_selections'], 1)
        self.assertEqual((test_proof['fixture_statement_selections'], test_proof['additional_native_source_guards']), (9, 2))
        original = ast.parse(self.original.captured[retained.TEST])
        functions = lambda tree: sorted(n.name for n in ast.walk(tree) if isinstance(n, (ast.FunctionDef, ast.AsyncFunctionDef)))
        self.assertEqual(functions(original), functions(selected))

    def test_changed_physical_generator_and_descriptor_are_rejected(self):
        for name in (retained.WORD_AUTHOR, 'hepta/hia_android_arm64_scalar.py'):
            with self.subTest(path=name), self.copy_root() as root:
                path = root / name
                path.write_bytes(path.read_bytes() + b'\n')
                with self.assertRaises(ValueError):
                    current.BuildProfilesSourceHistory(root)

    def test_callback_cannot_substitute_historical_bytes_for_physical_source(self):
        with self.copy_root() as root:
            def false_read(path):
                if path.relative_to(root).as_posix() == 'hepta/cli.py':
                    return self.original._views['hepta/cli.py']
                return path.read_bytes()
            with self.assertRaisesRegex(ValueError, 'callback differs from complete physical bytes'):
                current.BuildProfilesSourceHistory(root, take=false_read)

    def test_source_mode_drift_is_rejected_at_terminal_capture(self):
        with self.copy_root() as root:
            history = current.BuildProfilesSourceHistory(root)
            path = root / 'hepta/hia_core_api.py'
            mode = path.stat().st_mode & 0o7777
            path.chmod(mode ^ 0o100)
            with self.assertRaisesRegex(ValueError, 'bytes or mode changed'):
                history.verify()
            path.chmod(mode)
            history.close()

    def test_non_independent_source_files_are_rejected(self):
        for kind in ('symlink', 'hardlink'):
            with self.subTest(kind=kind), self.copy_root() as root:
                path, original = root / 'hepta/hia_core_api.py', root / 'copy-of-core-api.py'
                path.rename(original)
                if kind == 'symlink':
                    path.symlink_to(original)
                else:
                    path.hardlink_to(original)
                with self.assertRaises((ValueError, OSError)):
                    current.BuildProfilesSourceHistory(root)

    def test_changed_relation_fixture_is_rejected_before_domain_use(self):
        with self.copy_root() as root:
            path = root / current.FIXTURE
            value = json.loads(path.read_bytes())
            value['whole_native_delivery_qualified'] = True
            path.write_text(json.dumps(value))
            with self.assertRaisesRegex(ValueError, 'complete build-profile source fixture changed'):
                current.BuildProfilesSourceHistory(root)

    def test_captured_views_and_current_capabilities_cannot_drift(self):
        with self.copy_root() as root:
            history = current.BuildProfilesSourceHistory(root)
            saved = dict(history._views)
            history._views['hepta/cli.py'] += b'\n'
            with self.assertRaisesRegex(ValueError, 'historical view changed'):
                history.verify()
            history._views = saved
            capability = history.current_capabilities()
            capability['unexpected'] = True
            self.assertNotIn('unexpected', history.current_capabilities())
            saved_fixture = copy.deepcopy(history.fixture)
            history.fixture['current_generation']['source_bytes'] += 1
            with self.assertRaisesRegex(ValueError, 'historical view changed'):
                history.verify()
            history.fixture = saved_fixture
            history.close()


if __name__ == '__main__':
    unittest.main()
