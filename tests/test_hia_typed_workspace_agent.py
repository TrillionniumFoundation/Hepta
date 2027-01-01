"""Typed workspace Agent routes: fixed owners, original artifacts, no ELF execution.

These controls exercise service-domain calls and the installed one-request worker.
They do not stand in for the separate Runtime stdio/SSH integration.
"""
from __future__ import annotations

import base64
from contextlib import ExitStack, contextmanager, redirect_stderr
import ctypes
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_agent_contract as contract
from hepta import hia_agent_worker as worker
from hepta import hia_native_helpers as helpers
from hepta import hia_typed_workspace_agent as bridge
from hepta import hia_typed_workspace_producer as producer_module
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, wire as agent_wire
from hepta.hia_scalar_module_object_native import ModuleImageSelection
from tests.test_hia_typed_workspace_installed_pipeline import no_target_processes

ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'hepta.hia.agent.typed-scalar-workspace-elf.v1'
COLD = 'HEPTA_HIA_TYPED_WORKSPACE_AGENT_COLD_REPORT'
EVIDENCE = 'HEPTA_HIA_TYPED_WORKSPACE_AGENT_FIXTURE_EVIDENCE'
ROLES = ('graph', 'object', 'linker')
FIELDS = (
    'typed_scalar_workspace_profile',
    'typed_scalar_workspace_graph_manifest',
    'typed_scalar_workspace_graph_manifest_sha256',
    'typed_scalar_workspace_object_manifest',
    'typed_scalar_workspace_object_manifest_sha256',
    'typed_scalar_workspace_linker_manifest',
    'typed_scalar_workspace_linker_manifest_sha256',
)


def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(',', ':'), allow_nan=False) + '\n').encode()


def record(path, value):
    with path.open('xb') as stream:
        stream.write(json.dumps(value, sort_keys=True, indent=2, allow_nan=False).encode() + b'\n')


