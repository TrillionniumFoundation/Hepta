"""Actual current resource bridges and their strict independent observation."""
from pathlib import Path
from unittest.mock import patch
import unittest

from tests import hia_native_final_resource_binding_scope as current

ROOT = Path(__file__).resolve().parents[1]


class NativeFinalResourceBindingTests(unittest.TestCase):
    def test_actual_199_resources_and_all_214_production_lookups_are_observed(self):
        observed = current.CurrentResourceObserver(ROOT)
        actual = observed.observe(ROOT, current.original.EXPECTED_BUNDLED_SOURCE_BINDINGS)
        self.assertEqual(len(actual), 199)
        self.assertEqual(set(actual), set(current.contract.NATIVE_SOURCE_FILES))
        record = observed.report()
        self.assertEqual(record['runtime_resources'], 108)
        self.assertEqual(record['custody_resources'], 91)
        self.assertEqual(record['physical_resource_lookups'], 214)
        repeated = {name: value for name, value in record['lookup_multiplicities'].items() if value > 1}
        self.assertEqual(len(repeated), 15)
        self.assertEqual(set(repeated.values()), {2})
        for field in ('old_246_controls_execution_claimed', 'physical_capture_rewritten',
                      'whole_native_delivery_qualified', 'installed_worker_qualified'):
            self.assertIs(record[field], False)

    def test_complete_old_observer_and_its_original_246_domain_remain_intact(self):
        raw = (ROOT / current.OBSERVER).read_bytes()
        self.assertEqual(current.pin(raw), current.ORIGINAL_PIN)
        current.program(raw)
        with self.assertRaisesRegex(ValueError, 'complete original resource observer differs'):
            current.program(raw + b'\n')
        self.assertEqual(len(current.original.CUSTODY_NATIVE_RESOURCES), 138)
        with self.assertRaises(AssertionError):
            current.original.observe_native_source_bindings(
                ROOT, current.original.EXPECTED_BUNDLED_SOURCE_BINDINGS)
        self.assertEqual((ROOT / current.OBSERVER).read_bytes(), raw)

    def test_changed_actual_source_callbacks_and_runtime_roles_refuse(self):
        name = current.ADDITIONS[-1]
        def changed(path):
            raw = (ROOT / path).read_bytes()
            return raw + b'\n' if path == name else raw
        with self.assertRaisesRegex(ValueError, 'callback differs from actual physical bytes'):
            current.CurrentResourceObserver(ROOT, read=changed)
        with patch.object(current.contract, 'NATIVE_SOURCE_FILES', current.contract.NATIVE_SOURCE_FILES[:-1]):
            with self.assertRaisesRegex(ValueError, 'loaded current resource roles differ'):
                current.CurrentResourceObserver(ROOT)

    def test_late_producer_binding_and_declared_lookup_mutations_refuse(self):
        selected = current.CurrentResourceObserver(ROOT)
        with patch.object(current.contract, 'installation_manifest', lambda: {}):
            with self.assertRaisesRegex(ValueError, 'namespace changed'):
                selected.observe(ROOT, current.original.EXPECTED_BUNDLED_SOURCE_BINDINGS)
        selected.verify()
        selected.expected[current.ADDITIONS[0]] += 1
        with self.assertRaisesRegex(ValueError, 'observation domain changed'):
            selected.observe(ROOT, current.original.EXPECTED_BUNDLED_SOURCE_BINDINGS)

    def test_explicit_default_scope_restores_the_original_function_after_success_and_error(self):
        original = current.original.observe_native_source_bindings
        with current.current_binding_scope({'ROOT': ROOT}) as selected:
            actual = current.original.observe_native_source_bindings(
                ROOT, current.original.EXPECTED_BUNDLED_SOURCE_BINDINGS)
            self.assertEqual(len(actual), 199)
            self.assertEqual(selected.report()['observed_resources'], 199)
        self.assertIs(current.original.observe_native_source_bindings, original)
        with self.assertRaisesRegex(RuntimeError, 'controlled source failure'):
            with current.current_binding_scope({'ROOT': ROOT}):
                raise RuntimeError('controlled source failure')
        self.assertIs(current.original.observe_native_source_bindings, original)

    def test_record_copy_and_internal_qualification_mutation_are_independent(self):
        selected = current.CurrentResourceObserver(ROOT)
        selected.observe(ROOT, current.original.EXPECTED_BUNDLED_SOURCE_BINDINGS)
        detached = selected.report()
        detached['installed_worker_qualified'] = True
        self.assertFalse(selected.report()['installed_worker_qualified'])
        with self.assertRaisesRegex(ValueError, 'observation already completed'):
            selected.observe(ROOT, current.original.EXPECTED_BUNDLED_SOURCE_BINDINGS)
        selected._record['installed_worker_qualified'] = True
        with self.assertRaisesRegex(ValueError, 'observation record changed'):
            selected.report()

    def test_scope_exit_refuses_foreign_namespace_mutation_and_restores_owned_alias(self):
        original = current.original.observe_native_source_bindings
        custody = current.original.CUSTODY_NATIVE_RESOURCES
        try:
            with self.assertRaisesRegex(ValueError, 'namespace changed'):
                with current.current_binding_scope({'ROOT': ROOT}):
                    current.original.CUSTODY_NATIVE_RESOURCES = custody[:-1]
                    raise RuntimeError('controlled foreign binding mutation')
            self.assertIs(current.original.observe_native_source_bindings, original)
        finally:
            current.original.CUSTODY_NATIVE_RESOURCES = custody

    def test_current_role_comparison_keeps_both_actual_compilers_and_all_other_roles(self):
        from tests import hia_current_caller_input_profile as history
        from tests import hia_retained_solver_contract_data as solver
        selected = current.package.Selection(ROOT)
        raw = selected.base_read(current.AGENT)
        roles = history.roles(raw)
        namespace = dict(roles, ROOT=ROOT, RESOURCES=history.resources(roles))
        saved = dict(namespace)
        comparison = current._compiler_comparison(selected, raw)
        self.assertEqual(comparison.replace(solver.COMPILER_PRIOR, solver.COMPILER_CURRENT, 1), raw)
        with self.assertRaisesRegex(ValueError, 'complete current source differs'):
            solver.solver_source_predecessor(raw)
        with self.assertRaisesRegex(ValueError, 'complete physical source'):
            current._compiler_comparison(selected, raw + b'\n')
        with current.current_resource_roles(namespace) as review:
            self.assertEqual(namespace['COMPILER_BUILD_FILES'], current.COMPILER_INPUTS[:1])
            self.assertEqual(current.contract.COMPILER_BUILD_FILES, current.COMPILER_INPUTS)
            for name in history.ROLE_NAMES:
                if name != 'COMPILER_BUILD_FILES':
                    self.assertEqual(namespace[name], roles[name])
            self.assertEqual(review['scope'],
                             'EXPLICIT_CURRENT_RESOURCES_CLOSED_COMPILER_ASSERTION_DATA')
            self.assertEqual(review['complete_retained_comparison'], current.pin(comparison))
            self.assertEqual(review['complete_physical_sources'][current.AGENT], current.pin(raw))
            for name in ('physical_capture_rewritten', 'current_product_execution_qualified',
                         'historical_assertions_changed', 'whole_native_stack_qualified'):
                self.assertFalse(review[name])
        self.assertEqual(namespace, saved)
        selected.verify()

    def test_current_role_comparison_restores_test_data_on_error_and_rejects_changed_roles(self):
        from tests import hia_current_caller_input_profile as history
        roles = history.roles((ROOT / current.AGENT).read_bytes())
        namespace = dict(roles, ROOT=ROOT, RESOURCES=history.resources(roles))
        saved = dict(namespace)
        with self.assertRaisesRegex(RuntimeError, 'controlled role failure'):
            with current.current_resource_roles(namespace):
                raise RuntimeError('controlled role failure')
        self.assertEqual(namespace, saved)
        namespace['NATIVE_SOURCE_FILES'] = namespace['NATIVE_SOURCE_FILES'][:-1]
        with self.assertRaisesRegex(ValueError, 'declarations differ from actual source'):
            with current.current_resource_roles(namespace):
                self.fail('altered source declaration accepted')


if __name__ == '__main__':
    unittest.main()
