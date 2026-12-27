"""Source controls for the explicit M3 observer boundary, without native qualification."""
from copy import deepcopy
import ast
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from experiments.hia_compiler_modules_v9_worker import run_mcp_qualification as observer


def same(left, right):
    return json.dumps(left, sort_keys=True, separators=(',', ':')) == json.dumps(
        right, sort_keys=True, separators=(',', ':'))


POLICY = SimpleNamespace(PROFILE='hia.current-v9-module-compiler-linux-x86_64.v1', same_json=same)
PIN = 'a' * 64


class CapacityV97GenerationContractTests(unittest.TestCase):
    def test_exact_profile_routing_and_rejection_before_observation(self):
        from unittest.mock import patch
        from experiments.hia_compiler_modules_v9_worker.capacity_v97 import run_worker_qualification as local
        from hepta import hia_module_compiler_v9_generation_producer as m3
        from hepta import hia_module_compiler_v9_generation_core_producer as core
        from hepta import hia_module_compiler_v9_generation_json_producer as private
        self.assertEqual(observer.GENERATION_PROFILES,
                         (m3.WORKER_PROFILE, core.WORKER_PROFILE, private.WORKER_PROFILE))
        self.assertEqual(observer.GENERATION_NATIVE_CORE_SCHEMA, core.SCHEMA)
        self.assertEqual(observer.GENERATION_NATIVE_JSON_CORE_SCHEMA, private.SCHEMA)
        for index, name in enumerate(observer.GENERATION_PROFILES):
            self.assertIn("capacity-v97-generational-",name)
            with patch.object(local, "_observe") as dispatch:
                local.run_generation("manifest", PIN, "output", profile=name)
                dispatch.assert_called_once_with("manifest", PIN, "output", native_core=index>0,
                                                 generational=True, native_json=index==2)
        with patch.object(local, "_observe", side_effect=AssertionError("unadmitted profile")):
            for name in (None, 1, [], observer.PROFILE, observer.CAPACITY_V97_PROFILE,
                         observer.CAPACITY_V97_NATIVE_CORE_PROFILE, *(
                             name.replace("capacity-v97-", "") for name in observer.GENERATION_PROFILES)):
                with self.subTest(profile=name), self.assertRaisesRegex(ValueError, "explicit capacity-v97"):
                    local.run_generation("manifest", PIN, "output", profile=name)

    def test_current_complete_compiler_bytes_and_generation_bindings(self):
        from hepta.hia_agent_assembly import assemble_program
        from hepta import hia_module_compiler_v9_generation_producer as m3
        from hepta import hia_module_compiler_v9_generation_core_producer as core
        from hepta import hia_module_compiler_v9_generation_json_producer as private
        from experiments.hia_compiler_modules_v9_generations import run
        self.assertEqual((run.SCHEMA, run.PROFILE), (m3.GEN_SCHEMA, m3.GEN_PROFILE))
        self.assertEqual((m3.PROFILE, core.PROFILE, private.PROFILE),
                         (observer.GENERATION_INSTALLATION_PROFILE,
                          observer.GENERATION_NATIVE_CORE_INSTALLATION_PROFILE,
                          observer.GENERATION_NATIVE_JSON_CORE_INSTALLATION_PROFILE))
        raw = (m3.ROOT / "examples/hia_bootstrap/selfhost.hepta").read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), m3.module.SOURCE_SHA)
        compiled = assemble_program(raw)
        self.assertEqual(compiled.sha256, observer.CAPACITY_V97_COMPLETE_CORE_SHA256)
        self.assertEqual(len(compiled.canonical_bytes), observer.CAPACITY_V97_COMPLETE_CORE_BYTES)
        self.assertNotEqual(compiled.sha256, observer.COMPLETE_CORE_SHA256)
        self.assertNotEqual(compiled.sha256, observer.CAPACITY_V96_COMPLETE_CORE_SHA256)


    def test_both_native_controls_use_the_frozen_v97_core_and_reject_previous_pins(self):
        from unittest.mock import patch
        from experiments.hia_compiler_modules_v9_generations import run_core_controls as core
        from experiments.hia_compiler_modules_v9_generations import run_json_core_controls as private
        checked, document, facts = private.original_complete()
        self.assertEqual(facts['canonical_core_sha256'], observer.CAPACITY_V97_COMPLETE_CORE_SHA256)
        self.assertEqual(facts['canonical_core_bytes'], observer.CAPACITY_V97_COMPLETE_CORE_BYTES)
        self.assertEqual(core.validate_complete_compiler(checked), (document, (126, 1520, 8057)))
        for key, value in [('COMPLETE_COMPILER_CORE_SHA256', observer.CAPACITY_V96_COMPLETE_CORE_SHA256),
                           ('COMPLETE_COMPILER_CORE_SHA256', observer.COMPLETE_CORE_SHA256),
                           ('COMPLETE_COMPILER_CORE_BYTES', observer.COMPLETE_CORE_BYTES)]:
            with (self.subTest(field=key, value=value), patch.object(core.reference, key, value),
                  self.assertRaisesRegex(core.policy.SelfhostBuildRejected, 'compiler bodies changed')):
                core.validate_complete_compiler(checked)

    def test_refused_child_does_not_imply_timeout(self):
        from experiments.hia_compiler_modules_v9_generations.run_core_controls import case_failure
        result = case_failure("complete", dict(status="QUALIFICATION_FAILED", returncode=1,
                                                timed_out=False, exit_observed_before_deadline=True))
        for field in ("complete", "QUALIFICATION_FAILED", "returncode=1", "timed_out=False",
                      "exit_observed_before_deadline=True"):
            self.assertIn(field, result)


class ReportPublicationTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.path = Path(temp.name) / 'report.json'
        self.value = {'status': 'STARTED', 'transport_sessions': [{'protocol': [
            {'request': {'id': 1, 'params': {'arguments': {'inline': '原始字节'}}},
             'response': {'value': None, 'adopted': False, 'tag': 2**64 - 1}}]}]}
        self.flags = []

    def write(self, path, value, *, compact=False):
        self.flags.append(compact)
        layout = {'separators': (',', ':')} if compact else {'indent': 2}
        path.write_text(json.dumps(value, sort_keys=True, ensure_ascii=False, **layout) + '\n')

    def test_complete_intermediate_snapshots_and_original_final_bytes(self):
        observer.publish_report(self.path, self.value, self.write)
        first = self.path.read_bytes()
        self.assertEqual(json.loads(first), self.value)
        self.value['status'] = 'PASS'
        observer.publish_report(self.path, self.value, self.write)
        self.assertEqual(self.value['status'], 'PASS')
        self.assertEqual(self.path.read_bytes(), first)
        for errors in (None, ['owner incomplete']):
            with self.assertRaisesRegex(RuntimeError, 'cleanup'):
                observer.publish_report(self.path, {**self.value, 'cleanup_errors': errors}, self.write, final=True)
        self.value['cleanup_errors'] = []
        observer.publish_report(self.path, self.value, self.write, final=True)
        self.assertEqual(self.flags, [True, True, False])
        self.assertEqual(self.path.read_text(), json.dumps(self.value, sort_keys=True,
            ensure_ascii=False, indent=2) + '\n')

    def test_failed_write_or_publication_preserves_prior_complete_report(self):
        observer.publish_report(self.path, self.value, self.write)
        first = self.path.read_bytes()
        def partial(staged, _value, *, compact=False):
            staged.write_bytes(b'{"status":')
            self.assertEqual(self.path.read_bytes(), first)
            raise OSError('file sync failed')
        with self.assertRaisesRegex(OSError, 'sync failed'):
            observer.publish_report(self.path, self.value, partial)
        with patch.object(observer.os, 'replace', side_effect=OSError('replace failed')), self.assertRaisesRegex(
                OSError, 'replace failed'):
            observer.publish_report(self.path, {'status': 'HOLD'}, self.write, final=True)
        self.assertEqual(self.path.read_bytes(), first)
        self.assertEqual(list(self.path.parent.iterdir()), [self.path])

    def test_older_writer_receives_all_observations_and_hold(self):
        self.value['status'] = 'HOLD'
        observer.publish_report(self.path, self.value, lambda path, value: self.write(path, value))
        self.assertEqual(self.flags, [False])
        self.assertEqual(json.loads(self.path.read_bytes()), self.value)


class CurrentWireCatalogTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.source = (Path(__file__).resolve().parents[1]
            / 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes()
        cls.pin = sha256(cls.source).hexdigest()
        cls.catalog = json.loads(cls.source)

    def check(self, source=None, runtime=None, pin=None):
        return observer.checked_wire_catalog(
            self.source if source is None else source,
            self.source if runtime is None else runtime,
            self.pin if pin is None else pin)

    def encoded(self, value):
        return json.dumps(value, sort_keys=True, separators=(',', ':')).encode()

    def test_actual_selected_catalog_admits_without_a_second_historical_pin(self):
        catalog = self.check()
        self.assertEqual(catalog, self.catalog)
        imported = next(tool for tool in catalog['tools'] if tool['name'] == 'hia_candidate')
        alternatives = imported['inputSchema']['properties']['change']['oneOf']
        formats = next(choice['properties']['format']['enum'] for choice in alternatives
                       if choice['properties']['kind'].get('const') == 'import')
        self.assertIn('core-json', formats)
        self.assertIn('hia-asm.v2', formats)
        observer.check_published_hia_schemas(catalog, deepcopy(catalog['tools']))

    def test_stale_worker_and_different_runtime_bytes_remain_refused(self):
        historical = '28673df88e8a1af7403b68c200f6c39df3f63bc9b3b491e349db07326395be2f'
        for pin in (historical, '0' * 64, self.pin.upper(), None, True):
            with self.subTest(pin=pin), self.assertRaisesRegex(RuntimeError, 'Worker installation'):
                observer.checked_wire_catalog(self.source, self.source, pin)
        with self.assertRaisesRegex(RuntimeError, 'source trees'):
            self.check(runtime=self.source + b'\n')

    def test_matching_digests_do_not_replace_catalog_schema_admission(self):
        alternatives = []
        wrong_schema = deepcopy(self.catalog)
        wrong_schema['schema'] = 'unreviewed.catalog.v1'
        alternatives.append(wrong_schema)
        missing = deepcopy(self.catalog)
        missing['tools'].pop()
        alternatives.append(missing)
        duplicate = deepcopy(self.catalog)
        duplicate['tools'][-1] = deepcopy(duplicate['tools'][0])
        alternatives.append(duplicate)
        untyped = deepcopy(self.catalog)
        untyped['tools'][0]['outputSchema'] = None
        alternatives.append(untyped)
        for catalog in alternatives:
            raw = self.encoded(catalog)
            with self.subTest(schema=catalog.get('schema')), self.assertRaises(RuntimeError):
                observer.checked_wire_catalog(raw, raw, sha256(raw).hexdigest())

    def test_duplicate_json_members_and_non_json_numbers_remain_refused(self):
        duplicate = self.source.replace(b'"schema":', b'"schema":"ignored","schema":', 1)
        nonfinite = self.source.replace(b'"schema":', b'"unreviewed":NaN,"schema":', 1)
        for raw in (duplicate, nonfinite):
            with self.subTest(raw_bytes=len(raw)), self.assertRaises(RuntimeError):
                observer.checked_wire_catalog(raw, raw, sha256(raw).hexdigest())

    def test_live_tools_must_publish_all_exact_input_and_output_schemas(self):
        observer.check_published_hia_schemas(self.catalog,
            [{'name': 'process_status'}, *deepcopy(self.catalog['tools'])])
        for index in range(len(self.catalog['tools'])):
            for field in ('description', 'inputSchema', 'outputSchema'):
                published = deepcopy(self.catalog['tools'])
                published[index][field] = 'drift' if field == 'description' else {'type': 'object'}
                with self.subTest(index=index, field=field), self.assertRaisesRegex(
                        RuntimeError, 'tools/list changed'):
                    observer.check_published_hia_schemas(self.catalog, published)

    def test_live_tool_names_cannot_hide_duplicates_or_unknown_hia_entries(self):
        original = deepcopy(self.catalog['tools'])
        for published in (original[:-1], [*original, original[0]],
                          [*original, {'name': 'hia_unreviewed'}],
                          [*original[:-1], original[0]]):
            with self.subTest(count=len(published)), self.assertRaises(RuntimeError):
                observer.check_published_hia_schemas(self.catalog, published)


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
    return {'schema': 'hepta.audit.current-v9-capacity-v97-generation-worker-installation.v1',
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
                    observer.CAPACITY_V97_PROFILE: 'E_HIA_MODULE_V9_CAPACITY_V97_INSTALLATION:',
                    observer.CAPACITY_V97_NATIVE_CORE_PROFILE: 'E_HIA_MODULE_V9_CAPACITY_V97_CORE_INSTALLATION:',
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
            self.assertEqual(len(calls), 11)
            self.assertEqual(len(records), 11)
            self.assertIn('capacity-v97-m0-with-generation-manifest', records)
            self.assertIn('capacity-v97-core-with-generation-manifest', records)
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

    def test_m3_refusals_cover_current_capacity_and_false_opt_in_is_refused(self):
        with tempfile.TemporaryDirectory(prefix='m3-original-refusal-') as directory:
            selection, calls, records = self.refusals(Path(directory), native_core=False)
            self.assertEqual(selection.checks, 2)
            self.assertEqual(len(calls), 9)
            self.assertEqual(len(records), 9)
            self.assertIn('capacity-v97-m0-with-generation-manifest', records)
            self.assertIn('capacity-v97-core-with-generation-manifest', records)
        with tempfile.TemporaryDirectory(prefix='m3-explicit-refusal-') as directory:
            with self.assertRaises(RuntimeError):
                self.refusals(Path(directory), native_core=1)


def generation_json_fixture():
    installation = generation()
    composition = generation_core(installation)
    composition['core_admission'].update(schema='hepta.hia.core-admission-native.v1',
        manifest_sha256='3' * 64, source_sha256='4' * 64, image_sha256='5' * 64)
    owners = {'compiler_sha256': installation['linked_image_sha256']}
    for role, schema, digit in (
        ('json_decode_identity', 'hepta.hia.json-decode-native.v1', '6'),
        ('json_canonical_identity', 'hepta.hia.json-canonical-native.v1', '7'),
        ('core_admission_identity', 'hepta.hia.core-admission-native.v1', '8'),
    ):
        owner = {'schema': schema, 'host': 'linux-x86_64-lp64',
            'manifest_path': '/installation/' + role + '.manifest.json',
            'manifest_sha256': digit * 64, 'source_sha256': digit * 64,
            'image_path': '/installation/' + role + '.image.bin', 'image_sha256': digit * 64,
            'compiler_sha256': owners['compiler_sha256']}
        if role == 'core_admission_identity':
            owner.update(composition['core_admission'])
        owners[role] = owner
    selected = {'schema': observer.GENERATION_NATIVE_JSON_CORE_SCHEMA,
        'profile': observer.GENERATION_NATIVE_JSON_CORE_INSTALLATION_PROFILE,
        'manifest_sha256': '9' * 64, 'source_map_sha256': 'a' * 64,
        'qualification': 'development', 'native_core_installation': deepcopy(composition),
        'private_json_owner_descriptor_sha256': 'b' * 64, 'owner_binding': owners,
        'scope': {'default_selected': False, 'release_qualified': False, 'execution_authority': False,
            'json_environment_selectors': False, 'original_generation_records_rewritten': False,
            'retained_observation_restores_physical_custody': False, 'whole_worker_self_hosted': False,
            'general_refinement_proved': False, 'full_cold_qualification_inherited': False,
            'native_json_owners': 2, 'native_core_owners': 1,
            'baseline_m0_native_build_calls': 38, 'generation_native_calls': 175,
            'generation_installation_native_calls': 16, 'core_native_compile_calls': 1,
            'json_native_compile_calls': 2, 'worker_complete_compiler_object_executions': 0,
            'raw_bytes_limit': 8 << 20, 'raw_nodes_limit': 262144, 'edit_depth_limit': 128,
            'core_depth_limit': 64, 'output_kinds': ['object'], 'codegen_kinds': ['canonical'],
            'primitive_schemas': ['hepta.hia.program.v8', 'hepta.hia.program.v9'],
            'raw_artifact_callers': ['agent_program', 'agent_candidate_import'],
            'hosted_boundaries': ['RPC and metadata JSON', 'VerifiedProgram custody'],
            'successful_raw_intake_completed_calls': {'json_decode': 3, 'json_canonical': 1,
                                                     'core_admission': 1}}}
    session = Session(installation, composition=composition)
    for profile in (session.compiler, session.backend):
        profile['producer']['native_json_installation'] = deepcopy(selected)
    session.backend.update(native_raw_core_json_intake=True, json_environment_selectors=False,
        private_json_owner_descriptor_sha256=selected['private_json_owner_descriptor_sha256'],
        hosted_boundaries=deepcopy(selected['scope']['hosted_boundaries']))
    return installation, composition, selected, session


class GenerationalPrivateJsonMcpObserverSourceTests(unittest.TestCase):
    def selected(self, installation, composition, selected, session, *, generation_core=True):
        return observer.selected_profile(session, POLICY, PIN, composition, installation,
            generation_core=generation_core, json_composition=selected)

    def test_fifth_issued_profile_binds_exact_outer_identity_and_three_original_owners(self):
        installation, composition, selected, session = generation_json_fixture()
        observed = self.selected(installation, composition, selected, session)
        self.assertEqual(observed['producer']['native_json_installation'], selected)
        self.assertEqual(set(selected['owner_binding']), {'compiler_sha256', 'json_decode_identity',
            'json_canonical_identity', 'core_admission_identity'})
        for explicit in (False, None, 1):
            with self.subTest(explicit=explicit), self.assertRaises(RuntimeError):
                self.selected(installation, composition, selected, session, generation_core=explicit)
        with self.assertRaises(RuntimeError):
            observer.selected_profile(session, POLICY, PIN, composition, installation, generation_core=True)

    def test_fifth_rejects_old_four_profile_identities_and_unselected_json_authority(self):
        installation, composition, selected, _session = generation_json_fixture()
        foreign_sessions = [Session(legacy()),
            Session(legacy(), composition={'module_installation': legacy(),
                'scope': {'hosted_boundaries': []}}),
            Session(installation), Session(installation, composition=composition)]
        for session in foreign_sessions:
            with self.subTest(profile=session.compiler), self.assertRaises(RuntimeError):
                self.selected(installation, composition, selected, session)
        for name, value in (('schema', observer.GENERATION_NATIVE_CORE_SCHEMA),
                            ('profile', observer.GENERATION_NATIVE_CORE_INSTALLATION_PROFILE),
                            ('qualification', 'release')):
            installation, composition, changed, session = generation_json_fixture()
            changed[name] = value
            with self.subTest(name=name), self.assertRaises(RuntimeError):
                self.selected(installation, composition, changed, session)
        installation, composition, selected, session = generation_json_fixture()
        selected['native_core_installation']['module_installation'] = legacy()
        with self.assertRaises(RuntimeError):
            self.selected(installation, composition, selected, session)

    def test_fifth_rejects_missing_extra_relabelled_or_different_compiler_owner(self):
        changes = (
            lambda selected: selected['owner_binding'].pop('json_decode_identity'),
            lambda selected: selected['owner_binding'].update(extra={}),
            lambda selected: selected['owner_binding'].update(compiler_sha256='0' * 64),
            lambda selected: selected['owner_binding']['json_decode_identity'].update(
                schema='hepta.hia.json-canonical-native.v1'),
            lambda selected: selected['owner_binding']['json_canonical_identity'].update(
                compiler_sha256='0' * 64),
            lambda selected: selected['owner_binding']['core_admission_identity'].update(
                image_sha256='0' * 64),
            lambda selected: selected['owner_binding']['json_decode_identity'].update(
                manifest_sha256=False),
            lambda selected: selected['owner_binding']['json_decode_identity'].update(
                image_path='relative/image'),
            lambda selected: selected['owner_binding']['json_decode_identity'].update(extra=True),
        )
        for index, change in enumerate(changes):
            installation, composition, selected, session = generation_json_fixture()
            change(selected)
            with self.subTest(index=index), self.assertRaises(RuntimeError):
                self.selected(installation, composition, selected, session)

    def test_fifth_keeps_original_lineage_completed_call_counts_and_no_execution(self):
        modifications = [(name, True) for name in ('default_selected', 'release_qualified',
            'execution_authority', 'json_environment_selectors', 'whole_worker_self_hosted',
            'full_cold_qualification_inherited', 'retained_observation_restores_physical_custody')]
        modifications += [('native_json_owners', 1), ('native_core_owners', True),
            ('generation_native_calls', 174), ('generation_installation_native_calls', 15),
            ('core_native_compile_calls', 0), ('json_native_compile_calls', 1),
            ('raw_bytes_limit', (8 << 20) + 1), ('edit_depth_limit', 129),
            ('worker_complete_compiler_object_executions', 1), ('output_kinds', ['shared'])]
        for name, value in modifications:
            installation, composition, selected, session = generation_json_fixture()
            selected['scope'][name] = value
            with self.subTest(name=name), self.assertRaises(RuntimeError):
                self.selected(installation, composition, selected, session)
        for value in ({'json_decode': 3, 'json_canonical': True, 'core_admission': 1},
                      {'json_decode': 2, 'json_canonical': 1, 'core_admission': 1}):
            installation, composition, selected, session = generation_json_fixture()
            selected['scope']['successful_raw_intake_completed_calls'] = value
            with self.subTest(value=value), self.assertRaises(RuntimeError):
                self.selected(installation, composition, selected, session)

    def test_fifth_rejects_issued_descriptor_owner_and_hosted_backend_drift(self):
        for name, value in (('native_raw_core_json_intake', False),
                            ('json_environment_selectors', True),
                            ('private_json_owner_descriptor_sha256', '0' * 64),
                            ('hosted_boundaries', [])):
            installation, composition, selected, session = generation_json_fixture()
            session.backend[name] = value
            with self.subTest(name=name), self.assertRaises(RuntimeError):
                self.selected(installation, composition, selected, session)
        installation, composition, selected, session = generation_json_fixture()
        for profile in (session.compiler, session.backend):
            profile['producer']['native_json_installation']['owner_binding']['json_decode_identity']['image_sha256'] = '0' * 64
        with self.assertRaises(RuntimeError):
            self.selected(installation, composition, selected, session)

    def test_fifth_preserves_the_single_core_helper_pin_instead_of_json_descriptor(self):
        _installation, composition, selected, _session = generation_json_fixture()
        pins = dict(worker_sha256='a' * 64, backend_sha256='b' * 64, catalog_sha256='c' * 64)
        expected = {**pins, 'native_helpers_sha256': composition['native_helpers_sha256']}
        self.assertEqual(observer.operator_worker_pins(expected, composition),
            {**pins, 'selfhost_module_native_helpers_sha256': composition['native_helpers_sha256']})
        for replacement in (selected['private_json_owner_descriptor_sha256'],
                            selected['owner_binding']['json_decode_identity']['manifest_sha256']):
            with self.subTest(replacement=replacement), self.assertRaises(RuntimeError):
                observer.operator_worker_pins({**pins, 'native_helpers_sha256': replacement}, composition)

    def raw_call_fixture(self):
        from hashlib import sha256
        from hepta.hia_core_json_intake_native import STAGES
        from hepta.hia_module_core_json_intake import OBSERVATION_SCHEMA, ADMISSION_SCHEMA, PROFILE
        _installation, _composition, selected, _issued = generation_json_fixture()
        raw = b'{"functions":[],"schema":"hepta.hia.program.v9"}'
        program = SimpleNamespace(canonical_bytes=raw)
        candidate = {'id': 'candidate', 'uri': 'artifact://candidate', 'sha256': sha256(raw).hexdigest()}
        artifact = {**candidate, 'id': 'original', 'uri': 'artifact://original'}
        owners = selected['owner_binding']
        def observation(caller, reference, scope):
            stages = []
            roles = ('json_decode_identity', 'json_decode_identity', 'json_canonical_identity',
                     'json_decode_identity', 'core_admission_identity')
            for index, (stage, role) in enumerate(zip(STAGES, roles, strict=True)):
                stages.append({'stage': stage, 'owner_role': role, 'input_sha256': sha256(raw).hexdigest(),
                    'input_bytes': len(raw), 'max_nodes': 262144 if index < 4 else None,
                    'max_depth': (128 if index == 0 else 64) if index < 4 else None,
                    'api_completed': True, 'output_sha256': sha256(raw).hexdigest() if index == 2 else None,
                    'output_bytes': len(raw) if index == 2 else None})
            admission = {'schema': ADMISSION_SCHEMA, 'observation_scope': scope, 'invocation': 1,
                'canonical_core_sha256': sha256(raw).hexdigest(), 'canonical_bytes': len(raw),
                'native_entry_completed': True, 'return_status': 0, 'owner_binding': deepcopy(owners)}
            return {'schema': OBSERVATION_SCHEMA, 'owner_profile': PROFILE, 'observation_scope': scope,
                'invocation': 1, 'caller_kind': caller, 'original_artifact_reference': deepcopy(reference),
                'raw_input_sha256': sha256(raw).hexdigest(), 'raw_input_bytes': len(raw),
                'canonical_core_sha256': sha256(raw).hexdigest(), 'canonical_bytes': len(raw),
                'stages': stages, 'completed_owner_calls_by_role': {'json_decode_identity': 3,
                    'json_canonical_identity': 1, 'core_admission_identity': 1},
                'core_admission_observation': admission, 'owner_binding': deepcopy(owners)}
        import_observed = observation('agent_candidate_import', artifact, '1' * 32)
        verification = observation('agent_program', candidate, '2' * 32)
        emission = observation('agent_program', candidate, '3' * 32)
        data = {'import': {'raw_core_intake_observation': import_observed},
                'verify': {'raw_core_intake_observation': verification}}
        session = SimpleNamespace(read=lambda reference: raw,
                                  read_json=lambda reference: deepcopy(data[reference]))
        imported = {'diagnostics': 'import'}
        admitted = {'checks': [{'evidence_artifact': 'verify'}]}
        built = {'raw_core_intake_observation': emission,
                 'native_build': {'producer_receipt': {'native_json_installation': deepcopy(selected)}}}
        encoded = {'native_build': {'producer_receipt': {'native_json_installation': deepcopy(selected)}}}
        return [session, imported, admitted, built, encoded, program, candidate, artifact, selected], data

    def test_fifth_consumer_uses_actual_five_stage_validator_and_both_compiler_receipts(self):
        arguments, _data = self.raw_call_fixture()
        value = observer.native_json_observations(*arguments)
        self.assertEqual(set(value['owner_binding']), {'compiler_sha256', 'json_decode_identity',
            'json_canonical_identity', 'core_admission_identity'})
        for label in ('import', 'verification', 'emission'):
            self.assertEqual(len(value[label + '_observation']['stages']), 5)
        self.assertFalse(value['retained_replay_is_new_native_execution'])
        self.assertFalse(value['encoding_raw_intake_observation_retained'])
        self.assertEqual(value['encoding_producer_installation'], arguments[-1])

    def test_fifth_consumer_rejects_wrong_original_raw_stage_owner_count_and_caller(self):
        changes = (
            lambda args, data: data['verify']['raw_core_intake_observation']['stages'].pop(),
            lambda args, data: data['verify']['raw_core_intake_observation']['stages'][0].update(
                owner_role='core_admission_identity'),
            lambda args, data: data['verify']['raw_core_intake_observation']['completed_owner_calls_by_role'].update(
                json_decode_identity=True),
            lambda args, data: data['import']['raw_core_intake_observation'].update(caller_kind='agent_program'),
            lambda args, data: data['verify']['raw_core_intake_observation']['original_artifact_reference'].update(id='foreign'),
            lambda args, data: args[3]['raw_core_intake_observation']['owner_binding'].update(compiler_sha256='0' * 64),
            lambda args, data: args[0].__dict__.update(read=lambda reference: b'{}'),
        )
        for index, change in enumerate(changes):
            arguments, data = self.raw_call_fixture()
            change(arguments, data)
            with self.subTest(index=index), self.assertRaises((RuntimeError, ValueError)):
                observer.native_json_observations(*arguments)

    def test_fifth_consumer_does_not_relabel_old_receipts_or_reuse_one_native_observation(self):
        for position in (3, 4):
            arguments, _data = self.raw_call_fixture()
            arguments[position]['native_build']['producer_receipt']['native_json_installation'] = generation_core()
            with self.subTest(position=position), self.assertRaises(RuntimeError):
                observer.native_json_observations(*arguments)
        arguments, data = self.raw_call_fixture()
        observed = data['verify']['raw_core_intake_observation']
        observed['observation_scope'] = '1' * 32
        observed['core_admission_observation']['observation_scope'] = '1' * 32
        with self.assertRaises(RuntimeError):
            observer.native_json_observations(*arguments)

    def test_original_cli_adds_only_the_explicit_fifth_worker_profile(self):
        result = subprocess.run([sys.executable, '-I', '-B', str(Path(observer.__file__)), '--help'],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        for profile in (observer.PROFILE, observer.NATIVE_CORE_PROFILE, observer.GENERATION_PROFILE,
                        observer.GENERATION_NATIVE_CORE_PROFILE, observer.GENERATION_NATIVE_JSON_CORE_PROFILE):
            self.assertIn(profile.encode(), result.stdout)
        self.assertNotIn(b'--json-helpers', result.stdout)

    def fifth_refusals(self, root, *, mutation=None):
        selection = SimpleNamespace(core_path=root / 'module-generation-core-manifest.json',
            core_selection=SimpleNamespace(sha256='b' * 64, module_path=root / 'module-generation-manifest.json'),
            module_selection=SimpleNamespace(sha256='c' * 64,
                value={'baseline_module_manifest': str(root / 'module-manifest.json'),
                       'baseline_module_manifest_sha256': 'd' * 64}))
        checks, calls, records = [], [], {}
        selection.check = lambda: checks.append(True)
        def owned(argv, **kwargs):
            calls.append(argv)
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
                    observer.CAPACITY_V97_PROFILE: 'E_HIA_MODULE_V9_CAPACITY_V97_INSTALLATION:',
                    observer.CAPACITY_V97_NATIVE_CORE_PROFILE: 'E_HIA_MODULE_V9_CAPACITY_V97_CORE_INSTALLATION:',
                    observer.GENERATION_PROFILE: 'E_HIA_MODULE_GENERATION_INSTALLATION:',
                    observer.GENERATION_NATIVE_CORE_PROFILE: 'E_HIA_MODULE_GENERATION_CORE_INSTALLATION:',
                    observer.GENERATION_NATIVE_JSON_CORE_PROFILE: 'E_HIA_MODULE_GENERATION_JSON_INSTALLATION:'}[profile]
            kwargs['stdout_path'].write_bytes(b'')
            kwargs['stderr_path'].write_text(reason + ' refused\n')
            result = {'returncode': 2, 'timed_out': False, 'exit_observed_before_deadline': True,
                'cleanup': {'complete': True, 'observed_echild': True, 'leader_reaped': True,
                            'remaining_direct_children': [], 'errors': []}}
            if mutation is not None:
                mutation(result, kwargs)
            return result
        observer.generation_selection_refusals(selection, root / 'module-generation-json-core-manifest.json',
            PIN, hepta=root, output=root, environment={'PATH': '/usr/bin'}, run_owned=owned, records=records,
            native_core=True, native_json=True)
        return checks, calls, records

    def test_fifth_refusals_cover_all_four_foreign_selectors_and_original_owned_boundaries(self):
        with tempfile.TemporaryDirectory(prefix='m3-json-observer-') as directory:
            checks, calls, records = self.fifth_refusals(Path(directory))
            self.assertEqual(len(checks), 2)
            self.assertEqual(len(calls), 13)
            self.assertEqual(len(records), 13)
            self.assertIn('capacity-v97-m0-with-generation-manifest', records)
            self.assertIn('capacity-v97-core-with-generation-manifest', records)
            for label in ('m3-core-with-m3-json-manifest', 'm3-with-m3-json-manifest',
                          'm0-with-m3-json-manifest', 'core-with-m3-json-manifest'):
                self.assertIn(label, records)
            self.assertTrue(all(row['mcp_call'] is False and row['admission_succeeded'] is False
                                for row in records.values()))
            self.assertEqual(calls[0][calls[0].index('--selfhost-compiler-sha256') + 1], 'b' * 64)
            self.assertEqual(calls[1][calls[1].index('--selfhost-compiler-sha256') + 1], 'c' * 64)

    def test_fifth_refusal_crash_timeout_partial_owner_and_wrong_reason_are_not_pass(self):
        mutations = (
            lambda row, paths: row.update(returncode=1),
            lambda row, paths: row.update(returncode=True),
            lambda row, paths: row.update(timed_out=True),
            lambda row, paths: row['cleanup'].update(observed_echild=False),
            lambda row, paths: paths['stdout_path'].write_bytes(b'output'),
            lambda row, paths: paths['stderr_path'].write_bytes(b'unrelated failure'),
        )
        for index, mutation in enumerate(mutations):
            with self.subTest(index=index), tempfile.TemporaryDirectory(prefix='m3-json-refused-') as directory:
                with self.assertRaises(RuntimeError):
                    self.fifth_refusals(Path(directory), mutation=mutation)



class McpRefusalLifetimeTests(unittest.TestCase):
    """Refusal observations must keep their original context and fail closed."""

    def subject(self, name):
        class RefusalSession:
            def __init__(self):
                self.context = {'id': name, 'sha256': 'a' * 64}
                self.sequence = 0

            def key(self, label):
                self.sequence += 1
                return name + '/' + str(self.sequence) + '/' + label

            def arguments(self, *, context=True, **fields):
                result = {'catalog_sha256': 'b' * 64, 'request_key': self.key('call')}
                if context:
                    result['context'] = deepcopy(self.context)
                result.update(fields)
                return result

        session = RefusalSession()
        return {'session': session, 'arguments': session.arguments(
                    candidate={'id': 'candidate', 'sha256': 'c' * 64},
                    backend_profile={'id': 'backend', 'sha256': 'd' * 64},
                    output_kind='object'),
                'emitted': {'native_artifact': {'id': 'native', 'sha256': 'e' * 64},
                            'build_receipt': {'id': 'build', 'sha256': 'f' * 64}},
                'admitted': {'verification_receipt': {'id': 'core', 'sha256': '1' * 64}},
                'encoded': {'verification_receipt': {'id': 'encoding', 'sha256': '2' * 64}},
                'checked': SimpleNamespace(sha256='c' * 64), 'object_bytes': b'original-word-object',
                'context_started_ns': 100,
                'context_budget': {'max_total_wall_ms': 600000, 'max_native_wall_ms': 10000}}

    def client(self, mutation=None):
        class RefusalClient:
            def __init__(self):
                self.records = []

            def call(self, tool, arguments, *, expected_status):
                if tool == 'hia_emit':
                    code = ('E_HIA_SELFHOST_PROFILE' if arguments.get('output_kind') == 'shared'
                            else 'E_HIA_PROFILE_STALE')
                elif tool == 'hia_describe':
                    code = 'E_HIA_PROFILE'
                else:
                    code = 'E_HIA_MODULE_V9_PROFILE'
                response = {'status': 'rejected', 'error': {'code': code}}
                if mutation is not None:
                    mutation(len(self.records), response)
                self.records.append({'tool': tool, 'arguments': deepcopy(arguments),
                                     'expected_status': expected_status, 'response': deepcopy(response)})
                return response
        return RefusalClient()

    def observe(self, subject, client, *, phase='initial-context', times=(101, 102)):
        from unittest.mock import patch
        owners = []
        with patch.object(observer.time, 'monotonic_ns', side_effect=times):
            result = observer.word_profile_refusals(subject, client,
                lambda label, call: owners.append((label, call)), phase=phase)
        return result, owners

    def test_both_phases_preserve_all_seven_original_refusal_requests(self):
        initial, fresh = self.subject('old-context'), self.subject('fresh-context')
        original = deepcopy(initial['arguments'])
        reports = []
        labels = []
        for subject, phase in ((initial, 'initial-context'), (fresh, 'fresh-worker')):
            client = self.client()
            report, owners = self.observe(subject, client, phase=phase)
            self.assertEqual([row['tool'] for row in client.records],
                ['hia_emit', 'hia_describe', 'hia_emit', 'hia_evaluate',
                 'hia_slot_status', 'hia_rollback', 'hia_adopt'])
            self.assertEqual(len(report['rejections']), 7)
            self.assertTrue(all(row['expected_status'] == 'rejected' for row in client.records))
            self.assertNotIn('context', client.records[4]['arguments'])
            for row in (client.records[0], *client.records[2:4], *client.records[5:]):
                self.assertEqual(row['arguments']['context'], subject['session'].context)
            self.assertFalse(report['old_context_renewed'])
            self.assertEqual(report['generated_object_invocations'], 0)
            self.assertEqual(report['context_budget']['max_total_wall_ms'], 600000)
            reports.append(report)
            labels.append({label for label, _ in owners})
        self.assertNotEqual(reports[0]['context'], reports[1]['context'])
        self.assertEqual(reports[0]['canonical_core_sha256'], reports[1]['canonical_core_sha256'])
        self.assertEqual(reports[0]['object_sha256'], reports[1]['object_sha256'])
        self.assertTrue(labels[0].isdisjoint(labels[1]))
        self.assertEqual(initial['arguments'], original)
        self.assertEqual(initial['session'].context['id'], 'old-context')

    def test_any_wrong_refusal_reason_is_not_accepted_as_an_effect_control(self):
        for changed in range(7):
            with self.subTest(changed=changed):
                def mutate(index, response):
                    if index == changed:
                        response['error']['code'] = 'E_HIA_BUDGET'
                with self.assertRaisesRegex(RuntimeError, 'refusal|restriction'):
                    self.observe(self.subject('live'), self.client(mutate))

    def test_success_or_ambiguous_result_cannot_count_as_a_refusal(self):
        for field, value in (('status', 'completed'), ('status', 'unknown'), ('result', {})):
            for changed in range(7):
                with self.subTest(field=field, changed=changed):
                    def mutate(index, response):
                        if index == changed:
                            response[field] = value
                    with self.assertRaisesRegex(RuntimeError, 'complete original refusal group'):
                        self.observe(self.subject('live'), self.client(mutate))

    def test_expired_context_refuses_before_any_control_and_is_never_renewed(self):
        subject, client = self.subject('expired'), self.client()
        with self.assertRaisesRegex(RuntimeError, 'original live context'):
            self.observe(subject, client, times=(100 + 600000 * 1000000,))
        self.assertEqual(client.records, [])
        self.assertEqual(subject['context_started_ns'], 100)
        self.assertEqual(subject['session'].context['id'], 'expired')

    def test_context_expiry_during_controls_cannot_publish_a_passing_observation(self):
        with self.assertRaisesRegex(RuntimeError, 'original context lifetime'):
            self.observe(self.subject('expires'), self.client(),
                         times=(101, 100 + 600000 * 1000000))

    def test_original_limits_and_explicit_phase_are_required(self):
        for key, value in (('max_total_wall_ms', 600001), ('max_total_wall_ms', 599999),
                           ('max_native_wall_ms', 10001), ('max_native_wall_ms', 9999)):
            subject, client = self.subject('live'), self.client()
            subject['context_budget'][key] = value
            with self.subTest(key=key, value=value), self.assertRaisesRegex(RuntimeError, 'original frozen'):
                self.observe(subject, client)
            self.assertEqual(client.records, [])
        with self.assertRaisesRegex(RuntimeError, 'explicit refusal phase'):
            self.observe(self.subject('live'), self.client(), phase='retained-replay')





class CompleteExportRefusalLifetimeTests(unittest.TestCase):
    def controls(self, mutation=None):
        from hepta.hia_agent_store import wire
        tree = ast.parse(Path(observer.__file__).read_text())
        main = next(node for node in tree.body
                    if isinstance(node, ast.FunctionDef) and node.name == 'main')
        names = ('complete_resource_export_refusal', 'emit_subject')
        nodes = [deepcopy(next(node for node in main.body
                    if isinstance(node, ast.FunctionDef) and node.name == name))
                 for name in names]
        namespace = {'deepcopy': deepcopy, 'sha256': sha256, 'wire': wire,
                     'require': observer.require}
        exec(compile(ast.Module(body=nodes, type_ignores=[]), observer.__file__, 'exec'), namespace)
        session = McpRefusalLifetimeTests().subject('same-complete-context')['session']
        document = {'schema': 'hepta.hia.program.v9',
                    'functions': [{'name': 'f0', 'blocks': [{'ops': ['original-body']}]},
                                  {'name': 'f66', 'blocks': [{'ops': ['context-only-body']}]}]}
        response = {'status': 'rejected', 'error': {
            'code': 'E_HIA_TYPE', 'phase': 'core_verification',
            'message': 'E_HIA_TYPE: public exports cannot carry resource descriptors'}}
        if mutation is not None:
            mutation(response)
        events, captures, owners = [], [], []
        client = SimpleNamespace(records=[])

        def capture_source(current, label, raw):
            self.assertIs(current, session)
            self.assertEqual(label, 'complete-borrowed-export')
            events.append('path-capture')
            captures.append(json.loads(raw))
            return {'id': 'borrowed-source', 'sha256': sha256(raw).hexdigest()}

        def call(tool, arguments, *, expected_status):
            events.append(tool)
            observer.require(response['status'] == expected_status, 'expected rejected status')
            client.records.append({'tool': tool, 'arguments': deepcopy(arguments),
                                   'response': deepcopy(response)})
            return deepcopy(response)

        def keep_worker(label, record):
            events.append('keep-worker')
            owners.append((label, record))

        client.call = call
        namespace.update(client=client, capture_source=capture_source, keep_worker=keep_worker)
        return namespace, session, document, events, captures, owners

    def test_original_type_refusal_keeps_complete_bodies_and_the_same_context(self):
        namespace, session, document, events, captures, owners = self.controls()
        original = deepcopy(document)
        context = deepcopy(session.context)
        result = namespace['complete_resource_export_refusal'](session, document)
        self.assertEqual(document, original)
        self.assertEqual(captures, [{**original, 'exports': ['f0']}])
        self.assertEqual(session.context, context)
        self.assertEqual(namespace['client'].records[0]['arguments']['context'], context)
        self.assertEqual(namespace['client'].records[0]['arguments']['change']['format'], 'core-json')
        self.assertEqual([name for name, _ in owners], ['complete-borrowed-export-refusal'])
        self.assertEqual(events, ['path-capture', 'hia_candidate', 'keep-worker'])
        self.assertTrue(result['all_original_function_bodies_retained'])
        self.assertFalse(result['candidate_created'])
        self.assertFalse(result['core_admitted'])
        self.assertFalse(result['emit_attempted'])
        self.assertFalse(result['compiler_entry_f0_external_abi_qualified'])

    def test_expired_context_or_another_refusal_never_counts_as_the_type_control(self):
        mutations = [
            lambda value: value['error'].update(code='E_HIA_BUDGET', phase='context',
                message='context total wall budget has expired'),
            lambda value: value['error'].update(phase='context'),
            lambda value: value['error'].update(message='another type error'),
            lambda value: value.update(result={}),
            lambda value: value.update(status='completed'),
            lambda value: value.update(status='unknown'),
        ]
        for index, mutate in enumerate(mutations):
            namespace, session, document, _, _, owners = self.controls(mutate)
            with self.subTest(index=index), self.assertRaises(RuntimeError):
                namespace['complete_resource_export_refusal'](session, document)
            self.assertEqual(owners, [])
            self.assertEqual(session.context['id'], 'same-complete-context')

    def test_real_subject_flow_checks_type_before_positive_candidate_paging(self):
        namespace, session, document, events, _, _ = self.controls()
        session.manifest = {'installation': {}}

        def freeze(workload):
            events.append('freeze')
            return {'context': deepcopy(session.context),
                    'manifest': {'sha256': session.context['sha256']}}

        def read_json(manifest):
            events.append('budget-read')
            return {'budget': {'max_total_wall_ms': 600000, 'max_native_wall_ms': 10000}}

        class PositiveCandidateReached(Exception):
            pass

        def capture_candidate(*args):
            events.append('positive-candidate')
            raise PositiveCandidateReached()

        session.freeze, session.read_json = freeze, read_json
        report = {'subjects': {}, 'checks': {}, 'selected_profile': {}}
        namespace.update(Session=lambda *args, **kwargs: session,
            args=SimpleNamespace(expected_hepta_source='349f0ad9f32931773cd39cd2d19b9b390abae6bf'),
            pins={}, selected_profile=lambda *args, **kwargs: {}, policy=POLICY,
            module_pin=PIN, composition=None, generation=None, generation_core=False,
            json_composition=None, expected_objects={'complete': {}}, report=report,
            time=SimpleNamespace(monotonic_ns=lambda: 100), capture_candidate=capture_candidate)
        checked = SimpleNamespace(as_dict=lambda: deepcopy(document), structured_bytes=None,
            scalar_entrypoints={'f66'}, canonical_bytes=namespace['wire'](document), sha256=PIN)
        with self.assertRaises(PositiveCandidateReached):
            namespace['emit_subject']('complete', checked, {}, {})
        self.assertEqual(events, ['freeze', 'budget-read', 'path-capture',
                                 'hia_candidate', 'keep-worker', 'positive-candidate'])
        self.assertEqual(report['subjects']['complete']['context_budget'],
                         {'max_total_wall_ms': 600000, 'max_native_wall_ms': 10000})
        self.assertTrue(report['checks']['complete_f0_resource_export_refused_by_original_core'])


class CapacityV96McpObserverSourceTests(unittest.TestCase):
    """Additional inert profile/receipt controls; no native or MCP qualification."""

    def test_cli_adds_exactly_two_capacity_profiles_and_preserves_default(self):
        source = ast.parse(Path(observer.__file__).read_text())
        argument = next(node for node in ast.walk(source)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == 'add_argument' and node.args
            and isinstance(node.args[0], ast.Constant) and node.args[0].value == '--worker-profile')
        choices = next(item.value for item in argument.keywords if item.arg == 'choices')
        self.assertEqual([getattr(observer, item.id) for item in choices.elts[:7]], [
            observer.PROFILE, observer.NATIVE_CORE_PROFILE, observer.GENERATION_PROFILE,
            observer.GENERATION_NATIVE_CORE_PROFILE, observer.GENERATION_NATIVE_JSON_CORE_PROFILE,
            'module-built-classic-v9-capacity-v96-object-development-v1',
            'module-built-classic-v9-capacity-v96-native-core-object-development-v1'])
        self.assertEqual(next(item.value.id for item in argument.keywords if item.arg == 'default'), 'PROFILE')
        result = subprocess.run([sys.executable, '-I', '-B', str(Path(observer.__file__)), '--help'],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertIn(observer.CAPACITY_V96_PROFILE.encode(), result.stdout)
        self.assertIn(observer.CAPACITY_V96_NATIVE_CORE_PROFILE.encode(), result.stdout)
        self.assertNotIn(b'--native-helpers', result.stdout)

    def test_capacity_issued_profile_keeps_source_pin_and_original_no_effect_scope(self):
        policy = SimpleNamespace(PROFILE='hia.current-v9-capacity-v96-module-compiler-linux-x86_64.v1', same_json=same)
        installation = legacy()
        installation['profile'] = policy.PROFILE
        selected = observer.selected_profile(Session(installation), policy, PIN)
        self.assertEqual(selected['producer']['module_installation'], installation)
        for changed in (
                {**installation, 'profile': POLICY.PROFILE},
                {**installation, 'manifest_sha256': '0' * 64},
                {**installation, 'scope': {**installation['scope'], 'full_cold_qualification_passed': True}},
                {**installation, 'scope': {**installation['scope'], 'ordinary_cold_gate_replaced': True}}):
            with self.subTest(changed=changed), self.assertRaises(RuntimeError):
                observer.selected_profile(Session(changed), policy, PIN)

    def test_capacity_core_translates_only_its_single_internal_helper_pin(self):
        pins = dict(worker_sha256='a' * 64, backend_sha256='b' * 64, catalog_sha256='c' * 64)
        composition = {'profile': observer.CAPACITY_V96_NATIVE_CORE_INSTALLATION_PROFILE,
                       'native_helpers_sha256': 'd' * 64}
        self.assertEqual(observer.operator_worker_pins({**pins, 'native_helpers_sha256': 'd' * 64}, composition),
                         {**pins, 'selfhost_module_native_helpers_sha256': 'd' * 64})
        for wrong in (pins, {**pins, 'native_helpers_sha256': 'e' * 64},
                      {**pins, 'native_helpers_sha256': True},
                      {**pins, 'native_helpers_sha256': 'd' * 64, 'external_helpers_sha256': 'd' * 64}):
            with self.subTest(wrong=wrong), self.assertRaises(RuntimeError):
                observer.operator_worker_pins(wrong, composition)

    def observations(self, capacity, *, wrong_schema=False, wrong_composition=False):
        from types import ModuleType
        from unittest.mock import patch
        old_schema = 'hepta.hia.module-v9-native-core-observation.v1'
        new_schema = 'hepta.hia.module-v9-capacity-v96-native-core-observation.v1'
        schema = new_schema if capacity is True else old_schema
        profile = (observer.CAPACITY_V96_NATIVE_CORE_INSTALLATION_PROFILE if capacity is True
                   else 'hia.current-v9-module-native-core-compiler-linux-x86_64.v1')
        composition = {'profile': 'wrong' if wrong_composition else profile}
        program = SimpleNamespace(sha256=PIN, input_sha256='b' * 64, canonical_bytes=b'{}')
        calls = []
        modules = {'hepta': ModuleType('hepta')}
        modules['hepta'].__path__ = []
        for suffix, expected in (('hia_module_compiler_v9_core_producer', old_schema),
                                 ('hia_module_compiler_v9_capacity_v96_core_producer', new_schema)):
            module = ModuleType('hepta.' + suffix)
            def validate(observation, checked, binding, *, expected=expected):
                calls.append(expected)
                observer.require(observation['schema'] == expected, 'wrong selected observation schema')
                self.assertIs(checked, program)
                self.assertEqual(binding, composition)
            module.validate_observation = validate
            modules[module.__name__] = module
        observed = {'schema': old_schema if wrong_schema else schema,
                    'observation_scope': '0' * 32, 'invocation': 1}
        evidence = {'core_admission_owner': 'HIA', 'core_sha256': PIN,
                    'input_sha256': program.input_sha256, 'canonical_bytes': '2',
                    'module_native_core_admission': deepcopy(observed)}
        receipt = {'native_core_installation': composition, 'native_core_admission': deepcopy(observed)}
        repeated = deepcopy(receipt)
        repeated['native_core_admission']['invocation'] = 2
        with patch.dict(sys.modules, modules):
            result = observer.native_core_observations(
                SimpleNamespace(read_json=lambda name: deepcopy(evidence)),
                {'checks': [{'evidence_artifact': 'evidence'}]},
                {'native_build': {'producer_receipt': receipt}},
                {'native_build': {'producer_receipt': repeated}}, program, composition,
                capacity_v96=capacity)
        return result, calls

    def test_capacity_uses_its_observation_validator_and_legacy_still_uses_original(self):
        for capacity, expected in ((False, 'hepta.hia.module-v9-native-core-observation.v1'),
                                   (True, 'hepta.hia.module-v9-capacity-v96-native-core-observation.v1')):
            with self.subTest(capacity=capacity):
                result, calls = self.observations(capacity)
                self.assertEqual(calls, [expected] * 3)
                self.assertFalse(result['retained_replay_is_new_native_execution'])
                self.assertNotEqual(result['emission']['invocation'], result['encoding']['invocation'])

    def test_capacity_refuses_old_receipt_schema_wrong_composition_and_untyped_selector(self):
        with self.assertRaisesRegex(RuntimeError, 'wrong selected observation schema'):
            self.observations(True, wrong_schema=True)
        with self.assertRaisesRegex(RuntimeError, 'exact native Core composition'):
            self.observations(True, wrong_composition=True)
        for invalid in (1, 0, 'true', None):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(RuntimeError, 'explicit capacity-v96'):
                self.observations(invalid)



class CapacityV97McpObserverSourceTests(unittest.TestCase):
    """Additional inert profile/receipt controls; no native or MCP qualification."""

    def test_cli_adds_exactly_two_v97_profiles_after_seven_predecessors_and_preserves_default(self):
        source = ast.parse(Path(observer.__file__).read_text())
        argument = next(node for node in ast.walk(source)
            if isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
            and node.func.attr == 'add_argument' and node.args
            and isinstance(node.args[0], ast.Constant) and node.args[0].value == '--worker-profile')
        choices = next(item.value for item in argument.keywords if item.arg == 'choices')
        self.assertEqual([getattr(observer, item.id) for item in choices.elts], [
            observer.PROFILE, observer.NATIVE_CORE_PROFILE, observer.GENERATION_PROFILE,
            observer.GENERATION_NATIVE_CORE_PROFILE, observer.GENERATION_NATIVE_JSON_CORE_PROFILE,
            observer.CAPACITY_V96_PROFILE, observer.CAPACITY_V96_NATIVE_CORE_PROFILE,
            'module-built-classic-v9-capacity-v97-object-development-v1',
            'module-built-classic-v9-capacity-v97-native-core-object-development-v1'])
        self.assertEqual(next(item.value.id for item in argument.keywords if item.arg == 'default'), 'PROFILE')
        result = subprocess.run([sys.executable, '-I', '-B', str(Path(observer.__file__)), '--help'],
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=15)
        self.assertEqual(result.returncode, 0, result.stderr.decode())
        self.assertIn(observer.CAPACITY_V97_PROFILE.encode(), result.stdout)
        self.assertIn(observer.CAPACITY_V97_NATIVE_CORE_PROFILE.encode(), result.stdout)
        self.assertNotIn(b'--native-helpers', result.stdout)

    def test_capacity_issued_profile_keeps_source_pin_and_original_no_effect_scope(self):
        policy = SimpleNamespace(PROFILE='hia.current-v9-capacity-v97-module-compiler-linux-x86_64.v1', same_json=same)
        installation = legacy()
        installation['profile'] = policy.PROFILE
        selected = observer.selected_profile(Session(installation), policy, PIN)
        self.assertEqual(selected['producer']['module_installation'], installation)
        for changed in (
                {**installation, 'profile': POLICY.PROFILE},
                {**installation, 'manifest_sha256': '0' * 64},
                {**installation, 'scope': {**installation['scope'], 'full_cold_qualification_passed': True}},
                {**installation, 'scope': {**installation['scope'], 'ordinary_cold_gate_replaced': True}}):
            with self.subTest(changed=changed), self.assertRaises(RuntimeError):
                observer.selected_profile(Session(changed), policy, PIN)

    def test_capacity_core_translates_only_its_single_internal_helper_pin(self):
        pins = dict(worker_sha256='a' * 64, backend_sha256='b' * 64, catalog_sha256='c' * 64)
        composition = {'profile': observer.CAPACITY_V97_NATIVE_CORE_INSTALLATION_PROFILE,
                       'native_helpers_sha256': 'd' * 64}
        self.assertEqual(observer.operator_worker_pins({**pins, 'native_helpers_sha256': 'd' * 64}, composition),
                         {**pins, 'selfhost_module_native_helpers_sha256': 'd' * 64})
        for wrong in (pins, {**pins, 'native_helpers_sha256': 'e' * 64},
                      {**pins, 'native_helpers_sha256': True},
                      {**pins, 'native_helpers_sha256': 'd' * 64, 'external_helpers_sha256': 'd' * 64}):
            with self.subTest(wrong=wrong), self.assertRaises(RuntimeError):
                observer.operator_worker_pins(wrong, composition)

    def observations(self, capacity, *, wrong_schema=False, wrong_composition=False):
        from types import ModuleType
        from unittest.mock import patch
        old_schema = 'hepta.hia.module-v9-native-core-observation.v1'
        new_schema = 'hepta.hia.module-v9-capacity-v97-native-core-observation.v1'
        schema = new_schema if capacity is True else old_schema
        profile = (observer.CAPACITY_V97_NATIVE_CORE_INSTALLATION_PROFILE if capacity is True
                   else 'hia.current-v9-module-native-core-compiler-linux-x86_64.v1')
        composition = {'profile': 'wrong' if wrong_composition else profile}
        program = SimpleNamespace(sha256=PIN, input_sha256='b' * 64, canonical_bytes=b'{}')
        calls = []
        modules = {'hepta': ModuleType('hepta')}
        modules['hepta'].__path__ = []
        for suffix, expected in (('hia_module_compiler_v9_core_producer', old_schema),
                                 ('hia_module_compiler_v9_capacity_v97_core_producer', new_schema)):
            module = ModuleType('hepta.' + suffix)
            def validate(observation, checked, binding, *, expected=expected):
                calls.append(expected)
                observer.require(observation['schema'] == expected, 'wrong selected observation schema')
                self.assertIs(checked, program)
                self.assertEqual(binding, composition)
            module.validate_observation = validate
            modules[module.__name__] = module
        observed = {'schema': ('hepta.hia.module-v9-capacity-v96-native-core-observation.v1'
                    if wrong_schema == 'v96' else old_schema if wrong_schema else schema),
                    'observation_scope': '0' * 32, 'invocation': 1}
        evidence = {'core_admission_owner': 'HIA', 'core_sha256': PIN,
                    'input_sha256': program.input_sha256, 'canonical_bytes': '2',
                    'module_native_core_admission': deepcopy(observed)}
        receipt = {'native_core_installation': composition, 'native_core_admission': deepcopy(observed)}
        repeated = deepcopy(receipt)
        repeated['native_core_admission']['invocation'] = 2
        with patch.dict(sys.modules, modules):
            result = observer.native_core_observations(
                SimpleNamespace(read_json=lambda name: deepcopy(evidence)),
                {'checks': [{'evidence_artifact': 'evidence'}]},
                {'native_build': {'producer_receipt': receipt}},
                {'native_build': {'producer_receipt': repeated}}, program, composition,
                capacity_v97=capacity)
        return result, calls

    def test_capacity_uses_its_observation_validator_and_legacy_still_uses_original(self):
        for capacity, expected in ((False, 'hepta.hia.module-v9-native-core-observation.v1'),
                                   (True, 'hepta.hia.module-v9-capacity-v97-native-core-observation.v1')):
            with self.subTest(capacity=capacity):
                result, calls = self.observations(capacity)
                self.assertEqual(calls, [expected] * 3)
                self.assertFalse(result['retained_replay_is_new_native_execution'])
                self.assertNotEqual(result['emission']['invocation'], result['encoding']['invocation'])

    def test_capacity_refuses_old_receipt_schema_wrong_composition_and_untyped_selector(self):
        with self.assertRaisesRegex(RuntimeError, 'wrong selected observation schema'):
            self.observations(True, wrong_schema=True)
        with self.assertRaisesRegex(RuntimeError, 'wrong selected observation schema'):
            self.observations(True, wrong_schema='v96')
        with self.assertRaisesRegex(RuntimeError, 'exact native Core composition'):
            self.observations(True, wrong_composition=True)
        for invalid in (1, 0, 'true', None):
            with self.subTest(invalid=invalid), self.assertRaisesRegex(RuntimeError, 'explicit capacity-v97'):
                self.observations(invalid)
    def test_pending_reference_and_mixed_versions_refuse_before_access(self):
        from unittest.mock import patch
        flags = []
        for name in ('runtime', 'runtime-source', 'hepta', 'manifest', 'output'):
            flags.extend(['--' + name, '/operator/missing'])
        for name in ('runtime-source', 'hepta-source', 'manifest-sha256'):
            flags.extend(['--expected-' + name, '1' * 64])
        for name in ('word', 'complete'):
            flags.extend(['--expected-' + name + '-object-sha256', '2' * 64,
                          '--expected-' + name + '-object-bytes', '1'])
        for profile in (observer.CAPACITY_V97_PROFILE, observer.CAPACITY_V97_NATIVE_CORE_PROFILE):
            for size, pin in ((None, None), (True, '1' * 64), (0, '1' * 64),
                              (1, 'A' * 64), (1, None), ((8 << 20) + 1, '1' * 64)):
                with self.subTest(profile=profile, size=size, pin=pin):
                    with (patch.object(observer, 'CAPACITY_V97_COMPLETE_CORE_BYTES', size),
                          patch.object(observer, 'CAPACITY_V97_COMPLETE_CORE_SHA256', pin),
                          patch.object(Path, 'resolve', side_effect=AssertionError('path before reference')),
                          patch.object(Path, 'mkdir', side_effect=AssertionError('output before reference')),
                          patch.object(observer, 'load_fixture', side_effect=AssertionError('fixture before reference')),
                          self.assertRaisesRegex(RuntimeError, 'capacity-v97 canonical reference is not frozen')):
                        observer.main(flags + ['--worker-profile', profile])
        with self.assertRaisesRegex(RuntimeError, 'mutually exclusive'):
            observer.native_core_observations(None, None, None, None, None, None,
                                              capacity_v96=True, capacity_v97=True)



if __name__ == '__main__':
    unittest.main()