def retain(path, raw):
    with path.open('xb') as stream:
        stream.write(raw)
    return {'path': str(path), 'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}


def named_reference():
    return {'id': 'source', 'sha256': 'a' * 64, 'uri': 'hia://artifacts/source'}


def profile_reference():
    return {'id': 'profile', 'sha256': 'b' * 64}


def caller_context_arguments(service, prefix, retain_json):
    examples = bridge.discovery_examples()
    workload = retain_json(prefix + '-workload', examples['workload'])
    objective = retain_json(prefix + '-objective', examples['objective'])
    costs = retain_json(prefix + '-costs', examples['cost_policy'])
    return {
        'catalog_sha256': service.catalog_sha256, 'request_key': prefix + '-context',
        'compiler_profile': service.profiles['compiler'],
        'target_profile': service.profiles['target'], 'baseline_program': None,
        'workload': workload, 'objective': objective,
        'budget': {'max_candidates': 16, 'max_model_tokens': 0,
                   'max_total_wall_ms': 60000, 'max_native_wall_ms': 10000,
                   'max_memory_bytes': str(256 << 20), 'cost_policy': costs},
    }


class TypedWorkspaceAgentSourceTests(unittest.TestCase):
    def test_crossed_retained_wire_versions_refuse_before_original_graph_or_core_reads(self):
        context_ref = profile_reference()
        candidate_ref = named_reference()
        installed = {'source-control': 'closed candidate/binding pairs'}
        allowed = {
            ('hepta.hia.agent.typed-workspace-candidate.v1',
             'hepta.hia.agent.typed-workspace-binding.v1'),
            ('hepta.hia.agent.typed-workspace-candidate.v1',
             'hepta.hia.agent.typed-module-workspace-binding.v1'),
            ('hepta.hia.agent.typed-workspace-candidate.v2',
             'hepta.hia.agent.typed-workspace-binding.v2'),
        }
        candidates = ('hepta.hia.agent.typed-workspace-candidate.v1',
                      'hepta.hia.agent.typed-workspace-candidate.v2')
        bindings = ('hepta.hia.agent.typed-workspace-binding.v1',
                    'hepta.hia.agent.typed-module-workspace-binding.v1',
                    'hepta.hia.agent.typed-workspace-binding.v2', 'unknown-binding')
        for candidate_schema in candidates:
            for binding_schema in bindings:
                if (candidate_schema, binding_schema) in allowed:
                    continue
                with self.subTest(candidate=candidate_schema, binding=binding_schema):
                    calls = []

                    def get(ref, *, kind):
                        self.assertEqual((ref, kind), (candidate_ref, 'core'))
                        calls.append(('candidate', kind))
                        return b'not parsed before pair refusal', {
                            'schema': candidate_schema, 'context': context_ref,
                            'typed_workspace_binding': profile_reference(), 'installation': installed}

                    def get_json(ref, *, kind):
                        self.assertEqual((ref, kind), (profile_reference(), 'typed-workspace-binding'))
                        calls.append(('binding', kind))
                        return {'schema': binding_schema,
                                'input_format': 'module-workspace-json.v1'}, {}

                    service = SimpleNamespace(identities=installed,
                                              store=SimpleNamespace(get=get, get_json=get_json))
                    with (patch.object(bridge, 'check_current'),
                          patch.object(bridge, '_context', return_value={}),
                          patch.object(bridge, 'verify_program',
                                       side_effect=AssertionError('Core parsing before pair refusal')) as verify):
                        with self.assertRaises(AgentRejected) as denied:
                            bridge.candidate_inputs(service, candidate_ref, context_ref,
                                                    fresh_admission=False)
                        self.assertEqual(denied.exception.code, 'E_HIA_RECEIPT_BINDING')
                        verify.assert_not_called()
                    self.assertEqual(calls, [('candidate', 'core'),
                                             ('binding', 'typed-workspace-binding')])

    def test_core_error_boundary_reuses_details_without_manufacturing_graph_context(self):
        from hepta.hia_core_module_graph_image import CoreModuleRejected
        from hepta.hia_program import HIAProgramRejected
        from tests.test_hia_rejection_diagnostics import actual_core_refusal, core_refusal_documents
        # Source transport control: observe the producer's error boundary only.
        # No native Typed owner is selected or invoked by this fixture.
        core_error = actual_core_refusal(dict(core_refusal_documents())["loan"])
        raw = b'{"source_transport_fixture":"workspace"}'
        with tempfile.TemporaryDirectory(prefix='hia-typed-error-source-') as folder, \
                helpers.native_helpers_scope(), no_target_processes(), \
                patch.object(ModuleImageSelection, '__init__',
                             side_effect=AssertionError('Typed image mapping reached')):
            service = HIAAgentService(Path(folder) / 'state')
            try:
                source = service.store.put(raw, 'input')
                request = {'context': profile_reference(), 'change': {
                    'kind': 'import', 'format': 'core-workspace-json.v1', 'source': source}}
                for failure in (core_error, CoreModuleRejected('source graph refusal'),
                                ValueError('source selection refusal')):
                    calls = []

                    def refused(actual, *, entry):
                        calls.append((actual, entry))
                        raise failure

                    producer = SimpleNamespace(admit_workspace=refused)
                    with self.subTest(error=type(failure).__name__), \
                            patch.object(bridge, '_context',
                                         return_value={'typed_workspace_entry': 'entry'}), \
                            patch.object(bridge, 'check_current', return_value=producer):
                        with self.assertRaises(type(failure)) as caught:
                            bridge.create_candidate(service, request)
                        self.assertIs(caught.exception, failure)
                        self.assertEqual(calls, [(raw, 'entry')])
                        response = service._error('typed-source-error', failure)
                        contract.validate(response, service.tools['hia_candidate']['outputSchema'])
                        self.assertEqual(response['error']['phase'], 'admission')
                        self.assertEqual(response['error']['message'], str(failure))
                        if isinstance(failure, HIAProgramRejected):
                            self.assertEqual(response['error']['code'], failure.code)
                            details, _ = service.store.get_json(response['error']['details_artifact'])
                            self.assertEqual(details['source_artifact'], source)
                            self.assertEqual(details['source_format'], 'core-workspace-json.v1')
                            self.assertEqual(details['diagnostic']['core_location'], failure.location)
                            self.assertEqual(details['diagnostic']['core_related_values'], list(failure.related_values))
                            self.assertIsNone(details['diagnostic']['span'])
                        else:
                            self.assertEqual(response['error']['code'], 'E_HIA_REJECTED')
                            self.assertIsNone(response['error']['details_artifact'])
                            self.assertFalse(hasattr(failure, 'pending_core_diagnostic'))
            finally:
                service.close()

    def test_interface_refusal_mapping_is_only_for_the_explicit_module_input(self):
        from hepta import hia_module_source_map as maps
        from hepta.hia_module_interface import _adapt_typed, TARGET, ModuleInterfaceRejected
        from tests.test_hia_module_source_map import wrapper, assert_interface_span
        from tests.test_hia_returned_loan_interfaces import choose_loan
        document = wrapper(choose_loan(9))
        document['modules'][0]['interface']['exports'][0]['return_loans'] = [False]
        raw = ('\r\n' + json.dumps(document, ensure_ascii=False, indent=2).replace('\n', '\r\n')
               + '\r\n').encode('utf-8')
        with self.assertRaises(ModuleInterfaceRejected) as original:
            _adapt_typed(raw, TARGET)
        with tempfile.TemporaryDirectory(prefix='hia-typed-interface-source-') as folder, \
                helpers.native_helpers_scope(), no_target_processes(), patch.object(
                    ModuleImageSelection, '__init__', side_effect=AssertionError('Typed native image mapping')):
            service = HIAAgentService(Path(folder) / 'state')
            try:
                source = service.store.put(raw, 'input')
                for input_format in ('core-workspace-json.v1', 'module-workspace-json.v1'):
                    for unavailable in (False, True):
                        request = {'context': profile_reference(), 'change': {
                            'kind': 'import', 'format': input_format, 'source': source}}
                        calls = []

                        def refused(actual, **options):
                            calls.append((actual, options))
                            return _adapt_typed(actual, TARGET)

                        original_positions = maps.typed_module_positions
                        selected = SimpleNamespace(admit_workspace=refused)
                        with self.subTest(format=input_format, unavailable=unavailable), patch.object(
                                bridge, '_context', return_value={'typed_workspace_entry': 'entry'}), \
                                patch.object(bridge, 'check_current', return_value=selected), patch.object(
                                maps, 'typed_module_positions',
                                side_effect=ValueError('original arena unavailable') if unavailable
                                            else original_positions) as positions:
                            with self.assertRaises(ModuleInterfaceRejected) as caught:
                                bridge.create_candidate(service, request)
                        error = caught.exception
                        self.assertEqual((error.code, str(error)),
                                         (original.exception.code, str(original.exception)))
                        self.assertEqual(len(calls), 1)
                        self.assertEqual(calls[0][0], raw)
                        response = service._error('typed-interface-source', error)
                        contract.validate(response, service.tools['hia_candidate']['outputSchema'])
                        self.assertEqual(response['error']['code'], error.code)
                        if input_format == 'core-workspace-json.v1':
                            self.assertEqual(positions.call_count, 0)
                            self.assertEqual(set(vars(error)), {'code'})
                            self.assertIsNone(response['error']['details_artifact'])
                        else:
                            positions.assert_called_once_with(raw)
                            details, _ = service.store.get_json(response['error']['details_artifact'])
                            self.assertEqual(details['source_artifact'], source)
                            if unavailable:
                                self.assertEqual(details['diagnostic']['source_mapping']['status'], 'unavailable')
                                self.assertIsNone(details['diagnostic']['span'])
                            else:
                                assert_interface_span(self, details['diagnostic'], raw, document,
                                    '/modules/0/interface/exports/0/return_loans/0', error.code)
            finally:
                service.close()

    def test_partial_or_mixed_worker_selection_is_rejected_before_any_scope(self):
        values = (PROFILE, '/not-opened/graph.json', 'a' * 64,
                  '/not-opened/object.json', 'b' * 64,
                  '/not-opened/linker.json', 'c' * 64)
        options = [('--' + field.replace('_', '-'), value)
                   for field, value in zip(FIELDS, values, strict=True)]
        with patch.object(helpers, 'native_helpers_scope',
                          side_effect=AssertionError('worker entered owner scope')) as entered:
            for mask in range(1, 127):
                argv = ['--installation-manifest']
                for index, pair in enumerate(options):
                    if mask & (1 << index):
                        argv.extend(pair)
                with self.subTest(mask=mask), redirect_stderr(io.StringIO()) as error:
                    self.assertEqual(worker.main(argv), 2)
                    self.assertIn('all seven operator fields', error.getvalue())
            full = ['--installation-manifest', *(item for pair in options for item in pair)]
            for flag, value in (
                    ('--native-helpers-manifest', '/not-opened/helper.json'),
                    ('--expected-native-helpers-sha256', 'd' * 64),
                    ('--selfhost-compiler-manifest', '/not-opened/compiler.json'),
                    ('--selfhost-compiler-sha256', 'e' * 64),
                    ('--selfhost-delivery-profile', 'selfhost-scalar-shared-v1'),
                    ('--selfhost-execution-profile', 'selfhost-scalar-shared-execution-v1'),
                    ('--hosted-scalar-object-profile',
                     'hepta.hia.program.macos-arm64-scalar-object-hosted.v1'),
                    ('--hosted-scalar-object-owner-profile',
                     'hepta.hia.program.arm64-scalar-hia-lowering-object.v3')):
                with self.subTest(other=flag), redirect_stderr(io.StringIO()) as error:
                    self.assertEqual(worker.main([*full, flag, value]), 2)
                    self.assertIn('exclusive', error.getvalue())
            entered.assert_not_called()

    def test_default_domain_refuses_typed_import_and_executable_before_image_calls(self):
        with tempfile.TemporaryDirectory(prefix='hia-typed-agent-source-') as folder, \
                helpers.native_helpers_scope(), no_target_processes(), \
                patch.object(ModuleImageSelection, '__init__',
                             side_effect=AssertionError('Typed image mapping reached')) as mapping:
            service = HIAAgentService(Path(folder) / 'state')
            try:
                self.assertIsNone(service.typed_workspace)
                self.assertEqual(bridge.selection_fields(service), {})
                for input_format in producer_module.INPUT_FORMATS:
                    with self.subTest(input_format=input_format), self.assertRaises(AgentRejected) as denied:
                        service._hia_candidate({'change': {
                            'kind': 'import', 'format': input_format,
                            'source': named_reference()}})
                    self.assertEqual(denied.exception.code, 'E_HIA_TYPED_WORKSPACE_PROFILE')
                with self.assertRaises(AgentRejected) as denied:
                    service._hia_emit({'output_kind': 'executable'})
                self.assertEqual(denied.exception.code, 'E_HIA_TYPED_WORKSPACE_PROFILE')
                self.assertEqual(len(service.tools), 12)
                self.assertNotIn('typed_workspace_elf_guide', service.resources)
                backend, _ = service.store.get_json(service.profile_artifacts['backend'])
                self.assertNotEqual(backend['profile'], PROFILE)
                mapping.assert_not_called()
            finally:
                service.close()

    def test_new_data_shapes_do_not_grant_operator_or_execution_authority(self):
        catalog, digest = contract.catalog()
        tools = {item['name']: item for item in catalog['tools']}
        self.assertEqual(len(tools), 12)
        candidate = {
            'catalog_sha256': digest, 'request_key': 'workspace',
            'context': profile_reference(), 'change': {
                'kind': 'import', 'format': 'core-workspace-json.v1',
                'source': named_reference()}}
        contract.validate(candidate, tools['hia_candidate']['inputSchema'])
        module_candidate = json.loads(wire(candidate))
        module_candidate['change']['format'] = 'module-workspace-json.v1'
        contract.validate(module_candidate, tools['hia_candidate']['inputSchema'])
        for field in FIELDS:
            for placement in ('outer', 'change'):
                changed = json.loads(wire(candidate))
                target = changed if placement == 'outer' else changed['change']
                target[field] = '/caller/has/no-owner-selection'
                with self.subTest(field=field, placement=placement), self.assertRaises(ValueError):
                    contract.validate(changed, tools['hia_candidate']['inputSchema'])
        examples = bridge.discovery_examples()
        contract.validate(examples['workload'], contract.TYPED_COMPILE_WORKLOAD_SCHEMA)
        self.assertFalse(examples['examples_admitted_or_executed'])
        self.assertFalse(examples['objective']['require_net_benefit'])
        self.assertEqual(examples['objective']['required_claims'], ['core_admission'])
        self.assertIsNone(examples['cost_policy']['external_costs']['model_tokens'])
        for field in ('cases', 'warmups', 'iterations', 'baseline', 'execute', 'owner_manifest'):
            changed = dict(examples['workload'])
            changed[field] = []
            with self.subTest(workload_field=field), self.assertRaises(ValueError):
                contract.validate(changed, contract.TYPED_COMPILE_WORKLOAD_SCHEMA)


class PublicAgentClient:
    """Use only public tool requests/readback; invoke returns actual owner deltas."""
    def __init__(self, case, invoke, output, installation):
        self.case = case
        self.invoke = invoke
        self.output = output
        self.output.mkdir(mode=0o700)
        self.installation = installation
        self.catalog_sha256 = installation['catalog_sha256']
        self.tools = {item['name']: item for item in contract.catalog()[0]['tools']}
        self.trace = []
        self.read_number = 0
        self.profiles = None

    def call(self, tool, args, *, entries=(0, 0, 0), status='completed'):
        result, counts = self.invoke(tool, args)
        actual = tuple(counts[name] for name in ('graph', 'module_object', 'linker'))
        self.case.assertEqual(actual, entries, (tool, args, result, counts))
        self.case.assertEqual(result['status'], status, (tool, result))
        contract.validate(result, self.tools[tool]['outputSchema'])
        row = {'tool': tool, 'arguments': args, 'response': result,
               'typed_native_entries': dict(counts), 'expected_entries': list(entries)}
        self.trace.append(row)
        record(self.output / ('request-%03d.json' % len(self.trace)), row)
        return result

    def completed(self, tool, args, *, entries=(0, 0, 0)):
        return self.call(tool, args, entries=entries)['result']

    def read(self, ref, label):
        self.read_number += 1
        raw = bytearray()
        cursor = None
        seen = set()
        for page in range(1024):
            arguments = {'catalog_sha256': self.catalog_sha256,
                         'artifact': ref, 'max_bytes': 16384}
            if cursor is not None:
                arguments['cursor'] = cursor
            result = self.completed('hia_read', arguments)
            self.case.assertEqual(result['artifact'], ref)
            if result['encoding'] == 'utf8':
                data = result['content'].encode('utf-8')
            else:
                self.case.assertEqual(result['encoding'], 'base64')
                data = base64.b64decode(result['content'], validate=True)
                self.case.assertEqual(base64.b64encode(data).decode('ascii'), result['content'])
            self.case.assertLessEqual(len(data), 16384)
            raw.extend(data)
            self.case.assertLessEqual(len(raw), 16 << 20)
            next_cursor = result['next_cursor']
            if next_cursor is None:
                break
            self.case.assertTrue(data, 'a retained artifact page made no progress')
            self.case.assertNotIn(next_cursor, seen)
            seen.add(next_cursor)
            cursor = next_cursor
        else:
            self.case.fail('bounded artifact read did not end')
        data = bytes(raw)
        self.case.assertEqual(sha256(data).hexdigest(), ref['sha256'])
        retain(self.output / ('read-%03d-%s.bin' % (self.read_number, label)), data)
        return data

    def read_json(self, ref, label):
        return json.loads(self.read(ref, label))

    def discover(self):
        discovered = self.completed('hia_describe', {'section': 'manifest', 'max_bytes': 16384})
        self.case.assertEqual(discovered['catalog_sha256'], self.catalog_sha256)
        self.case.assertIsNone(discovered['next_cursor'])
        self.manifest = self.read_json(discovered['manifest'], 'manifest')
        self.case.assertEqual(self.manifest['installation'], self.installation)
        self.case.assertFalse(self.manifest['cold_start_learning_or_net_benefit_proved'])
        self.profiles = self.manifest['profiles']
        self.case.assertEqual(discovered['backend_profiles'], [self.profiles['backend']])
        self.backend = self.read_json(self.manifest['profile_manifests']['backend'], 'backend')
        self.case.assertEqual(self.backend['profile'], PROFILE)
        self.case.assertEqual(self.manifest['selected_capabilities']['frontend']['source_formats'],
                              self.backend['candidate_import_formats'])
        self.case.assertEqual(self.backend['candidate_import_formats'], list(producer_module.INPUT_FORMATS))
        self.case.assertEqual(self.backend['candidate_import_formats'],
                              self.backend['producer']['candidate_import_formats'])
        self.case.assertEqual(self.backend['output_kinds'], ['executable'])
        self.case.assertEqual(self.backend['codegen_kinds'], ['canonical'])
        for field in ('evaluate_supported', 'adopt_supported', 'rollback_supported',
                      'slot_invocation_supported', 'selection_implies_native_entry',
                      'whole_worker_self_hosted', 'whole_native_delivery_qualified',
                      'universal_backend_refinement_proved'):
            self.case.assertFalse(self.backend[field], field)
        guide = self.read(self.manifest['resources']['typed_workspace_elf_guide'], 'typed-guide')
        self.case.assertIn(b'core-workspace-json.v1', guide)
        raw_catalog = self.read(self.manifest['resources']['tool_catalog'], 'catalog')
        self.case.assertEqual(sha256(raw_catalog).hexdigest(), self.catalog_sha256)
        self.case.assertEqual(len(json.loads(raw_catalog)['tools']), 12)
        self.examples = self.read_json(self.manifest['resources']['examples'], 'examples')
        self.case.assertEqual(self.examples, bridge.discovery_examples())
        self.case.assertFalse(self.examples['examples_admitted_or_executed'])

    def retain_json(self, key, value):
        data = wire(value)
        result = self.completed('hia_artifact', {
            'catalog_sha256': self.catalog_sha256, 'request_key': key,
            'artifact_profile': self.profiles['artifact'],
            'source': {'kind': 'utf8', 'text': data.decode('utf-8')}})
        self.case.assertEqual(result['byte_length'], str(len(data)))
        self.case.assertEqual(result['artifact']['sha256'], sha256(data).hexdigest())
        self.case.assertFalse(result['content_admitted_as_program'])
        self.case.assertFalse(result['execution_authority_granted'])
        return result['artifact']

    def context(self, prefix):
        args = caller_context_arguments(self, prefix, self.retain_json)
        result = self.completed('hia_context', args)
        context = result['context']
        original = self.read_json(result['manifest'], prefix + '-context')
        self.case.assertEqual(original['installation'], self.installation)
        self.case.assertEqual(original['typed_scalar_workspace_profile'], PROFILE)
        self.case.assertEqual(original['typed_workspace_entry'], 'entry')
        self.case.assertTrue(original['compile_only'])
        self.case.assertFalse(original['execution_workload'])
        self.case.assertIsNone(original['baseline_program'])
        self.case.assertEqual(original['foreign_buffer_exports'], [])
        self.case.assertFalse(result['context_is_execution_authority'])
        policy = self.read_json(original['budget']['cost_policy'], prefix + '-cost-policy')
        self.case.assertFalse(policy['external_costs_complete'])
        self.case.assertTrue(all(value is None for value in policy['external_costs'].values()))
        return context

    def candidate(self, prefix, context, workspace, input_format='core-workspace-json.v1'):
        original = self.retain_json(prefix + '-workspace', workspace)
        args = {'catalog_sha256': self.catalog_sha256, 'request_key': prefix + '-candidate',
                'context': context, 'change': {'kind': 'import',
                    'format': input_format, 'source': original}}
        response = self.call('hia_candidate', args, entries=(1, 0, 0))
        result = response['result']
        self.case.assertTrue(result['core_admitted'])
        self.case.assertFalse(result['behavior_equivalence_proved'])
        self.case.assertFalse(result['adopted'])
        replay = self.call('hia_candidate', args)
        self.case.assertEqual(replay, response)
        canonical = self.read(result['candidate'], prefix + '-canonical-core')
        self.case.assertEqual(json.loads(canonical)['schema'], 'hepta.hia.program.v8')
        self.case.assertEqual(self.read(original, prefix + '-original-workspace'), wire(workspace))
        diagnostic = self.read_json(result['diagnostics'], prefix + '-candidate-diagnostic')
        self.case.assertFalse(diagnostic['object_or_linker_called'])
        binding = self.read_json(diagnostic['typed_workspace_binding'], prefix + '-workspace-binding')
        self.case.assertEqual(binding['workspace'], original)
        self.case.assertEqual(binding['workspace_sha256'], sha256(wire(workspace)).hexdigest())
        self.case.assertEqual(binding['canonical_core_sha256'], result['candidate']['sha256'])
        self.case.assertEqual(binding['installed_binding']['installation'], self.installation)
        self.case.assertFalse(binding['target_executed'])
        self.case.assertFalse(binding['independent_refinement_proved'])
        graph = self.read_json(binding['graph_receipt'], prefix + '-original-graph')
        self.case.assertEqual(graph['linked_core_sha256'], result['candidate']['sha256'])
        return result['candidate'], original, canonical, binding

    def verify(self, prefix, context, candidate, binding):
        args = {'catalog_sha256': self.catalog_sha256, 'request_key': prefix + '-verify',
                'context': context, 'candidate': candidate, 'base_program': None,
                'validation_profile': self.profiles['validation'],
                'subject': {'kind': 'core'}, 'claims': ['core_admission']}
        response = self.call('hia_verify', args, entries=(1, 0, 0))
        result = response['result']
        self.case.assertEqual(result['typed_scalar_workspace_profile'], PROFILE)
        self.case.assertEqual(result['target_triple'], 'x86_64-unknown-linux-gnu')
        self.case.assertEqual(result['object_format'], 'elf')
        self.case.assertNotIn('hosted_scalar_object_proof_profile', result)
        self.case.assertEqual(len(result['checks']), 1)
        check, = result['checks']
        self.case.assertEqual((check['claim'], check['status'], check['checker']['method']),
                              ('core_admission', 'proved', 'core_admission'))
        self.case.assertEqual(check['subject']['kind'], 'core')
        evidence = self.read_json(check['evidence_artifact'], prefix + '-verification-evidence')
        admission = evidence['typed_workspace_admission']
        self.case.assertEqual(admission['workspace'], binding['workspace'])
        self.case.assertEqual(admission['installed_binding'], binding['installed_binding'])
        self.case.assertEqual(admission['original_graph_receipt'], binding['graph_receipt'])
        completed_graph = admission['completed_graph_receipt']
        self.case.assertIsInstance(completed_graph, dict)
        self.case.assertEqual(completed_graph, self.read_json(
            admission['original_graph_receipt'], prefix + '-verify-original-graph'))
        self.case.assertEqual(completed_graph['linked_core_sha256'], candidate['sha256'])
        receipt = self.read_json(result['verification_receipt'], prefix + '-verification')
        self.case.assertEqual(receipt['installation'], self.installation)
        self.case.assertEqual(receipt['candidate'], candidate)
        self.case.assertIsNone(receipt['base_program'])
        # Verification replay consumes the original receipt and performs a fresh
        # graph admission. It does not mint a new proof or call either byte owner.
        replay = self.call('hia_verify', args, entries=(1, 0, 0))
        self.case.assertEqual(replay, response)
        self.case.assertEqual(self.read_json(result['verification_receipt'],
                                             prefix + '-verification-replay'), receipt)
        return result['verification_receipt']

    def emit_arguments(self, prefix, context, candidate, verification):
        return {'catalog_sha256': self.catalog_sha256, 'request_key': prefix + '-emit',
                'context': context, 'candidate': candidate,
                'backend_profile': self.profiles['backend'], 'output_kind': 'executable',
                'codegen': {'kind': 'canonical', 'lowering_profile': self.profiles['lowering']},
                'verification_receipts': [verification]}

    def module_success(self, prefix):
        from hepta.hia_module_interface import MCP_FORMAT, module_workspace_projection, TARGET
        first_trace = len(self.trace)
        self.discover()
        self.case.assertIn(MCP_FORMAT, self.backend['candidate_import_formats'])
        context = self.context('explicit-modules')
        wrapper = self.examples['module_workspace']
        original = self.retain_json('explicit-module-input', wrapper)
        args = {'catalog_sha256': self.catalog_sha256, 'request_key': 'explicit-module-candidate',
                'context': context, 'change': {'kind': 'import', 'format': MCP_FORMAT, 'source': original}}
        response = self.call('hia_candidate', args, entries=(1, 0, 0))
        result = response['result']
        self.case.assertEqual(self.call('hia_candidate', args), response)
        diagnostic = self.read_json(result['diagnostics'], 'explicit-module-diagnostic')
        source_map = self.read_json(diagnostic['source_map'], 'explicit-module-source-map')
        self.case.assertEqual(source_map['schema'], 'hepta.hia.module-source-map-index.v1')
        self.case.assertEqual(source_map['source_sha256'], original['sha256'])
        self.case.assertEqual(source_map['core_sha256'], result['candidate']['sha256'])
        self.case.assertEqual(source_map['source_name'], original['uri'])
        self.case.assertTrue(source_map['complete'])
        self.case.assertFalse(source_map['mapping_grants_admission'])
        nodes = []
        for number, page in enumerate(source_map['pages']):
            raw_page = self.read(page, 'explicit-module-source-page-' + str(number))
            self.case.assertLessEqual(len(raw_page), 256 * 1024)
            document = json.loads(raw_page)
            self.case.assertEqual(document['source_sha256'], original['sha256'])
            self.case.assertEqual(document['core_sha256'], result['candidate']['sha256'])
            nodes.extend(document['nodes'])
        self.case.assertEqual(source_map['node_count'], len(nodes))
        binding = self.read_json(diagnostic['typed_workspace_binding'], 'explicit-module-binding')
        self.case.assertEqual(binding['schema'], bridge.MODULE_BINDING_SCHEMA)
        self.case.assertEqual(binding['input_format'], MCP_FORMAT)
        self.case.assertEqual(binding['workspace'], original)
        self.case.assertEqual(binding['workspace_sha256'], original['sha256'])
        self.case.assertEqual(self.read(original, 'explicit-module-original'), wire(wrapper))
        projection = module_workspace_projection(wire(wrapper), target=TARGET)[0]
        self.case.assertEqual(self.read(diagnostic['projected_workspace'], 'explicit-module-projection'), projection)
        interface_report = self.read_json(binding['graph_receipt'], 'explicit-module-contracts')
        self.case.assertEqual(interface_report['workspace_input_sha256'], original['sha256'])
        self.case.assertEqual(interface_report['linked_core_sha256'], result['candidate']['sha256'])
        self.case.assertTrue(interface_report['claims']['declared_module_contracts_checked'])
        self.case.assertFalse(interface_report['claims']['backend_refinement_proved'])
        self.case.assertEqual(source_map['native_graph_result_sha256'],
                              interface_report['graph']['native_graph_result_sha256'])
        from hepta.hia_json_source_positions import ReferenceJsonPositions
        source_positions = ReferenceJsonPositions(wire(wrapper))
        for node in nodes:
            position = source_positions.span(node['source_path'])
            for field in ('byte_start', 'byte_end', 'line', 'column', 'end_line', 'end_column'):
                self.case.assertEqual(node[field], position[field])
        self.case.assertTrue(any(node['kind'] == 'call_target' for node in nodes))
        self.case.assertEqual([node['path'] for node in nodes if node['kind'] == 'function'],
                              ['/functions/0', '/functions/1'])
        legacy, _ref, canonical, _binding = self.candidate('same-legacy', context, self.examples['workspace'])
        self.case.assertEqual(legacy['sha256'], result['candidate']['sha256'])
        self.case.assertEqual(self.read(result['candidate'], 'explicit-module-core'), canonical)
        receipt = self.verify('explicit-module', context, result['candidate'], binding)
        emit = self.emit_arguments('explicit-module', context, result['candidate'], receipt)
        produced = self.call('hia_emit', emit, entries=(2, 2, 1))
        self.case.assertEqual(self.call('hia_emit', emit), produced)
        build = self.read_json(produced['result']['build_receipt'], 'explicit-module-build')
        self.case.assertEqual(build['workspace'], original)
        self.case.assertEqual(build['schema'], bridge.MODULE_BUILD_SCHEMA)
        self.case.assertEqual(build['producer_receipt']['module_workspace_sha256'], original['sha256'])
        self.case.assertEqual(build['producer_receipt']['module_interface_receipt'], interface_report)
        self.case.assertEqual(build['producer_receipt']['workspace_sha256'], sha256(projection).hexdigest())
        raw = self.read_json(build['raw_build_files'], 'explicit-module-build-files')
        self.case.assertEqual(self.read(raw['files']['workspace.json']['artifact'], 'actual-workspace'), projection)
        self.case.assertEqual(self.read(raw['files']['module-workspace.json']['artifact'],
                                       'actual-module-workspace'), wire(wrapper))
        self.case.assertEqual(self.read_json(raw['files']['module-interface.json']['artifact'],
                                            'actual-module-interface'), interface_report)
        self.case.assertEqual(self.read(raw['files']['linked-core.json']['artifact'], 'actual-core'), canonical)
        final = self.read(produced['result']['native_artifact'], 'actual-elf')
        self.case.assertEqual(final, self.read(raw['files']['linked.elf']['artifact'], 'actual-elf-raw'))
        self.case.assertFalse(build['machine_refinement_proved'])
        self.case.assertFalse(build['native_execution_observed'])
        used = {name: sum(row['typed_native_entries'][name] for row in self.trace[first_trace:])
                for name in ('graph', 'module_object', 'linker')}
        self.case.assertEqual(used, {'graph': 6, 'module_object': 2, 'linker': 1})
        report = {'schema': 'hepta.audit.typed-module-workspace-public-flow.v1', 'status': 'PASS',
                  'installation': self.installation, 'original_module_workspace': original,
                  'legacy_workspace': diagnostic['projected_workspace'], 'context': context,
                  'canonical_sha256': result['candidate']['sha256'],
                  'module_interface_receipt': binding['graph_receipt'],
                  'source_map_artifact': diagnostic['source_map'],
                  'source_map_nodes': len(nodes),
                  'verification_receipt': receipt, 'build_receipt': produced['result']['build_receipt'],
                  'executable_sha256': sha256(final).hexdigest(), 'typed_native_entries': used,
                  'contract_values_inferred': False, 'generated_program_executed': False,
                  'machine_refinement_proved': False, 'runtime_stdio_ssh_exercised': False}
        record(self.output / (prefix + '-module-summary.json'), report)
        return report

    def module_refusal_mapping(self, prefix):
        from hepta.hia_module_interface import MCP_FORMAT
        from tests.test_hia_rejection_diagnostics import core_refusal_documents
        first = len(self.trace)
        context = self.context(prefix + '-mapped-refusals')
        observations = []
        for label, invalid in core_refusal_documents():
            if label == 'function':
                continue
            value = json.loads(wire(self.examples['module_workspace']))
            functions = value['modules'][1]['core']['functions']
            local_index = len(functions)
            global_index = len(value['modules'][0]['core']['functions']) + local_index
            bad = invalid['functions'][0]
            bad['name'] = 'bad_' + label
            functions.append(bad)
            original = self.retain_json(prefix + '-invalid-module-' + label, value)
            args = {'catalog_sha256': self.catalog_sha256,
                    'request_key': prefix + '-mapped-refusal-' + label, 'context': context,
                    'change': {'kind': 'import', 'format': MCP_FORMAT, 'source': original}}
            response = self.call('hia_candidate', args, entries=(1, 0, 0), status='rejected')
            self.case.assertEqual(self.call('hia_candidate', args, status='rejected'), response)
            details = self.read_json(response['error']['details_artifact'], prefix + '-refusal-' + label)
            diagnostic = details['diagnostic']
            self.case.assertFalse(details['accepted'])
            self.case.assertEqual(details['source_format'], MCP_FORMAT)
            self.case.assertEqual(details['source_artifact'], original)
            self.case.assertEqual(diagnostic['source_mapping']['status'], 'located')
            self.case.assertEqual(diagnostic['source_sha256'], original['sha256'])
            self.case.assertTrue(diagnostic['span']['path'].startswith('/functions/' + str(global_index) + '/'))
            self.case.assertTrue(diagnostic['span']['source_path'].startswith(
                '/modules/1/core/functions/' + str(local_index) + '/'))
            self.case.assertEqual(diagnostic['span']['source_function'], 'bad_' + label)
            self.case.assertNotIn('core_sha256', details)
            if label == 'loan':
                self.case.assertEqual({node['value'] for node in diagnostic['related']}, {'owner', 'reader'})
            observations.append({'case': label, 'source': original,
                                 'details': response['error']['details_artifact'], 'diagnostic': diagnostic})
        used = {name: sum(row['typed_native_entries'][name] for row in self.trace[first:])
                for name in ('graph', 'module_object', 'linker')}
        self.case.assertEqual(used, {'graph': 2, 'module_object': 0, 'linker': 0})
        result = {'schema': 'hepta.audit.typed-module-source-refusals.v1',
                  'status': 'PASS', 'cases': observations, 'typed_native_entries': used,
                  'generated_program_executed': False, 'accepted': False}
        record(self.output / (prefix + '-module-refusal-summary.json'), result)
        return result

    def success(self, prefix, input_format='core-workspace-json.v1'):
        self.discover()
        context = self.context(prefix)
        module_input = input_format == 'module-workspace-json.v1'
        workspace = self.examples['module_workspace' if module_input else 'workspace']
        candidate, original, canonical, binding = self.candidate(
            prefix, context, workspace, input_format=input_format)
        verification = self.verify(prefix, context, candidate, binding)
        args = self.emit_arguments(prefix, context, candidate, verification)
        # One fresh graph for the consumed Core receipt, plus the builder's graph.
        response = self.call('hia_emit', args, entries=(2, 2, 1))
        result = response['result']
        self.case.assertEqual(result['codegen_backend'], 'hia-native-typed-modules')
        self.case.assertEqual(result['typed_scalar_workspace_profile'], PROFILE)
        self.case.assertEqual(result['target_triple'], 'x86_64-unknown-linux-gnu')
        self.case.assertEqual(result['object_format'], 'elf')
        self.case.assertTrue(result['linker_used'])
        for field in ('llvm_codegen_used', 'external_assembler_used',
                      'native_execution_observed', 'adopted'):
            self.case.assertFalse(result[field], field)
        receipt = self.read_json(result['build_receipt'], prefix + '-build')
        self.case.assertEqual(receipt['schema'],
            'hepta.hia.agent.build.typed-workspace-elf.v2' if module_input
            else 'hepta.hia.agent.build.typed-workspace-elf.v1')
        self.case.assertEqual(receipt['verification_receipts'], [verification])
        self.case.assertFalse(receipt['machine_refinement_proved'])
        manifest = self.read_json(receipt['raw_build_files'], prefix + '-raw-build-files')
        self.case.assertEqual(manifest['installation'], self.installation)
        expected_names = {'workspace.json', 'linked-core.json', 'build.json', 'linked.elf',
                          'module-0.hepta', 'module-0.packet.bin', 'module-0.o',
                          'module-1.hepta', 'module-1.packet.bin', 'module-1.o'}
        if module_input:
            expected_names.update(('module-workspace.json', 'module-interface.json'))
        self.case.assertEqual(set(manifest['files']), expected_names)
        payload = {}
        for name, row in manifest['files'].items():
            self.case.assertEqual(Path(name).name, name)
            raw = self.read(row['artifact'], prefix + '-raw-' + name.replace('.', '-'))
            self.case.assertEqual(row['byte_length'], str(len(raw)))
            self.case.assertEqual(row['sha256'], sha256(raw).hexdigest())
            payload[name] = raw
        if module_input:
            expected_projection = json.dumps(self.examples['workspace'], sort_keys=True,
                                             separators=(',', ':'), allow_nan=False).encode()
            self.case.assertEqual(payload['workspace.json'], expected_projection)
            self.case.assertEqual(payload['module-workspace.json'], wire(workspace))
            original_interface = self.read_json(binding['graph_receipt'], prefix + '-module-interface')
            self.case.assertEqual(json.loads(payload['module-interface.json']), original_interface)
            self.case.assertEqual(original_interface['workspace_input_sha256'], original['sha256'])
            self.case.assertEqual(original_interface['legacy_workspace_sha256'], sha256(expected_projection).hexdigest())
        else:
            self.case.assertEqual(payload['workspace.json'], wire(workspace))
        self.case.assertEqual(payload['linked-core.json'], canonical)
        native = self.read(result['native_artifact'], prefix + '-ELF')
        self.case.assertEqual(native, payload['linked.elf'])
        self.case.assertEqual(native[:4], b'\x7fELF')
        actual_build = json.loads(payload['build.json'])
        self.case.assertEqual(receipt['producer_receipt'], actual_build)
        self.case.assertEqual(receipt['producer_receipt_artifact'],
                              manifest['files']['build.json']['artifact'])
        self.case.assertEqual(actual_build['workspace_sha256'], sha256(payload['workspace.json']).hexdigest())
        if module_input:
            self.case.assertEqual(actual_build['schema'], 'hepta.hia.typed-scalar-module-installed-build.v2')
            self.case.assertEqual(actual_build['module_workspace_sha256'], original['sha256'])
            self.case.assertEqual(actual_build['module_interface_receipt'], original_interface)
            self.case.assertEqual(actual_build['module_interface_receipt_sha256'],
                                  sha256(payload['module-interface.json']).hexdigest())
        self.case.assertEqual(actual_build['core_sha256'], candidate['sha256'])
        self.case.assertEqual(actual_build['executable_sha256'], sha256(native).hexdigest())
        self.case.assertEqual(actual_build['native_entries'],
                              {'graph': 1, 'module_object': 2, 'linker': 1})
        self.case.assertEqual(actual_build['installed_binding'], binding['installed_binding'])
        self.case.assertEqual(actual_build['native_images'], self.backend['native_images'])
        self.case.assertEqual(actual_build['status'], 'NATIVE_MODULE_OBJECTS_LINKED_UNEXECUTED')
        for row in actual_build['modules']:
            raw = payload[row['object_path']]
            self.case.assertEqual((row['object_bytes'], row['object_sha256']),
                                  (len(raw), sha256(raw).hexdigest()))
        for field in ('target_executed', 'all_input_refinement_proved', 'general_module_ABI',
                      'fake_import_bodies', 'host_instruction_or_relocation_emission',
                      'default_MCP_or_compiler_activated'):
            self.case.assertFalse(actual_build[field], field)
        replay = self.call('hia_emit', args)
        self.case.assertEqual(replay, response)
        self.case.assertEqual(self.read_json(result['build_receipt'],
                                             prefix + '-build-replay'), receipt)
        report = {'schema': 'hepta.audit.typed-workspace-agent-public-flow.v1',
                  'status': 'PASS', 'installation': self.installation,
                  'context': context, 'candidate': candidate,
                  'verification_receipt': verification, 'build_receipt': result['build_receipt'],
                  'workspace_sha256': original['sha256'], 'canonical_sha256': candidate['sha256'],
                  'executable_sha256': sha256(native).hexdigest(),
                  'request_count': len(self.trace),
                  'typed_native_entries': {name: sum(row['typed_native_entries'][name]
                                              for row in self.trace)
                                           for name in ('graph', 'module_object', 'linker')},
                  'emit_entries_including_receipt_consumption': [2, 2, 1],
                  'builder_receipt_entries': [1, 2, 1],
                  'verification_replay_entries': [1, 0, 0],
                  'emit_replay_entries': [0, 0, 0],
                  'target_executed': False, 'independent_machine_proof_executed': False,
                  'runtime_stdio_ssh_exercised': False,
                  'counter_scope': 'three Typed graph/object/linker ctypes entries only'}
        record(self.output / 'flow-summary.json', report)
        return report


INSTALLED_WORKER_CHILD = r'''
import ctypes, hashlib, importlib.abc, json, os, subprocess, sys, traceback
from contextlib import ExitStack
from pathlib import Path
from unittest.mock import patch
installed=Path(sys.argv[1]).resolve(strict=True)
counter_path=Path(sys.argv[2]).absolute()
expected_path=Path(sys.argv[3]).resolve(strict=True)
arguments=sys.argv[4:]
expected=json.loads(expected_path.read_bytes())
assert not counter_path.exists()
class NoSourceTools(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname.split('.',1)[0] in ('tools','tests'):
            raise ImportError('installed worker cannot import checkout qualification tools')
sys.meta_path.insert(0,NoSourceTools())
sys.path.insert(0,str(installed))
from hepta import hia_agent_contract as contract
from hepta import hia_agent_worker as worker
from hepta import hia_native_helpers as helpers
from hepta import hia_typed_workspace_agent as bridge
from hepta import hia_typed_workspace_producer as producer
from hepta import hia_scalar_modules as modules
from hepta import hia_module_interface as module_interface
from hepta import hia_scalar_module_object_native as images
from hepta import hia_core_module_graph_image as graph_image
from hepta import hia_producer_scope_state as scope_state
from hepta import hia_module_source_map as module_maps
from hepta import hia_source_map as source_maps
from hepta import hia_diagnostics as diagnostics
from hepta import hia_json_source_positions as positions
from hepta import hia_json_source_positions_native as position_images
loaded=(contract,worker,helpers,bridge,producer,modules,module_interface,images,graph_image,scope_state,
        module_maps,source_maps,diagnostics,positions,position_images)
locations={}
for module in loaded:
    path=Path(module.__file__).resolve(strict=True)
    assert installed in path.parents
    raw=path.read_bytes()
    row={'path':str(path),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
    assert {k:row[k] for k in ('bytes','sha256')}==expected['modules'][module.__name__]
    locations[module.__name__]=row
assert not any(n=='tools' or n.startswith('tools.') or n=='tests' or n.startswith('tests.')
               for n in sys.modules)
counts={'graph':0,'module_object':0,'linker':0}
mapped=[]
wrapped={}
original_init=images.ModuleImageSelection.__init__
def tracked(self,*args,**kwargs):
    original_init(self,*args,**kwargs)
    identity=dict(self.identity)
    role=identity['role']
    assert role in ('graph','object','linker'),role
    native=self.native
    token=id(native)
    if token not in wrapped:
        original=native._entry
        assert isinstance(original,ctypes._CFuncPtr)
        key='module_object' if role=='object' else role
        def counted(*values,_original=original,_key=key):
            counts[_key]+=1
            return _original(*values)
        wrapped[token]=(native,original)
        native._entry=counted
    if identity not in mapped:
        mapped.append(identity)
def forbidden(*args,**kwargs):
    raise AssertionError('compile-only installed worker attempted target/process execution')
code=None
error=None
try:
    with ExitStack() as stack:
        stack.enter_context(patch.object(images.ModuleImageSelection,'__init__',tracked))
        stack.enter_context(patch.object(position_images.NativeJsonSourcePositions,'__init__',forbidden))
        stack.enter_context(patch.object(subprocess,'Popen',forbidden))
        for name in ('system','execv','execve','execl','execlp','execvp','execvpe',
                     'posix_spawn','posix_spawnp','fork','forkpty'):
            if hasattr(os,name):
                stack.enter_context(patch.object(os,name,forbidden))
        code=worker.main(arguments)
except BaseException as exception:
    error={'type':type(exception).__name__,'message':str(exception),
           'traceback':traceback.format_exc()}
    raise
finally:
    for native,original in wrapped.values():
        native._entry=original
    report={'schema':'hepta.audit.typed-installed-one-request-entry-counts.v1',
            'worker_returncode':code,'exception':error,'typed_native_entries':counts,
            'mapped_owner_identities':mapped,'locations':locations,
            'tools_or_tests_imported':any(n=='tools' or n.startswith('tools.')
                or n=='tests' or n.startswith('tests.') for n in sys.modules),
            'counter_scope':'three actual ctypes entries only; no success result substituted',
            'runtime_stdio_ssh_exercised':False,'target_execution_requested':False}
    with counter_path.open('x') as stream:
        stream.write(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+'\n')
raise SystemExit(code)
'''


class TypedWorkspaceAgentNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cold_name, evidence_name = os.environ.get(COLD), os.environ.get(EVIDENCE)
        if not cold_name or not evidence_name:
            raise RuntimeError('ordinary Typed routes require this source cold and fresh evidence')
        cls.folder = Path(evidence_name).absolute()
        if cls.folder.exists() or cls.folder.is_symlink() or cls.folder.parent.resolve() != cls.folder.parent:
            raise RuntimeError('fresh ordinary Agent evidence directory required')
        cls.folder.mkdir(mode=0o700)
        cls.cold = Path(cold_name).absolute()
        cls.cold_raw = cls.cold.read_bytes()
        outer = json.loads(cls.cold_raw)
        nested = json.loads(Path(outer['nested_report']).read_bytes())
        cls.compiler = Path(nested['generations'][-1]['produced_image'])
        from tools.build_hia_json_preflight import build, admit_cold_build
        cls.source_map = admit_cold_build(cls.compiler.read_bytes(), cls.cold_raw)
        cls.manifests = {}
        for role, candidate in (('graph', 'core-module-graph'),
                                ('object', 'scalar-module-object'), ('linker', 'elf-linker')):
            manifest = build(cls.folder / ('build-' + role), cls.compiler, cls.cold,
                             candidate=candidate)
            cls.manifests[role] = (str(manifest), sha256(manifest.read_bytes()).hexdigest())
        cls.options = {role + suffix: cls.manifests[role][index]
                       for role in ROLES
                       for index, suffix in enumerate(('_manifest', '_manifest_sha256'))}
        cls.selection = (PROFILE, *(value for role in ROLES for value in cls.manifests[role]))
        cls.selected = {role: ModuleImageSelection(role, *cls.manifests[role]) for role in ROLES}
        cls.identities = [dict(cls.selected[role].identity) for role in ROLES]
        cls.compiler_sha256 = sha256(cls.compiler.read_bytes()).hexdigest()
        if {item['compiler_sha256'] for item in cls.identities} != {cls.compiler_sha256}:
            raise AssertionError('ordinary Agent three owners did not use the same fresh compiler')
        record(cls.folder / 'selection.json', {
            'schema': 'hepta.audit.typed-workspace-agent-selection.v1',
            'source_manifest': cls.source_map, 'cold_report_sha256': sha256(cls.cold_raw).hexdigest(),
            'compiler_sha256': cls.compiler_sha256, 'native_images': cls.identities,
            'owner_profile': PROFILE, 'target_execution_requested': False,
            'runtime_stdio_ssh_exercised': False})

    @classmethod
    def tearDownClass(cls):
        from tools.build_hia_json_preflight import current_sources
        assert cls.cold.read_bytes() == cls.cold_raw
        assert current_sources() == cls.source_map
        for selected in cls.selected.values():
            selected.check()

    @contextmanager
    def selected_scope(self):
        counts = {'graph': 0, 'module_object': 0, 'linker': 0}
        with helpers.native_helpers_scope(typed_workspace_owner=self.selection), \
                producer_module.typed_workspace_producer_scope(PROFILE, **self.options) as producer, \
                ExitStack() as stack:
            composition = helpers.require_typed_workspace_composition(self.selection)
            self.assertIs(producer.composition, composition)
            self.assertEqual([dict(item.identity) for item in composition.selections], self.identities)
            for role, selected in zip(counts, composition.selections, strict=True):
                original = selected.native._entry
                self.assertIsInstance(original, ctypes._CFuncPtr)
                def counted(*args, _original=original, _role=role):
                    counts[_role] += 1
                    return _original(*args)
                stack.enter_context(patch.object(selected.native, '_entry', counted))
            yield producer, composition, counts

    @contextmanager
    def service_client(self, name):
        case = self.folder / name
        case.mkdir(mode=0o700)
        with self.selected_scope() as (_producer, _composition, counts), no_target_processes():
            service = HIAAgentService(case / 'state')
            try:
                self.assertEqual(counts, {'graph': 0, 'module_object': 0, 'linker': 0})
                self.assertEqual(service.identities, contract.installation_manifest())
                def invoke(tool, arguments):
                    before = dict(counts)
                    response = service.call(tool, arguments)
                    return response, {key: counts[key] - before[key] for key in counts}
                client = PublicAgentClient(self, invoke, case / 'public-readback', service.identities)
                yield service, client, counts
                self.assertEqual(service.identities, contract.installation_manifest())
            finally:
                service.close()

    def test_service_public_flow_preserves_real_raw_bytes_and_exact_replay_entries(self):
        with self.service_client('ordinary-service') as (service, client, counts):
            report = client.success('service')
            self.assertEqual(report['typed_native_entries'],
                             {'graph': 5, 'module_object': 2, 'linker': 1})
            before = dict(counts)
            original_build, _metadata = service.store.get_json(report['build_receipt'])
            record_value, native, objects, program = bridge.read_build(
                service, report['build_receipt'], report['context'],
                original_build['native_artifact'], report['candidate'])
            self.assertEqual(counts, before)
            self.assertEqual(program.sha256, report['canonical_sha256'])
            self.assertEqual(len(objects), 2)
            self.assertEqual(sha256(native).hexdigest(), report['executable_sha256'])
            self.assertFalse(record_value['machine_refinement_proved'])
            self.assertFalse(any(service.store.root.glob('typed-workspace-build-*')),
                             'successful raw retention should remove only its own temporary payload')

    def test_explicit_module_contracts_bind_public_candidate_build_and_replay(self):
        with self.service_client('explicit-module-service') as (service, client, counts):
            report = client.module_success('service')
            self.assertEqual(report['typed_native_entries'], counts)
            build, _ = service.store.get_json(report['build_receipt'], kind='build-receipt')
            canonical, metadata = service.store.get(build['candidate'], kind='core')
            issued, _ = service.store.get_json(metadata['typed_workspace_binding'],
                                               kind='typed-workspace-binding')
            interface, _ = service.store.get_json(issued['graph_receipt'],
                                                  kind='typed-workspace-graph')
            plain_graph = {key: value for key, value in interface['graph'].items()
                           if key not in ('native_graph_input_sha256', 'native_graph_result_sha256')}
            context = report['context']
            original, projected = report['original_module_workspace'], report['legacy_workspace']
            retained_graph = service.store.json(plain_graph, 'typed-workspace-graph', {
                'context': context, 'workspace': projected, 'installation': service.identities})
            retained_interface = service.store.json(interface, 'typed-module-interface', {
                'context': context, 'module_workspace': original, 'workspace': projected,
                'installation': service.identities})
            # Compatibility fixture made from this test's actual graph/Core
            # observation. It is an explicitly retained v1 record, not a new
            # public v1 issuance or a qualification inherited from another tree.
            retained = {**issued, 'schema': bridge.RETAINED_MODULE_BINDING_SCHEMA,
                        'workspace': projected, 'workspace_sha256': projected['sha256'],
                        'module_workspace': original, 'module_workspace_sha256': original['sha256'],
                        'module_interface_receipt': retained_interface, 'graph_receipt': retained_graph}
            retained_ref = service.store.json(retained, 'typed-workspace-binding')
            candidate = service.store.put(canonical, 'core', {
                'schema': bridge.CANDIDATE_SCHEMA, 'context': context,
                'typed_workspace_binding': retained_ref, 'installation': service.identities})
            before = dict(counts)
            info = bridge.candidate_inputs(service, candidate, context, fresh_admission=False)
            self.assertEqual(counts, before)
            self.assertEqual(info['binding_kind'], 'module.v1')
            self.assertEqual(info['source_artifact'], original)
            self.assertEqual(info['workspace_raw'],
                             service.store.get(projected, kind='input')[0])
            self.assertEqual(info['module_workspace_raw'],
                             service.store.get(original, kind='input')[0])
            self.assertEqual(info['module_interface_receipt'], interface)
            self.assertEqual(bridge._build_input_format(info), 'core-workspace-json.v1')
            fresh = bridge.candidate_inputs(service, candidate, context, fresh_admission=True)
            self.assertEqual(fresh['canonical'], canonical)
            self.assertEqual(fresh['fresh_graph_receipt'], plain_graph)
            self.assertEqual(counts, {**before, 'graph': before['graph'] + 1})
            record(client.output / 'retained-module-v1-read.json', {
                'schema': 'hepta.audit.typed-retained-module-v1-read.v1',
                'status': 'PASS', 'source_fixture_from_current_actual_graph': True,
                'retained_candidate': candidate, 'retained_binding': retained_ref,
                'original_module_workspace': original, 'projected_workspace': projected,
                'canonical_sha256': sha256(canonical).hexdigest(),
                'retained_read_native_entries': [0, 0, 0],
                'fresh_read_native_entries': [1, 0, 0],
                'public_v1_candidate_issued': False, 'target_executed': False})

    def test_actual_module_core_refusals_retain_original_locations_without_byte_owners(self):
        with self.service_client('explicit-module-mapped-refusals') as (_service, client, counts):
            client.discover()
            report = client.module_refusal_mapping('service')
            self.assertEqual(report['typed_native_entries'], counts)

    def test_module_contract_refusals_do_not_reach_byte_owners_or_infer_semantics(self):
        from hepta.hia_module_interface import MCP_FORMAT
        with self.service_client('explicit-module-refusals') as (_service, client, counts):
            client.discover()
            context = client.context('module-refusals')
            original = client.examples['module_workspace']
            cases = []
            changed = json.loads(wire(original)); changed['target'] = 'aarch64-linux-android'
            cases.append(('target', changed, 0))
            changed = json.loads(wire(original)); del changed['modules'][0]['interface']['imports'][0]['effects']
            cases.append(('missing-effects', changed, 0))
            changed = json.loads(wire(original)); changed['modules'][0]['interface']['imports'][0]['params'] = ['u64']
            cases.append(('signature', changed, 1))
            changed = json.loads(wire(original)); changed['modules'][0]['interface']['imports'][0]['effects'] = ['trap']
            cases.append(('effects', changed, 1))
            changed = json.loads(wire(original)); changed['modules'][0]['interface']['imports'][0]['return_loans'] = [0]
            cases.append(('loan-origin', changed, 0))
            for name, changed, entries in cases:
                with self.subTest(name=name):
                    source = client.retain_json('module-refusal-input-' + name, changed)
                    args = {'catalog_sha256': client.catalog_sha256, 'request_key': 'module-refusal-' + name,
                            'context': context, 'change': {'kind': 'import', 'format': MCP_FORMAT, 'source': source}}
                    refused = client.call('hia_candidate', args, entries=(entries, 0, 0), status='rejected')
                    self.assertNotIn('result', refused)
                    self.assertEqual(client.call('hia_candidate', args, status='rejected'), refused)
            self.assertEqual(counts['module_object'], 0)
            self.assertEqual(counts['linker'], 0)

    def test_declared_module_public_flow_retains_outer_projection_and_same_graph(self):
        with self.service_client('module-interface-service') as (service, client, counts):
            report = client.success('module-interface', input_format='module-workspace-json.v1')
            self.assertEqual(report['typed_native_entries'],
                             {'graph': 5, 'module_object': 2, 'linker': 1})
            before = dict(counts)
            build, _metadata = service.store.get_json(report['build_receipt'])
            original, native, objects, program = bridge.read_build(
                service, report['build_receipt'], report['context'],
                build['native_artifact'], report['candidate'])
            self.assertEqual(counts, before)
            self.assertEqual(original['input_format'], 'module-workspace-json.v1')
            self.assertEqual(len(objects), 2)
            self.assertEqual(program.sha256, report['canonical_sha256'])
            self.assertEqual(sha256(native).hexdigest(), report['executable_sha256'])

    def test_declared_module_refusals_precede_object_entries_and_bind_original_format(self):
        with self.service_client('module-interface-refusals') as (service, client, counts):
            client.discover()
            context = client.context('module-refusals')
            wrapper = client.examples['module_workspace']
            for field, value, code, entries in (
                    ('target', 'aarch64-linux-android', 'E_HIA_MODULE_TARGET', (0, 0, 0)),
                    ('params', ['u64'], 'E_HIA_MODULE_CONTRACT', (1, 0, 0)),
                    ('effects', ['read'], 'E_HIA_MODULE_CONTRACT', (1, 0, 0)),
                    ('return_loans', [0], 'E_HIA_MODULE_INTERFACE', (0, 0, 0))):
                changed = json.loads(wire(wrapper))
                if field == 'target':
                    changed[field] = value
                else:
                    changed['modules'][0]['interface']['imports'][0][field] = value
                raw = client.retain_json('wrong-' + field, changed)
                denied = client.call('hia_candidate', {
                    'catalog_sha256': client.catalog_sha256, 'request_key': 'wrong-' + field,
                    'context': context, 'change': {'kind': 'import',
                        'format': 'module-workspace-json.v1', 'source': raw}},
                    status='rejected', entries=entries)
                self.assertEqual(denied['error']['code'], code)
            candidate, raw, canonical, binding = client.candidate(
                'right-module', context, wrapper, input_format='module-workspace-json.v1')
            original_info = bridge.candidate_inputs(service, candidate, context, fresh_admission=False)
            self.assertEqual(original_info['input_format'], 'module-workspace-json.v1')
            self.assertEqual(original_info['binding_kind'], 'module.v2')
            original_interface = original_info['graph_receipt']
            before = dict(counts)
            for mutation in ('claims', 'imports', 'packet'):
                changed_receipt = json.loads(wire(original_interface))
                if mutation == 'claims':
                    changed_receipt['claims']['backend_refinement_proved'] = True
                elif mutation == 'imports':
                    changed_receipt['imports'][0]['native_function_index'] = 1 << 20
                else:
                    changed_receipt['graph']['native_graph_input_sha256'] = '0' * 64
                with self.subTest(retained_v2_receipt=mutation), self.assertRaises(AgentRejected) as denied:
                    bridge._check_module_graph(changed_receipt, wire(wrapper), canonical,
                                               binding['installed_binding'])
                self.assertEqual(denied.exception.code, 'E_HIA_RECEIPT_BINDING')
                self.assertEqual(counts, before)
            # A new key cannot reinterpret the same raw wrapper as legacy wire.
            denied = client.call('hia_candidate', {
                'catalog_sha256': client.catalog_sha256, 'request_key': 'mislabel-module-as-legacy',
                'context': context, 'change': {'kind': 'import',
                    'format': 'core-workspace-json.v1', 'source': raw}}, status='rejected')
            self.assertNotIn('result', denied)
            # Cross-format/outer-source changes cannot borrow a retained receipt.
            changed = json.loads(wire(wrapper))
            changed['modules'][0]['core']['functions'][0]['blocks'][0]['ops'][0]['attrs']['value'] = 31
            other, _raw, _core, _binding = client.candidate(
                'different-module', context, changed, input_format='module-workspace-json.v1')
            verification = client.verify('right-module', context, candidate, binding)
            denied = client.call('hia_emit', client.emit_arguments(
                'foreign-module-proof', context, other, verification), status='rejected')
            self.assertEqual(denied['error']['code'], 'E_HIA_RECEIPT_BINDING')
            self.assertEqual(counts['module_object'], 0)
            self.assertEqual(counts['linker'], 0)

    def test_service_rejects_foreign_receipts_execution_and_partial_publication(self):
        with self.service_client('service-refusals') as (service, client, counts):
            client.discover()
            context = client.context('refusal')
            workspace = client.examples['workspace']
            candidate, _original, _canonical, binding = client.candidate('one', context, workspace)
            receipt = client.verify('one', context, candidate, binding)
            changed = json.loads(wire(workspace))
            changed['modules'][0]['core']['functions'][0]['blocks'][0]['ops'][0]['attrs']['value'] = 31
            other, _raw, _core, _binding = client.candidate('other', context, changed)
            foreign = client.call('hia_emit',
                client.emit_arguments('foreign', context, other, receipt), status='rejected')
            self.assertEqual(foreign['error']['code'], 'E_HIA_RECEIPT_BINDING')
            self.assertNotIn('result', foreign)
            unsupported = client.call('hia_verify', {
                'catalog_sha256': client.catalog_sha256, 'request_key': 'no-typed-old-proof',
                'context': context, 'candidate': candidate, 'base_program': other,
                'validation_profile': client.profiles['validation'], 'subject': {'kind': 'core'},
                'claims': ['behavior_equivalence']}, status='rejected')
            self.assertEqual(unsupported['error']['code'], 'E_HIA_TYPED_WORKSPACE_PROFILE')
            refused = (
                ('hia_evaluate', {'baseline_artifact': candidate, 'candidate_artifact': other,
                    'build_receipt': receipt, 'verification_receipts': [receipt]}),
                ('hia_adopt', {'target_slot': 'unused', 'expected_current': {
                    'generation': '0', 'epoch': '0'}, 'candidate_artifact': candidate,
                    'evaluation_receipt': receipt, 'verification_receipts': [receipt]}),
                ('hia_rollback', {'target_slot': 'unused', 'expected_current': {
                    'generation': '0', 'epoch': '0'}, 'retained_generation': '0',
                    'reason': 'Typed ELF must remain unexecuted'}),
            )
            for name, fields in refused:
                result = client.call(name, {'catalog_sha256': client.catalog_sha256,
                    'request_key': 'deny-' + name, 'context': context, **fields}, status='rejected')
                self.assertEqual(result['error']['code'], 'E_HIA_TYPED_WORKSPACE_PROFILE')
            before = dict(counts)
            for function, args in ((service.acquire_slot, ('unused',)),
                                   (service.invoke_lease, ({}, 'entry', [])),
                                   (service.release_slot, ({},))):
                with self.assertRaises(AgentRejected) as denied:
                    function(*args)
                self.assertEqual(denied.exception.code, 'E_HIA_TYPED_WORKSPACE_PROFILE')
            self.assertEqual(counts, before)
            emission = client.emit_arguments('late-failure', context, candidate, receipt)
            # Failure-only injection after the real builder/byte owners. No
            # successful native call or output is supplied by this test double.
            with patch.object(bridge, 'read_build',
                              side_effect=ValueError('injected final retained-read refusal')) as late:
                failed = client.call('hia_emit', emission, entries=(2, 2, 1), status='rejected')
                late.assert_called_once()
            self.assertNotIn('result', failed)
            details = failed['error']['details_artifact']
            self.assertIsNotNone(details)
            diagnostic = client.read_json(details, 'partial-build-diagnostic')
            self.assertFalse(diagnostic['approved'])
            self.assertFalse(diagnostic['target_executed'])
            self.assertIsNone(diagnostic['capture_error'])
            private = Path(diagnostic['retained_private_directory'])
            self.assertEqual(private.parent, service.store.root)
            self.assertTrue((private / 'payload' / 'linked.elf').is_file())
            self.assertTrue((private / 'payload' / 'build.json').is_file())
            self.assertEqual((private / 'payload' / 'linked.elf').stat().st_mode & 0o111, 0)
            retained = client.read_json(diagnostic['raw_build_files'], 'partial-build-files')
            self.assertIn('build.json', retained['files'])
            self.assertIn('linked.elf', retained['files'])
            for filename in ('build.json', 'linked.elf'):
                self.assertEqual(client.read(retained['files'][filename]['artifact'],
                                              'partial-' + filename.replace('.', '-')),
                                  (private / 'payload' / filename).read_bytes())
            replay = client.call('hia_emit', emission, status='rejected')
            self.assertEqual(replay, failed)
            record(client.output / 'refusals-summary.json', {
                'schema': 'hepta.audit.typed-workspace-agent-refusals.v1', 'status': 'PASS',
                'foreign_receipt_byte_entries': 0, 'old_proof_profile_enabled': False,
                'execution_routes_rejected': [name for name, _ in refused],
                'partial_publication_preserved': True, 'approved_build_returned': False,
                'failed_replay_typed_entries': [0, 0, 0],
                'failure_only_injection': 'final bridge.read_build after actual three-owner build',
                'target_executed': False, 'runtime_stdio_ssh_exercised': False})


    def test_real_installed_one_request_worker_binds_three_owners_and_original_replays(self):
        case = self.folder / 'installed-one-request-worker'
        case.mkdir(mode=0o700)
        self.assertNotIn(ROOT, case.resolve().parents,
                         'installed worker must run outside the source checkout')
        source = case / 'package-source'
        source.mkdir(mode=0o700)
        shutil.copytree(ROOT / 'hepta', source / 'hepta',
                        ignore=shutil.ignore_patterns('__pycache__'))
        resources = {'docs/' + name for name in contract.DISCOVERY_FILES}
        for group in (
                contract.NATIVE_SOURCE_FILES, contract.SOURCE_BUILD_FILES,
                contract.COMPILER_BUILD_FILES, contract.BACKEND_BUILD_FILES,
                contract.SCALAR_LEAF_BUILD_FILES,
                contract.PUBLICATION_BUILD_FILES, contract.EMITTER_BUILD_FILES,
                contract.BYTE_WRAPPER_BUILD_FILES, contract.MACHINE_OBJECT_BUILD_FILES,
                contract.EXECUTION_OBSERVATION_BUILD_FILES, contract.CONTINUATION_BUILD_FILES,
                contract.OBJECT_VALIDATION_FILES):
            resources.update(group)
        for line in (ROOT / 'MANIFEST.in').read_text().splitlines():
            if line.startswith('include '):
                resources.add(line.removeprefix('include ').strip())
        for name in sorted(resources | {'setup.py', 'pyproject.toml', 'MANIFEST.in'}):
            destination = source / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(ROOT / name, destination)
        commands = []
        def command(argv, label, *, timeout=120, cwd=case, input_bytes=None):
            result = None
            stdout = stderr = b''
            try:
                result = subprocess.run(argv, cwd=cwd, env=dict(os.environ), input=input_bytes,
                    stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=timeout, check=False)
                stdout, stderr = result.stdout, result.stderr
            except subprocess.TimeoutExpired as error:
                stdout = error.output if error.output is not None else b''
                stderr = error.stderr if error.stderr is not None else b''
                raise
            finally:
                out = retain(case / (label + '.stdout'), stdout)
                err = retain(case / (label + '.stderr'), stderr)
                row = {'argv': argv, 'cwd': str(cwd), 'timeout_seconds': timeout,
                       'returncode': None if result is None else result.returncode,
                       'status': 'TIMEOUT_OR_EXCEPTION' if result is None else 'RETURNED',
                       'stdout': out, 'stderr': err,
                       'input_sha256': None if input_bytes is None else sha256(input_bytes).hexdigest()}
                commands.append(row)
                record(case / ('command-%03d.json' % len(commands)), row)
            return result

        sdists, wheels, installed = case / 'sdists', case / 'wheels', case / 'installed'
        result = command([sys.executable, '-B', 'setup.py', 'sdist', '--dist-dir', str(sdists)],
                         'sdist', cwd=source)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        sdist, = sdists.glob('*.tar.gz')
        required = [
            'hepta/hia_agent_worker.py', 'hepta/hia_agent_service.py',
            'hepta/hia_agent_contract.py', 'hepta/hia_typed_workspace_agent.py',
            'hepta/hia_typed_workspace_producer.py', 'hepta/hia_producer_scope_state.py',
            'hepta/hia_core_module_graph_image.py', 'hepta/hia_scalar_modules.py',
            'hepta/hia_module_interface.py',
            'hepta/hia_module_source_map.py', 'hepta/hia_source_map.py', 'hepta/hia_diagnostics.py',
            'hepta/hia_json_source_positions.py', 'hepta/hia_json_source_positions_native.py',
            'docs/HIA_AGENT_TYPED_WORKSPACE_ELF_V1.md',
        ]
        with tarfile.open(sdist, 'r:gz') as archive:
            prefix, = {member.name.split('/', 1)[0] for member in archive.getmembers()}
            for name in required:
                member = archive.extractfile(prefix + '/' + name)
                self.assertIsNotNone(member, name)
                with member:
                    self.assertEqual(member.read(), (ROOT / name).read_bytes(), name)
        result = command([sys.executable, '-B', '-m', 'pip', 'wheel', '--no-cache-dir', '--no-deps',
                          '--no-index', '--no-build-isolation', '--wheel-dir', str(wheels), str(sdist)],
                         'wheel')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        wheel, = wheels.glob('*.whl')
        result = command([sys.executable, '-B', '-m', 'pip', 'install', '--no-cache-dir', '--no-deps',
                          '--no-index', '--target', str(installed), str(wheel)], 'install')
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        modules = {}
        for name in ('hia_agent_contract', 'hia_agent_worker', 'hia_native_helpers',
                     'hia_typed_workspace_agent', 'hia_typed_workspace_producer',
                     'hia_scalar_modules', 'hia_module_interface', 'hia_scalar_module_object_native',
                     'hia_core_module_graph_image', 'hia_producer_scope_state',
                     'hia_module_source_map', 'hia_source_map', 'hia_diagnostics',
                     'hia_json_source_positions', 'hia_json_source_positions_native'):
            raw = (ROOT / 'hepta' / (name + '.py')).read_bytes()
            modules['hepta.' + name] = {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
        expected = case / 'installed-inputs.json'
        record(expected, {'modules': modules})
        retain(case / 'installed-worker-child.py', INSTALLED_WORKER_CHILD.encode())
        outside = case / 'outside-checkout'
        outside.mkdir(mode=0o700)
        state = outside / 'worker-state'
        selected_flags = []
        values = (PROFILE, *(value for role in ROLES for value in self.manifests[role]))
        for field, value in zip(FIELDS, values, strict=True):
            selected_flags.extend(['--' + field.replace('_', '-'), value])
        sequence = 0
        counters = []
        def run_worker(argv, stdin=None):
            nonlocal sequence
            sequence += 1
            name = 'worker-%03d' % sequence
            count_path = case / (name + '.counts.json')
            result = command([sys.executable, '-I', '-B', '-c', INSTALLED_WORKER_CHILD,
                              str(installed), str(count_path), str(expected), *argv],
                             name, timeout=20, cwd=outside, input_bytes=stdin)
            counts = json.loads(count_path.read_bytes())
            self.assertEqual(counts['worker_returncode'], result.returncode)
            self.assertIsNone(counts['exception'])
            self.assertFalse(counts['tools_or_tests_imported'])
            self.assertFalse(counts['runtime_stdio_ssh_exercised'])
            self.assertEqual(set(counts['locations']), set(modules))
            if argv and '--typed-scalar-workspace-profile' in argv:
                self.assertEqual(counts['mapped_owner_identities'], self.identities)
            else:
                self.assertEqual(counts['mapped_owner_identities'], [])
            counters.append({'sequence': sequence, 'counter_file': str(count_path),
                             'typed_native_entries': counts['typed_native_entries']})
            return result, counts['typed_native_entries']

        default_query, counts = run_worker(['--installation-manifest'])
        self.assertEqual((default_query.returncode, default_query.stderr), (0, b''))
        self.assertEqual(counts, {'graph': 0, 'module_object': 0, 'linker': 0})
        default_installation = json.loads(default_query.stdout)
        selected_query, counts = run_worker([*selected_flags, '--installation-manifest'])
        self.assertEqual((selected_query.returncode, selected_query.stderr), (0, b''))
        self.assertEqual(counts, {'graph': 0, 'module_object': 0, 'linker': 0})
        installation = json.loads(selected_query.stdout)
        with self.selected_scope() as (_producer, _composition, actual_counts):
            self.assertEqual(installation, contract.installation_manifest())
            self.assertEqual(actual_counts, {'graph': 0, 'module_object': 0, 'linker': 0})
        self.assertEqual(installation['worker_sha256'], default_installation['worker_sha256'])
        self.assertEqual(installation['catalog_sha256'], default_installation['catalog_sha256'])
        self.assertNotEqual(installation['backend_sha256'], default_installation['backend_sha256'])
        self.assertFalse(state.exists(), 'installation query must not create request state')
        pins = []
        for name in ('worker', 'backend', 'catalog'):
            pins.extend(['--expected-' + name + '-sha256', installation[name + '_sha256']])
        operator_binding = {
            'schema': 'hepta.audit.typed-workspace-one-request-profile.v1',
            'fields': dict(zip(FIELDS, values, strict=True)), 'installation': installation,
            'state_root': str(state),
            'scope': 'explicit test operator identity; not a Rust-computed Runtime profile'}
        profile_sha = sha256(agent_wire(operator_binding)).hexdigest()
        record(case / 'worker-profile-binding.json',
               {'profile': operator_binding, 'profile_sha256': profile_sha})
        def envelope(tool, arguments):
            value = {'schema': 'hia-agent-worker-request-v1', 'tool': tool,
                     'arguments': arguments, 'profile_sha256': profile_sha,
                     'catalog_sha256': installation['catalog_sha256']}
            value['request_sha256'] = sha256(agent_wire(value)).hexdigest()
            return value

        probe = envelope('hia_describe', {'section': 'manifest'})
        wrong = [*pins]
        wrong[1] = '0' * 64 if installation['worker_sha256'] != '0' * 64 else '1' * 64
        denied, counts = run_worker([*selected_flags, *wrong, '--state-root', str(state),
                                     '--request-json-stdin'], agent_wire(probe) + b'\n')
        self.assertEqual((denied.returncode, denied.stdout), (2, b''))
        self.assertIn(b'administrator source pin differs before execution', denied.stderr)
        self.assertEqual(counts, {'graph': 0, 'module_object': 0, 'linker': 0})
        self.assertFalse(state.exists(), 'wrong installation pin entered the service')
        def invoke(tool, arguments):
            request = envelope(tool, arguments)
            request_raw = agent_wire(request) + b'\n'
            retain(case / ('request-%03d.stdin' % (sequence + 1)), request_raw)
            result, counts = run_worker(
                [*selected_flags, *pins, '--state-root', str(state), '--request-json-stdin'],
                request_raw)
            self.assertEqual((result.returncode, result.stderr), (0, b''), result.stdout)
            report = json.loads(result.stdout)
            self.assertEqual(result.stdout, agent_wire(report) + b'\n')
            self.assertEqual(report['schema'], 'hia-agent-worker-report-v1')
            self.assertTrue(report['complete'])
            for field in ('tool', 'request_sha256', 'profile_sha256', 'catalog_sha256'):
                self.assertEqual(report[field], request[field])
            for field in ('worker_sha256', 'backend_sha256', 'catalog_sha256'):
                self.assertEqual(report[field], installation[field])
            self.assertNotIn('native_helpers_sha256', report)
            return report['response'], counts

        client = PublicAgentClient(self, invoke, case / 'public-readback', installation)
        flow = client.success('installed')
        self.assertEqual(flow['typed_native_entries'], {'graph': 5, 'module_object': 2, 'linker': 1})
        module_client = PublicAgentClient(self, invoke, case / 'public-module-readback', installation)
        module_flow = module_client.module_success('installed')
        module_refusals = module_client.module_refusal_mapping('installed')
        declared_module_client = PublicAgentClient(self, invoke, case / 'module-public-readback', installation)
        declared_module_flow = declared_module_client.success('installed-module', input_format='module-workspace-json.v1')
        self.assertEqual(declared_module_flow['typed_native_entries'],
                         {'graph': 5, 'module_object': 2, 'linker': 1})
        final_query, counts = run_worker([*selected_flags, '--installation-manifest'])
        self.assertEqual((final_query.returncode, final_query.stderr), (0, b''))
        self.assertEqual(json.loads(final_query.stdout), installation)
        self.assertEqual(counts, {'graph': 0, 'module_object': 0, 'linker': 0})
        record(case / 'installed-one-request-summary.json', {
            'schema': 'hepta.audit.typed-workspace-installed-one-request.v1',
            'explicit_module_interface_flow': module_flow,
            'original_module_source_refusals': module_refusals,
            'status': 'PASS', 'installation': installation,
            'default_installation': default_installation,
            'profile_sha256': profile_sha, 'profile_scope': operator_binding['scope'],
            'sdist': {'bytes': sdist.stat().st_size, 'sha256': sha256(sdist.read_bytes()).hexdigest()},
            'wheel': {'bytes': wheel.stat().st_size, 'sha256': sha256(wheel.read_bytes()).hexdigest()},
            'module_identities': modules, 'worker_calls': sequence, 'calls': counters,
            'actual_one_request_worker_exercised': True, 'fresh_process_per_request': True,
            'runtime_stdio_ssh_exercised': False, 'default_profile_changed': False,
            'target_executed': False, 'independent_machine_proof_executed': False,
            'preserved_public_flow': flow, 'declared_module_public_flow': declared_module_flow})
