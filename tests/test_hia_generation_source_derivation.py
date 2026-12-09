"""Current generation source-only selection and complete retained observers."""
import ast
from copy import deepcopy
import json
from pathlib import Path
import re
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_generation_source_derivation as current
from tools import qualify_hia_generation_source_derivation as gate

ROOT = Path(__file__).resolve().parents[1]


class GenerationSourceDerivationTests(unittest.TestCase):
    def test_complete_workflow_inverse_keeps_all_original_steps_and_budgets(self):
        profile = current.load_profile(ROOT)
        raw = (ROOT / current.WORKFLOW).read_bytes()
        old = current.workflow_predecessor(raw, profile=profile)
        self.assertEqual(current.pin(old), current.PRIOR_WORKFLOW)
        self.assertEqual(current.choose_workflow(old), raw)
        self.assertEqual(current.pin(current.previous.workflow_predecessor(old)), current.previous.PRIOR_WORKFLOW)
        names = lambda body: [line for line in body.splitlines() if line.startswith(b'      - name:')]
        self.assertEqual(names(raw), names(old))
        for pattern in (rb'timeout-minutes: [0-9]+', rb'--kill-after=[0-9]+s [0-9]+s',
                        rb'--qualification-seconds [0-9]+', rb'trace=execve,execveat'):
            self.assertEqual(re.findall(pattern, raw), re.findall(pattern, old))
        for name in current.SUPPORT:
            self.assertEqual(raw.count(("      - '" + name + "'\n").encode()), 1)
        self.assertEqual(raw.count(b'tests.test_hia_generation_composite_successor '), 1)
        self.assertEqual(raw.count(b'hia_generation_source_derivation.py retained-controls '), 1)
        self.assertEqual(raw.count(b'from tools.hia_generation_source_derivation import validate_preparation_selection'), 2)
        self.assertEqual(raw.count(b'--generation-composite-profile generation-borrowed-composites-v1 '), 1)

    def test_workflow_mutation_cannot_remove_selection_audit_or_original_deadlines(self):
        profile = current.load_profile(ROOT)
        raw = (ROOT / current.WORKFLOW).read_bytes()
        for marker in (b'timeout-minutes: 20', b'--kill-after=3s 240s',
                       b'tools/hia_generation_native_prepare.py',
                       b'--generation-composite-profile generation-borrowed-composites-v1',
                       b'tools/qualify_hia_generation_source_derivation.py',
                       b'hia_generation_source_derivation.py retained-controls',
                       b'tests.test_hia_generation_composite_successor',
                       b'validate_preparation_selection', b"prep['source_count'] == 1912",
                       b"len(seeds['invocations']) == 61"):
            self.assertIn(marker, raw)
            with self.subTest(marker=marker), self.assertRaises(ValueError):
                current.workflow_predecessor(raw.replace(marker, b'unregistered', 1), profile=profile)
        for changed in (raw[:-1], raw+b'\n', bytearray(raw), current.workflow_predecessor(raw, profile=profile)):
            with self.assertRaises(ValueError):
                current.workflow_predecessor(changed, profile=profile)

    def test_complete_two_original_qualifier_functions_are_preserved(self):
        raw = (ROOT / 'tools/qualify_hia_current_source_derivation.py').read_bytes()
        for name in ('qualify', 'current_inputs'):
            selected = gate.selected_function(raw, name)
            original = next(n for n in ast.parse(raw).body if isinstance(n, ast.FunctionDef) and n.name == name)
            if name == 'qualify':
                before = ast.parse('capture = PhysicalInputs(source)').body
                after = ast.parse('capture = PhysicalInputs(source)\n_generation_source_selection(capture)').body
                gate.binding.replace(selected, after, before)
            else:
                for before, after in (
                    ('native = background.prepare(root)',
                     'native = background.prepare(root)\nreplacements.update(_generation_catalog_predecessors(capture))'),
                    ('from tools import hia_background_error_status as background',
                     'from tools import hia_generation_composite_prepare as background')):
                    gate.binding.replace(selected, ast.parse(after).body, ast.parse(before).body)
            self.assertEqual(gate.binding.dump(selected),
                             gate.binding.dump(ast.Module(body=[original], type_ignores=[])))
        selected = gate.selected_function(raw, 'qualify')
        call = [n for n in ast.walk(selected) if isinstance(n, ast.Call)
                and isinstance(n.func, ast.Attribute) and n.func.attr == 'run']
        self.assertEqual(len(call), 1)
        self.assertEqual(next(k.value.value for k in call[0].keywords if k.arg == 'timeout'), 240)
        self.assertIn('capture.verify()', ast.unparse(selected))
        self.assertIn('repeated == replacements', ast.unparse(selected))
        self.assertIn('current_inputs(capture)', ast.unparse(selected))

    def test_unreviewed_or_ambiguous_qualifier_sources_are_refused(self):
        raw = (ROOT / 'tools/qualify_hia_current_source_derivation.py').read_bytes()
        for changed in (raw + b'\n', raw[:-1], bytearray(raw), raw.replace(b'timeout=240', b'timeout=241')):
            with self.assertRaises(ValueError):
                gate.selected_function(changed, 'qualify')
        with self.assertRaises(ValueError):
            gate.selected_function(raw, 'unknown')
        tree = ast.parse('native = background.prepare(root)\nnative = background.prepare(root)\n')
        original = deepcopy(tree)
        with self.assertRaises(ValueError):
            gate.binding.replace(tree, ast.parse('native = background.prepare(root)').body,
                                 ast.parse('native = replacement(root)').body)
        self.assertEqual(ast.dump(tree), ast.dump(original))

    def test_actual_four_sources_and_all_fourteen_original_graphs_are_read_only(self):
        before = {name: (ROOT / name).read_bytes() for name in current.CURRENT_PRODUCTS}
        capture = current.previous.PhysicalInputs(ROOT)
        replacements, record = gate.current_inputs(capture)
        self.assertEqual(len(record['graphs']), 14)
        self.assertEqual((record['native_sources'], record['historical_native_sources'], record['qualification_phases']),
                         (1912, 1911, 60))
        old = current.composite.predecessors(capture.read)
        self.assertEqual({name: replacements[name] for name in gate.CATALOGS},
                         {name: old[name] for name in gate.CATALOGS})
        for name, raw in before.items():
            self.assertEqual((ROOT / name).read_bytes(), raw)
            self.assertEqual(capture.rows[name][:2], (len(raw), current.pin(raw)['sha256']))
        marker = record['generation_composite_source_successor']
        self.assertTrue(marker['complete_original_function_inverse_verified'])
        self.assertFalse(marker['physical_capture_rewritten'])
        self.assertFalse(marker['native_execution_claimed'])
        capture.verify()

    def test_immutable_original_qualifier_does_not_silently_accept_new_workflow(self):
        with self.assertRaises(ValueError):
            current.previous.current_inputs(current.previous.PhysicalInputs(ROOT))

    def test_actual_generation_product_and_selection_source_mutations_are_refused(self):
        names = (*current.CURRENT_PRODUCTS, *current.preparation.SOURCES, current.CORE_CONTROLS,
                 current.QUALIFIER, current.TEST, current.PROFILE)
        for changed in names:
            with self.subTest(path=changed), self.assertRaises(ValueError):
                current.load_profile(ROOT, read=lambda name: (ROOT / name).read_bytes() +
                                     (b'\n' if name == changed else b''))

    def test_replaced_running_core_function_is_refused_by_existing_finite_guard(self):
        with patch.object(current.composite, 'retained_graph', lambda raw, stage, **kwargs: raw):
            with self.assertRaisesRegex(ValueError, 'runtime function'):
                gate.current_inputs(current.previous.PhysicalInputs(ROOT))

    def test_new_selection_keeps_every_original_record_check_and_adds_generation(self):
        original = current.current
        entry = original.preparation
        report = {'schema': 'hepta.hia.current-native-source-preparation.v1', 'passed': True,
                  'source_count': 1912, 'phase_count': 60, 'qualification_nodes': 479890,
                  'plan_regeneration_twice_exact': True, 'target_or_successor_compiler_used': False,
                  'whole_cold_qualified': False, 'whole_native_delivery_qualified': False,
                  'source_authority': dict(zip(('bytes', 'sha256'), original.current.AUTHORITY_PIN)),
                  'current_native_source_successor': entry.capture_selection(ROOT),
                  'borrowed_u64_successor': entry.borrowed.capture_selection(ROOT),
                  'generation_composite_successor': current.preparation.capture_selection(ROOT)}
        self.assertTrue(current.validate_preparation_selection(report, ROOT))
        for field in ('current_native_source_successor', 'borrowed_u64_successor', 'generation_composite_successor'):
            changed = deepcopy(report)
            changed[field]['profile'] = 'unregistered'
            with self.subTest(field=field), self.assertRaises(ValueError):
                current.validate_preparation_selection(changed, ROOT)
        changed = deepcopy(report)
        del changed['generation_composite_successor']
        with self.assertRaises(ValueError):
            current.validate_preparation_selection(changed, ROOT)
        for name, value in (('source_count', 1911), ('phase_count', 59),
                            ('qualification_nodes', 479891), ('whole_cold_qualified', True)):
            with self.subTest(field=name), self.assertRaises(ValueError):
                current.validate_preparation_selection(dict(report, **{name: value}), ROOT)

    def test_complete_product_observer_body_and_module_globals_are_retained(self):
        module = current.current
        before = dict(vars(module))
        old, new = module.product_scope(), current.product_scope()
        self.assertEqual(dict(vars(module)), before)
        self.assertIs(old['_current_preparation_selection'], module.validate_preparation_selection)
        self.assertIs(new['_current_preparation_selection'], current.validate_preparation_selection)
        for name in ('capture', 'main'):
            self.assertEqual(old[name].__code__.co_code, new[name].__code__.co_code)
            self.assertEqual(old[name].__code__.co_consts, new[name].__code__.co_consts)
            self.assertEqual(old[name].__code__.co_names, new[name].__code__.co_names)
        self.assertEqual(old['MAXIMUM_RECEIPT_BYTES'], new['MAXIMUM_RECEIPT_BYTES'])

    def test_all_original_eighteen_and_eleven_case_ids_remain_exact(self):
        read = lambda name: (ROOT / name).read_bytes()
        identities = current.original_control_ids(read)
        self.assertEqual(len(identities), len(set(identities)))
        self.assertEqual([sum(name.startswith(module + '.') for name in identities)
                          for module in current.CONTROL_MODULES], [18, 11])
        for module in current.CONTROL_MODULES:
            changed = module.replace('.', '/') + '.py'
            with self.assertRaises(ValueError):
                current.original_control_ids(lambda name: read(name) + (b'\n' if name == changed else b''))
        capture = current.previous.PhysicalInputs(ROOT)
        dependencies = current.retained_fixture_inputs(capture)
        self.assertEqual(len(dependencies), 14)
        omitted = {
            'docs/HIA_NDU_RANK_BINDING_NATIVE.md':
                {'bytes': 2808, 'sha256': '0180c949975c50c7ac87d09131c6a891dc229d505d6db4dc523aebb301b1b40b'},
            'docs/HIA_NDU_RANK_BINDING_NATIVE_QUALIFICATION.json':
                {'bytes': 5962, 'sha256': '6f5f25774511707f84627aaa1ff579685e3a43b31a3bf1acb4801354b89c327f'},
            'tools/qualify_hia_ndu_rank_binding.py':
                {'bytes': 12209, 'sha256': 'dd6c65f3ea23ffd54df8148d79c375ef4cff608d865de2c329f75c463b681f6a'},
        }
        self.assertEqual({name: current.pin(dependencies[name]) for name in omitted}, omitted)
        old_names = set(current.previous.fixture_names(capture))
        self.assertEqual(set(dependencies) - old_names, set(omitted))
        self.assertEqual(len(set(dependencies).intersection(old_names)), 11)
        replacements = current.composite.predecessors(capture.read)
        replacements[current.WORKFLOW] = current.workflow_predecessor(capture.read(current.WORKFLOW))
        with tempfile.TemporaryDirectory() as temporary:
            destination = Path(temporary) / 'source'
            records, declared = current.write_retained_fixture(capture, replacements, destination)
            self.assertEqual(set(records), old_names | set(omitted))
            self.assertEqual(set(declared), set(dependencies))
            for name, raw in dependencies.items():
                self.assertEqual((destination / name).read_bytes(), raw)
                self.assertEqual(records[name], (current.pin(raw), (ROOT / name).stat().st_mode & 0o7777))
            current.verify_retained_fixture(capture, records, destination)
            for changed in omitted:
                target = destination / changed
                raw = target.read_bytes()
                target.write_bytes(raw + b'\n')
                with self.subTest(terminal_input=changed), self.assertRaisesRegex(ValueError, re.escape(changed)):
                    current.verify_retained_fixture(capture, records, destination)
                target.write_bytes(raw)
            current.verify_retained_fixture(capture, records, destination)
        for changed in omitted:
            with patch.object(capture, 'read', lambda name: read(name) + (b'\n' if name == changed else b'')):
                with self.subTest(physical_input=changed), self.assertRaises(ValueError):
                    current.retained_fixture_inputs(capture)
        capture.verify()

    def test_source_only_support_does_not_enter_native_or_sdist_domains(self):
        profile = current.load_profile(ROOT)
        self.assertEqual(profile['scope'], 'complete-git-checkout-ci-observers')
        names = set(current.previous.splices._names((ROOT / 'MANIFEST.in').read_bytes()))
        names.update(current.previous.source_inventory((ROOT / 'tools/hia_selfhost_contract.py').read_bytes()))
        native = json.loads((ROOT / current.current.current.AUTHORITY).read_bytes())['paths']
        self.assertEqual(len(native), 1912)
        self.assertFalse(set(current.SUPPORT).intersection(names | set(native)))
        for name in current.ORIGINAL_PINS:
            self.assertEqual(current.current.pin((ROOT / name).read_bytes()), current.ORIGINAL_PINS[name])


if __name__ == '__main__':
    unittest.main(verbosity=2)
