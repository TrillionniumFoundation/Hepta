"""Source controls for the explicit M3 observer boundary, without native qualification."""
from copy import deepcopy
import json
from types import SimpleNamespace
import unittest

from experiments.hia_compiler_modules_v9_worker import run_mcp_qualification as observer


def same(left, right):
    return json.dumps(left, sort_keys=True, separators=(',', ':')) == json.dumps(
        right, sort_keys=True, separators=(',', ':'))


POLICY = SimpleNamespace(PROFILE='hia.current-v9-module-compiler-linux-x86_64.v1', same_json=same)
PIN = 'a' * 64


class Session:
    def __init__(self, installation, *, composition=None):
        producer = {'module_installation': deepcopy(installation), 'compiler_cold_report_sha256': None}
        if composition is not None:
            producer['native_core_installation'] = deepcopy(composition)
        self.compiler = {'backend': 'hia-selfhost', 'producer': deepcopy(producer)}
        self.backend = {'producer': deepcopy(producer), 'output_kinds': ['object'],
            'core_schemas': ['hepta.hia.program.v8', 'hepta.hia.program.v9'],
            **dict.fromkeys(('evaluate_supported', 'adopt_supported', 'rollback_supported',
                             'slot_status_supported', 'slot_invocation_supported'), False)}
        if composition is not None:
            self.backend.update(native_core_admission=True,
                primitive_core_declaration_and_body_policy_owner='HIA',
                hosted_primitive_core_declaration_and_body_policy=False,
                hosted_boundaries=deepcopy(composition['scope']['hosted_boundaries']))
        self.manifest = {'profile_manifests': {'compiler': 'compiler', 'backend': 'backend'}}

    def read_json(self, name):
        return deepcopy(getattr(self, name))


def legacy():
    return {'profile': POLICY.PROFILE, 'manifest_sha256': PIN, 'qualification': 'development',
        'scope': {'full_cold_qualification_passed': False, 'ordinary_cold_gate_replaced': False}}


def generation():
    return {'schema': 'hepta.audit.current-v9-generation-worker-installation.v1',
        'profile': observer.GENERATION_INSTALLATION_PROFILE, 'manifest_sha256': PIN,
        'qualification': 'development', 'source_map_sha256': 'b' * 64,
        'baseline_module_manifest_sha256': 'c' * 64,
        'generation': {'generation': 3, 'native_calls': 175, 'inputs_sha256': 'd' * 64,
                       'result_sha256': 'e' * 64},
        'scope': {'generation': 3, 'object_only_runtime': True, 'execution_authority': False,
            'full_cold_qualification_inherited': False, 'worker_complete_compiler_object_executions': 0}}


