"""Installed source custody for the explicit typed product; no native qualification."""
import ast
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest

from hepta.hia_agent_contract import TYPED_PROGRAM_BUILD_FILES
from hepta.hia_typed_native_product import NATIVE_SOURCE_FILES
from hepta.hia_native_admission_io import source_resource_path

ROOT = Path(__file__).resolve().parents[1]


def build_helpers(root=ROOT):
    names = {'agent_resources', 'executable_capture_resources',
             'nominal_program_resources', 'typed_program_resources'}
    tree = ast.parse((ROOT / 'setup.py').read_text())
    definitions = [node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name in names]
    assert {node.name for node in definitions} == names
    namespace = {'ROOT': root, 'Path': Path, 'ast': ast}
    exec(compile(ast.Module(body=definitions, type_ignores=[]), 'setup.py', 'exec'), namespace)
    return namespace


class TypedSourcePackageTests(unittest.TestCase):
    def test_current_explicit_source_lists_cover_all_product_custody_members(self):
        helper = build_helpers()
        base = helper['agent_resources']()
        current = base + helper['nominal_program_resources'](base) + helper['executable_capture_resources'](base)
        extra = helper['typed_program_resources'](current)
        self.assertEqual(TYPED_PROGRAM_BUILD_FILES, NATIVE_SOURCE_FILES)
        self.assertEqual(len(NATIVE_SOURCE_FILES), 38)
        self.assertFalse(set(current) & set(extra))
        self.assertEqual(len(current + extra), len(set(current + extra)))
        self.assertTrue(set(NATIVE_SOURCE_FILES) <= set(current + extra))
        for name in NATIVE_SOURCE_FILES:
            with self.subTest(name=name):
                self.assertTrue((ROOT / name).is_file())

    def test_installed_layout_resolves_the_exact_38_source_bytes(self):
        with tempfile.TemporaryDirectory(prefix='hia-typed-source-package-') as temporary:
            root = Path(temporary)
            anchor = root / 'hepta/hia_typed_native_product.py'
            anchor.parent.mkdir()
            anchor.write_bytes((ROOT / 'hepta/hia_typed_native_product.py').read_bytes())
            for name in NATIVE_SOURCE_FILES:
                raw = (ROOT / name).read_bytes()
                destination = root / 'hepta/_data' / name
                destination.parent.mkdir(parents=True, exist_ok=True)
                destination.write_bytes(raw)
                resolved = source_resource_path(anchor, name)
                self.assertEqual(resolved, destination)
                self.assertEqual(sha256(resolved.read_bytes()).digest(), sha256(raw).digest())

    def test_package_source_declarations_reject_duplicates_and_path_escapes(self):
        for names in (('a', 'a'), ('../outside',), ('/absolute',), ['not-a-tuple']):
            with self.subTest(names=names), tempfile.TemporaryDirectory(prefix='hia-typed-package-refusal-') as temporary:
                root = Path(temporary)
                (root / 'hepta').mkdir()
                (root / 'hepta/hia_agent_contract.py').write_text('TYPED_PROGRAM_BUILD_FILES = ' + repr(names) + '\n')
                with self.assertRaises(ValueError):
                    build_helpers(root)['typed_program_resources'](())


if __name__ == '__main__':
    unittest.main()
