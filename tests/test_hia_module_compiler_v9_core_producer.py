"""Pure composition contracts; no native image or qualification is fabricated.

The real source-built package and completed native calls are required by
run_core_controls.py and the --native-core ordinary worker qualification.
"""
from __future__ import annotations

from contextlib import contextmanager, redirect_stderr
from copy import copy, deepcopy
import importlib.util
import io
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_module_compiler_v9_core_producer as policy
from hepta.hia_program import verify_program, HIAProgramRejected
from hepta.hia_producer_scope_state import COMPILER_PRODUCER


def document():
    return {'schema':'hepta.hia.program.v8', 'module':'wire_controls', 'functions':[
        {'name':'f', 'params':[], 'returns':[], 'effects':[], 'entry':'entry', 'blocks':[
            {'id':'entry', 'params':[], 'ops':[], 'term':{'op':'ret', 'values':[]}}]}]}


class CoreCompositionWireTests(unittest.TestCase):
    def setUp(self):
        self.program = verify_program(document())
        # A wire-validation fixture is not a completed native observation.
        self.binding = {'test_wire_binding': '1' * 64}
        self.observation = {'schema':policy.OBSERVATION_SCHEMA,
            'observation_scope':'a' * 32, 'invocation':1,
            'canonical_core_sha256':self.program.sha256,
            'canonical_bytes':len(self.program.canonical_bytes),
            'native_entry_completed':True, 'return_status':0,
            'owner_binding':deepcopy(self.binding),
            'hosted_declaration_or_body_policy_used':False,
            'receipt_authorizes_execution':False}

    def test_retained_wire_binds_subject_without_reexecuting_or_mapping(self):
        with patch.object(policy.core.NativeCoreAdmission, '__init__',
                          side_effect=AssertionError('wire validation must not map an image')):
            policy.validate_observation(self.observation, self.program, self.binding)
            changed = document()
            changed['module'] = 'another_subject'
            with self.assertRaises(policy.SelfhostBuildRejected):
                policy.validate_observation(self.observation, verify_program(changed), self.binding)

    def test_boolean_numbers_scope_and_unknown_fields_are_refused(self):
        cases = [('invocation', True), ('invocation', 0), ('invocation', 1 << 64),
            ('canonical_bytes', True), ('return_status', False), ('return_status', 1),
            ('native_entry_completed', 1), ('observation_scope', 'A' * 32),
            ('hosted_declaration_or_body_policy_used', 0), ('receipt_authorizes_execution', 0)]
        for field, value in cases:
            with self.subTest(field=field, value=value):
                changed = deepcopy(self.observation)
                changed[field] = value
                with self.assertRaises(policy.SelfhostBuildRejected) as error:
                    policy.validate_observation(changed, self.program, self.binding)
                self.assertEqual(error.exception.code, 'E_HIA_MODULE_V9_CORE_INSTALLATION')
        for changed in ({**self.observation, 'unowned':True},
                {key:value for key,value in self.observation.items() if key != 'owner_binding'}):
            with self.assertRaises(policy.SelfhostBuildRejected):
                policy.validate_observation(changed, self.program, self.binding)

    def test_another_binding_cannot_authorize_a_retained_observation(self):
        with self.assertRaises(policy.SelfhostBuildRejected):
            policy.validate_observation(self.observation, self.program, {'test_wire_binding':'2' * 64})
        self.observation['owner_binding'] = {'count':True}
        with self.assertRaises(policy.SelfhostBuildRejected):
            policy.validate_observation(self.observation, self.program, {'count':1})

    def test_single_original_core_helper_has_no_external_selector_or_authority(self):
        value = policy.helper_value('1' * 64)
        self.assertEqual(value['helpers'], [{'selector':policy.core.SELECTOR,
            'manifest_path':'core-admission.manifest.json', 'manifest_sha256':'1' * 64}])
        scope = policy.composition_scope()
        self.assertEqual(scope['module_native_build_calls'], 38)
        self.assertEqual(scope['core_native_compile_calls'], 1)
        self.assertEqual((scope['core_native_compile_wall_seconds'], scope['core_native_compile_cpu_seconds'],
            scope['core_native_compile_address_bytes'], scope['core_native_compile_stack_bytes'],
            scope['cleanup_seconds']), (20, 10, 256 << 20, 8 << 20, 3))
        self.assertFalse(scope['whole_worker_self_hosted'])
        self.assertFalse(scope['execution_authority'])
        for pin in ('', 'A' * 64, True, '1' * 63):
            with self.assertRaises(policy.SelfhostBuildRejected):
                policy.helper_value(pin)

    def test_only_named_stderr_capture_can_be_empty(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'stderr.log'
            path.touch(mode=0o600)
            captured = policy.read_artifact(path, allow_empty=True)
            self.assertEqual(captured.raw, b'')
            with self.assertRaises(ValueError):
                policy.read_artifact(path)

    def test_unbound_package_header_is_refused_before_any_module_or_image(self):
        with tempfile.TemporaryDirectory() as directory:
            path = Path(directory) / 'module-core-manifest.json'
            raw = policy.canonical({'schema':policy.SCHEMA, 'profile':policy.PROFILE,
                'target':policy.module.TARGET, 'qualification':'development',
                'source_map_sha256':'1' * 64, 'files':{}})
            path.write_bytes(raw)
            path.chmod(0o600)
            with (patch.object(policy.module, 'ModuleV9Selection', side_effect=AssertionError('premature module selection')),
                  patch.object(policy.core.NativeCoreAdmission, '__init__', side_effect=AssertionError('premature mapping'))):
                with self.assertRaisesRegex(policy.SelfhostBuildRejected, 'closed current native Core composition'):
                    policy.ModuleV9CoreSelection(path, policy.digest(raw))
                with self.assertRaisesRegex(policy.SelfhostBuildRejected, 'operator pin'):
                    policy.ModuleV9CoreSelection(path, '0' * 64)

    def test_another_producer_is_refused_before_construction(self):
        token = COMPILER_PRODUCER.set(object())
        try:
            with patch.object(policy, 'ModuleV9CoreProducer', side_effect=AssertionError('premature construction')):
                with self.assertRaisesRegex(policy.SelfhostBuildRejected, 'another compiler producer'):
                    with policy.module_compiler_v9_core_scope('/missing', '1' * 64):
                        self.fail('unexpected selected scope')
        finally:
            COMPILER_PRODUCER.reset(token)


class CoreDescriptionIdentityTests(unittest.TestCase):
    @contextmanager
    def metadata_fixture(self):
        # Exercise the real metadata and child-binding checks, then stop at the
        # external helper boundary. No image is constructed, selected or mapped;
        # physical custody and native-owner admission belong to the native gate.
        child = object.__new__(policy.module.ModuleV9Selection)
        child.value = {'source_map_sha256': '1' * 64, 'qualification': 'development'}
        child.sha256, child.proof = '2' * 64, {'test_metadata_fixture': True}
        child.source_names, child.snapshots = (), []
        child.base = SimpleNamespace(check=lambda: None)
        child._metadata_preimage = policy.module.canonical(
            {'manifest': child.value, 'proof': child.proof})
        composition = object.__new__(policy.ModuleV9CoreSelection)
        composition.module_selection, composition.module_source_names = child, ()
        composition.snapshots, composition.sources = [], []
        composition.value = {'source_map_sha256': '3' * 64, 'qualification': 'development',
            'files': {'core-admission.manifest.json': {'sha256': '4' * 64}}}
        composition.sha256, composition.helper_sha256 = '5' * 64, '6' * 64
        composition.core_manifest = {'image_sha256': '7' * 64}
        composition._preimage = policy.canonical(
            {'manifest': composition.value, 'core': composition.core_manifest})
        producer = object.__new__(policy.ModuleV9CoreProducer)
        producer.composition, producer.module_selection = composition, child
        producer.owner = (policy.os.getpid(), policy.threading.get_ident())

        class ExternalNativeBoundary(Exception):
            pass

        def external_boundary():
            raise ExternalNativeBoundary()

        producer.binding = SimpleNamespace(check=external_boundary)
        checked_selection = producer.check_selection

        def check_metadata_boundary():
            try:
                checked_selection()
            except ExternalNativeBoundary:
                pass

        producer.check_selection = check_metadata_boundary
        base = {'schema': 'test-only-base-description', 'retained': {'values': [1, 2]}}
        with (patch.object(policy.module, 'source_paths', return_value=()),
              patch.object(policy.module, 'check_repository_imports'),
              patch.object(policy.core, 'installed_core_admission',
                           side_effect=AssertionError('metadata fixture cannot select a native image')),
              patch.object(policy.module.SelfhostProducer, 'description', autospec=True,
                           side_effect=lambda _producer: deepcopy(base)) as description):
            yield producer, child, base, description

    def test_description_preserves_public_identities_without_mutable_aliases(self):
        with self.metadata_fixture() as (producer, child, base, _description):
            expected = {**deepcopy(base), 'module_installation': child.identity(),
                        'native_core_installation': producer.composition.identity()}
            value = producer.description()
            self.assertEqual(value, expected)
            value['module_installation']['scope']['execution_authority'] = 'changed by consumer'
            self.assertEqual(value['native_core_installation']['module_installation'],
                             expected['module_installation'])
            value['native_core_installation']['module_installation']['scope'].clear()
            value['native_core_installation']['scope']['output_kinds'].append('unselected')
            value['retained']['values'].append(3)
            self.assertEqual(child.identity(), expected['module_installation'])
            self.assertEqual(producer.composition.identity(), expected['native_core_installation'])
            self.assertEqual(producer.description(), expected)

    def test_description_refuses_metadata_changed_during_field_assembly(self):
        with self.metadata_fixture() as (producer, _child, base, description):
            def change_metadata(_producer):
                producer.composition.value['source_map_sha256'] = '8' * 64
                return deepcopy(base)
            description.side_effect = change_metadata
            with self.assertRaisesRegex(policy.SelfhostBuildRejected,
                                        'composition metadata changed') as error:
                producer.description()
            self.assertEqual(error.exception.code, 'E_HIA_MODULE_V9_CORE_INSTALLATION')

    def test_description_refuses_an_equivalent_replacement_child_during_assembly(self):
        with self.metadata_fixture() as (producer, child, base, description):
            replacement = copy(child)
            self.assertEqual(replacement.identity(), child.identity())
            def change_child(_producer):
                producer.module_selection = replacement
                return deepcopy(base)
            description.side_effect = change_child
            with self.assertRaisesRegex(policy.SelfhostBuildRejected,
                                        'child selection changed') as error:
                producer.description()
            self.assertEqual(error.exception.code, 'E_HIA_MODULE_V9_CORE_INSTALLATION')



class CoreCompositionSourceRosterTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.hia_selfhost_contract import CONTRACT_PATH, validated_snapshot
        cls.contract_path = CONTRACT_PATH
        cls.contract, cls.expected = validated_snapshot()
        cls.cold_files = cls.contract["source_identity"]["files"]

    def fixture(self):
        return deepcopy(self.contract), dict(self.expected)

    def assert_refused_before_capture(self, contract, expected):
        with (patch("tools.hia_selfhost_contract.validated_snapshot",
                    return_value=(contract, expected)),
              patch.object(policy.module, "_read",
                           side_effect=AssertionError("captured before source admission")) as capture):
            with self.assertRaisesRegex(policy.SelfhostBuildRejected,
                                        "complete current compiler and Core source inventory"):
                policy.capture_sources()
            capture.assert_not_called()

    def test_fixed_generated_contract_is_captured_outside_original_source_member_bound(self):
        self.assertNotIn(self.contract_path, self.cold_files)
        self.assertLessEqual(len(self.cold_files), policy.module.MAX_SOURCE_FILES)
        self.assertEqual(set(self.expected), set(self.cold_files) | {self.contract_path})
        raw, captures = policy.capture_sources()
        value = policy.module._decode(raw)
        self.assertEqual(set(value["files"]), set(self.expected))
        self.assertEqual(len(captures), len(self.expected))
        self.assertLessEqual(len(raw), policy.LIMIT)
        by_path = {item.path.relative_to(policy.ROOT).as_posix(): item for item in captures}
        self.assertEqual(set(by_path), set(self.expected))
        for name, pin in self.expected.items():
            self.assertEqual(value["files"][name],
                             {"bytes": len(by_path[name].raw), "sha256": pin})
            self.assertEqual(policy.digest(by_path[name].raw), pin)

    def test_2049_source_members_remain_refused_before_any_capture(self):
        contract, expected = self.fixture()
        cold = contract["source_identity"]["files"]
        index = 0
        while len(cold) <= policy.module.MAX_SOURCE_FILES:
            name = "tests/unselected_source_bound_fixture_%d.py" % index
            index += 1
            self.assertNotIn(name, cold)
            cold[name] = expected[name] = "1" * 64
        self.assertEqual(len(cold), policy.module.MAX_SOURCE_FILES + 1)
        self.assert_refused_before_capture(contract, expected)

    def test_contract_collision_missing_member_extra_member_and_changed_pin_are_refused(self):
        cases = []
        contract, expected = self.fixture()
        contract["source_identity"]["files"][self.contract_path] = expected[self.contract_path]
        cases.append(("contract collision", contract, expected))
        contract, expected = self.fixture()
        del expected[self.contract_path]
        cases.append(("missing generated contract", contract, expected))
        contract, expected = self.fixture()
        expected["tests/unselected_extra_source.py"] = "1" * 64
        cases.append(("second extra source", contract, expected))
        contract, expected = self.fixture()
        del expected[policy.CORE_SOURCE]
        cases.append(("missing real source", contract, expected))
        contract, expected = self.fixture()
        expected[policy.CORE_SOURCE] = "0" * 64
        cases.append(("different source pin", contract, expected))
        contract, expected = self.fixture()
        expected[self.contract_path] = True
        cases.append(("non-digest generated contract", contract, expected))
        for label, contract, expected in cases:
            with self.subTest(case=label):
                self.assert_refused_before_capture(contract, expected)

    def test_changed_generated_contract_pin_is_refused_by_actual_file_capture(self):
        contract, expected = self.fixture()
        expected[self.contract_path] = "0" * 64
        with patch("tools.hia_selfhost_contract.validated_snapshot",
                   return_value=(contract, expected)):
            with self.assertRaisesRegex(policy.SelfhostBuildRejected,
                                        "current composition source differs"):
                policy.capture_sources()


class CoreCompositionRoutingTests(unittest.TestCase):
    def flags(self):
        return ['--selfhost-module-profile',policy.WORKER_PROFILE,
            '--selfhost-compiler-manifest','/operator/module-core-manifest.json',
            '--selfhost-compiler-sha256','1' * 64,'--installation-manifest']

    def test_explicit_route_only_enters_its_paired_scope(self):
        from hepta import hia_agent_worker as worker
        entered = []
        @contextmanager
        def route_only(manifest, pin):
            entered.append((manifest, pin))
            yield None
        with (patch.object(policy, 'module_compiler_v9_core_scope', side_effect=route_only),
              patch.object(policy.module, 'module_compiler_v9_scope', side_effect=AssertionError('wrong profile')),
              patch.object(worker, '_reference_run', return_value=37) as run):
            self.assertEqual(worker.main(self.flags()), 37)
        self.assertEqual(entered, [('/operator/module-core-manifest.json','1' * 64)])
        self.assertEqual(run.call_count, 1)

    def test_independent_helpers_delivery_and_execution_stay_exclusive(self):
        from hepta import hia_agent_worker as worker
        for option in ('--native-helpers-manifest', '--expected-native-helpers-sha256',
                '--selfhost-delivery-profile', '--selfhost-execution-profile'):
            with self.subTest(option=option):
                error = io.StringIO()
                with (redirect_stderr(error),
                      patch.object(policy, 'module_compiler_v9_core_scope', side_effect=AssertionError('selected before rejection')),
                      patch.object(worker, '_reference_run', side_effect=AssertionError('worker started before rejection'))):
                    self.assertEqual(worker.main(self.flags() + [option,'unselected']), 2)
                self.assertIn('exclusive with other producer, helper, delivery and execution selections', error.getvalue())

    def test_both_operator_pins_are_required(self):
        from hepta import hia_agent_worker as worker
        error = io.StringIO()
        with (redirect_stderr(error),
              patch.object(policy, 'module_compiler_v9_core_scope', side_effect=AssertionError('selected before pins'))):
            self.assertEqual(worker.main(['--selfhost-module-profile',policy.WORKER_PROFILE]), 2)
        self.assertIn('requires both administrator manifest pins', error.getvalue())


class CoreFunctionalFixtureTests(unittest.TestCase):
    def test_native_rejection_fixture_expectations_are_independent_reference_decisions(self):
        # This checks test inputs only, and is not the native functional gate.
        path = Path(__file__).resolve().parents[1] / 'experiments/hia_compiler_modules_v9_worker/run_core_controls.py'
        spec = importlib.util.spec_from_file_location('core_control_fixtures', path)
        controls = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(controls)
        for label, value, code in controls.rejected_inputs():
            with self.subTest(label=label):
                with self.assertRaises(HIAProgramRejected) as error:
                    verify_program(value)
                self.assertEqual(error.exception.code, code)


if __name__ == '__main__':
    unittest.main()
