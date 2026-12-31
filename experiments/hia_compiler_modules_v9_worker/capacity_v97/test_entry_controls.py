"""Versioned selection refusals and routing; no native package is fabricated.

Run with the repository's strict unittest gate using this full module name.
Routing-only stubs never admit an artifact, map an image, or issue authority.
"""
from __future__ import annotations

from contextlib import ExitStack, contextmanager, nullcontext, redirect_stderr
import io
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_module_compiler_v9_capacity_v97_producer as module
from hepta import hia_module_compiler_v9_capacity_v97_core_producer as core
from hepta.hia_producer_scope_state import COMPILER_PRODUCER


class PendingArtifactBoundaryTests(unittest.TestCase):
    def setUp(self):
        token = COMPILER_PRODUCER.set(None)
        self.addCleanup(COMPILER_PRODUCER.reset, token)

    @contextmanager
    def no_artifact_access(self):
        with ExitStack() as stack:
            stack.enter_context(patch.object(module, 'IMAGE_SHA', None))
            reads = [
                stack.enter_context(patch.object(module, '_read',
                    side_effect=AssertionError('artifact read before frozen pins'))),
                stack.enter_context(patch.object(core, 'read_artifact',
                    side_effect=AssertionError('Core artifact read before frozen pins'))),
                stack.enter_context(patch.object(core.core.NativeCoreAdmission, '__init__',
                    side_effect=AssertionError('native Core mapped before frozen pins'))),
                stack.enter_context(patch.object(module.SelfhostProducer, '__init__',
                    side_effect=AssertionError('executable selected before frozen pins'))),
            ]
            yield
            for observed in reads:
                observed.assert_not_called()

    def test_module_pending_source_request_selection_and_scope_refuse_before_reads(self):
        operations = (
            module.capture_sources,
            lambda: module.check_request({}, 'owners', '1' * 64),
            lambda: module.ModuleV9CapacityV97Selection('/operator/missing.json', '1' * 64),
            lambda: module.ModuleV9CapacityV97Producer('/operator/missing.json', '1' * 64),
        )
        with self.no_artifact_access():
            for operation in operations:
                with self.subTest(operation=operation):
                    with self.assertRaisesRegex(module.SelfhostBuildRejected,
                            'unavailable until actual native artifacts are frozen') as caught:
                        operation()
                    self.assertEqual(caught.exception.code, 'E_HIA_MODULE_V9_CAPACITY_V97_INSTALLATION')
            with self.assertRaises(module.SelfhostBuildRejected):
                with module.module_compiler_v9_capacity_v97_scope('/operator/missing.json', '1' * 64):
                    self.fail('pending module scope entered')
        self.assertIsNone(COMPILER_PRODUCER.get())

    def test_core_pending_source_selection_and_scope_refuse_before_reads(self):
        operations = (
            core.capture_sources,
            lambda: core.ModuleV9CapacityV97CoreSelection('/operator/missing.json', '1' * 64),
            lambda: core.ModuleV9CapacityV97CoreProducer('/operator/missing.json', '1' * 64),
        )
        with self.no_artifact_access():
            for operation in operations:
                with self.subTest(operation=operation):
                    with self.assertRaisesRegex(module.SelfhostBuildRejected,
                            'unavailable until actual native artifacts are frozen') as caught:
                        operation()
                    self.assertEqual(caught.exception.code, 'E_HIA_MODULE_V9_CAPACITY_V97_INSTALLATION')
            with self.assertRaises(module.SelfhostBuildRejected):
                with core.module_compiler_v9_capacity_v97_core_scope('/operator/missing.json', '1' * 64):
                    self.fail('pending Core scope entered')
        self.assertIsNone(COMPILER_PRODUCER.get())

    def test_cli_pending_profiles_refuse_before_any_helper_or_image_access(self):
        from hepta import hia_agent_worker as worker
        for profile in (module.WORKER_PROFILE, core.WORKER_PROFILE):
            with self.subTest(profile=profile), self.no_artifact_access():
                errors = io.StringIO()
                with (redirect_stderr(errors),
                      patch('hepta.hia_native_helpers.native_helpers_scope',
                          side_effect=AssertionError('helper scope before frozen pins')),
                      patch.object(worker, '_run', side_effect=AssertionError('worker started')),
                      patch.object(worker, '_reference_run', side_effect=AssertionError('worker started'))):
                    result = worker.main(['--selfhost-module-profile', profile,
                        '--selfhost-compiler-manifest', '/operator/missing.json',
                        '--selfhost-compiler-sha256', '1' * 64, '--installation-manifest'])
                self.assertEqual(result, 2)
                self.assertIn('unavailable until actual native artifacts are frozen', errors.getvalue())


