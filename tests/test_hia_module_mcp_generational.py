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



def _schedule_nested(name, namespace, source=None):
    """Load only an observer function, never its CLI or product entry point."""
    import ast
    path = Path(observer.__file__) if source is None else Path(source)
    tree = ast.parse(path.read_bytes())
    main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'main')
    definition = next(node for node in main.body if isinstance(node, ast.FunctionDef) and node.name == name)
    unit = ast.Module(body=[deepcopy(definition)], type_ignores=[])
    exec(compile(ast.fix_missing_locations(unit), str(path), 'exec'), namespace)
    return namespace[name]


class _CustodyScheduleFixture:
    """Wire-only fake peers: no Core verifier, image, process or MCP server."""
    def __init__(self, output, *, composition=True, source=None):
        import ast
        import base64
        from hashlib import sha256
        self.sha256 = sha256
        self.output = output
        self.inputs = output / 'inputs'
        self.inputs.mkdir()
        self.events, self.owners, self.records = [], [], []
        self.data = {}
        self.expired = False
        self.source = source
        self.report = {'subjects': {}, 'checks': {}}
        self.document = {'schema': 'hepta.hia.program.v9', 'module': 'wire_only_schedule_fixture',
                         'functions': [], 'exports': ['fixture']}
        self.wire = lambda value: json.dumps(value, sort_keys=True, separators=(',', ':')).encode()
        self.core = self.wire(self.document)
        self.checked = SimpleNamespace(as_dict=lambda: deepcopy(self.document), canonical_bytes=self.core,
            structured_bytes=None, sha256=sha256(self.core).hexdigest(), scalar_entrypoints=('fixture',))
        self.object = b'\x00\xffwire-only-object\x00' * 5000
        self.installation = {'fixture_module_installation': 'a' * 64}
        self.selected = {'producer': {'module_installation': self.installation}}
        self.report['selected_profile'] = self.selected
        self.candidate = self.ref('candidate', self.core)
        self.native = self.ref('native', self.object)
        self.receipt = {'core_sha256': self.checked.sha256,
            'compiler_wire_sha256': sha256(self.core).hexdigest(), 'exports': ['fixture'],
            'module_installation': self.installation,
            'capture': {'execution': 'sealed-memfd-exec', 'leader_reaped': True, 'returncode': 0},
            'artifact_bytes': len(self.object), 'artifact_sha256': sha256(self.object).hexdigest()}
        self.build = {'output_kind': 'object', 'candidate': self.candidate,
            'core_sha256': self.checked.sha256, 'native_build': {
                'core_sha256': self.checked.sha256, 'producer_receipt': self.receipt}}
        self.build_ref = self.ref('build', self.wire(self.build))
        self.verification_ref = self.ref('verification', self.wire({'wire_fixture': True}))
        self.admitted = {'checks': [{'status': 'proved', 'evidence_artifact': self.verification_ref}],
                         'verification_receipt': self.ref('admission-receipt', b'fixture admission')}
        self.evidence = {'method': 'complete_native_rederivation', 'bytes_equal': True,
            'object_identity_equal': True, 'native_build': {'producer_receipt': deepcopy(self.receipt)}}
        self.evidence_ref = self.ref('encoding', self.wire(self.evidence))
        self.encoded = {'checks': [{'status': 'proved', 'evidence_artifact': self.evidence_ref}],
                        'verification_receipt': self.ref('encoding-receipt', b'fixture encoding')}
        self.emitted = {'codegen_backend': 'hia-selfhost', 'native_artifact': self.native,
            'build_receipt': self.build_ref,
            **dict.fromkeys(('llvm_codegen_used', 'external_assembler_used', 'linker_used',
                             'native_execution_observed', 'adopted'), False)}
        fixture = self
        session_source = Path(observer.__file__).resolve().parents[2] / 'tools/hia_agent_native_qualification.py'
        session_tree = ast.parse(session_source.read_bytes())
        original_session = next(node for node in session_tree.body
                                if isinstance(node, ast.ClassDef) and node.name == 'Session')
        methods = {'key', 'arguments', 'read', 'read_json', 'verify', 'encoding'}
        selected_methods = [deepcopy(node) for node in original_session.body
            if isinstance(node, ast.FunctionDef) and node.name in methods]
        assert len(selected_methods) == len(methods)
        namespace = {'json': json, 'base64': base64, 'sha256': sha256,
                     'QualificationFailure': RuntimeError}
        exec(compile(ast.fix_missing_locations(ast.Module(body=selected_methods, type_ignores=[])),
                     str(session_source), 'exec'), namespace)

        class WireSession:
            def __init__(self, client, *, prefix):
                self.client, self.prefix, self.sequence, self.context = client, prefix, 0, None
                self.catalog_sha256 = observer.CATALOG_SHA256
                self.manifest = {'installation': {'fixture_worker': True}}
                self.profiles = {'artifact': {'id': 'artifact'}, 'validation': {'id': 'validation'},
                                 'lowering': {'id': 'lowering'}}
                self.backend = {'id': 'backend'}

            def freeze(self, workload):
                self.context = {'id': 'same-context', 'sha256': 'b' * 64}
                fixture.events.append(('freeze', deepcopy(self.context)))

        for name in methods:
            setattr(WireSession, name, namespace[name])

        def native_observations(session, admitted, built, encoded, program, composition):
            value = session.read_json(admitted['checks'][0]['evidence_artifact'])
            observer.require(value == {'wire_fixture': True}, 'wire fixture Core observation differs')
            return {'fixture_only': True}

        def keep_worker(label, call):
            self.owners.append((label, deepcopy(call)))
            return {'owner': {'id': 'owner-' + label}, 'worker': {'fixture_only': True}}

        self.namespace = {'Session': WireSession, 'client': self,
            'args': SimpleNamespace(expected_hepta_source='c' * 40),
            'pins': {'fixture_worker': True}, 'require': observer.require,
            'selected_profile': lambda *a, **kw: self.selected,
            'policy': SimpleNamespace(same_json=same,
                _read=lambda path, limit: SimpleNamespace(raw=path.read_bytes())),
            'module_pin': 'd' * 64, 'composition': {'wire_fixture': True} if composition else None,
            'generation': None, 'generation_core': False, 'report': self.report,
            'expected_objects': {'complete': {'bytes': len(self.object), 'sha256': sha256(self.object).hexdigest()}},
            'sha256': sha256, 'deepcopy': deepcopy, 'json': json, 'os': __import__('os'),
            'wire': self.wire, 'output': self.output, 'inputs': self.inputs,
            'keep_worker': keep_worker, 'save': lambda: None,
            'native_core_observations': native_observations}
        for name in ('capture_source', 'capture_candidate', 'emit_subject'):
            _schedule_nested(name, self.namespace, source)
        if source is None:
            _schedule_nested('retain_subject', self.namespace, source)

    def ref(self, kind, raw):
        digest = self.sha256(raw).hexdigest()
        ref = {'id': kind, 'sha256': digest, 'uri': 'hia://artifacts/' + kind}
        self.data[kind] = raw
        return ref

    def call(self, tool, arguments, expected_status=None):
        import base64
        arguments = deepcopy(arguments)
        if self.expired and 'context' in arguments:
            raise AssertionError('a context semantic request occurred after custody started')
        self.events.append((tool, arguments))
        if tool == 'hia_artifact':
            result = {'artifact': self.ref('input-' + Path(arguments['source']['path']).stem,
                                          Path(arguments['source']['path']).read_bytes())}
        elif tool == 'hia_candidate':
            document = json.loads(self.data[arguments['change']['source']['id']])
            if document.get('exports') == ['f0']:
                response = {'status': 'rejected', 'error': {'code': 'E_HIA_TYPE',
                    'phase': 'core_verification',
                    'message': 'E_HIA_TYPE: public exports cannot carry resource descriptors'}}
                self.records.append({'tool': tool, 'arguments': arguments, 'response': deepcopy(response)})
                return response
            result = {'candidate': self.candidate, 'core_admitted': True, 'adopted': False}
        elif tool == 'hia_verify':
            result = self.encoded if arguments['claims'] == ['encoding_check'] else self.admitted
        elif tool == 'hia_emit':
            result = self.emitted
        elif tool == 'hia_read':
            assert set(arguments) <= {'catalog_sha256', 'artifact', 'cursor', 'max_bytes'}
            assert arguments['max_bytes'] == 65536
            ref = arguments['artifact']
            raw = self.data[ref['id']]
            offset = int(arguments.get('cursor', '0'))
            chunk = raw[offset:offset + arguments['max_bytes']]
            result = {'artifact': ref, 'encoding': 'base64',
                'content': base64.b64encode(chunk).decode(),
                'next_cursor': str(offset + len(chunk)) if offset + len(chunk) < len(raw) else None}
        else:
            raise AssertionError('unexpected wire fixture call: ' + tool)
        response = {'status': 'completed', 'result': deepcopy(result)}
        self.records.append({'tool': tool, 'arguments': arguments, 'response': deepcopy(response)})
        return response

    def result(self, tool, arguments):
        return self.call(tool, arguments)['result']

    def produce(self):
        return self.namespace['emit_subject']('complete', self.checked, {'fixture_workload': True},
                                             {'fixture_source': True})

    def retain(self, subject):
        return self.namespace['retain_subject']('complete', subject)

    def f0_control(self, subject):
        import ast
        path = Path(observer.__file__) if self.source is None else Path(self.source)
        tree = ast.parse(path.read_bytes())
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'main')
        containers = [node.body for node in ast.walk(main) if isinstance(node, ast.Try)]
        first = ast.dump(ast.parse("complete = subjects['complete']").body[0])
        last = ast.dump(ast.parse("report['checks']['complete_f0_resource_export_refused_by_original_core'] = True").body[0])
        blocks = []
        for body in containers:
            positions = {ast.dump(node):index for index, node in enumerate(body)}
            if first in positions and last in positions:
                blocks.append(body[positions[first]:positions[last]+1])
        assert len(blocks) == 1
        namespace = dict(self.namespace, subjects={'complete':subject}, complete_document=self.document)
        exec(compile(ast.fix_missing_locations(ast.Module(body=deepcopy(blocks[0]), type_ignores=[])),
                     str(path), 'exec'), namespace)
        return namespace['refused']


