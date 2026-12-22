"""Source controls for the explicit M3 observer boundary, without native qualification."""
from copy import deepcopy
import json
from pathlib import Path
import subprocess
import sys
import tempfile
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
        'linked_image_sha256': '1' * 64,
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


def generation_core(installation=None):
    installation = generation() if installation is None else installation
    return {'schema': observer.GENERATION_NATIVE_CORE_SCHEMA,
        'profile': observer.GENERATION_NATIVE_CORE_INSTALLATION_PROFILE,
        'qualification': 'development', 'manifest_sha256': 'f' * 64,
        'module_installation': deepcopy(installation), 'native_helpers_sha256': '2' * 64,
        'core_admission': {'compiler_sha256': installation['linked_image_sha256']},
        'scope': {'default_selected': False, 'release_qualified': False, 'execution_authority': False,
            'full_cold_qualification_inherited': False, 'original_generation_records_rewritten': False,
            'native_core_helpers': 1, 'baseline_m0_native_build_calls': 38,
            'generation_native_calls': 175, 'generation_installation_native_calls': 16,
            'core_native_compile_calls': 1, 'worker_complete_compiler_object_executions': 0,
            'output_kinds': ['object'], 'codegen_kinds': ['canonical'],
            'hosted_boundaries': ['strict decode', 'VerifiedProgram custody']}}