class ExplicitRoutingTests(unittest.TestCase):
    def flags(self, profile):
        return ['--selfhost-module-profile', profile,
            '--selfhost-compiler-manifest', '/operator/module-manifest.json',
            '--selfhost-compiler-sha256', '1' * 64, '--installation-manifest']

    @contextmanager
    def other_scopes_forbidden(self):
        with (patch('hepta.hia_module_compiler_v9_capacity_v96_producer.module_compiler_v9_capacity_v96_scope',
                    side_effect=AssertionError('capacity-v96 module scope selected')),
              patch('hepta.hia_module_compiler_v9_capacity_v96_core_producer.module_compiler_v9_capacity_v96_core_scope',
                    side_effect=AssertionError('capacity-v96 Core scope selected')),
              patch('hepta.hia_module_compiler_v9_producer.module_compiler_v9_scope',
                    side_effect=AssertionError('legacy v9 scope selected')),
              patch('hepta.hia_module_compiler_v9_core_producer.module_compiler_v9_core_scope',
                    side_effect=AssertionError('legacy Core scope selected')),
              patch('hepta.hia_module_compiler_producer.module_compiler_scope',
                    side_effect=AssertionError('legacy v5 scope selected')),
              patch('hepta.hia_compiler_producer.compiler_producer_scope',
                    side_effect=AssertionError('default scope selected'))):
            yield

    def test_each_explicit_profile_enters_only_its_paired_scope(self):
        from hepta import hia_agent_worker as worker
        rows = (
            (module, 'module_compiler_v9_capacity_v97_scope', '_run'),
            (core, 'module_compiler_v9_capacity_v97_core_scope', '_reference_run'),
        )
        for policy, name, runner in rows:
            entered = []

            @contextmanager
            def route_only(manifest, pin):
                entered.append((manifest, pin))
                yield None

            with self.subTest(profile=policy.WORKER_PROFILE), self.other_scopes_forbidden():
                with (patch.object(policy, name, side_effect=route_only),
                      patch.object(module, 'require_frozen_capacity_v97_artifacts', return_value=None),
                      patch('hepta.hia_native_helpers.native_helpers_scope', return_value=nullcontext()),
                      patch('hepta.hia_hosted_scalar_producer.hosted_scalar_producer_scope', return_value=nullcontext()),
                      patch('hepta.hia_typed_workspace_producer.typed_workspace_producer_scope', return_value=nullcontext()),
                      patch.object(worker, runner, return_value=37) as observed):
                    self.assertEqual(worker.main(self.flags(policy.WORKER_PROFILE)), 37)
                self.assertEqual(entered, [('/operator/module-manifest.json', '1' * 64)])
                observed.assert_called_once()

    def test_each_profile_requires_both_nonempty_operator_pins(self):
        from hepta import hia_agent_worker as worker
        for profile in (module.WORKER_PROFILE, core.WORKER_PROFILE):
            for additional in ([], ['--selfhost-compiler-manifest', '/operator/input.json'],
                    ['--selfhost-compiler-sha256', '1' * 64],
                    ['--selfhost-compiler-manifest', '', '--selfhost-compiler-sha256', '1' * 64],
                    ['--selfhost-compiler-manifest', '/operator/input.json', '--selfhost-compiler-sha256', '']):
                errors = io.StringIO()
                with self.subTest(profile=profile, additional=additional):
                    with (redirect_stderr(errors),
                          patch.object(module, 'require_frozen_capacity_v97_artifacts',
                              side_effect=AssertionError('artifact admission before two operator pins'))):
                        self.assertEqual(worker.main(['--selfhost-module-profile', profile] + additional), 2)
                    self.assertIn('requires both administrator manifest pins', errors.getvalue())

    def test_helpers_delivery_and_execution_stay_exclusive_before_admission(self):
        from hepta import hia_agent_worker as worker
        for profile in (module.WORKER_PROFILE, core.WORKER_PROFILE):
            for option in ('--native-helpers-manifest', '--expected-native-helpers-sha256',
                    '--selfhost-delivery-profile', '--selfhost-execution-profile'):
                errors = io.StringIO()
                with self.subTest(profile=profile, option=option):
                    with (redirect_stderr(errors),
                          patch.object(module, 'require_frozen_capacity_v97_artifacts',
                              side_effect=AssertionError('artifact admission before exclusivity'))):
                        self.assertEqual(worker.main(self.flags(profile) + [option, 'unselected']), 2)
                    self.assertIn('exclusive with other producer, helper, delivery and execution selections',
                                  errors.getvalue())

    def test_no_module_selection_keeps_the_original_default_scope(self):
        from hepta import hia_agent_worker as worker
        with (patch('hepta.hia_compiler_producer.compiler_producer_scope', return_value=nullcontext()) as selected,
              patch.object(module, 'module_compiler_v9_capacity_v97_scope',
                  side_effect=AssertionError('new module selected by default')),
              patch.object(core, 'module_compiler_v9_capacity_v97_core_scope',
                  side_effect=AssertionError('new Core selected by default')),
              patch('hepta.hia_native_helpers.native_helpers_scope', return_value=nullcontext()),
              patch('hepta.hia_hosted_scalar_producer.hosted_scalar_producer_scope', return_value=nullcontext()),
              patch('hepta.hia_typed_workspace_producer.typed_workspace_producer_scope', return_value=nullcontext()),
              patch.object(worker, '_run', return_value=19)):
            self.assertEqual(worker.main(['--installation-manifest']), 19)
        selected.assert_called_once_with(None, None, delivery_profile=None, execution_profile=None)

    def test_profile_names_are_closed_before_any_scope(self):
        from hepta import hia_agent_worker as worker
        for value in (module.WORKER_PROFILE + '-unknown', core.WORKER_PROFILE.upper(), 'capacity-v97'):
            with self.subTest(profile=value), redirect_stderr(io.StringIO()):
                with (patch.object(module, 'require_frozen_capacity_v97_artifacts',
                          side_effect=AssertionError('unknown profile reached artifact admission')),
                      self.assertRaises(SystemExit) as caught):
                    worker.main(self.flags(value))
                self.assertEqual(caught.exception.code, 2)


