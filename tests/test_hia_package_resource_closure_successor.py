"""Exercise complete resource staging, current source custody and refusals."""
import ast
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
import zipfile

from tests import hia_current_caller_input_profile as custody
from tools import hia_package_resource_closure_successor as successor

ROOT = Path(__file__).resolve().parents[1]


class PackageResourceClosureTests(unittest.TestCase):
    def read(self, name):
        return (ROOT / name).read_bytes()

    def test_complete_current_profile_preserves_native_and_original_custody_inputs(self):
        captured = custody.Capture(ROOT)
        value = custody.profile(captured, current_package=True)
        selected = json.loads(captured.read(successor.PROFILE))
        retained = successor.retained_reader(captured.read, selected)
        self.assertEqual(value['current_manifest'], successor.pin(captured.read(successor.MANIFEST)))
        self.assertTrue(set(successor.ADDITIONAL_SDIST) <= set(value['additional_sdist_support']))
        self.assertEqual(set(selected['source_relations']), set(successor.RELATION_PATHS))
        self.assertEqual(len(selected['source_relations']), 5)
        self.assertEqual(successor.pin(retained(successor.TARGET)), successor.BEFORE_PIN)
        self.assertEqual(successor.pin(captured.rows[successor.TARGET][0]), successor.AFTER_PIN)
        successor.validate_feature(retained(successor.TARGET), captured.read(successor.TARGET))
        native = selected['native_state']
        self.assertEqual((native['authority_count'], native['cold_source_count']), (1934, 1933))
        self.assertEqual(native['reviewed_changed_native_sources'], [])
        producer = successor.previous.previous.production
        self.assertEqual(native['native_production_source_head'], producer.SOURCE_HEAD)
        self.assertEqual(native['native_production_source_tree'], producer.SOURCE_TREE)
        self.assertFalse(native['native_production_record_relabelled'])
        self.assertFalse(native['whole_native_delivery_qualified'])
        self.assertFalse(value['package_resource_closure_successor']['physical_capture_rewritten'])
        self.assertFalse(set(captured.rows) & successor.CHECKOUT_ONLY)
        captured.verify()

    def test_changed_resources_registrations_support_or_original_custody_code_refuse(self):
        for name in dict.fromkeys((*successor.ADDITIONAL_RESOURCES,
                                   *successor.ADDITIONAL_SUPPORT,
                                   *successor.REGISTRATION, successor.TARGET)):
            raw = self.read(name)
            with self.subTest(path=name), self.assertRaises(ValueError):
                successor.profile(lambda path: raw + b'\n' if path == name else self.read(path))
        raw = self.read(successor.MANIFEST)
        for name in successor.ADDITIONAL_RESOURCES:
            line = ('include ' + name + '\n').encode()
            for changed in (raw.replace(line, b'', 1), raw + line):
                with self.subTest(resource=name), self.assertRaises(ValueError):
                    successor.profile(lambda path: changed if path == successor.MANIFEST else self.read(path))

    def test_source_changes_between_reads_are_rejected(self):
        calls = 0
        def changing(name):
            nonlocal calls
            raw = self.read(name)
            if name == successor.TARGET:
                calls += 1
                if calls > 1:
                    return raw + b'\n'
            return raw
        with self.assertRaises(ValueError):
            successor.profile(changing)
        self.assertGreater(calls, 1)

    def test_actual_base_wheel_contains_every_complete_declared_resource(self):
        from tools.hia_native_package_custody import _inventory
        from tools.build_hia_default_release import _base_wheel
        captured = custody.Capture(ROOT)
        source = captured.read('setup.py')
        tree = ast.parse(source)
        functions = {'agent_resources', 'executable_capture_resources',
                     'nominal_program_resources', 'typed_program_resources',
                     'public_selfhost_resources'}
        constants = {'VM_INTEGER_DIVREM_RESOURCES', 'VM_INTEGER_ARITHMETIC_RESOURCES',
                     'VM_INTEGER_SCALAR_RESOURCES', 'NOMINAL_BYTE_BOUNDARY_RESOURCES',
                     'SELFHOST_BORROWED_RESOURCES'}
        selected = [node for node in tree.body
                    if isinstance(node, ast.FunctionDef) and node.name in functions
                    or isinstance(node, ast.Assign) and any(
                        isinstance(target, ast.Name) and target.id in constants
                        for target in node.targets)]
        self.assertEqual(len(selected), len(functions) + len(constants))
        namespace = {'ROOT': ROOT, 'Path': Path, 'ast': ast}
        exec(compile(ast.Module(body=selected, type_ignores=[]), str(ROOT / 'setup.py'), 'exec'), namespace)
        names = namespace['agent_resources']()
        names = (names + namespace['executable_capture_resources'](names)
                 + namespace['nominal_program_resources'](names)
                 + namespace['VM_INTEGER_DIVREM_RESOURCES']
                 + namespace['VM_INTEGER_ARITHMETIC_RESOURCES']
                 + namespace['VM_INTEGER_SCALAR_RESOURCES']
                 + namespace['NOMINAL_BYTE_BOUNDARY_RESOURCES'])
        names += namespace['typed_program_resources'](names)
        names += namespace['public_selfhost_resources'](names)
        names += tuple(name for name in namespace['SELFHOST_BORROWED_RESOURCES'] if name not in names)
        self.assertEqual(len(names), 413)
        self.assertEqual(len(names), len(set(names)))
        native = json.loads(captured.read(successor.AUTHORITY))['paths']
        sources = {name: sha256(captured.read(name)).hexdigest() for name in native}
        package_names, actual = _inventory(ROOT, native_sources=sources)
        package = {name: actual[name] for name in package_names}
        self.assertTrue(set(names) <= set(package))
        for name, raw in actual.items():
            self.assertEqual(captured.read(name), raw)
        relation = json.loads(captured.read(successor.PROFILE))['source_relations'][successor.MANIFEST]
        previous_manifest = successor.roundtrip(captured.read(successor.MANIFEST), relation)
        previous_names = {line[8:] for line in previous_manifest.decode().splitlines()
                          if line.startswith('include ')}
        self.assertEqual(set(names) - previous_names, set(successor.ADDITIONAL_RESOURCES))
        with tempfile.TemporaryDirectory(prefix='hia-complete-resource-base-wheel-') as directory:
            output = Path(directory)
            stage = output / 'source'
            stage.mkdir()
            wheel, _ = _base_wheel(stage, output / 'wheel', package, native_store_only=True)
            with zipfile.ZipFile(wheel) as archive:
                members = archive.namelist()
                self.assertEqual(len(members), len(set(members)))
                for name in names:
                    self.assertEqual((stage / name).read_bytes(), package[name])
                    self.assertEqual(archive.read('hepta/_data/' + name), package[name])
                self.assertIsNone(archive.testzip())
        captured.verify()


if __name__ == '__main__':
    unittest.main()
