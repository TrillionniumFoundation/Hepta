"""Pure composition contracts; no native image or qualification is fabricated.

The real source-built package and completed native calls are required by
run_core_controls.py and the --native-core ordinary worker qualification.
"""
from __future__ import annotations

from contextlib import contextmanager, redirect_stderr
from copy import deepcopy
import importlib.util
import io
from pathlib import Path
from types import SimpleNamespace
import tempfile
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



class CoreSourceInventoryCapacityTests(unittest.TestCase):
    """Source-map controls only; synthetic reads grant no native qualification."""

    def fixture(self, count=2):
        self.assertGreaterEqual(count, 1)
        core_raw = (policy.ROOT / policy.CORE_SOURCE).read_bytes()
        self.assertEqual(policy.digest(core_raw), policy.CORE_SOURCE_SHA)
        raws = {policy.CORE_SOURCE: core_raw}
        for index in range(count - 1):
            raws["cold-sources/source-%04d.py" % index] = b"fixture source\n"
        return {name: policy.digest(raw) for name, raw in raws.items()}, raws

    @contextmanager
    def sources(self, expected, raws, *, names=None, change=None):
        calls = []
        source_names = (policy.CORE_SOURCE,) if names is None else tuple(names)
        def read(path, maximum):
            name = path.relative_to(policy.ROOT).as_posix()
            self.assertEqual(maximum, policy.SOURCE_FILE_LIMIT)
            calls.append(name)
            item = SimpleNamespace(path=path, raw=raws[name], identity=(name, 1))
            return change(item, name, calls) if change is not None else item
        with (patch("tools.build_hia_json_preflight.current_sources", return_value=expected),
              patch.object(policy.module, "source_paths", return_value=source_names),
              patch.object(policy.module, "_read", side_effect=read)):
            yield calls

    def maximum_map(self, expected):
        return policy.canonical({"schema": policy.SOURCE_MAP_SCHEMA, "files": {
            name: {"bytes": policy.SOURCE_FILE_LIMIT, "sha256": value}
            for name, value in expected.items()}})

    def test_full_cold_roster_above_module_limit_retains_every_first_and_second_read(self):
        self.assertEqual(policy.module.MAX_SOURCE_FILES, 2048)
        expected, raws = self.fixture(policy.module.MAX_SOURCE_FILES + 4)
        with self.sources(expected, raws) as calls:
            raw, captures = policy.capture_sources()
        self.assertEqual(calls, sorted(expected) + sorted(expected))
        self.assertEqual([item.path.relative_to(policy.ROOT).as_posix() for item in captures],
                         sorted(expected))
        self.assertEqual(policy.module._decode(raw), {
            "schema": policy.SOURCE_MAP_SCHEMA, "files": {
                name: {"bytes": len(body), "sha256": policy.digest(body)}
                for name, body in raws.items()}})
        self.assertLessEqual(len(raw), len(self.maximum_map(expected)))
        self.assertLessEqual(len(self.maximum_map(expected)), policy.LIMIT)

    def test_module_roster_still_refuses_its_original_2049th_member(self):
        self.assertEqual(policy.module.MAX_SOURCE_FILES, 2048)
        names = tuple("module-%04d.py" % index for index in range(2049))
        with (patch.object(policy.module, "SOURCE_DIRECTORIES", ()),
              patch.object(policy.module, "SOURCE_EXTRA", names[:2048])):
            self.assertEqual(policy.module.source_paths(), tuple(sorted(names[:2048])))
        with (patch.object(policy.module, "SOURCE_DIRECTORIES", ()),
              patch.object(policy.module, "SOURCE_EXTRA", names),
              patch.object(policy.module, "_read", side_effect=AssertionError("premature source read"))):
            with self.assertRaisesRegex(policy.SelfhostBuildRejected,
                                        "current-module source inventory exceeds its original bound"):
                policy.module.source_paths()

    def test_capacity_boundary_is_maximum_wire_bytes_and_precedes_all_reads(self):
        expected, raws = self.fixture()
        bound = len(self.maximum_map(expected))
        with patch.object(policy, "LIMIT", bound), self.sources(expected, raws) as calls:
            raw, _captures = policy.capture_sources()
        self.assertEqual(calls, sorted(expected) + sorted(expected))
        self.assertLess(len(raw), bound - 1)
        with patch.object(policy, "LIMIT", bound - 1), self.sources(expected, raws) as calls:
            with self.assertRaisesRegex(policy.SelfhostBuildRejected,
                                        "existing source-map byte bound"):
                policy.capture_sources()
        self.assertEqual(calls, [])

    def test_small_count_with_oversized_names_cannot_evade_existing_map_limit(self):
        expected, raws = self.fixture(1)
        expected["x" * policy.LIMIT] = "0" * 64
        self.assertLess(len(expected), policy.module.MAX_SOURCE_FILES)
        with self.sources(expected, raws) as calls:
            with self.assertRaisesRegex(policy.SelfhostBuildRejected,
                                        "existing source-map byte bound"):
                policy.capture_sources()
        self.assertEqual(calls, [])

    def test_empty_wrong_shape_missing_module_and_missing_core_refuse_before_reads(self):
        expected, raws = self.fixture()
        missing_core = {name: value for name, value in expected.items()
                        if name != policy.CORE_SOURCE}
        cases = [(None, ()), (False, ()), ([], ()), ({}, ()),
                 (expected, (policy.CORE_SOURCE, "unrecorded-module.py")),
                 (missing_core, ())]
        for selected, names in cases:
            with self.subTest(selected=selected, names=names), self.sources(
                    selected, raws, names=names) as calls:
                with self.assertRaisesRegex(policy.SelfhostBuildRejected,
                                            "complete current compiler and Core source inventory"):
                    policy.capture_sources()
            self.assertEqual(calls, [])

    def test_first_read_hash_and_second_read_original_identity_remain_required(self):
        expected, raws = self.fixture()
        changed = dict(raws)
        first = sorted(expected)[0]
        changed[first] = changed[first] + b"changed"
        with self.sources(expected, changed) as calls:
            with self.assertRaisesRegex(policy.SelfhostBuildRejected,
                                        "current composition source differs"):
                policy.capture_sources()
        self.assertEqual(calls, [first])
        last = sorted(expected)[-1]
        def replace_identity(item, name, calls):
            if name == last and len(calls) == 2 * len(expected):
                return SimpleNamespace(path=item.path, raw=item.raw, identity=(name, 2))
            return item
        with self.sources(expected, raws, change=replace_identity) as calls:
            with self.assertRaisesRegex(policy.SelfhostBuildRejected,
                                        "composition source changed during capture"):
                policy.capture_sources()
        self.assertEqual(calls, sorted(expected) + sorted(expected))

    def test_rehashed_different_core_still_refuses_original_owner_pin(self):
        expected, raws = self.fixture()
        raws[policy.CORE_SOURCE] += b"\n"
        expected[policy.CORE_SOURCE] = policy.digest(raws[policy.CORE_SOURCE])
        with self.sources(expected, raws) as calls:
            with self.assertRaisesRegex(policy.SelfhostBuildRejected,
                                        "existing v9-capable Core owner source"):
                policy.capture_sources()
        self.assertEqual(calls, sorted(expected))

    def test_actual_validated_cold_inventory_fits_without_dropping_any_source(self):
        from tools.build_hia_json_preflight import current_sources
        expected = current_sources()
        self.assertIs(type(expected), dict)
        self.assertTrue(expected)
        self.assertLessEqual(set(policy.module.source_paths()), set(expected))
        self.assertIn(policy.CORE_SOURCE, expected)
        self.assertEqual(expected[policy.CORE_SOURCE], policy.CORE_SOURCE_SHA)
        self.assertLessEqual(len(self.maximum_map(expected)), policy.LIMIT)
        self.assertEqual((policy.LIMIT, policy.SOURCE_FILE_LIMIT, policy.module.MAX_SOURCE_FILES),
                         (1 << 20, 4 << 20, 2048))


if __name__ == '__main__':
    unittest.main()