class GenerationalNativeCoreMcpObserverSourceTests(unittest.TestCase):
    def test_fourth_profile_requires_its_explicit_flag_and_exact_outer_identity(self):
        installation = generation()
        composition = generation_core(installation)
        session = Session(installation, composition=composition)
        selected = observer.selected_profile(session, POLICY, PIN, composition, installation,
                                              generation_core=True)
        self.assertEqual(selected['producer']['native_core_installation'], composition)
        for explicit in (False, None, 1):
            with self.subTest(explicit=explicit), self.assertRaises(RuntimeError):
                observer.selected_profile(session, POLICY, PIN, composition, installation,
                                          generation_core=explicit)
        with self.assertRaises(RuntimeError):
            observer.selected_profile(Session(installation), POLICY, PIN, generation=installation,
                                      generation_core=True)

    def test_fourth_profile_refuses_old_core_identity_and_cold_compiler_substitution(self):
        installation = generation()
        for field, value in (
            ('schema', 'hepta.audit.current-v9-module-native-core-installation.v1'),
            ('profile', 'hia.current-v9-module-native-core-compiler-linux-x86_64.v1'),
            ('qualification', 'release'),
        ):
            composition = generation_core(installation)
            composition[field] = value
            with self.subTest(field=field), self.assertRaises(RuntimeError):
                observer.selected_profile(Session(installation, composition=composition), POLICY, PIN,
                                          composition, installation, generation_core=True)
        composition = generation_core(installation)
        composition['core_admission']['compiler_sha256'] = '0' * 64
        with self.assertRaises(RuntimeError):
            observer.selected_profile(Session(installation, composition=composition), POLICY, PIN,
                                      composition, installation, generation_core=True)
        composition = generation_core(installation)
        composition['module_installation'] = legacy()
        with self.assertRaises(RuntimeError):
            observer.selected_profile(Session(installation, composition=composition), POLICY, PIN,
                                      composition, installation, generation_core=True)

    def test_fourth_profile_keeps_original_call_counts_and_object_only_authority(self):
        installation = generation()
        changes = [(name, True) for name in ('default_selected', 'release_qualified',
            'execution_authority', 'full_cold_qualification_inherited',
            'original_generation_records_rewritten')]
        changes += [('native_core_helpers', 2), ('baseline_m0_native_build_calls', 37),
            ('generation_native_calls', 174), ('generation_installation_native_calls', 15),
            ('core_native_compile_calls', True), ('worker_complete_compiler_object_executions', 1),
            ('worker_complete_compiler_object_executions', False),
            ('output_kinds', ['object', 'shared']), ('codegen_kinds', ['canonical', 'plan'])]
        for field, value in changes:
            composition = generation_core(installation)
            composition['scope'][field] = value
            with self.subTest(field=field, value=value), self.assertRaises(RuntimeError):
                observer.selected_profile(Session(installation, composition=composition), POLICY, PIN,
                                          composition, installation, generation_core=True)

    def test_fourth_profile_rejects_issued_lineage_drift_and_hosted_core_admission(self):
        installation = generation()
        composition = generation_core(installation)
        session = Session(installation, composition=composition)
        for issued in (session.compiler, session.backend):
            issued['producer']['native_core_installation']['module_installation']['generation']['native_calls'] = 176
        with self.assertRaises(RuntimeError):
            observer.selected_profile(session, POLICY, PIN, composition, installation, generation_core=True)
        for name, value in (('native_core_admission', False),
                            ('primitive_core_declaration_and_body_policy_owner', 'Python'),
                            ('hosted_primitive_core_declaration_and_body_policy', True)):
            session = Session(installation, composition=composition)
            session.backend[name] = value
            with self.subTest(name=name), self.assertRaises(RuntimeError):
                observer.selected_profile(session, POLICY, PIN, composition, installation, generation_core=True)

    def test_fourth_profile_translates_only_the_exact_internal_helper_identity(self):
        composition = generation_core()
        pins = dict(worker_sha256='a' * 64, backend_sha256='b' * 64, catalog_sha256='c' * 64)
        selected = observer.operator_worker_pins(
            {**pins, 'native_helpers_sha256': composition['native_helpers_sha256']}, composition)
        self.assertEqual(selected, {**pins, 'selfhost_module_native_helpers_sha256': '2' * 64})
        for supplied in (pins, {**pins, 'native_helpers_sha256': '0' * 64}):
            with self.subTest(supplied=supplied), self.assertRaises(RuntimeError):
                observer.operator_worker_pins(supplied, composition)

    def test_original_cli_advertises_the_fourth_explicit_profile(self):
        observed = subprocess.run([sys.executable, '-I', '-B', str(Path(observer.__file__)), '--help'],
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
        self.assertEqual(observed.returncode, 0, observed.stderr.decode())
        for profile in (observer.PROFILE, observer.NATIVE_CORE_PROFILE, observer.GENERATION_PROFILE,
                        observer.GENERATION_NATIVE_CORE_PROFILE):
            self.assertIn(profile.encode(), observed.stdout)

    def refusals(self, root, *, mutate=None, native_core=True):
        class Selection:
            checks = 0
            module_path = root / 'module-generation-manifest.json'
            module_selection = SimpleNamespace(sha256='b' * 64,
                value={'baseline_module_manifest': str(root / 'module-manifest.json'),
                       'baseline_module_manifest_sha256': 'c' * 64})
            value = module_selection.value

            def check(self):
                self.checks += 1

        selection, calls, records = Selection(), [], {}

        def owned(argv, **kwargs):
            calls.append((argv, kwargs))
            self.assertEqual(kwargs['qualification_seconds'], 45)
            self.assertEqual(kwargs['cwd'], root)
            self.assertEqual(kwargs['env'], {'PATH': '/usr/bin'})
            profile = argv[argv.index('--selfhost-module-profile') + 1]
            if '--hosted-scalar-object-profile' in argv:
                reason = 'hosted scalar object selection is exclusive with native helpers and selfhost selections'
            elif '--native-helpers-manifest' in argv or '--selfhost-execution-profile' in argv:
                reason = 'module compiler selection is exclusive with other producer, helper, delivery and execution selections'
            else:
                reason = {observer.PROFILE: 'E_HIA_MODULE_V9_INSTALLATION:',
                    observer.NATIVE_CORE_PROFILE: 'E_HIA_MODULE_V9_CORE_INSTALLATION:',
                    observer.GENERATION_PROFILE: 'E_HIA_MODULE_GENERATION_INSTALLATION:',
                    observer.GENERATION_NATIVE_CORE_PROFILE: 'E_HIA_MODULE_GENERATION_CORE_INSTALLATION:'}[profile]
            kwargs['stdout_path'].write_bytes(b'')
            kwargs['stderr_path'].write_text(reason + ' refused\n')
            result = {'returncode': 2, 'timed_out': False, 'exit_observed_before_deadline': True,
                'cleanup': {'complete': True, 'observed_echild': True, 'leader_reaped': True,
                            'remaining_direct_children': [], 'errors': []}}
            if mutate is not None:
                mutate(result, kwargs)
            return result

        manifest_name = 'module-generation-core-manifest.json' if native_core is True else 'module-generation-manifest.json'
        observer.generation_selection_refusals(selection, root / manifest_name, PIN,
            hepta=root, output=root, environment={'PATH': '/usr/bin'}, run_owned=owned,
            records=records, native_core=native_core)
        return selection, calls, records

    def test_fourth_refusals_use_original_owned_limits_and_all_foreign_manifest_branches(self):
        with tempfile.TemporaryDirectory(prefix='m3-core-observer-') as directory:
            selection, calls, records = self.refusals(Path(directory))
            self.assertEqual(selection.checks, 2)
            self.assertEqual(len(calls), 9)
            self.assertEqual(len(records), 9)
            self.assertIn('m3-core-with-m0-manifest', records)
            self.assertIn('m3-core-with-m3-manifest', records)
            self.assertIn('core-with-m3-core-manifest', records)
            self.assertTrue(all(row['mcp_call'] is False and row['admission_succeeded'] is False
                                for row in records.values()))
            first = calls[0][0]
            self.assertEqual(first[first.index('--selfhost-compiler-sha256') + 1], 'b' * 64)
            stale = next(argv for argv, _ in calls if '0' + 'a' * 63 in argv)
            self.assertIn(observer.GENERATION_NATIVE_CORE_PROFILE, stale)

    def test_refusal_failure_timeout_output_and_incomplete_reaping_are_not_success(self):
        mutations = (
            lambda row, paths: row.update(returncode=1),
            lambda row, paths: row.update(returncode=True),
            lambda row, paths: row.update(timed_out=True),
            lambda row, paths: row['cleanup'].update(observed_echild=False),
            lambda row, paths: paths['stdout_path'].write_bytes(b'unexpected'),
            lambda row, paths: paths['stderr_path'].write_bytes(b'wrong admission boundary'),
        )
        for index, mutate in enumerate(mutations):
            with self.subTest(index=index), tempfile.TemporaryDirectory(prefix='m3-core-refusal-') as directory:
                with self.assertRaises(RuntimeError):
                    self.refusals(Path(directory), mutate=mutate)

    def test_existing_m3_refusal_count_and_false_opt_in_are_preserved(self):
        with tempfile.TemporaryDirectory(prefix='m3-original-refusal-') as directory:
            selection, calls, records = self.refusals(Path(directory), native_core=False)
            self.assertEqual(selection.checks, 2)
            self.assertEqual(len(calls), 7)
            self.assertEqual(len(records), 7)
        with tempfile.TemporaryDirectory(prefix='m3-explicit-refusal-') as directory:
            with self.assertRaises(RuntimeError):
                self.refusals(Path(directory), native_core=1)


if __name__ == '__main__':
    unittest.main()
