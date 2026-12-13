"""Current preparation selection with every original ownership and NDU guard."""
import ast
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_scalar_workspace_native_prepare as current

ROOT = Path(__file__).resolve().parents[1]


class NativeScalarWorkspacePreparationTests(unittest.TestCase):
    def test_every_original_assertion_and_process_owner_body_is_retained(self):
        old = ast.parse(Path(current.retained.__file__).read_bytes())
        old_main = next(node for node in old.body if isinstance(node, ast.FunctionDef)
                        and node.name == 'main')
        new_main = current.selected_main().body[0]
        dump = lambda node: ast.dump(node, include_attributes=False)
        self.assertEqual([dump(node) for node in ast.walk(old_main) if isinstance(node, ast.Assert)],
                         [dump(node) for node in ast.walk(new_main) if isinstance(node, ast.Assert)])
        for name in ('invoke', 'module', 'save', 'write_json'):
            old_node = next(node for node in ast.walk(old_main)
                            if isinstance(node, ast.FunctionDef) and node.name == name)
            new_node = next(node for node in ast.walk(new_main)
                            if isinstance(node, ast.FunctionDef) and node.name == name)
            self.assertEqual(dump(old_node), dump(new_node), name)
        entry = current.preparation_function()
        self.assertEqual(entry.__name__, 'main')
        self.assertIs(entry.__globals__['_capture_selection'], current.capture_selection)
        self.assertIs(entry.__globals__['_unchanged_selection'], current.unchanged_selection)

    def test_modified_or_truncated_original_preparer_is_refused(self):
        raw = Path(current.retained.__file__).read_bytes()
        for changed in (raw + b'\n', raw[:-1], raw.replace(b'timeout=30', b'timeout=300')):
            with self.subTest(change=len(changed)), self.assertRaises(ValueError):
                current.selected_main(changed)

    def test_selected_authors_leave_all_original_modules_and_order_unchanged(self):
        worker = current.worker
        modules = worker.MODULES
        profiles = dict(current.constructor.package_author.RANK_PROFILE_PINS)
        functions = {name: value for name, value in vars(worker).items()
                     if callable(value)}
        for role in ('worker', 'catalog'):
            self.assertEqual(current.author_function(role).__name__, 'main')
        self.assertIs(worker.MODULES, modules)
        self.assertEqual(profiles, current.constructor.package_author.RANK_PROFILE_PINS)
        self.assertNotIn(current.constructor.PROFILE, profiles)
        self.assertEqual(current.constructor.package_author.CURRENT_PROFILE, 'constructor-identity-v98')
        self.assertEqual(modules.count('tools.generate_hia_ndu_package_members'), 1)
        for name in worker.AUTHORITY_MODULES:
            self.assertLess(modules.index('tools.generate_hia_ndu_package_members'), modules.index(name))
        for name, value in functions.items():
            self.assertIs(vars(worker)[name], value)

    def test_loaded_original_function_replacement_is_refused(self):
        with patch.object(current.worker, 'main', lambda: None):
            with self.assertRaisesRegex(ValueError, 'loaded complete original function'):
                current.author_function('worker')

    def test_source_registration_expands_only_declared_literal_tuples(self):
        self.assertEqual(current._source_files(b"LEAF=('one',)\nSOURCE_FILES=(*LEAF,'two')\n"),
                         ('one', 'two'))
        for raw in (b"SOURCE_FILES=(str(1),)\n", b"SOURCE_FILES=(*missing,)\n",
                    b"SOURCE_FILES=(*SOURCE_FILES,)\n",
                    b"SOURCE_FILES=('one',)\nSOURCE_FILES=('two',)\n"):
            with self.subTest(source=raw), self.assertRaises(ValueError):
                current._source_files(raw)

    def test_complete_common_constructor_replays_all_seven_current_plans(self):
        prefix = ROOT / current.service.prior.original.PLANS
        before = {name: (prefix / name).read_bytes() for name in current.CONSTRUCTION_PLANS}
        result = current.generate(ROOT)
        self.assertEqual(len(result['stages']), 7)
        self.assertLessEqual(result['maximum_stage_imports'], 64)
        self.assertEqual({name: current.pin(raw) for name, raw in before.items()},
                         current.CONSTRUCTION_PLANS)
        self.assertEqual({name: (prefix / name).read_bytes() for name in before}, before)
        function = current.construction_function()
        self.assertIs(function.__globals__['graph'], current.graph)
        self.assertIs(function.__globals__['compose_authority'], current.compose_authority)

    def test_current_authority_does_not_silently_admit_earlier_count_domains(self):
        raw = (ROOT / current.AUTHORITY).read_bytes()
        self.assertEqual(current.compose_authority(raw), raw)
        for earlier in (current.catalogs.scalar_catalog_predecessor(raw, cold=False),
                        current.catalogs.catalog_predecessor(raw, cold=False), raw + b'\n'):
            with self.assertRaises(ValueError):
                current.compose_authority(earlier)

    def test_common_phase_publication_retains_actual_metadata_identity(self):
        name = current.common.METADATA
        path = ROOT / name
        before = current.custody.history._read(path)
        self.assertEqual(current.phases.publish_phase(ROOT, name, before[0]), len(before[0]))
        self.assertEqual(current.custody.history._read(path), before)
        with self.assertRaises(ValueError):
            current.phases.publish_phase(ROOT, name, before[0] + b'\n')
        self.assertEqual(current.custody.history._read(path), before)

    def test_current_physical_selection_keeps_complete_catalogs_and_ndu_inputs(self):
        selected = current.capture_selection(ROOT)
        row = selected.record()
        self.assertEqual((row['source_count'], row['cold_source_count']), (1884, 1883))
        self.assertEqual((row['release']['stages'], row['release']['publications']), (37, 153))
        self.assertEqual((row['ndu_sources'], row['ndu_inputs'], row['ndu_outputs']), (89, 99, 8))
        self.assertEqual(row['ndu_profile'], 'constructor-dispatch-v99')
        self.assertEqual(row['phase_author'], 'tools.generate_hia_common_source_phase_plans')
        self.assertEqual(len(row['construction_plans']), 7)
        self.assertEqual(row['complete_retained_metadata']['bytes'], 139986)
        files = row['selection_sources']
        for name, _ in current.constructor.package_author.CONTRACTS:
            self.assertIn(name, files)
            value = json.loads((ROOT / name).read_bytes())
            for source, digest in value['source_files'].items():
                self.assertIn(source, files)
                self.assertEqual(files[source]['sha256'], digest)
        self.assertTrue(set(current.catalogs.SCALAR_NATIVE_INPUT_PINS) <= set(files))
        for key in ('historical_qualification_transferred', 'native_execution_claimed',
                    'whole_cold_qualified', 'whole_native_delivery_qualified'):
            self.assertIs(row[key], False)
        current.unchanged_selection(selected)

    def test_foreign_root_and_fabricated_selection_owner_are_refused(self):
        with tempfile.TemporaryDirectory() as directory:
            with self.assertRaisesRegex(ValueError, 'actual executing checkout'):
                current.capture_selection(Path(directory))
        with self.assertRaises(ValueError):
            current.unchanged_selection({'source_count': 1884})

    def test_count_preserving_authority_and_stage_mutations_are_refused(self):
        baseline = {name: (ROOT / name).read_bytes() for name in current.CATALOG_PINS}
        authority = json.loads(baseline[current.AUTHORITY])
        changed = deepcopy(authority)
        changed['paths'][-1] = 'tools/unregistered-but-same-count.S'
        cases = [(current.AUTHORITY, current.catalogs.canonical(changed)),
                 (current.AUTHORITY, baseline[current.AUTHORITY] + b'\n'),
                 (current.COLD, baseline[current.COLD] + b'\n'),
                 (current.TABLE, baseline[current.TABLE].replace(b'scalar_workspace', b'scalar_workspacX'))]
        for name, raw in cases:
            class ChangedCapture:
                def take(self, path):
                    return raw if path == name else (ROOT / path).read_bytes()
            with self.subTest(path=name), self.assertRaisesRegex(ValueError, 'complete 1884-source/37-stage'):
                current._checked_catalogs(ChangedCapture())

    def test_each_actual_ndu_source_is_still_required_and_pinned(self):
        constructor = current.constructor
        pins = {}
        for name, _ in constructor.package_author.CONTRACTS:
            pins.update(json.loads((ROOT / name).read_bytes())['source_files'])
        self.assertEqual(len(pins), 89)
        for name in sorted(pins):
            for missing in (False, True):
                def read(path):
                    raw = (ROOT / path).read_bytes()
                    if path == name:
                        if missing:
                            raise FileNotFoundError(path)
                        return raw + b'\n'
                    return raw
                with self.subTest(path=name, missing=missing), self.assertRaises((ValueError, FileNotFoundError)):
                    constructor.package_policy(read, current=True)

    def test_whole_ndu_contract_and_old_profile_remain_strict(self):
        constructor = current.constructor
        for contract, _ in constructor.package_author.CONTRACTS:
            def read(path):
                raw = (ROOT / path).read_bytes()
                return raw + b'\n' if path == contract else raw
            with self.subTest(path=contract), self.assertRaisesRegex(ValueError, 'selected exact whole NDU contract'):
                constructor.package_policy(read, current=True)
        with self.assertRaisesRegex(ValueError, 'selected exact whole NDU contract'):
            constructor.package_author.inventory()

    def test_current_ndu_policy_and_original_compiler_limits(self):
        from hepta.hia_agent_assembly import _parse_assembly_document
        from hepta.hia_program import verify_program
        constructor = current.constructor
        raw = constructor.package_policy(lambda name: (ROOT / name).read_bytes(), current=True)
        self.assertEqual(raw, (ROOT / constructor.ndu.PACKAGE_POLICY).read_bytes())
        self.assertEqual(current.pin(raw), current.NDU_POLICY_PIN)
        document = _parse_assembly_document(raw.decode('ascii'))
        verify_program(document)
        self.assertLess(sum(len(fn['blocks']) for fn in document['functions']), 1536)
        self.assertLessEqual(sum(len(block['ops']) for fn in document['functions']
                                 for block in fn['blocks']), 8192)

    def test_cold_catalog_writer_preserves_exact_bytes_and_physical_identity(self):
        path = ROOT / current.COLD
        raw, before = current.custody.history._read(path)
        current.write_cold_catalog(path, json.loads(raw))
        self.assertEqual(current.custody.history._read(path), (raw, before))
        bad = json.loads(raw)
        bad['files'][-1] = 'tools/unknown-native-source.S'
        with self.assertRaises(ValueError):
            current.write_cold_catalog(path, bad)

    def test_actual_ndu_and_catalog_entry_checks_execute(self):
        for mode in ('--ndu', '--catalog'):
            result = subprocess.run([sys.executable, '-B', '-m', current.MODULE, mode, '--check'],
                                    cwd=ROOT, capture_output=True, timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr.decode(errors='replace'))
            self.assertTrue(result.stdout)


if __name__ == '__main__':
    unittest.main()
