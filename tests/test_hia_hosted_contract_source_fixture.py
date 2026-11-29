"""Physical source fixture controls with explicit small constructor test doubles.

The original SelfhostContractTests separately exercise the actual complete
current hosted constructor and release validator.  These small domains test
capture, source-tree isolation, late changes and cleanup, never native code.
"""
from hashlib import sha256
import importlib
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from tests import hia_hosted_contract_source_fixture as fixture
from tools.hia_selfhost_contract import CONTRACT_PATH
from tools.hia_release_contract import HOSTED_SEED


class HostedContractSourceFixtureTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix='hia-hosted-fixture-controls-')
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name)
        self.source = self.directory / 'physical'
        self.source.mkdir()
        self.files = (
            'hepta/__init__.py', 'hepta/fixture_input.py', 'tools/__init__.py',
            'tools/build_hia_fixture.py', 'tools/replay_hia_selfhost_cold.py',
            'tests/__init__.py', 'tests/test_hia_selfhost_contract.py',
            'tests/hia_hosted_contract_source_fixture.py')
        for name in self.files:
            path = self.source / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(b'' if name.endswith('__init__.py') else
                             ('# never executed: ' + name + '\n').encode())
            path.chmod(0o644)
        self.contract = self.source / CONTRACT_PATH
        self.contract.parent.mkdir(parents=True, exist_ok=True)
        self.contract.write_text(json.dumps(self.construct(self.source)))
        self.contract.chmod(0o644)
        self.stack = []
        for target, replacement in (
                ('tools.hia_selfhost_contract.support_contract', self.construct),
                ('tools.hia_release_contract.validate_release_contract', self.validate)):
            context = patch(target, side_effect=replacement)
            context.start()
            self.addCleanup(context.stop)

    def construct(self, root):
        root = Path(root)
        names = set(self.files)
        names.update(p.relative_to(root).as_posix() for p in (root / 'hepta').glob('*.py'))
        return {'scope': 'hosted-fixture-constructor-precondition-double',
                'source_identity': {'roles': {'seed_entry': HOSTED_SEED},
                                    'files': {name: sha256((root / name).read_bytes()).hexdigest()
                                              for name in sorted(names)}}}

    def validate(self, root):
        root = Path(root)
        value = json.loads((root / CONTRACT_PATH).read_bytes())
        if value != self.construct(root):
            raise ValueError('fixture model source closure differs')
        return value

    def test_complete_current_files_are_copied_with_modes_and_source_contract_untouched(self):
        before = {name: fixture._read(self.source, name) for name in (*self.files, CONTRACT_PATH)}
        with fixture.hosted_contract_source(self.source) as view:
            self.assertNotEqual(view, self.source)
            self.assertEqual(self.validate(view), self.validate(self.source))
            for name in self.files:
                self.assertEqual(fixture._read(view, name), before[name])
                self.assertNotEqual((view / name).stat().st_ino, (self.source / name).stat().st_ino)
        self.assertEqual({name: fixture._read(self.source, name)
                          for name in before}, before)

    def test_current_bytes_mode_contract_and_new_sources_are_rejected_at_exit(self):
        source = self.source / 'hepta/fixture_input.py'
        original, contract = source.read_bytes(), self.contract.read_bytes()
        added_python = self.source / 'hepta/late_input.py'
        added_builder = self.source / 'tools/build_hia_late.py'
        for change in ('bytes', 'mode', 'contract', 'python-inventory', 'builder-inventory'):
            try:
                with self.subTest(change=change), self.assertRaises((ValueError, OSError)):
                    with fixture.hosted_contract_source(self.source):
                        if change == 'bytes':
                            source.write_bytes(original + b'# late\n')
                        elif change == 'mode':
                            source.chmod(0o600)
                        elif change == 'contract':
                            self.contract.write_bytes(contract + b'\n')
                        elif change == 'python-inventory':
                            added_python.write_bytes(b'# unknown input\n')
                        else:
                            added_builder.write_bytes(b'# unknown builder\n')
            finally:
                source.write_bytes(original)
                source.chmod(0o644)
                self.contract.write_bytes(contract)
                added_python.unlink(missing_ok=True)
                added_builder.unlink(missing_ok=True)

    def test_copied_bytes_mode_link_and_contract_do_not_replace_physical_custody(self):
        for change in ('bytes', 'mode', 'link', 'contract'):
            with self.subTest(change=change), self.assertRaises((ValueError, OSError)):
                with fixture.hosted_contract_source(self.source) as view:
                    path = view / 'hepta/fixture_input.py'
                    if change == 'bytes':
                        path.write_bytes(path.read_bytes() + b'# late\n')
                    elif change == 'mode':
                        path.chmod(0o600)
                    elif change == 'link':
                        path.unlink()
                        path.symlink_to(self.source / 'hepta/fixture_input.py')
                    else:
                        contract = view / CONTRACT_PATH
                        contract.write_bytes(contract.read_bytes() + b'\n')

    def test_unknown_roles_missing_sources_and_aliases_refuse_before_yield(self):
        original = self.contract.read_bytes()
        changed = json.loads(original)
        changed['source_identity']['roles'] = {'seed_entry': 'unreviewed-owner'}
        self.contract.write_text(json.dumps(changed))
        with self.assertRaises(ValueError):
            with fixture.hosted_contract_source(self.source):
                self.fail('unreviewed source domain yielded a fixture')
        self.contract.write_bytes(original)
        path = self.source / 'tests/hia_hosted_contract_source_fixture.py'
        raw = path.read_bytes()
        path.unlink()
        with self.assertRaises((ValueError, OSError)):
            with fixture.hosted_contract_source(self.source):
                self.fail('missing declared input yielded a fixture')
        path.write_bytes(raw)
        alias = self.directory / 'redirected'
        alias.symlink_to(self.source, target_is_directory=True)
        with self.assertRaisesRegex(ValueError, 'root is redirected'):
            with fixture.hosted_contract_source(alias):
                self.fail('redirected root yielded a fixture')
        hardlink = self.directory / 'hardlink'
        hardlink.hardlink_to(path)
        with self.assertRaisesRegex(ValueError, 'private regular file'):
            with fixture.hosted_contract_source(self.source):
                self.fail('aliased physical input yielded a fixture')

    def test_last_constructor_callback_cannot_hide_earlier_physical_source_drift(self):
        armed = False
        path = self.source / 'hepta/fixture_input.py'
        original = path.read_bytes()

        def late(root):
            value = self.construct(root)
            if armed and Path(root) != self.source:
                path.write_bytes(original + b'# changed after source calculation\n')
            return value

        with patch('tools.hia_selfhost_contract.support_contract', side_effect=late):
            with self.assertRaisesRegex(ValueError, 'current or copied source changed'):
                with fixture.hosted_contract_source(self.source):
                    armed = True

    def test_actual_private_imports_restore_all_original_modules_even_after_refusal(self):
        path = self.source / 'tools/build_hia_fixture.py'
        path.write_text("MARKER = 'executed physical fixture source'\n")
        before = {name: value for name, value in sys.modules.items() if fixture._project_module(name)}
        parent = before['tools']
        parent_attributes = dict(vars(parent))
        path_object, old_path = sys.path, tuple(sys.path)
        for change in ('none', 'exception', 'module-root', 'import-path', 'parent-binding'):
            expected = RuntimeError if change == 'exception' else ValueError
            try:
                with fixture._project_imports(self.source):
                    module = importlib.import_module('tools.build_hia_fixture')
                    self.assertEqual(Path(module.__file__).resolve(), path.resolve())
                    self.assertEqual(module.MARKER, 'executed physical fixture source')
                    self.assertNotIn(module, before.values())
                    if change == 'exception':
                        raise RuntimeError('original class failed')
                    if change == 'module-root':
                        module.__file__ = __file__
                    if change == 'import-path':
                        sys.path.append(str(self.directory / 'unreviewed'))
                    if change == 'parent-binding':
                        parent.unreviewed_fixture_child = module
            except expected:
                self.assertNotEqual(change, 'none')
            else:
                self.assertEqual(change, 'none')
            self.assertEqual({name: value for name, value in sys.modules.items()
                              if fixture._project_module(name)}, before)
            self.assertIs(sys.path, path_object)
            self.assertEqual(tuple(sys.path), old_path)
            self.assertEqual(set(vars(parent)), set(parent_attributes))
            for key, value in parent_attributes.items():
                self.assertIs(vars(parent)[key], value)

    def test_real_namespace_package_has_only_the_captured_private_search_root(self):
        (self.source / 'tools/__init__.py').unlink()
        path = self.source / 'tools/build_hia_fixture.py'
        path.write_text("MARKER = 'actual namespace source'\n")
        original = sys.modules['tools']
        with fixture._project_imports(self.source):
            module = importlib.import_module('tools.build_hia_fixture')
            namespace = sys.modules['tools']
            self.assertIsNone(namespace.__file__)
            self.assertEqual(tuple(namespace.__path__), (str(self.source / 'tools'),))
            self.assertEqual(Path(module.__file__).resolve(), path.resolve())
            self.assertEqual(module.MARKER, 'actual namespace source')
            sys.path.insert(0, str(self.source))
            self.assertTrue(all(path == str(self.source / 'tools')
                                for path in namespace.__path__))
        self.assertIs(sys.modules['tools'], original)
        with self.assertRaisesRegex(ValueError, 'namespace includes another project root'):
            with fixture._project_imports(self.source):
                importlib.import_module('tools.build_hia_fixture')
                sys.modules['tools'].__path__ = [str(self.source / 'tools'),
                                                str(self.directory / 'foreign-tools')]
        self.assertIs(sys.modules['tools'], original)

    def test_invalid_import_path_is_rejected_before_original_module_mutation(self):
        before = {name: value for name, value in sys.modules.items()
                  if fixture._project_module(name)}
        path_object, old_path = sys.path, tuple(sys.path)
        for invalid in ('non-string', 'non-list'):
            try:
                if invalid == 'non-string':
                    sys.path.append(object())
                else:
                    sys.path = tuple(old_path)
                supplied, supplied_contents = sys.path, tuple(sys.path)
                with self.assertRaisesRegex(ValueError, 'only source strings'):
                    with fixture._project_imports(self.source):
                        self.fail('invalid import input reached the class')
                self.assertEqual({name: value for name, value in sys.modules.items()
                                  if fixture._project_module(name)}, before)
                self.assertIs(sys.path, supplied)
                self.assertEqual(tuple(sys.path), supplied_contents)
            finally:
                sys.path = path_object
                path_object[:] = old_path


if __name__ == '__main__':
    unittest.main()
