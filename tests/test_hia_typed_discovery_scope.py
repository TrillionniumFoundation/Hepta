"""Explicit typed metadata keeps the default native bootstrap ABI unchanged.

These are hosted routing/ownership controls. They execute no semantic image
and do not qualify an installed typed Worker.
"""
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from hepta import hia_agent_typed_workspace as v3
from hepta import hia_agent_typed_program as v6
from hepta import hia_native_helpers as helpers
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected
from hepta.hia_service_discovery_native import ServiceDiscoveryFrame
from hepta.hia_typed_workspace_worker_bundle import NativeTypedWorkspaceWorkerBinding
from hepta.hia_typed_program_worker_bundle import NativeTypedProgramWorkerBinding


class ExplicitTypedDiscoveryTests(unittest.TestCase):
    def service(self, resources=None):
        return SimpleNamespace(resources={} if resources is None else resources,
                               _native_candidate_import=object(), store=Mock())

    def test_default_scope_does_not_add_resources_or_inspect_a_program(self):
        service = self.service({'original': object()})
        before = service.resources.copy()
        with patch.object(helpers, '_ACTIVE', None), patch.object(helpers, '_SCOPE_OWNER', None), \
                patch.object(v3, '_scope', side_effect=AssertionError('unexpected typed admission')):
            self.assertFalse(v3.publish_selected_resources(service))
        self.assertEqual(service.resources, before)
        service.store.put.assert_not_called()

    def test_v3_scope_publishes_only_v3_after_original_authority_admission(self):
        active = object.__new__(NativeTypedWorkspaceWorkerBinding)
        service = self.service()
        with patch.object(helpers, '_ACTIVE', active), patch.object(helpers, '_check_scope_owner'), \
                patch.object(v3, '_scope', return_value=(active, (1, 2))) as admit, \
                patch.object(v3, 'publish_resources') as publish3, \
                patch.object(v6, 'publish_resources') as publish6:
            self.assertTrue(v3.publish_selected_resources(service))
        admit.assert_called_once_with(service._native_candidate_import)
        publish3.assert_called_once_with(service)
        publish6.assert_not_called()

    def test_v6_scope_retains_v3_and_adds_the_single_v6_index(self):
        active = object.__new__(NativeTypedProgramWorkerBinding)
        service = self.service()
        calls = []
        with patch.object(helpers, '_ACTIVE', active), patch.object(helpers, '_check_scope_owner'), \
                patch.object(v3, '_scope', side_effect=lambda importer: calls.append('admit')), \
                patch.object(v3, 'publish_resources', side_effect=lambda svc: calls.append('v3')), \
                patch.object(v6, 'publish_resources', side_effect=lambda svc: calls.append('v6')):
            self.assertTrue(v3.publish_selected_resources(service))
        self.assertEqual(calls, ['admit', 'v3', 'v6'])

    def test_refused_explicit_authority_publishes_no_typed_resource(self):
        active = object.__new__(NativeTypedWorkspaceWorkerBinding)
        with patch.object(helpers, '_ACTIVE', active), patch.object(helpers, '_check_scope_owner'), \
                patch.object(v3, '_scope', side_effect=ValueError('captured authority changed')), \
                patch.object(v3, 'publish_resources') as publish3, \
                patch.object(v6, 'publish_resources') as publish6, \
                self.assertRaisesRegex(ValueError, 'authority changed'):
            v3.publish_selected_resources(self.service())
        publish3.assert_not_called()
        publish6.assert_not_called()

    def test_every_missing_v3_reference_is_refused(self):
        required = v3.language_catalog()['required_resources']
        for missing in required:
            service = self.service({name: name for name in required if name != missing})
            with self.subTest(missing=missing), self.assertRaises(AgentRejected) as caught:
                v3.require_discovery_resources(service, v3.WORKSPACE_SCHEMA)
            self.assertEqual(caught.exception.code, 'E_HIA_NATIVE_UNAVAILABLE')

    def test_v3_references_do_not_admit_a_v6_index(self):
        service = self.service({name: name for name in v3.language_catalog()['required_resources']})
        v3.require_discovery_resources(service, v3.WORKSPACE_SCHEMA)
        with self.assertRaises(AgentRejected):
            v3.require_discovery_resources(service, v6.WORKSPACE_SCHEMA)
        service.resources[v6.INDEX_RESOURCE] = 'issued-v6-index'
        v3.require_discovery_resources(service, v6.WORKSPACE_SCHEMA)

    def test_default_primitive_schema_needs_no_typed_resources(self):
        v3.require_discovery_resources(self.service(), 'hepta.hia.program.v8')

    def test_native_service_port_refuses_typed_metadata_before_opcode_fallback(self):
        for schema in (v3.WORKSPACE_SCHEMA, v6.WORKSPACE_SCHEMA):
            frame = object.__new__(ServiceDiscoveryFrame)
            old = Mock(side_effect=AssertionError('primitive resolver must not handle typed schema'))
            frame.data = {'self': self.service(), 'language_schema': schema, 'opcode_catalog': old}
            with self.subTest(schema=schema), self.assertRaises(AgentRejected):
                frame._port_describe_language()
            old.assert_not_called()
            frame.data['self'].store.profile.assert_not_called()

    def test_reference_service_refuses_before_issuing_a_typed_profile(self):
        for schema in (v3.WORKSPACE_SCHEMA, v6.WORKSPACE_SCHEMA):
            service = self.service()
            with self.subTest(schema=schema), self.assertRaises(AgentRejected):
                HIAAgentService._reference_describe(service, {'section': 'language', 'language_schema': schema})
            service.store.profile.assert_not_called()

    def test_explicit_v6_port_returns_only_the_fixed_language_index(self):
        frame = object.__new__(ServiceDiscoveryFrame)
        old = Mock(side_effect=AssertionError('no primitive fallback'))
        frame.data = {'self': self.service({v6.INDEX_RESOURCE: 'issued-index'}),
                      'language_schema': v6.WORKSPACE_SCHEMA, 'opcode_catalog': old}
        self.assertEqual(frame._port_describe_language(), 0)
        self.assertEqual(frame.data['language'], v6.language_catalog())
        old.assert_not_called()


if __name__ == '__main__':
    unittest.main()