class VersionedObserverBoundaryTests(unittest.TestCase):
    def test_ordinary_observer_refuses_unmigrated_m3_and_json_before_output(self):
        from experiments.hia_compiler_modules_v9_worker.capacity_v97 import run_worker_qualification as ordinary
        cases = ((False, True, False), (True, True, False), (True, True, True))
        for native_core, generational, native_json in cases:
            with self.subTest(flags=(native_core, generational, native_json)):
                with (patch.object(Path, 'mkdir', side_effect=AssertionError('output before closed profile')),
                      patch.object(module, '_read', side_effect=AssertionError('artifact before closed profile')),
                      self.assertRaisesRegex(module.SelfhostBuildRejected,
                          'supports only its explicit module or module plus Core profile')):
                    ordinary.run(Path('/operator/manifest.json'), '1' * 64, Path('/operator/output'),
                                 native_core=native_core, generational=generational, native_json=native_json)

    def test_unfrozen_core_reference_refuses_both_control_entries_before_access(self):
        from experiments.hia_compiler_modules_v9_worker.capacity_v97 import run_core_controls as controls
        with (patch.object(controls, 'COMPLETE_COMPILER_CORE_SHA256', None),
              patch.object(controls, 'source_identity', side_effect=AssertionError('source before frozen reference')),
              patch.object(core, 'ModuleV9CapacityV97CoreSelection',
                  side_effect=AssertionError('image before frozen reference'))):
            for function in (controls.run, controls.native_case):
                with self.subTest(function=function.__name__):
                    with self.assertRaisesRegex(core.SelfhostBuildRejected,
                            'canonical reference is not frozen'):
                        function(SimpleNamespace())


if __name__ == '__main__':
    unittest.main()
