"""Pure composition contracts; no native image or qualification is fabricated.

The real source-built package and completed native calls are required by
run_core_controls.py and the --native-core ordinary worker qualification.
"""
from __future__ import annotations

from contextlib import contextmanager, redirect_stderr
from copy import copy, deepcopy
import ast
import importlib.util
import inspect
import io
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_module_compiler_v9_core_producer as policy
from hepta.hia_program import verify_program, HIAProgramRejected
from hepta.hia_producer_scope_state import COMPILER_PRODUCER


@contextmanager
def bounded_source_roster_fixture(cold_count):
    """Real files for the retained count boundary, never a current cold pass.

    The complete retained v1 checkout is replayed separately. This small-file
    fixture exercises the unchanged v1 algorithm at its exact 2048/2049
    boundary without removing any members from the actual current checkout.
    """
    from tools.hia_selfhost_contract import CONTRACT_PATH
    original_core = (policy.ROOT / policy.CORE_SOURCE).read_bytes()
    with tempfile.TemporaryDirectory(prefix="native-core-source-count-fixture-") as directory:
        root = Path(directory)
        cold = {}
        for index in range(cold_count):
            name = policy.CORE_SOURCE if index == 0 else "fixture/member-%05d.py" % index
            raw = original_core if index == 0 else b"# source-count fixture only\n"
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            path.chmod(0o644)
            cold[name] = policy.digest(raw)
        contract = {"fixture_only": True, "source_identity": {"files": cold}}
        path = root / CONTRACT_PATH
        path.parent.mkdir(parents=True, exist_ok=True)
        raw = policy.canonical(contract)
        path.write_bytes(raw)
        path.chmod(0o644)
        expected = {**cold, CONTRACT_PATH: policy.digest(raw)}
        names = tuple(sorted((policy.CORE_SOURCE, CONTRACT_PATH)))
        with (patch.object(policy, "ROOT", root),
              patch.object(policy.module, "source_paths", return_value=names),
              patch("tools.hia_selfhost_contract.validated_snapshot",
                    side_effect=lambda: (deepcopy(contract), dict(expected)))):
            yield root, contract, expected, names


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
        composition.value = {'schema': policy.SCHEMA, 'profile': policy.PROFILE,
            'source_map_sha256': '3' * 64, 'qualification': 'development',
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
        from tools.hia_selfhost_contract import CONTRACT_PATH
        cls.contract_path = CONTRACT_PATH
        _root, cls.contract, cls.expected, _names = cls.enterClassContext(
            bounded_source_roster_fixture(policy.module.MAX_SOURCE_FILES))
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


class CoreCompositionSourceGraphV2Tests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.hia_selfhost_contract import CONTRACT_PATH, validated_snapshot
        cls.contract_path = CONTRACT_PATH
        cls.contract, cls.expected = validated_snapshot()
        cls.module_names = policy.module.source_paths()

    def capture(self):
        return policy.capture_sources(source_count_contract=policy.SOURCE_COUNT_V2)

    def test_retained_v1_capture_scope_and_identity_bodies_keep_original_bytes(self):
        for function, old_name, pin in (
                (policy._capture_sources_v1, "capture_sources",
                 "16fe7fe82a1c1c8cc095ecc57178ff536a20867da405fb503e5673d46afcd952"),
                (policy._composition_scope_v1, "composition_scope",
                 "9a9661dc17bac8b6c4808c98dd6bf4c42c3f6820ba77522c04a7fbf9662f76a8"),
                (policy.ModuleV9CoreSelection._identity_fields_v1, "_identity_fields",
                 "9803dadbe3a63719cc3ac34a8e67f92701e85cc5710dacb34cd800df4cfd37e6")):
            with self.subTest(function=old_name):
                raw = inspect.getsource(function)
                marker = "def " + function.__name__ + "("
                self.assertEqual(raw.count(marker), 1)
                raw = raw.replace(marker, "def " + old_name + "(", 1)
                self.assertEqual(policy.digest(raw.encode("utf-8")), pin)

    def assert_refused_before_capture(self, contract, expected, names=None):
        with (patch("tools.hia_selfhost_contract.validated_snapshot", return_value=(contract, expected)),
              patch.object(policy.module, "source_paths", return_value=(
                  self.module_names if names is None else names)),
              patch.object(policy.module, "_read", side_effect=AssertionError("premature capture")) as read):
            with self.assertRaises(policy.SelfhostBuildRejected):
                self.capture()
            read.assert_not_called()

    def test_actual_v2_binds_all_current_sources_and_exact_overlapping_domains(self):
        raw, captures = self.capture()
        value = policy.module._decode(raw)
        self.assertEqual(value["schema"], policy.SOURCE_MAP_SCHEMA_V2)
        self.assertEqual(value["source_count_contract"],
            policy.module_native_core_source_count_contract(policy.SOURCE_COUNT_V2))
        self.assertLessEqual(len(raw), policy.LIMIT)
        self.assertEqual(len(captures), len(self.expected))
        by_path = {item.path.relative_to(policy.ROOT).as_posix(): item for item in captures}
        self.assertEqual(set(by_path), set(value["files"]))
        self.assertEqual(set(by_path), set(self.expected))
        for name, pin in self.expected.items():
            self.assertEqual(value["files"][name], {"bytes": len(by_path[name].raw), "sha256": pin})
            self.assertEqual(policy.digest(by_path[name].raw), pin)
        domains = value["source_domains"]
        cold = self.contract["source_identity"]["files"]
        self.assertGreater(len(cold), policy.module.MAX_SOURCE_FILES)
        self.assertLessEqual(len(self.module_names), policy.module.MAX_SOURCE_FILES)
        self.assertEqual(domains["module"], {"members": list(self.module_names),
            "files": len(self.module_names),
            "bytes": sum(len(by_path[name].raw) for name in self.module_names)})
        self.assertEqual(domains["cold"], {"members": sorted(cold), "files": len(cold),
            "bytes": sum(len(by_path[name].raw) for name in cold)})
        self.assertEqual(domains["generated_contract"], {
            "path": self.contract_path, **value["files"][self.contract_path]})
        self.assertEqual(domains["complete_capture"], {"files": len(by_path),
            "bytes": sum(len(item.raw) for item in captures)})
        self.assertIn(self.contract_path, domains["module"]["members"])
        self.assertNotIn(self.contract_path, domains["cold"]["members"])
        self.assertEqual(set(domains["module"]["members"]) & set(domains["cold"]["members"]),
                         set(self.module_names) - {self.contract_path})

    def test_actual_current_cold_roster_still_cannot_enter_v1(self):
        self.assertGreater(len(self.contract["source_identity"]["files"]), policy.module.MAX_SOURCE_FILES)
        with patch.object(policy.module, "_read", side_effect=AssertionError("premature v1 capture")) as read:
            with self.assertRaisesRegex(policy.SelfhostBuildRejected,
                                        "complete current compiler and Core source inventory"):
                policy.capture_sources()
            read.assert_not_called()

    def test_v2_keeps_2048_module_members_and_refuses_2049_before_capture(self):
        names = list(self.module_names)
        for name in sorted(self.expected):
            if name not in names:
                names.append(name)
            if len(names) == policy.module.MAX_SOURCE_FILES + 1:
                break
        self.assertEqual(len(names), policy.module.MAX_SOURCE_FILES + 1)
        self.assert_refused_before_capture(self.contract, self.expected, tuple(sorted(names)))

    def test_v2_exact_2048_module_boundary_keeps_every_extra_cold_member(self):
        with bounded_source_roster_fixture(2049) as (_root, contract, expected, _names):
            names = {policy.CORE_SOURCE, self.contract_path}
            for name in sorted(expected):
                if len(names) == policy.module.MAX_SOURCE_FILES:
                    break
                names.add(name)
            self.assertEqual(len(names), 2048)
            with patch.object(policy.module, "source_paths", return_value=tuple(sorted(names))):
                raw, captures = self.capture()
            value = policy.module._decode(raw)
            self.assertEqual(value["source_domains"]["module"]["files"], 2048)
            self.assertEqual(value["source_domains"]["cold"]["files"], 2049)
            self.assertEqual(set(value["files"]), set(expected))
            self.assertEqual(len(captures), 2050)
            self.assertEqual(set(contract["source_identity"]["files"]) - names,
                set(value["source_domains"]["cold"]["members"]) - names)

    def test_v2_unknown_selection_never_uses_a_default_or_captures_sources(self):
        for selection in (None, True, 2, "", "cold-source-members-v2", "V2"):
            with self.subTest(selection=selection), patch("tools.hia_selfhost_contract.validated_snapshot",
                    side_effect=AssertionError("unknown selection captured inputs")):
                with self.assertRaises(policy.SelfhostBuildRejected):
                    policy.capture_sources(source_count_contract=selection)

    def test_v2_refuses_incomplete_foreign_or_ambiguous_domain_membership(self):
        cases = []
        contract, expected = deepcopy(self.contract), dict(self.expected)
        contract["source_identity"]["files"][self.contract_path] = expected[self.contract_path]
        cases.append(("contract in cold", contract, expected, self.module_names))
        contract, expected = deepcopy(self.contract), dict(self.expected)
        del expected[self.contract_path]
        cases.append(("missing contract", contract, expected, self.module_names))
        contract, expected = deepcopy(self.contract), dict(self.expected)
        expected["foreign/unbound.py"] = "1" * 64
        cases.append(("second extra member", contract, expected, self.module_names))
        contract, expected = deepcopy(self.contract), dict(self.expected)
        del expected[policy.CORE_SOURCE]
        cases.append(("missing cold member", contract, expected, self.module_names))
        contract, expected = deepcopy(self.contract), dict(self.expected)
        expected[policy.CORE_SOURCE] = "0" * 64
        cases.append(("different shared pin", contract, expected, self.module_names))
        contract, expected = deepcopy(self.contract), dict(self.expected)
        expected[self.contract_path] = True
        cases.append(("non-digest contract", contract, expected, self.module_names))
        cases.append(("duplicate module", self.contract, self.expected,
                      tuple(sorted((*self.module_names, self.module_names[0])))))
        cases.append(("foreign module", self.contract, self.expected,
                      tuple(sorted((*self.module_names, "foreign/unbound.py")))))
        cases.append(("module missing generated contract", self.contract, self.expected,
                      tuple(name for name in self.module_names if name != self.contract_path)))
        for label, contract, expected, names in cases:
            with self.subTest(case=label):
                self.assert_refused_before_capture(contract, expected, names)

    def test_v2_foreign_full_source_pin_and_changed_contract_are_captured_and_refused(self):
        for name in (policy.CORE_SOURCE, self.contract_path):
            contract, expected = deepcopy(self.contract), dict(self.expected)
            expected[name] = "0" * 64
            if name != self.contract_path:
                contract["source_identity"]["files"][name] = expected[name]
            with self.subTest(name=name), patch("tools.hia_selfhost_contract.validated_snapshot",
                    return_value=(contract, expected)):
                with self.assertRaisesRegex(policy.SelfhostBuildRejected, "current composition source differs"):
                    self.capture()

    def test_v2_whole_map_over_one_mib_is_refused_before_file_capture(self):
        contract, expected = deepcopy(self.contract), dict(self.expected)
        for index in range(8192):
            name = "fixture/map-capacity-member-%05d.py" % index
            contract["source_identity"]["files"][name] = expected[name] = "1" * 64
        with (patch("tools.hia_selfhost_contract.validated_snapshot", return_value=(contract, expected)),
              patch.object(policy.module, "_read", side_effect=AssertionError("oversized map captured files")) as read):
            with self.assertRaisesRegex(policy.SelfhostBuildRejected, "source map exceeds its original bound"):
                self.capture()
            read.assert_not_called()

    def test_v2_module_members_are_checked_again_after_all_captures(self):
        with patch.object(policy.module, "source_paths", side_effect=(
                self.module_names, tuple(name for name in self.module_names if name != self.contract_path))):
            with self.assertRaisesRegex(policy.SelfhostBuildRejected, "source members changed during capture"):
                self.capture()

    def test_v2_final_recheck_rejects_changed_cold_bytes_and_same_bytes_new_inode(self):
        for mutation in ("bytes", "inode"):
            with self.subTest(mutation=mutation), bounded_source_roster_fixture(2049) as (
                    root, _contract, expected, _module_names):
                target = root / "fixture/member-02048.py"
                old = target.read_bytes()
                captured_reads = 0
                original_read = policy.module._read
                with target.open("rb") as retained:
                    old_inode = policy.os.fstat(retained.fileno()).st_ino
                    def read(path, maximum):
                        nonlocal captured_reads
                        captured_reads += 1
                        if captured_reads == len(expected) + 1:
                            if mutation == "bytes":
                                target.write_bytes(old + b"# changed after capture\n")
                            else:
                                replacement = target.with_name("replacement.py")
                                replacement.write_bytes(old)
                                replacement.chmod(0o644)
                                self.assertNotEqual(replacement.stat().st_ino, old_inode)
                                replacement.replace(target)
                        return original_read(path, maximum)
                    with patch.object(policy.module, "_read", side_effect=read):
                        with self.assertRaisesRegex(policy.SelfhostBuildRejected,
                                                    "composition source changed during capture"):
                            self.capture()

    def test_v2_manifest_and_all_source_contract_fields_are_closed(self):
        v1 = policy.composition_manifest_value("1" * 64, {})
        v2 = policy.composition_manifest_value("1" * 64, {}, source_count_contract=policy.SOURCE_COUNT_V2)
        self.assertEqual(policy.source_count_contract_for_manifest(v1), policy.SOURCE_COUNT_V1)
        self.assertEqual(policy.source_count_contract_for_manifest(v2), policy.SOURCE_COUNT_V2)
        cases = []
        for field in ("schema", "profile"):
            changed = deepcopy(v2)
            changed[field] = v1[field]
            cases.append(changed)
        changed = deepcopy(v1)
        changed["source_count_contract"] = deepcopy(v2["source_count_contract"])
        cases.append(changed)
        changed = deepcopy(v2)
        del changed["source_count_contract"]
        cases.append(changed)
        for field, value in v2["source_count_contract"].items():
            changed = deepcopy(v2)
            changed["source_count_contract"][field] = (
                not value if type(value) is bool else value + 1 if type(value) is int else value + "-foreign")
            cases.append(changed)
            changed = deepcopy(v2)
            del changed["source_count_contract"][field]
            cases.append(changed)
        changed = deepcopy(v2)
        changed["source_count_contract"]["foreign"] = True
        cases.append(changed)
        for changed in cases:
            with self.subTest(value=changed), patch.object(policy.module, "ModuleV9Selection",
                    side_effect=AssertionError("source contract mapped an installation")):
                with self.assertRaises(policy.SelfhostBuildRejected):
                    policy.source_count_contract_for_manifest(changed)

    def test_v2_rebinding_full_map_and_operator_pin_does_not_change_current_domains(self):
        original_raw, _captures = self.capture()
        value = policy.module._decode(original_raw)
        cases = [("source-count", ("source_domains", "cold", "files"),
                  value["source_domains"]["cold"]["files"] - 1),
                 ("cold-bytes", ("source_domains", "cold", "bytes"),
                  value["source_domains"]["cold"]["bytes"] + 1),
                 ("module-bytes", ("source_domains", "module", "bytes"),
                  value["source_domains"]["module"]["bytes"] + 1),
                 ("capture-count", ("source_domains", "complete_capture", "files"),
                  value["source_domains"]["complete_capture"]["files"] + 1),
                 ("contract-pin", ("source_domains", "generated_contract", "sha256"), "0" * 64),
                 ("module-member", ("source_domains", "module", "members"),
                  value["source_domains"]["module"]["members"][:-1])]

        class NativeModuleBoundary(Exception):
            pass

        def package(folder, raw):
            pins = {}
            for name in policy.FILES:
                body = (raw if name == "core-source-map.json" else
                        b"" if name in policy.EMPTY_FILES else b"inert source-admission fixture only\n")
                path = folder / name
                path.write_bytes(body)
                path.chmod(0o600)
                pins[name] = {"bytes": len(body), "sha256": policy.digest(body)}
            manifest = policy.composition_manifest_value(policy.digest(raw), pins,
                source_count_contract=policy.SOURCE_COUNT_V2)
            raw_manifest = policy.canonical(manifest)
            path = folder / "module-core-manifest.json"
            path.write_bytes(raw_manifest)
            path.chmod(0o600)
            return path, policy.digest(raw_manifest)

        with tempfile.TemporaryDirectory() as directory:
            folder = Path(directory)
            path, pin = package(folder, original_raw)
            with patch.object(policy.module, "ModuleV9Selection", side_effect=NativeModuleBoundary) as boundary:
                with self.assertRaises(NativeModuleBoundary):
                    policy.ModuleV9CoreSelection(path, pin)
                boundary.assert_called_once()
            for label, keys, replacement in cases:
                changed = deepcopy(value)
                current = changed
                for key in keys[:-1]:
                    current = current[key]
                current[keys[-1]] = replacement
                path, pin = package(folder, policy.canonical(changed))
                with self.subTest(case=label), patch.object(policy.module, "ModuleV9Selection",
                        side_effect=AssertionError("changed graph reached native module admission")) as boundary:
                    with self.assertRaisesRegex(policy.SelfhostBuildRejected,
                                                "complete Core composition source closure differs"):
                        policy.ModuleV9CoreSelection(path, pin)
                    boundary.assert_not_called()

    def test_v2_public_identity_and_scope_bind_the_selected_count_contract(self):
        fixture = CoreDescriptionIdentityTests(
            methodName="test_description_preserves_public_identities_without_mutable_aliases")
        with fixture.metadata_fixture() as (producer, _child, _base, _description):
            legacy = producer.composition.identity()
            self.assertEqual(legacy["schema"], policy.SCHEMA)
            self.assertNotIn("source_count_contract", legacy)
            value = producer.composition.value
            value.update(schema=policy.SCHEMA_V2, profile=policy.PROFILE_V2,
                source_count_contract=policy.module_native_core_source_count_contract(policy.SOURCE_COUNT_V2))
            producer.composition._preimage = policy.canonical({
                "manifest": value, "core": producer.composition.core_manifest})
            current = producer.composition.identity()
            self.assertEqual(current["schema"], policy.SCHEMA_V2)
            self.assertEqual(current["profile"], policy.PROFILE_V2)
            self.assertEqual(current["source_count_contract"], value["source_count_contract"])
            self.assertEqual(current["scope"]["source_count_contract"], value["source_count_contract"])
            self.assertEqual({key: val for key, val in current["scope"].items()
                              if key != "source_count_contract"}, legacy["scope"])
            self.assertFalse(current["scope"]["execution_authority"])
            self.assertFalse(current["scope"]["full_cold_qualification_passed"])

    def test_v2_ordinary_builder_registry_and_support_use_one_explicit_selection(self):
        from hepta.hia_current_module_sources import current_module_profiles
        from tools.hia_selfhost_contract import validate_contract
        declaration = policy.module_native_core_source_count_contract(policy.SOURCE_COUNT_V2)
        row = next(row for row in current_module_profiles()
                   if row["producer_module"] == "hia_module_compiler_v9_core_producer")
        flags = ["--source-count-contract", policy.SOURCE_COUNT_V2]
        self.assertEqual(row["current_native_core_build_arguments"], flags)
        self.assertEqual(row["current_native_core_build_source_count_contract"], policy.SOURCE_COUNT_V2)
        self.assertEqual(row["native_core_source_count_contracts"][1], declaration)
        support = validate_contract()["native_core_composition_source_counts"]
        self.assertEqual(support["current_build_arguments"], flags)
        self.assertEqual(support["contracts"], row["native_core_source_count_contracts"])
        self.assertFalse(support["native_build_budgets_changed"])
        self.assertFalse(support["previous_native_qualification_inherited"])
        path = policy.ROOT / support["builder"]
        spec = importlib.util.spec_from_file_location("source_count_builder_fixture", path)
        builder = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(builder)
        with patch.object(builder, "checkout_identity", return_value={"fixture_only": True}) as checkout:
            identity, raw, captures = builder.source_identity("1" * 40,
                source_count_contract=policy.SOURCE_COUNT_V2)
        self.assertEqual(identity, {"fixture_only": True})
        self.assertEqual(checkout.call_args.kwargs["required_sources"], policy.module._decode(raw)["files"])
        self.assertEqual(len(captures), len(self.expected))
        tree = ast.parse(path.read_text())
        build = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "build")
        owned = next(node for node in ast.walk(build) if isinstance(node, ast.Call)
                     and isinstance(node.func, ast.Name) and node.func.id == "run_owned")
        command = owned.args[0].elts
        index = next(i for i, node in enumerate(command) if isinstance(node, ast.Constant)
                     and node.value == "--source-count-contract")
        self.assertEqual(ast.unparse(command[index + 1]), "args.source_count_contract")
        self.assertEqual(next(item.value.value for item in owned.keywords
                              if item.arg == "qualification_seconds"), 20)
        self.assertEqual(declaration["module_maximum_files"], 2048)
        self.assertEqual(declaration["maximum_source_map_bytes"], 1 << 20)
        self.assertEqual(declaration["maximum_manifest_bytes"], 65536)

    def test_v2_original_controls_bind_and_propagate_the_explicit_source_contract(self):
        from types import SimpleNamespace
        path = policy.ROOT / "experiments/hia_compiler_modules_v9_worker/run_core_controls.py"
        spec = importlib.util.spec_from_file_location("source_count_controls_fixture", path)
        controls = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(controls)
        with patch.object(controls, "checkout_identity", return_value={"fixture_only": True}) as checkout:
            identity, raw, captures = controls.source_identity("1" * 40,
                source_count_contract=policy.SOURCE_COUNT_V2)
        self.assertEqual(identity, {"fixture_only": True})
        self.assertEqual(checkout.call_args.kwargs["required_sources"], policy.module._decode(raw)["files"])
        self.assertEqual(len(captures), len(self.expected))
        with self.assertRaisesRegex(policy.SelfhostBuildRejected,
                                    "complete current compiler and Core source inventory"):
            controls.source_identity("1" * 40)

        # This inert control proves rejection before case evaluation or
        # identity use even when source capture was already admitted independently.
        value = policy.composition_manifest_value("1" * 64, {},
            source_count_contract=policy.SOURCE_COUNT_V2)
        args = SimpleNamespace(expected_head="1" * 40, source_count_contract=policy.SOURCE_COUNT_V1,
            native_case="words", manifest=Path("/inert/source-control-only.json"),
            manifest_sha256="2" * 64)
        with (patch.object(controls, "source_identity", return_value=({}, b"{}", ())),
              patch.object(controls, "sys", SimpleNamespace(
                  flags=SimpleNamespace(isolated=1), dont_write_bytecode=True)),
              patch.object(policy, "module_compiler_v9_core_scope") as scope,
              patch.object(controls, "verify_program", side_effect=AssertionError("case executed")) as verify):
            producer = scope.return_value.__enter__.return_value
            producer.composition.value = value
            with self.assertRaisesRegex(policy.SelfhostBuildRejected,
                                        "source-count contract differs from its manifest"):
                controls.native_case(args)
            verify.assert_not_called()
            producer.composition.identity.assert_not_called()
        tree = ast.parse(path.read_text())
        owned = next(node for node in ast.walk(tree) if isinstance(node, ast.Call)
                     and isinstance(node.func, ast.Name) and node.func.id == "run_owned")
        command = owned.args[0].elts
        index = next(i for i, node in enumerate(command) if isinstance(node, ast.Constant)
                     and node.value == "--source-count-contract")
        self.assertEqual(ast.unparse(command[index + 1]), "args.source_count_contract")
        self.assertEqual(next(item.value.value for item in owned.keywords
                              if item.arg == "qualification_seconds"), 20)
        parser_call = next(node for node in ast.walk(tree) if isinstance(node, ast.Call)
            and isinstance(node.func, ast.Attribute) and node.func.attr == "add_argument"
            and node.args and isinstance(node.args[0], ast.Constant)
            and node.args[0].value == "--source-count-contract")
        self.assertEqual(ast.unparse(next(item.value for item in parser_call.keywords
                                         if item.arg == "default")), "policy.SOURCE_COUNT_V1")

    def test_v2_worker_capture_selects_only_its_admitted_m0_core_manifest(self):
        from types import SimpleNamespace
        from unittest.mock import Mock
        path = policy.ROOT / "experiments/hia_compiler_modules_v9_worker/run_worker_qualification.py"
        spec = importlib.util.spec_from_file_location("source_count_worker_fixture", path)
        worker = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(worker)
        value = policy.composition_manifest_value("1" * 64, {},
            source_count_contract=policy.SOURCE_COUNT_V2)
        selection = SimpleNamespace(value=value)
        raw, captures = worker.capture_selected_sources(policy, selection,
            native_core=True, generational=False)
        self.assertEqual(raw, self.capture()[0])
        self.assertEqual(len(captures), len(self.expected))
        for mutation in ("schema", "profile", "source_count_contract"):
            changed = deepcopy(value)
            if mutation == "source_count_contract":
                changed[mutation]["generated_contract_files"] = True
            else:
                changed[mutation] += "-foreign"
            with self.subTest(mutation=mutation), patch.object(policy, "capture_sources",
                    side_effect=AssertionError("unadmitted manifest captured files")) as capture:
                with self.assertRaises(policy.SelfhostBuildRejected):
                    worker.capture_selected_sources(policy, SimpleNamespace(value=changed),
                        native_core=True, generational=False)
                capture.assert_not_called()
        # These are the unchanged module, generation, M3-Core and M3-JSON
        # capture APIs. Only the M0-Core wire has this version selection.
        for label, native_core, generational in (
                ("module", False, False), ("generation", False, True),
                ("M3-Core", True, True), ("M3-JSON", True, True)):
            with self.subTest(profile=label):
                other = SimpleNamespace(capture_sources=Mock(return_value=(b"inert map", ())),
                    source_count_contract_for_manifest=Mock(side_effect=AssertionError("foreign wire selected")))
                self.assertEqual(worker.capture_selected_sources(other, object(),
                    native_core=native_core, generational=generational), (b"inert map", ()))
                other.capture_sources.assert_called_once_with()
                other.source_count_contract_for_manifest.assert_not_called()
        tree = ast.parse(path.read_text())
        run = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "run")
        calls = [node for node in ast.walk(run) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Name) and node.func.id == "capture_selected_sources"]
        self.assertEqual(len(calls), 2)
        self.assertEqual(ast.dump(calls[0], include_attributes=False),
                         ast.dump(calls[1], include_attributes=False))


if __name__ == '__main__':
    unittest.main()
