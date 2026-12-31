"""Explicit module contracts at the ordinary typed MCP input boundary."""
from copy import deepcopy
import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from hepta import hia_agent_contract as contract
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected
from hepta.hia_module_interface import module_interface_profile
from hepta.hia_native_helpers import native_helpers_scope
from hepta.hia_scalar_module_object_native import ModuleImageSelection
from tests.test_hia_typed_workspace_agent import named_reference, profile_reference
from tests.test_hia_typed_workspace_installed_pipeline import no_target_processes

FORMAT = 'module-workspace-json.v1'


class ModuleWorkspaceAgentSourceTests(unittest.TestCase):
    def test_catalog_accepts_explicit_wrapper_data_and_rejects_caller_selection(self):
        catalog, digest = contract.catalog()
        schema = next(row['inputSchema'] for row in catalog['tools']
                      if row['name'] == 'hia_candidate')
        request = {'catalog_sha256': digest, 'request_key': 'explicit-modules',
                   'context': profile_reference(), 'change': {
                       'kind': 'import', 'format': FORMAT, 'source': named_reference()}}
        contract.validate(request, schema)
        for name, value in [('native', '/caller/owner.so'),
                            ('graph_manifest', '/caller/manifest.json'),
                            ('infer_effects', True), ('target', 'aarch64-linux-android')]:
            changed = deepcopy(request)
            changed['change'][name] = value
            with self.subTest(name=name), self.assertRaises(ValueError):
                contract.validate(changed, schema)

    def test_default_service_refuses_wrapper_before_artifact_or_owner_access(self):
        with tempfile.TemporaryDirectory(prefix='hia-module-mcp-source-') as folder, \
                native_helpers_scope(), no_target_processes(), \
                patch.object(ModuleImageSelection, '__init__',
                             side_effect=AssertionError('caller selected an owner')) as owner:
            service = HIAAgentService(Path(folder) / 'state')
            try:
                with patch.object(service.store, 'get',
                                  side_effect=AssertionError('unselected input was read')) as read:
                    with self.assertRaises(AgentRejected) as caught:
                        service._hia_candidate({'change': {'kind': 'import',
                            'format': FORMAT, 'source': named_reference()}})
                self.assertEqual(caught.exception.code, 'E_HIA_TYPED_WORKSPACE_PROFILE')
                read.assert_not_called()
                owner.assert_not_called()
            finally:
                service.close()

    def test_registry_limits_mcp_contracts_to_selected_scalar_producer(self):
        profile = module_interface_profile()
        self.assertTrue(profile['MCP_available'])
        support = profile['MCP_producer']
        self.assertEqual(support['input_format'], FORMAT)
        self.assertEqual(support['core_schemas'], ['hepta.hia.program.v8'])
        self.assertEqual(support['kinds'], ['executable'])
        self.assertEqual(support['targets'], ['x86_64-unknown-linux-gnu'])
        self.assertTrue(support['operator_selection_required'])
        self.assertFalse(support['generated_program_executed'])
        self.assertFalse(support['resource_modules_supported'])
        self.assertFalse(profile['backend_refinement_proved'])
        support['core_schemas'].append('unqualified-schema')
        self.assertEqual(module_interface_profile()['MCP_producer']['core_schemas'],
                         ['hepta.hia.program.v8'])


if __name__ == '__main__':
    unittest.main()
