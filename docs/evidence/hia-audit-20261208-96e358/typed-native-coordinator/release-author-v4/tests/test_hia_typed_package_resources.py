"""The host package must carry declared native source custody bytes as data."""
from pathlib import Path
import ast
import shutil
import tempfile
import unittest

from setuptools import Distribution
from setuptools.command.build_py import build_py


ROOT = Path(__file__).resolve().parents[1]
RESOURCE_SYMBOLS = (
    'DISCOVERY_FILES', 'NATIVE_SOURCE_FILES', 'SOURCE_BUILD_FILES',
    'COMPILER_BUILD_FILES', 'PUBLICATION_BUILD_FILES', 'BACKEND_BUILD_FILES',
    'EMITTER_BUILD_FILES', 'BYTE_WRAPPER_BUILD_FILES', 'MACHINE_OBJECT_BUILD_FILES',
    'EXECUTION_OBSERVATION_BUILD_FILES', 'CONTINUATION_BUILD_FILES',
)


def package_build_definitions(root):
    # Read the actual build hook without executing setup(), extension discovery,
    # or any product module. The real setuptools build_py still owns the build.
    tree = ast.parse((ROOT / 'setup.py').read_text())
    functions = {'agent_resources', 'executable_capture_resources',
                 'nominal_program_resources', 'typed_program_resources'}
    constants = {'VM_INTEGER_DIVREM_RESOURCES', 'VM_INTEGER_ARITHMETIC_RESOURCES',
                 'VM_INTEGER_SCALAR_RESOURCES', 'NOMINAL_BYTE_BOUNDARY_RESOURCES'}
    body = [node for node in tree.body if
            (isinstance(node, ast.FunctionDef) and node.name in functions)
            or (isinstance(node, ast.ClassDef) and node.name == 'AgentResourceBuild')
            or (isinstance(node, ast.Assign) and any(isinstance(target, ast.Name)
                and target.id in constants for target in node.targets))]
    namespace = {'ROOT': root, 'Path': Path, 'ast': ast, 'shutil': shutil, 'build_py': build_py}
    exec(compile(ast.Module(body=body, type_ignores=[]), str(ROOT / 'setup.py'), 'exec'), namespace)
    return namespace


class TypedPackageResourceTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='hia-typed-package-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        (self.root / 'hepta').mkdir()
        self.contract = {symbol: () for symbol in RESOURCE_SYMBOLS}
        self.contract['DISCOVERY_FILES'] = ('guide-v6.md', 'examples-v6.json')
        self.contract['NATIVE_SOURCE_FILES'] = ('examples/shared.hepta',)
        self.contract['TYPED_PROGRAM_BUILD_FILES'] = (
            'examples/shared.hepta', 'docs/authority.json', 'tools/adapter.S',
        )
        self.write_contract()
        for module, member in [('hia_executable_capture.py', 'examples/capture.hepta'),
                               ('hia_nominal_program_native.py', 'examples/nominal.hepta')]:
            (self.root / 'hepta' / module).write_text(
                'PACKAGE_RESOURCES = ' + repr((member,)) + '\nraise AssertionError("product imported")\n')
        self.definitions = package_build_definitions(self.root)

    def write_contract(self):
        (self.root / 'hepta/hia_agent_contract.py').write_text(
            ''.join(name + ' = ' + repr(value) + '\n' for name, value in self.contract.items())
            + 'raise AssertionError("contract imported")\n')

    def resource_bytes(self):
        definitions = self.definitions
        names = definitions['agent_resources']()
        existing = names + definitions['executable_capture_resources'](names)
        existing += definitions['nominal_program_resources'](names)
        for symbol in ('VM_INTEGER_DIVREM_RESOURCES', 'VM_INTEGER_ARITHMETIC_RESOURCES',
                       'VM_INTEGER_SCALAR_RESOURCES', 'NOMINAL_BYTE_BOUNDARY_RESOURCES'):
            existing += definitions[symbol]
        # Expected inclusion follows the declared union, independently of the new helper.
        return {name: b'\0\xffsource bytes: ' + name.encode() + b'\n'
                for name in set(existing) | set(self.contract['TYPED_PROGRAM_BUILD_FILES'])}

    def build(self):
        distribution = Distribution({'name': 'hia-resource-control', 'packages': []})
        distribution.script_name = 'setup.py'
        command = self.definitions['AgentResourceBuild'](distribution)
        command.build_lib = str(self.root / 'installed')
        command.ensure_finalized()
        command.run()
        return command

    def test_actual_build_copies_complete_declared_union_once_and_preserves_bytes(self):
        expected = self.resource_bytes()
        for name, raw in expected.items():
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        command = self.build()
        outputs = [Path(path) for path in command.get_outputs(include_bytecode=False)]
        prefix = self.root / 'installed/hepta/_data'
        self.assertEqual(len(outputs), len(set(outputs)))
        self.assertEqual({path.relative_to(prefix).as_posix() for path in outputs}, set(expected))
        for name, raw in expected.items():
            self.assertEqual((prefix / name).read_bytes(), raw)

    def test_missing_new_native_source_is_not_accepted(self):
        for name, raw in self.resource_bytes().items():
            if name == 'tools/adapter.S':
                continue
            path = self.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
        with self.assertRaisesRegex(ValueError, 'missing Agent package resource: tools/adapter.S'):
            self.build()

    def test_shared_sources_keep_old_position_and_are_not_duplicated(self):
        self.assertEqual(self.definitions['typed_program_resources'](('examples/shared.hepta',)),
                         ('docs/authority.json', 'tools/adapter.S'))

    def test_noncanonical_duplicate_or_nonliteral_declarations_are_rejected(self):
        for value in [('a', 'a'), ('../source',), ('/source',), ('a//b',), ('./source',),
                      ('a/./b',), ('a/../b',), ('a', 3), ['a']]:
            with self.subTest(value=value):
                self.contract['TYPED_PROGRAM_BUILD_FILES'] = value
                self.write_contract()
                with self.assertRaises(ValueError):
                    self.definitions['typed_program_resources'](())
        path = self.root / 'hepta/hia_agent_contract.py'
        path.write_text('TYPED_PROGRAM_BUILD_FILES = compute_paths()\n')
        with self.assertRaises(ValueError):
            self.definitions['typed_program_resources'](())
        path.write_text('TYPED_PROGRAM_BUILD_FILES = ()\nTYPED_PROGRAM_BUILD_FILES = ()\n')
        with self.assertRaises(ValueError):
            self.definitions['typed_program_resources'](())


if __name__ == '__main__':
    unittest.main()
