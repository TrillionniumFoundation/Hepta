"""Current template custody and unchanged complete generated HIA source bytes.

These are development/source checks. Retained Darwin hardware observations keep
their original source identities and do not become a new hardware execution.
"""
import ast
from hashlib import sha256
import json
from pathlib import Path
import re
import unittest

from tools import hia_darwin_authoring_templates as migration

ROOT = Path(__file__).resolve().parents[1]


class DarwinAuthoringTemplateTests(unittest.TestCase):
    def test_templates_keep_complete_original_bytes_and_are_python_authoring_data(self):
        from hepta.hia_agent_assembly import assemble_program
        for old, current in migration.RENAMES.items():
            with self.subTest(path=current):
                self.assertFalse((ROOT / old).exists())
                raw = (ROOT / current).read_bytes()
                self.assertEqual(migration.predecessor(old, raw), raw)
                self.assertTrue(all(isinstance(node, ast.FunctionDef)
                                    for node in ast.parse(raw).body))
                with self.assertRaises(ValueError):
                    assemble_program(raw)

    def test_every_changed_reader_recovers_only_its_complete_fixed_predecessor(self):
        for name in migration.EDITS:
            with self.subTest(path=name):
                physical = (ROOT / name).read_bytes()
                prior = migration.predecessor(name, physical)
                self.assertEqual((len(prior), sha256(prior).hexdigest()),
                                 migration.ORIGINAL[name])
                self.assertNotEqual(physical, prior)

    def test_unapproved_extra_missing_or_mutable_bytes_cannot_borrow_the_relation(self):
        for name in migration.ORIGINAL:
            physical = (ROOT / migration.current_path(name)).read_bytes()
            for changed in (physical + b'\n', physical[:-1], bytearray(physical)):
                with self.subTest(path=name, kind=type(changed).__name__):
                    with self.assertRaises(ValueError):
                        migration.predecessor(name, changed)

    def test_current_manifest_and_profile_bind_new_paths_with_unchanged_old_records(self):
        from tests.hia_current_caller_input_profile import profile
        from tests.test_hia_agent_installed_resources import RESOURCES, SDIST_SUPPORT_FILES
        from tools.hia_native_package_custody import OPTIONAL_TARGET_SOURCES
        manifest = (ROOT / 'MANIFEST.in').read_bytes()
        names = [line.removeprefix('include ') for line in manifest.decode().splitlines()
                 if line.startswith('include ')]
        self.assertEqual(len(names), len(set(names)))
        self.assertEqual(set(names), set(RESOURCES) | set(SDIST_SUPPORT_FILES))
        for old, current in migration.RENAMES.items():
            self.assertNotIn(old, names)
            self.assertEqual(names.count(current), 1)
            self.assertIn(current, OPTIONAL_TARGET_SOURCES)
        for name in migration.SUPPORT_FILES:
            self.assertEqual(names.count(name), 1)
            self.assertTrue((ROOT / name).is_file())
        current = profile(current_package=True)
        self.assertEqual(current['current_manifest'], migration.pin(manifest))
        self.assertFalse(current['authoring_template_successor']['native_execution_qualified'])
        self.assertFalse(current['authoring_template_successor']['historical_execution_records_changed'])
        for name, digest in (
            ('tests/fixtures/hia_current_caller_input_profile_v1.json',
             'f928133b554edfa79afafa8da40dedf3fa47f109d70cc67c288c29511aa06904'),
            ('docs/HIA_NATIVE_BORROWED_U64_NDU_PACKAGE_V1.json',
             '95f2cede06ca1f9555e94d89db57e2eb1f71d550573968c92f29bbf691750c40')):
            self.assertEqual(sha256((ROOT / name).read_bytes()).hexdigest(), digest)

    def test_explicit_source_input_addition_has_an_independent_complete_predecessor(self):
        from tests.hia_current_caller_input_profile import profile
        physical = (ROOT / 'MANIFEST.in').read_bytes()
        retained = migration.source_input_manifest_predecessor(physical)
        self.assertEqual(migration.pin(retained), migration.TEMPLATE_MANIFEST)
        self.assertEqual(migration.template_predecessor('MANIFEST.in', retained),
                         migration.predecessor('MANIFEST.in', physical))
        self.assertEqual(physical, retained + ''.join(
            'include ' + name + '\n' for name in migration.SOURCE_INPUT_FILES).encode())
        lines = physical.decode().splitlines()
        for name in migration.SOURCE_INPUT_FILES:
            self.assertEqual(lines.count('include ' + name), 1)
            self.assertTrue((ROOT / name).is_file(), name)
        current = profile(current_package=True)['source_input_package_successor']
        self.assertEqual(current['additional_sdist_support'], list(migration.SOURCE_INPUT_FILES))
        self.assertEqual(current['complete_physical_current'], migration.pin(physical))
        self.assertEqual(current['complete_retained_comparison'], migration.TEMPLATE_MANIFEST)
        self.assertFalse(current['physical_capture_rewritten'])
        self.assertFalse(current['native_execution_claimed'])
        self.assertFalse(current['whole_native_delivery_qualified'])
        for changed in (retained, physical + b'\n', physical[:-1],
                        b'# unreviewed\n' + physical, bytearray(physical)):
            with self.subTest(kind=type(changed).__name__):
                with self.assertRaises(ValueError):
                    migration.source_input_manifest_predecessor(changed)

    def test_nominal_and_resource_callers_have_exact_complete_source_predecessors(self):
        for name, expected in migration.SOURCE_INPUT_ORIGINAL.items():
            raw = (ROOT / name).read_bytes()
            before = migration.source_input_source_predecessor(name, raw)
            self.assertEqual((len(before), sha256(before).hexdigest()), expected)
            self.assertNotEqual(before, raw)
            for changed in (raw + b'\n', raw[:-1], bytearray(raw)):
                with self.subTest(path=name, kind=type(changed).__name__):
                    with self.assertRaises(ValueError):
                        migration.source_input_source_predecessor(name, changed)
        previous, current = migration.nominal_resource_views(
            (ROOT / migration.SOURCE_INPUT_PRODUCER).read_bytes())
        self.assertEqual((len(previous), len(current)), (10, 11))
        self.assertEqual(set(current) - set(previous), {migration.SOURCE_INPUT_RESOURCE})
        self.assertEqual(migration.pin((ROOT / migration.SOURCE_INPUT_RESOURCE).read_bytes()),
                         migration.SOURCE_INPUT_RESOURCE_PIN)
        from tests.hia_current_caller_input_profile import profile
        selected = profile(current_package=True)
        self.assertEqual(selected['current_resource_caller'], migration.pin(
            (ROOT / migration.SOURCE_INPUT_CALLER).read_bytes()))
        self.assertFalse(selected['source_input_package_successor']['native_execution_claimed'])

    def test_all_four_generated_hia_sources_are_byte_identical(self):
        from hepta.hia_agent_assembly import render_assembly
        from authoring.aarch64_darwin_cold_admission import generate as admission
        from authoring.aarch64_darwin_cold_construction import generate as construction
        from authoring.aarch64_darwin_leaf_owner import generate as leaf
        generated, report = admission.generate()
        self.assertEqual(generated, (ROOT / 'examples/hia_bootstrap/darwin_cold_construction_admit.hepta').read_bytes())
        self.assertEqual(admission.canonical(report),
                         (ROOT / 'authoring/aarch64_darwin_cold_admission/definition.json').read_bytes())
        leaf_record = json.loads((ROOT / 'authoring/aarch64_darwin_leaf_owner/definition.json').read_bytes())
        retained, _ = construction.retained_policy(leaf_record)
        extra = (ROOT / 'authoring/aarch64_darwin_cold_construction/construction.py.txt').read_text()
        for name, value in {
            'COLD_BASE': construction.COLD_BASE, 'ACTIVE_BASE': construction.ACTIVE_BASE,
            'MAGIC_COLD_REQUEST': int.from_bytes(b'HIDCBU01', 'little'),
            'MAGIC_COLD_RECEIPT': int.from_bytes(b'HIDCBR01', 'little'),
            'MAGIC_LEAF_REQUEST': int.from_bytes(b'HIDCOW01', 'little'),
            'MAGIC_MACH_PACKET': int.from_bytes(b'HMACH1M1', 'little'),
        }.items():
            extra = re.sub(r'\b' + name + r'\b', str(value), extra)
        source = retained + '\n' + extra + '\n' + construction.helpers()
        record = json.loads((ROOT / 'authoring/aarch64_darwin_cold_construction/definition.json').read_bytes())
        self.assertEqual(source, record['authored_complete_source'])
        value = construction.document(source)
        value['module'] = 'darwin_cold_construction_owner'
        self.assertEqual(render_assembly(value).encode(),
                         (ROOT / 'examples/hia_bootstrap/darwin_cold_construction_owner.hepta').read_bytes())
        template = (ROOT / 'authoring/aarch64_darwin_leaf_owner/policy.py.txt').read_text()
        for name, value in {'MAGIC_REQUEST': b'HIDCOW01', 'MAGIC_RECEIPT': b'HIDCOR01',
                            'MAGIC_EVENT': b'HIDCEV01'}.items():
            template = re.sub(r'\b' + name + r'\b', str(int.from_bytes(value, 'little')), template)
        authored = {node.name: ast.dump(node, include_attributes=False)
                    for node in ast.parse(leaf_record['native_policy'][0]['authored_source']).body}
        for node in ast.parse(template).body:
            self.assertEqual(ast.dump(node, include_attributes=False), authored[node.name])
        for row in leaf_record['native_policy']:
            value = leaf.native_document(row['authored_source'])
            value['module'] = row['name']
            actual = render_assembly(value).encode()
            self.assertEqual(actual, (ROOT / 'examples/hia_bootstrap' / (row['name'] + '.hepta')).read_bytes())
            self.assertEqual(migration.pin(actual), row['source'])

    def test_original_whole_tree_gate_still_refuses_misnamed_authoring_files(self):
        from tests.test_hia_source_suffix import source_tree
        from tools.check_hia_core_only import check
        with source_tree() as root:
            path = root / 'authoring/template.py.txt'
            path.parent.mkdir()
            path.write_text('def author(value:u64) -> u64:\n    return value\n')
            self.assertEqual(check(root)['status'], 'PASS')
            old = path.with_name('template.hia')
            old.write_bytes(path.read_bytes())
            with self.assertRaisesRegex(ValueError, 'legacy HIA source suffix'):
                check(root)
            old.rename(old.with_suffix('.hepta'))
            with self.assertRaisesRegex(ValueError, 'invalid HIA source content'):
                check(root)


if __name__ == '__main__':
    unittest.main(verbosity=2)
