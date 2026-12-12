"""Cross-profile controls introduced by the semantic union; no native execution."""
from copy import deepcopy
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from hepta.hia_agent_contract import catalog, validate
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected
from hepta.hia_compiler_producer import (SELFHOST_SCALAR_SHARED_DELIVERY,
                                       SelfhostProducer, compiler_producer_scope)
from hepta.hia_proof_contract import (SAFE_CORE_METHOD, SELFHOST_SCALAR_METHOD,
                                     SELFHOST_SHARED_METHOD)
from hepta.hia_selfhost_link import SHARED_SCALAR_LINK_V1


class AgentSelfhostProfileUnionTests(unittest.TestCase):
    def test_narrow_selection_cannot_inherit_broad_linker_authority(self):
        variants = [dict(linker='/missing/ld'), dict(linker_sha256='0' * 64),
                    dict(linker='/missing/ld', linker_sha256='0' * 64)]
        with patch('hepta.hia_compiler_producer._Selection',
                   side_effect=AssertionError('manifest inspected')):
            for fields in variants:
                with self.subTest(fields=fields), self.assertRaises(ValueError):
                    SelfhostProducer('/missing/manifest', '0' * 64,
                        delivery_profile=SELFHOST_SCALAR_SHARED_DELIVERY, **fields)
                with self.subTest(scope=fields), self.assertRaises(ValueError):
                    with compiler_producer_scope('/missing/manifest', '0' * 64,
                            delivery_profile=SELFHOST_SCALAR_SHARED_DELIVERY, **fields):
                        self.fail('mixed selection admitted')

    def test_retained_machine_methods_cannot_cross_selected_producers(self):
        selections = [
            (None, SAFE_CORE_METHOD),
            (SimpleNamespace(delivery_profile=SELFHOST_SCALAR_SHARED_DELIVERY, linker=None),
             SELFHOST_SHARED_METHOD),
            (SimpleNamespace(delivery_profile=SHARED_SCALAR_LINK_V1, linker=object()),
             SELFHOST_SCALAR_METHOD),
        ]
        program = SimpleNamespace(sha256='a' * 64)
        for producer, expected_method in selections:
            for method in {SAFE_CORE_METHOD, SELFHOST_SHARED_METHOD, SELFHOST_SCALAR_METHOD} - {expected_method}:
                with self.subTest(selected=expected_method, evidence=method):
                    service = HIAAgentService.__new__(HIAAgentService)
                    service.producer = producer
                    service.object_target = None
                    service._build_inputs = Mock(return_value=({}, b'final', b'object', program))
                    service._native_refinement_binding = Mock(return_value={})
                    with self.assertRaises(AgentRejected) as caught:
                        service._check_native_refinement_evidence(
                            {'method': method, 'artifact_binding': {}},
                            {'kind': 'native_artifact', 'build_receipt': {}, 'native_artifact': {}},
                            {}, program)
                    self.assertEqual(caught.exception.code, 'E_HIA_PROOF_SCOPE')

    def test_both_shared_profiles_refuse_lifecycle_before_state_or_native_access(self):
        for producer, code in [
            (SimpleNamespace(delivery_profile=SELFHOST_SCALAR_SHARED_DELIVERY, linker=None),
             'E_HIA_EXECUTION_PROFILE'),
            (SimpleNamespace(delivery_profile=SHARED_SCALAR_LINK_V1, linker=object()),
             'E_HIA_SELFHOST_LIFECYCLE'),
        ]:
            service = HIAAgentService.__new__(HIAAgentService)
            service.producer = producer
            service.object_target = None
            for operation in ('_hia_evaluate', '_hia_adopt', '_hia_rollback'):
                with self.subTest(profile=producer.delivery_profile, operation=operation):
                    with self.assertRaises(AgentRejected) as caught:
                        getattr(service, operation)({})
                    self.assertEqual(caught.exception.code, code)

    def test_service_catalog_validator_enforces_exclusive_delivery_markers(self):
        schema = next(tool['outputSchema'] for tool in catalog()[0]['tools'] if tool['name'] == 'hia_emit')
        artifact = {'id': 'fixture:artifact', 'sha256': 'a' * 64, 'uri': 'hia://artifacts/fixture-artifact'}
        profile = {'id': 'fixture:profile', 'sha256': 'b' * 64}
        response = {'contract_version': 'hepta.hia.agent-native.v1', 'request_id': 'fixture:result',
                    'status': 'completed', 'result': {
                        'candidate': artifact, 'native_artifact': artifact, 'build_receipt': artifact,
                        'backend_profile': profile, 'target_profile': profile,
                        'codegen_backend': 'hia-selfhost', 'llvm_codegen_used': False,
                        'external_assembler_used': False, 'linker_used': True,
                        'native_execution_observed': False, 'adopted': False}}
        markers = {'delivery_profile': SHARED_SCALAR_LINK_V1,
                   'selfhost_delivery_profile': SELFHOST_SCALAR_SHARED_DELIVERY}
        for marker, value in markers.items():
            selected = deepcopy(response)
            selected['result'][marker] = value
            validate(selected, schema)
            for changed in ({'linker_used': False}, {'codegen_backend': 'hia-direct'}, markers):
                rejected = deepcopy(selected)
                rejected['result'].update(changed)
                with self.subTest(marker=marker, changed=changed), self.assertRaises(AgentRejected) as caught:
                    validate(rejected, schema)
                self.assertEqual(caught.exception.code, 'E_HIA_SCHEMA')
        with self.assertRaises(AgentRejected):
            validate(response, schema)


if __name__ == '__main__':
    unittest.main()