class GenerationalMcpObserverSourceTests(unittest.TestCase):
    def test_existing_module_and_core_profiles_preserve_their_original_scope(self):
        original = legacy()
        session = Session(original)
        self.assertEqual(observer.selected_profile(session, POLICY, PIN)['producer']['module_installation'],
                         original)
        composition = {'module_installation': original, 'native_helpers_sha256': 'f' * 64,
                       'scope': {'hosted_boundaries': ['strict-json', 'custody']}}
        session = Session(original, composition=composition)
        self.assertEqual(observer.selected_profile(session, POLICY, PIN, composition)['producer']
                         ['native_core_installation'], composition)

    def test_exact_m3_lineage_is_bound_without_requiring_m0_scope_fields(self):
        expected = generation()
        selected = observer.selected_profile(Session(expected), POLICY, PIN, generation=expected)
        self.assertEqual(selected['producer']['module_installation'], expected)
        self.assertNotIn('full_cold_qualification_passed', expected['scope'])

    def test_m3_rejects_same_issued_profiles_with_wrong_selected_lineage(self):
        expected = generation()
        for key in ('source_map_sha256', 'baseline_module_manifest_sha256'):
            with self.subTest(key=key):
                changed = deepcopy(expected)
                changed[key] = '0' * 64
                with self.assertRaises(RuntimeError):
                    observer.selected_profile(Session(changed), POLICY, PIN, generation=expected)
        for key in ('inputs_sha256', 'result_sha256', 'native_calls'):
            with self.subTest(key=key):
                changed = deepcopy(expected)
                changed['generation'][key] = 176 if key == 'native_calls' else '0' * 64
                with self.assertRaises(RuntimeError):
                    observer.selected_profile(Session(changed), POLICY, PIN, generation=expected)
        with self.assertRaises(RuntimeError):
            observer.selected_profile(Session(expected), POLICY, '0' * 64, generation=expected)

    def test_m3_does_not_admit_core_composition_or_another_generation_scope(self):
        expected = generation()
        with self.assertRaises(RuntimeError):
            observer.selected_profile(Session(expected), POLICY, PIN,
                                      composition={'module_installation': legacy()}, generation=expected)
        for field, value in (
            ('generation', 4), ('generation', 3.0), ('object_only_runtime', False),
            ('execution_authority', True), ('full_cold_qualification_inherited', True),
            ('worker_complete_compiler_object_executions', 1),
            ('worker_complete_compiler_object_executions', False),
        ):
            with self.subTest(field=field, value=value):
                changed = deepcopy(expected)
                changed['scope'][field] = value
                with self.assertRaises(RuntimeError):
                    observer.selected_profile(Session(changed), POLICY, PIN, generation=changed)
        changed = deepcopy(expected)
        changed['profile'] = POLICY.PROFILE
        with self.assertRaises(RuntimeError):
            observer.selected_profile(Session(changed), POLICY, PIN, generation=changed)

    def test_m3_still_requires_unexecuted_objects_and_identical_issued_producers(self):
        expected = generation()
        for field in ('evaluate_supported', 'adopt_supported', 'rollback_supported',
                      'slot_status_supported', 'slot_invocation_supported'):
            with self.subTest(field=field):
                session = Session(expected)
                session.backend[field] = True
                with self.assertRaises(RuntimeError):
                    observer.selected_profile(session, POLICY, PIN, generation=expected)
        session = Session(expected)
        session.backend['output_kinds'] = ['object', 'shared']
        with self.assertRaises(RuntimeError):
            observer.selected_profile(session, POLICY, PIN, generation=expected)
        session = Session(expected)
        session.backend['producer']['module_installation']['source_map_sha256'] = 'f' * 64
        with self.assertRaises(RuntimeError):
            observer.selected_profile(session, POLICY, PIN, generation=expected)
        session = Session(expected, composition={'scope': {'hosted_boundaries': []}})
        with self.assertRaises(RuntimeError):
            observer.selected_profile(session, POLICY, PIN, generation=expected)

    def test_old_module_scope_cannot_be_relabelled_as_a_generation(self):
        with self.assertRaises(RuntimeError):
            observer.selected_profile(Session(legacy()), POLICY, PIN, generation=generation())
        changed = legacy()
        changed['scope']['ordinary_cold_gate_replaced'] = True
        with self.assertRaises(RuntimeError):
            observer.selected_profile(Session(changed), POLICY, PIN)

    def test_m3_installation_has_no_internal_or_external_helper_pin(self):
        pins = dict(worker_sha256='a' * 64, backend_sha256='b' * 64, catalog_sha256='c' * 64)
        self.assertEqual(observer.operator_worker_pins(pins, None), pins)
        with self.assertRaises(RuntimeError):
            observer.operator_worker_pins({**pins, 'native_helpers_sha256': 'd' * 64}, None)
        translated = observer.operator_worker_pins(
            {**pins, 'native_helpers_sha256': 'd' * 64}, {'native_helpers_sha256': 'd' * 64})
        self.assertEqual(translated, {**pins, 'selfhost_module_native_helpers_sha256': 'd' * 64})


if __name__ == '__main__':
    unittest.main()
