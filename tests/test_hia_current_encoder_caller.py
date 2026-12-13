"""Direct controls for explicit actual caller inventory and source ownership."""
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_current_encoder_caller as current
from tools import hia_native_final_component_package as package
from tests import hia_current_caller_input_profile as caller

ROOT = Path(__file__).resolve().parents[1]


class CurrentEncoderCallerTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.domain = current.CurrentDomain()

    @classmethod
    def tearDownClass(cls):
        cls.domain.close()

    def scope(self):
        return current.current_scope(domain=self.domain)

    def test_actual_manifest_resources_and_complete_native_domain(self):
        domain = self.domain
        self.assertEqual(len(domain.native), current.SOURCE_PROFILES[domain.source_profile][0])
        self.assertEqual(len(domain.cold), current.SOURCE_PROFILES[domain.source_profile][1])
        self.assertEqual(len(domain.resources), 305)
        self.assertEqual(set(domain.manifest),
                         set(domain.resources) | set(domain.original_support) | set(domain.additional_support))
        self.assertTrue(domain.registered)
        self.assertFalse(set(current.SUPPORT).intersection(domain.native))
        self.assertFalse(any(current.QUALIFICATION.values()))
        domain.verify()

    def test_complete_original_plan_and_actual_unfiltered_current_inventory(self):
        with self.scope() as domain:
            suite, ids = current.load_original_suite(domain)
            self.assertEqual(suite.countTestCases(), 183)
            self.assertEqual(list(ids), domain.profile['test_ids'])
            report = current.current_caller_admission(domain)
            self.assertEqual(report['actual_current_methods'], 132)
            self.assertEqual(report['actual_unfiltered_ids'], domain.profile['ordinary_ids'])
            self.assertEqual(report['additional_current_ids'], domain.profile['ordinary_additions'])
            self.assertEqual(len(report['rejected_mutations']), 7)
            self.assertTrue(report['actual_source_admit_and_finish_completed'])
            self.assertFalse(report['runtime_methods_executed'])
            self.assertFalse(any(report['qualification'].values()))

    def test_unknown_relation_and_mixed_complete_agent_endpoints_fail(self):
        domain = self.domain
        original = domain.profile['agent_relation']
        for fault in ('bytes', 'path', 'missing-edit'):
            altered = deepcopy(original)
            if fault == 'bytes':
                altered['after']['sha256'] = '0' * 64
            elif fault == 'path':
                altered['path'] = 'tests/unreviewed.py'
            else:
                altered['edits'] = altered['edits'][1:]
            domain.profile['agent_relation'] = altered
            try:
                with self.subTest(fault=fault), self.assertRaises(ValueError):
                    domain.agent_previous()
            finally:
                domain.profile['agent_relation'] = original
        domain.verify()

    def test_registration_rejects_partial_and_duplicate_additions(self):
        for name in current.encoder.REGISTRATIONS:
            base = b'# explicit independent registration control\n'
            lines = [(('include ' + value + '\n') if name == 'MANIFEST.in'
                     else ("    '" + value + "',\n")).encode() for value in current.SUPPORT]
            self.assertEqual(current.registration_predecessor(name, base), base)
            self.assertEqual(current.registration_predecessor(name, base + b''.join(lines)), base)
            for raw in (base + lines[0], base + b''.join(lines) + lines[0]):
                with self.subTest(path=name), self.assertRaises(ValueError):
                    current.registration_predecessor(name, raw)
        with self.assertRaises(ValueError):
            current.registration_predecessor('../unreviewed', b'')

    def test_callbacks_cannot_substitute_historical_bytes_or_other_roots(self):
        with self.scope():
            selected = current.CurrentSelection(ROOT, read=lambda name: b'forged old source')
            with self.assertRaises(ValueError):
                selected.take(caller.CONTRACT)
            selected = current.CurrentSelection(ROOT)
            with self.assertRaises(ValueError):
                selected.retained_read('public', 'MANIFEST.in')
            with self.assertRaises(ValueError):
                current.CurrentSelection(ROOT / 'tests')
        with self.assertRaises(ValueError):
            current.CurrentSelection(ROOT)

    def test_scope_restores_source_bindings_on_success_and_body_error(self):
        before = (package.Selection, package.extend_caller_profile,
                  package.current_sdist_support, caller.original_resource_roles)
        for fail in (False, True):
            try:
                with self.scope() as domain:
                    self.assertIs(package.Selection, current.CurrentSelection)
                    self.assertEqual(caller.profile(current_package=True)['current_contract'],
                                     current.pin(domain.take(caller.CONTRACT)))
                    if fail:
                        raise RuntimeError('controlled current scope error')
            except RuntimeError as error:
                self.assertEqual(str(error), 'controlled current scope error')
            self.assertEqual((package.Selection, package.extend_caller_profile,
                              package.current_sdist_support, caller.original_resource_roles), before)

    def test_live_inventory_mutation_and_truncated_plan_are_rejected(self):
        domain = self.domain
        old = domain.native
        domain.native = old[:-1]
        try:
            with self.assertRaises(ValueError):
                domain.verify()
        finally:
            domain.native = old
        with self.scope():
            with self.assertRaises(ValueError):
                current.load_original_suite(domain, domain.profile['selectors'][:-1])
        domain.verify()

    def test_loaded_contract_function_cannot_substitute_unreviewed_result(self):
        from tools import build_hia_json_preflight as preflight
        with patch.object(preflight, 'current_sources', return_value={}):
            with self.assertRaises(ValueError):
                self.domain.current_contract()
        self.domain.verify()

    def test_actual_resource_bridge_and_role_comparison_restore(self):
        from tests import hia_native_final_resource_binding_scope as bindings
        from tests import hia_native_resource_bindings as original
        from hepta import hia_agent_contract as contract
        with self.scope():
            from tests import test_hia_agent_installed_resources as controls
            observer = bindings.CurrentResourceObserver(ROOT)
            observed = observer.observe(ROOT, original.EXPECTED_BUNDLED_SOURCE_BINDINGS)
            self.assertEqual(len(observed), 199)
            self.assertEqual(observer.report()['physical_resource_lookups'], 214)
            namespace = dict(vars(controls))
            saved = {name: namespace[name] for name in ('COMPILER_BUILD_FILES', 'RESOURCES', 'ROOT')}
            with current.current_resource_roles(namespace) as review:
                self.assertEqual(len(namespace['COMPILER_BUILD_FILES']), 1)
                self.assertEqual(len(contract.COMPILER_BUILD_FILES), 2)
                self.assertFalse(review['physical_capture_rewritten'])
            self.assertEqual({name: namespace[name] for name in saved}, saved)
            with self.assertRaises(ValueError):
                with current.current_resource_roles(namespace) as review:
                    review['current_product_execution_qualified'] = True
            self.assertEqual({name: namespace[name] for name in saved}, saved)


if __name__ == '__main__':
    unittest.main()