class ContextCustodySchedulingSourceTests(unittest.TestCase):
    def test_all_context_semantics_precede_original_reads_and_keep_same_keys(self):
        with tempfile.TemporaryDirectory(prefix='module-custody-order-') as directory:
            fixture = _CustodyScheduleFixture(Path(directory))
            subject = fixture.produce()
            self.assertEqual([tool for tool, args in fixture.events],
                ['freeze', 'hia_artifact', 'hia_candidate', 'hia_verify', 'hia_emit', 'hia_verify'])
            calls = [args for tool, args in fixture.events if 'context' in args]
            self.assertEqual([args['context'] for args in calls], [subject['session'].context] * 4)
            self.assertEqual([args['request_key'].split('/')[-2] for args in calls], ['2', '3', '4', '5'])
            self.assertNotIn('original_core_bytes_retained', fixture.report['subjects']['complete'])
            self.assertEqual(fixture.report['checks'], {})
            self.assertEqual([label for label, call in fixture.owners],
                ['complete-source-capture', 'complete-import', 'complete-core-admission',
                 'complete-emission-original', 'complete-encoding'])
            refused = fixture.f0_control(subject)
            self.assertEqual(refused['error']['code'], 'E_HIA_TYPE')
            self.assertEqual(fixture.records[-1]['arguments']['context'], subject['session'].context)
            self.assertFalse(any(tool == 'hia_read' for tool, args in fixture.events))
            changed = json.loads(fixture.data[fixture.records[-1]['arguments']['change']['source']['id']])
            self.assertEqual(changed['functions'], fixture.document['functions'])
            self.assertEqual(changed['exports'], ['f0'])
            self.assertNotIn('original_core_bytes_retained', fixture.report['subjects']['complete'])

    def test_expired_context_does_not_enter_reads_and_every_page_is_preserved(self):
        with tempfile.TemporaryDirectory(prefix='module-custody-pages-') as directory:
            fixture = _CustodyScheduleFixture(Path(directory))
            subject = fixture.produce()
            fixture.expired = True
            self.assertIs(fixture.retain(subject), subject)
            reads = [args for tool, args in fixture.events if tool == 'hia_read']
            self.assertEqual([args['artifact']['id'] for args in reads],
                ['candidate', 'build', 'native', 'native', 'encoding', 'verification'])
            self.assertEqual([args.get('cursor') for args in reads],
                [None, None, None, '65536', None, None])
            self.assertTrue(all(args['max_bytes'] == 65536 and 'context' not in args
                                and 'request_key' not in args for args in reads))
            self.assertEqual((Path(directory)/'complete.o').read_bytes(), fixture.object)
            self.assertEqual((Path(directory)/'complete-build-receipt.json').read_bytes(), fixture.wire(fixture.build))
            self.assertEqual(subject['response']['result'], fixture.emitted)
            self.assertEqual(set(subject), {'session', 'checked', 'core_bytes', 'candidate', 'artifact',
                'admitted', 'arguments', 'response', 'emitted', 'first_owner', 'build_raw', 'built',
                'object_bytes', 'encoded'})
            self.assertTrue(fixture.report['subjects']['complete']['original_core_bytes_retained'])
            self.assertTrue(all(fixture.report['checks'].values()))

    def test_uncomposed_profile_retains_the_original_four_artifacts_only(self):
        with tempfile.TemporaryDirectory(prefix='module-custody-uncomposed-') as directory:
            fixture = _CustodyScheduleFixture(Path(directory), composition=False)
            subject = fixture.produce()
            fixture.retain(subject)
            self.assertEqual([args['artifact']['id'] for tool, args in fixture.events if tool == 'hia_read'],
                ['candidate', 'build', 'native', 'native', 'encoding'])
            self.assertNotIn('complete_actual_hia_core_verification_emission_and_encoding',
                             fixture.report['checks'])

    def test_corrupt_core_or_native_pages_still_fail_before_completion_claim(self):
        for ident in ('candidate', 'native'):
            with self.subTest(artifact=ident), tempfile.TemporaryDirectory(prefix='module-custody-corrupt-') as directory:
                fixture = _CustodyScheduleFixture(Path(directory))
                subject = fixture.produce()
                fixture.data[ident] += b'changed original bytes'
                with self.assertRaisesRegex(RuntimeError, 'issued digest'):
                    fixture.retain(subject)
                self.assertNotIn('complete_complete_core_and_object_native_reemission', fixture.report['checks'])
                if ident == 'candidate':
                    self.assertNotIn('original_core_bytes_retained', fixture.report['subjects']['complete'])

    def test_original_build_and_encoding_checks_still_reject_bound_wrong_content(self):
        for field in ('build_core', 'encoding_bytes_equal', 'encoding_compiler_wire'):
            with self.subTest(field=field), tempfile.TemporaryDirectory(prefix='module-custody-evidence-') as directory:
                fixture = _CustodyScheduleFixture(Path(directory))
                if field == 'build_core':
                    fixture.build['core_sha256'] = '0' * 64
                    fixture.emitted['build_receipt'] = fixture.ref('build', fixture.wire(fixture.build))
                else:
                    if field == 'encoding_bytes_equal':
                        fixture.evidence['bytes_equal'] = False
                    else:
                        fixture.evidence['native_build']['producer_receipt']['compiler_wire_sha256'] = '0' * 64
                    fixture.encoded['checks'][0]['evidence_artifact'] = fixture.ref('encoding', fixture.wire(fixture.evidence))
                subject = fixture.produce()
                with self.assertRaises(RuntimeError):
                    fixture.retain(subject)
                self.assertNotIn('complete_complete_core_and_object_native_reemission', fixture.report['checks'])

    def test_native_observation_failure_does_not_turn_custody_into_pass(self):
        with tempfile.TemporaryDirectory(prefix='module-custody-native-wire-') as directory:
            fixture = _CustodyScheduleFixture(Path(directory))
            fixture.admitted['checks'][0]['evidence_artifact'] = fixture.ref('verification',
                fixture.wire({'wire_fixture': False}))
            subject = fixture.produce()
            with self.assertRaisesRegex(RuntimeError, 'Core observation differs'):
                fixture.retain(subject)
            self.assertEqual(fixture.report['checks'], {})

    def test_original_negative_boundaries_precede_custody_and_owner_inventory(self):
        import ast
        source = Path(observer.__file__).read_text()
        word = source.index("        retain_subject('word', word)")
        complete = source.index("        retain_subject('complete', complete)")
        self.assertGreater(word, source.index("report['checks']['adoption_rollback_and_slot_access_refused_before_effects'] = True"))
        self.assertLess(word, source.index("        subjects['complete'] = emit_subject("))
        self.assertGreater(complete, source.index("report['checks']['complete_f0_resource_export_refused_by_original_core'] = True"))
        self.assertLess(complete, source.index('        original_jobs = helper.job_ids(transport, journal)'))
        tree = ast.parse(source)
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'main')
        nested = {node.name: node for node in main.body if isinstance(node, ast.FunctionDef)}
        for name in ('capture_candidate', 'emit_subject'):
            self.assertFalse(any(isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                                 and node.func.attr in ('read', 'read_json') for node in ast.walk(nested[name])))
        self.assertEqual(sum(isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                             and node.func.attr in ('read', 'read_json') for node in ast.walk(nested['retain_subject'])), 4)
        expected = ast.parse("""require(refused['error']['code'] == 'E_HIA_TYPE'
            and refused['error']['phase'] == 'core_verification'
            and refused['error']['message'] == 'E_HIA_TYPE: public exports cannot carry resource descriptors'
            and 'result' not in refused,
            'complete f0 export was not refused at the original Core import boundary')""").body[0].value
        self.assertIn(ast.dump(expected), [ast.dump(node) for node in ast.walk(main) if isinstance(node, ast.Call)])
        for statement in ("complete_session = complete['session']",
                          "borrowed_document = deepcopy(complete['checked'].as_dict())",
                          "borrowed_document['exports'] = ['f0']"):
            self.assertIn(ast.dump(ast.parse(statement).body[0]),
                          [ast.dump(node) for node in ast.walk(main) if isinstance(node, ast.Assign)])

    def test_read_contract_excludes_context_and_service_keeps_original_budget_guard(self):
        import ast
        root = Path(observer.__file__).resolve().parents[2]
        catalog = json.loads((root/'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes())
        schema = next(tool['inputSchema'] for tool in catalog['tools'] if tool['name'] == 'hia_read')
        self.assertIs(schema['additionalProperties'], False)
        self.assertEqual(set(schema['properties']), {'catalog_sha256', 'artifact', 'max_bytes', 'cursor'})
        self.assertEqual(schema['properties']['max_bytes']['maximum'], 65536)
        tree = ast.parse((root/'hepta/hia_agent_service.py').read_bytes())
        methods = {node.name: node for node in ast.walk(tree) if isinstance(node, ast.FunctionDef)}
        reader = methods['_hia_read']
        self.assertFalse(any(isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                             and node.func.attr in ('_context', '_budget', '_consume_attempt') for node in ast.walk(reader)))
        self.assertTrue(any(isinstance(node, ast.Call) and ast.unparse(node.func) == 'self.store.get'
                            for node in ast.walk(reader)))
        guards = [node for node in ast.walk(methods['_reference_call']) if isinstance(node, ast.If)
                  and ast.unparse(node.test) == "'context' in arguments"]
        self.assertEqual(len(guards), 1)
        self.assertTrue(any(isinstance(node, ast.Call) and ast.unparse(node.func) == 'self._budget'
                            for node in ast.walk(guards[0])))



from contextlib import contextmanager
from types import ModuleType
from unittest.mock import patch


class ObservationPoolConsumerSourceTests(unittest.TestCase):
    def main_tree(self):
        import ast
        path = Path(observer.__file__)
        tree = ast.parse(path.read_bytes())
        main = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == 'main')
        return path, main

    @contextmanager
    def transport_fixture(self, *, selected):
        """Run only the original consumer functions against inert transport objects."""
        import ast
        path, main = self.main_tree()
        names = ('check_sources', 'close_transport', 'open_transport', 'checked_call')
        definitions = [deepcopy(next(node for node in main.body
            if isinstance(node, ast.FunctionDef) and node.name == name)) for name in names]
        factory = ast.parse('def original_consumer_functions():\n    active_config = transport = None\n').body[0]
        factory.body.extend(definitions)
        factory.body.append(ast.Return(value=ast.Tuple(
            elts=[ast.Name(id=name, ctx=ast.Load()) for name in names], ctx=ast.Load())))
        unit = ast.Module(body=[factory], type_ignores=[])
        state = SimpleNamespace(events=[], created=[], configs={}, binding_refused=False,
                                source_changed=False, saved=0)
        hepta, runtime_source, output = Path('/inert/hepta'), Path('/inert/runtime'), Path('/inert/output')
        expected = {str(root): {'source': str(root), 'complete': 'original'}
                    for root in (hepta, runtime_source)}
        experiments = {'entries': ['original-experiment-source']}
        report = {'transport_sessions': [],
                  'python_source_imports': [expected[str(root)] for root in (hepta, runtime_source)],
                  'experiment_imports': experiments}
        binding = {'profile': 'hepta-observation-ssh-pool/v1', 'inert_original': True} if selected else None
        environment = {'PATH': '/inert/bin', 'HIA_DISPOSABLE_OBSERVATION_POOL': 'true'}

        def inventory(root):
            state.events.append(('source', str(root)))
            return {**expected[str(root)], **({'complete': 'changed'} if state.source_changed else {})}

        def experiment_inventory(root):
            self.assertEqual(root, hepta)
            state.events.append(('experiment', str(root)))
            return deepcopy(experiments)

        def write_json(path, config):
            state.events.append(('config', str(path)))
            state.configs[str(path)] = deepcopy(config)

        def selected_arguments(observed, path, env):
            self.assertIs(observed, binding)
            self.assertIs(env, environment)
            self.assertIn(str(path), state.configs)
            state.events.append(('observation_arguments', str(path)))
            if state.binding_refused:
                raise RuntimeError('original observation binding changed')
            return ['--runtime-observation-pool-profile', str(output / 'observation-ssh/profile.json')]

        def save():
            state.saved += 1

        def make_transport(arguments, **kwargs):
            state.events.append(('transport', tuple(arguments)))
            current = SimpleNamespace(arguments=list(arguments), options=kwargs, initialized={'inert': True},
                                      protocol_records=[], returncode=0, calls=[])
            current.process = SimpleNamespace(pid=8100 + len(state.created), poll=lambda: current.returncode)
            current.stderr = lambda: ''
            def call(tool, arguments):
                state.events.append(('call', tool))
                current.calls.append((tool, deepcopy(arguments)))
                return {'original_call_number': len(current.calls), 'arguments': deepcopy(arguments)}
            def close():
                state.events.append(('controller_close', current.process.pid))
            current.call, current.close = call, close
            state.created.append(current)
            return current

        module = ModuleType('tools.hia_agent_native_transport')
        module.MCPStdio = make_transport
        namespace = {'Path': Path, 'require': observer.require, 'helper': SimpleNamespace(
                source_import_inventory=inventory, write_json=write_json),
            'experiment_import_inventory': experiment_inventory, 'hepta': hepta,
            'runtime_source': runtime_source, 'runtime': runtime_source / 'target/debug/hepta-runtime',
            'output': output, 'ssh': SimpleNamespace(env=environment),
            'args': SimpleNamespace(environment_profile=observer.GITHUB_ENVIRONMENT),
            'EXISTING_DEV_ENVIRONMENT': observer.EXISTING_DEV_ENVIRONMENT,
            'PRIVATE_LOCAL_ENVIRONMENT': observer.PRIVATE_LOCAL_ENVIRONMENT,
            'observation_profile': SimpleNamespace(arguments=selected_arguments),
            'observation_binding': binding, 'report': report, 'save': save}
        exec(compile(ast.fix_missing_locations(unit), str(path), 'exec'), namespace)
        check, close, opened, called = namespace['original_consumer_functions']()
        with patch.dict(sys.modules, {'tools.hia_agent_native_transport': module}):
            yield SimpleNamespace(state=state, report=report, environment=environment, output=output,
                runtime=namespace['runtime'], runtime_source=runtime_source, binding=binding,
                check=check, close=close, open=opened, call=called)

    def config(self, profile=observer.PROFILE, *, fresh=False):
        return {'state_dir': '/inert/fresh-controller' if fresh else '/inert/controller',
            'hosts': {'loopback': {'remote_state_dir': '/inert/fresh-owner' if fresh else '/inert/owner'}},
            'hia_worker': {'selfhost_module_profile': profile, 'timeout_seconds': 120,
                           'memory_max_bytes': 1073741824}}

    def test_explicit_pool_cli_rejects_other_environments_before_any_path_or_fixture(self):
        arguments = []
        for name in ('runtime', 'runtime-source', 'hepta', 'manifest', 'output'):
            arguments.extend(('--' + name, '/inert/' + name))
        for name in ('runtime-source', 'hepta-source', 'manifest-sha256'):
            arguments.extend(('--expected-' + name, 'a' * (64 if name.endswith('sha256') else 40)))
        for name in ('word', 'complete'):
            arguments.extend(('--expected-' + name + '-object-sha256', 'b' * 64,
                              '--expected-' + name + '-object-bytes', '1'))
        for environment, allow in ((observer.GITHUB_ENVIRONMENT, False),
                                   (observer.EXISTING_DEV_ENVIRONMENT, True),
                                   (observer.PRIVATE_LOCAL_ENVIRONMENT, True)):
            argv = [*arguments, '--disposable-observation-pool', '--environment-profile', environment]
            if allow:
                argv.append('--allow-disposable-sshd')
            with self.subTest(environment=environment, allow=allow), \
                    patch.object(observer, 'load_fixture') as fixture, \
                    patch.object(observer.os, 'umask') as umask, \
                    patch.object(observer.Path, 'resolve') as resolve:
                with self.assertRaisesRegex(RuntimeError, 'explicitly allowed disposable SSH'):
                    observer.main(argv)
                fixture.assert_not_called()
                umask.assert_not_called()
                resolve.assert_not_called()

    def test_selected_setup_uses_reviewed_original_adapter_and_records_only_completed_prepare(self):
        import ast
        path, main = self.main_tree()
        runner = next(node for node in main.body if isinstance(node, ast.Try))
        setup = next(node for node in runner.body if isinstance(node, ast.If)
                     and ast.unparse(node.test) == 'args.disposable_observation_pool')
        preceding = runner.body[runner.body.index(setup) - 1]
        self.assertEqual(ast.unparse(preceding), 'ssh.start()')
        openings = [index for index, node in enumerate(runner.body)
                    if isinstance(node, ast.Expr) and isinstance(node.value, ast.Call)
                    and isinstance(node.value.func, ast.Name) and node.value.func.id == 'open_transport']
        self.assertTrue(openings)
        self.assertLess(runner.body.index(setup), min(openings))
        unit = ast.Module(body=[deepcopy(setup)], type_ignores=[])
        for enabled, prepare_fails in ((False, False), (True, False), (True, True)):
            events, report = [], {}
            binding = {'inert_original': True}
            def selected(*arguments):
                events.append(('selected', arguments))
                return True
            def prepare(ssh, output):
                events.append(('prepare', ssh, output))
                if prepare_fails:
                    raise RuntimeError('original preparation refused')
                return binding
            adapter = SimpleNamespace(selected=selected, prepare=prepare)
            def load(root):
                events.append(('load_reviewed', root))
                return adapter
            namespace = {'args': SimpleNamespace(disposable_observation_pool=enabled,
                    environment_profile=observer.GITHUB_ENVIRONMENT, allow_disposable_sshd=True),
                'helper': SimpleNamespace(load_reviewed_observation_profile=load),
                'runtime_source': Path('/inert/runtime'), 'ssh': object(), 'output': Path('/inert/output'),
                'observation_profile': None, 'observation_binding': None,
                'report': report, 'save': lambda: events.append(('save',))}
            with self.subTest(enabled=enabled, prepare_fails=prepare_fails):
                if prepare_fails:
                    with self.assertRaisesRegex(RuntimeError, 'preparation refused'):
                        exec(compile(ast.fix_missing_locations(unit), str(path), 'exec'), namespace)
                    self.assertIsNone(namespace['observation_binding'])
                    self.assertNotIn('observation_ssh', report)
                    self.assertNotIn(('save',), events)
                else:
                    exec(compile(ast.fix_missing_locations(unit), str(path), 'exec'), namespace)
                    if enabled:
                        self.assertIs(namespace['observation_binding'], binding)
                        self.assertIs(report['observation_ssh'], binding)
                        self.assertEqual([item[0] for item in events], ['load_reviewed', 'selected', 'prepare', 'save'])
                        self.assertEqual(events[1][1], (True, observer.GITHUB_ENVIRONMENT, True))
                    else:
                        self.assertEqual(events, [])
                        self.assertIsNone(namespace['observation_binding'])

    def test_unselected_transport_keeps_original_argv_timeout_and_ambient_flags_do_not_select(self):
        with self.transport_fixture(selected=False) as fixture:
            config = self.config()
            fixture.open(config, 'runtime-config.json')
            current = fixture.state.created[0]
            self.assertEqual(current.arguments, [str(fixture.runtime), 'mcp', '--path', str(fixture.output),
                '--runtime-config', str(fixture.output / 'runtime-config.json')])
            self.assertEqual(current.options, {'cwd': fixture.runtime_source, 'env': fixture.environment, 'timeout': 180})
            self.assertFalse(any(row[0] == 'observation_arguments' for row in fixture.state.events))
            self.assertEqual(fixture.state.configs[str(fixture.output / 'runtime-config.json')], config)
            fixture.close()
            self.assertEqual(fixture.report['transport_sessions'][0]['returncode'], 0)

    def test_every_restart_revalidates_original_profile_and_keeps_independent_controller_states(self):
        for profile in (observer.PROFILE, observer.NATIVE_CORE_PROFILE,
                        observer.GENERATION_PROFILE, observer.GENERATION_NATIVE_CORE_PROFILE):
            with self.subTest(profile=profile), self.transport_fixture(selected=True) as fixture:
                original, fresh = self.config(profile), self.config(profile, fresh=True)
                self.assertEqual(original['hia_worker'], fresh['hia_worker'])
                for name, config in (('runtime-config.json', original),
                        ('runtime-config-restart.json', original), ('runtime-config-fresh-worker.json', fresh)):
                    fixture.open(config, name)
                    response = fixture.call('hia_describe', {'section': 'backend'})
                    self.assertEqual(response['original_call_number'], 1)
                    fixture.close()
                self.assertEqual(len(fixture.state.created), 3)
                expected_paths = [str(fixture.output / name) for name in
                    ('runtime-config.json', 'runtime-config-restart.json', 'runtime-config-fresh-worker.json')]
                selected_paths = [row[1] for row in fixture.state.events if row[0] == 'observation_arguments']
                self.assertEqual(selected_paths, expected_paths)
                for current, path in zip(fixture.state.created, expected_paths):
                    self.assertEqual(current.arguments, [str(fixture.runtime), 'mcp', '--path', str(fixture.output),
                        '--runtime-config', path, '--runtime-observation-pool-profile',
                        str(fixture.output / 'observation-ssh/profile.json')])
                    self.assertEqual(current.options['timeout'], 180)
                    self.assertNotIn('--runtime-file-observation-pool', current.arguments)
                self.assertEqual(len({row['pid'] for row in fixture.report['transport_sessions']}), 3)
                self.assertEqual([row['controller_state'] for row in fixture.report['transport_sessions']],
                                 [original['state_dir'], original['state_dir'], fresh['state_dir']])
                self.assertEqual([row['returncode'] for row in fixture.report['transport_sessions']], [0, 0, 0])

    def test_binding_refusal_precedes_new_transport_and_cannot_fall_back_on_restart(self):
        with self.transport_fixture(selected=True) as fixture:
            fixture.state.binding_refused = True
            with self.assertRaisesRegex(RuntimeError, 'binding changed'):
                fixture.open(self.config(), 'runtime-config.json')
            self.assertEqual(fixture.state.created, [])
            fixture.state.binding_refused = False
            fixture.open(self.config(), 'runtime-config.json')
            fixture.close()
            fixture.state.binding_refused = True
            with self.assertRaisesRegex(RuntimeError, 'binding changed'):
                fixture.open(self.config(), 'runtime-config-restart.json')
            self.assertEqual(len(fixture.state.created), 1)
            self.assertEqual(len(fixture.report['transport_sessions']), 1)

    def test_each_tool_still_checks_both_complete_source_sets_before_and_after_without_result_reuse(self):
        with self.transport_fixture(selected=True) as fixture:
            fixture.open(self.config(), 'runtime-config.json')
            fixture.state.events.clear()
            first = fixture.call('hia_read', {'artifact': 'same-original', 'offset': 0})
            second = fixture.call('hia_read', {'artifact': 'same-original', 'offset': 0})
            self.assertEqual([first['original_call_number'], second['original_call_number']], [1, 2])
            self.assertEqual([row[0] for row in fixture.state.events],
                             ['source', 'source', 'experiment', 'call', 'source', 'source', 'experiment'] * 2)
            fixture.state.source_changed = True
            with self.assertRaisesRegex(RuntimeError, 'Python import bytes changed'):
                fixture.call('hia_read', {'artifact': 'same-original', 'offset': 0})
            self.assertEqual(len(fixture.state.created[0].calls), 2)
            fixture.close()

    def test_nonzero_controller_exit_is_retained_and_does_not_become_successful_cleanup(self):
        for returncode in (1, -15, None):
            with self.subTest(returncode=returncode), self.transport_fixture(selected=True) as fixture:
                fixture.open(self.config(), 'runtime-config.json')
                fixture.state.created[0].returncode = returncode
                with self.assertRaisesRegex(RuntimeError, 'did not exit normally'):
                    fixture.close()
                self.assertEqual(fixture.report['transport_sessions'][0]['returncode'], returncode)
                self.assertEqual(fixture.state.saved, 1)
                fixture.close()
                self.assertEqual(fixture.state.saved, 1)

    def test_cleanup_closes_controller_before_empty_pool_parent_and_never_masks_failure(self):
        import ast
        path, main = self.main_tree()
        runner = next(node for node in main.body if isinstance(node, ast.Try))
        final = ast.Module(body=deepcopy(runner.finalbody), type_ignores=[])
        for original_status, selected, mcp_failure, pool_failure in (
                ('PASS', False, False, False), ('PASS', True, False, False), ('HOLD', True, False, False),
                ('PASS', True, True, False), ('PASS', True, False, True), ('PASS', True, True, True)):
            events, errors, report = [], [], {'status': original_status}
            binding = {'inert_original': True} if selected else None
            environment = {'PATH': '/inert/bin'}
            def close_controller():
                events.append('controller')
                if mcp_failure:
                    raise RuntimeError('original controller failure')
            def close_pool(actual, env):
                self.assertIs(actual, binding)
                self.assertIs(env, environment)
                events.append('pool')
                if pool_failure:
                    raise RuntimeError('original socket directory remains')
                return {'profile_removed': True, 'inert_control_only': True}
            def close_ssh():
                events.append('ssh')
                return []
            namespace = {'transport': None, 'client': None, 'cleanup_errors': errors, 'report': report,
                'close_transport': close_controller, 'observation_binding': binding,
                'observation_profile': SimpleNamespace(close=close_pool),
                'ssh': SimpleNamespace(env=environment, close=close_ssh),
                'state_root': SimpleNamespace(exists=lambda: False),
                'save': lambda: events.append('save'),
                'journal': SimpleNamespace(close=lambda: events.append('journal'))}
            with self.subTest(original_status=original_status, selected=selected,
                              mcp_failure=mcp_failure, pool_failure=pool_failure):
                exec(compile(ast.fix_missing_locations(final), str(path), 'exec'), namespace)
                self.assertEqual(events, ['controller', *(['pool'] if selected else []), 'ssh', 'save', 'journal'])
                self.assertIs(report['cleanup_errors'], errors)
                self.assertEqual(report['status'], 'HOLD' if mcp_failure or pool_failure else original_status)
                if mcp_failure:
                    self.assertIn('MCP: original controller failure', errors)
                if pool_failure:
                    self.assertIn('observation SSH: original socket directory remains', errors)
                    self.assertNotIn('observation_ssh_cleanup', report)
                elif selected:
                    self.assertEqual(report['observation_ssh_cleanup'],
                                     {'profile_removed': True, 'inert_control_only': True})


if __name__ == '__main__':
    unittest.main()
