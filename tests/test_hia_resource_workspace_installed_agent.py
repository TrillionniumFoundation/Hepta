"""Resource workspace Agent routes: four owners, complete original files, no target execution.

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
import unittest
from unittest.mock import patch

from hepta import hia_agent_contract as contract
from hepta import hia_agent_worker as worker
from hepta import hia_native_helpers as helpers
from hepta import hia_resource_workspace_agent as bridge
from hepta import hia_resource_workspace_producer as producer_module
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, wire as agent_wire
from hepta.hia_scalar_module_object_native import ModuleImageSelection
from hepta.hia_resource_module_native import ResourceModuleImageSelection, packet_assembly, unpack_linked
from tests.test_hia_typed_workspace_installed_pipeline import no_target_processes

ROOT = Path(__file__).resolve().parents[1]
PROFILE = 'hepta.hia.agent.resource-workspace-elf.v1'
COLD = 'HEPTA_HIA_RESOURCE_WORKSPACE_AGENT_COLD_REPORT'
EVIDENCE = 'HEPTA_HIA_RESOURCE_WORKSPACE_AGENT_FIXTURE_EVIDENCE'
ROLES = ('graph', 'object', 'linker', 'frontend')
COUNTERS = ('graph', 'module_frontend', 'module_object', 'resource_linker')
COUNTER_BY_ROLE = {'graph': 'graph', 'object': 'module_object',
                   'linker': 'resource_linker', 'frontend': 'module_frontend'}
FIELDS = (
    'resource_workspace_profile',
    'resource_workspace_graph_manifest',
    'resource_workspace_graph_manifest_sha256',
    'resource_workspace_object_manifest',
    'resource_workspace_object_manifest_sha256',
    'resource_workspace_linker_manifest',
    'resource_workspace_linker_manifest_sha256',
    'resource_workspace_frontend_manifest',
    'resource_workspace_frontend_manifest_sha256',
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

    def call(self, tool, args, *, entries=(0, 0, 0, 0), status='completed'):
        result, counts = self.invoke(tool, args)
        actual = tuple(counts[name] for name in COUNTERS)
        self.case.assertEqual(actual, entries, (tool, args, result, counts))
        self.case.assertEqual(result['status'], status, (tool, result))
        contract.validate(result, self.tools[tool]['outputSchema'])
        row = {'tool': tool, 'arguments': args, 'response': result,
               'resource_native_entries': dict(counts), 'expected_entries': list(entries)}
        self.trace.append(row)
        record(self.output / ('request-%03d.json' % len(self.trace)), row)
        return result

    def completed(self, tool, args, *, entries=(0, 0, 0, 0)):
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
        self.case.assertEqual(self.backend['output_kinds'], ['executable'])
        self.case.assertEqual(self.backend['codegen_kinds'], ['canonical'])
        for field in ('evaluate_supported', 'adopt_supported', 'rollback_supported',
                      'slot_invocation_supported', 'selection_implies_native_entry',
                      'whole_worker_self_hosted', 'whole_native_delivery_qualified',
                      'universal_backend_refinement_proved'):
            self.case.assertFalse(self.backend[field], field)
        guide = self.read(self.manifest['resources']['resource_workspace_elf_guide'], 'resource-guide')
        self.case.assertIn(b'core-workspace-json.v1', guide)
        raw_catalog = self.read(self.manifest['resources']['tool_catalog'], 'catalog')
        self.case.assertEqual(sha256(raw_catalog).hexdigest(), self.catalog_sha256)
        self.case.assertEqual(len(json.loads(raw_catalog)['tools']), 11)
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
        self.case.assertEqual(original['resource_workspace_profile'], PROFILE)
        self.case.assertEqual(original['resource_workspace_entry'], 'entry')
        self.case.assertTrue(original['compile_only'])
        self.case.assertFalse(original['execution_workload'])
        self.case.assertIsNone(original['baseline_program'])
        self.case.assertEqual(original['foreign_buffer_exports'], [])
        self.case.assertFalse(result['context_is_execution_authority'])
        policy = self.read_json(original['budget']['cost_policy'], prefix + '-cost-policy')
        self.case.assertFalse(policy['external_costs_complete'])
        self.case.assertTrue(all(value is None for value in policy['external_costs'].values()))
        return context

    def candidate(self, prefix, context, workspace):
        original = self.retain_json(prefix + '-workspace', workspace)
        args = {'catalog_sha256': self.catalog_sha256, 'request_key': prefix + '-candidate',
                'context': context, 'change': {'kind': 'import',
                    'format': 'core-workspace-json.v1', 'source': original}}
        response = self.call('hia_candidate', args, entries=(1, 0, 0, 0))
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
        self.case.assertFalse(diagnostic['frontend_object_or_linker_called'])
        binding = self.read_json(diagnostic['resource_workspace_binding'], prefix + '-workspace-binding')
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
        response = self.call('hia_verify', args, entries=(1, 0, 0, 0))
        result = response['result']
        self.case.assertEqual(result['resource_workspace_profile'], PROFILE)
        self.case.assertEqual(result['target_triple'], 'x86_64-unknown-linux-gnu')
        self.case.assertEqual(result['object_format'], 'elf')
        self.case.assertNotIn('hosted_scalar_object_proof_profile', result)
        self.case.assertEqual(len(result['checks']), 1)
        check, = result['checks']
        self.case.assertEqual((check['claim'], check['status'], check['checker']['method']),
                              ('core_admission', 'proved', 'core_admission'))
        self.case.assertEqual(check['subject']['kind'], 'core')
        evidence = self.read_json(check['evidence_artifact'], prefix + '-verification-evidence')
        admission = evidence['resource_workspace_admission']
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
        # graph admission. It does not mint a new proof or call any of the three byte owners.
        replay = self.call('hia_verify', args, entries=(1, 0, 0, 0))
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

    def success(self, prefix):
        self.discover()
        context = self.context(prefix)
        workspace = self.examples['workspace']
        candidate, original, canonical, binding = self.candidate(prefix, context, workspace)
        verification = self.verify(prefix, context, candidate, binding)
        args = self.emit_arguments(prefix, context, candidate, verification)
        # One fresh graph for the consumed Core receipt, plus the builder's graph.
        response = self.call('hia_emit', args, entries=(2, 2, 2, 1))
        result = response['result']
        self.case.assertEqual(result['codegen_backend'], 'hia-native-resource-modules')
        self.case.assertEqual(result['resource_workspace_profile'], PROFILE)
        self.case.assertEqual(result['target_triple'], 'x86_64-unknown-linux-gnu')
        self.case.assertEqual(result['object_format'], 'elf')
        self.case.assertTrue(result['linker_used'])
        for field in ('llvm_codegen_used', 'external_assembler_used',
                      'native_execution_observed', 'adopted'):
            self.case.assertFalse(result[field], field)
        receipt = self.read_json(result['build_receipt'], prefix + '-build')
        self.case.assertEqual(receipt['schema'], 'hepta.hia.agent.build.resource-workspace-elf.v1')
        self.case.assertEqual(receipt['verification_receipts'], [verification])
        self.case.assertFalse(receipt['machine_refinement_proved'])
        manifest = self.read_json(receipt['raw_build_files'], prefix + '-raw-build-files')
        self.case.assertEqual(manifest['installation'], self.installation)
        expected_names = {'workspace.json', 'linked-core.json', 'build.json', 'linked.elf',
                          'linked.resource.bin', 'entry-abi.bin'}
        expected_names.update('module-%d.%s' % (index, suffix)
                              for index in range(2)
                              for suffix in ('hepta', 'packet.bin', 'packet.json', 'o'))
        self.case.assertEqual(set(manifest['files']), expected_names)
        payload = {}
        for name, row in manifest['files'].items():
            self.case.assertEqual(Path(name).name, name)
            raw = self.read(row['artifact'], prefix + '-raw-' + name.replace('.', '-'))
            self.case.assertEqual(row['byte_length'], str(len(raw)))
            self.case.assertEqual(row['sha256'], sha256(raw).hexdigest())
            payload[name] = raw
        self.case.assertEqual(payload['workspace.json'], wire(workspace))
        self.case.assertEqual(payload['linked-core.json'], canonical)
        native = self.read(result['native_artifact'], prefix + '-ELF')
        self.case.assertEqual(native, payload['linked.elf'])
        self.case.assertEqual(native[:4], b'\x7fELF')
        actual_build = json.loads(payload['build.json'])
        self.case.assertEqual(receipt['producer_receipt'], actual_build)
        self.case.assertEqual(receipt['producer_receipt_artifact'],
                              manifest['files']['build.json']['artifact'])
        self.case.assertEqual(actual_build['workspace_sha256'], original['sha256'])
        self.case.assertEqual(actual_build['core_sha256'], candidate['sha256'])
        self.case.assertEqual(actual_build['executable_sha256'], sha256(native).hexdigest())
        self.case.assertEqual(actual_build['native_entries'],
                              {'graph': 1, 'module_frontend': 2, 'module_object': 2, 'resource_linker': 1})
        self.case.assertEqual(actual_build['installed_binding'], binding['installed_binding'])
        self.case.assertEqual(actual_build['native_images'], self.backend['native_images'])
        self.case.assertEqual(actual_build['status'], 'NATIVE_RESOURCE_MODULES_LINKED_UNEXECUTED')
        for row in actual_build['modules']:
            raw = payload[row['object_path']]
            self.case.assertEqual((row['object_bytes'], row['object_sha256']),
                                  (len(raw), sha256(raw).hexdigest()))
        for field in ('target_executed', 'all_input_refinement_proved',
                      'resource_pointer_ownership_established', 'memory_authority_established_by_build',
                      'general_Core_or_selfhost_compiler_closed',
                      'host_assembly_or_packet_rendering', 'host_instruction_or_relocation_emission',
                      'default_MCP_or_compiler_activated'):
            self.case.assertFalse(actual_build[field], field)
        self.case.assertEqual(actual_build['memory_authority_requested'], 'owned-disjoint-resource-slots.v1')
        self.case.assertEqual(actual_build['entry_abi']['parameters'], ['readbuf', 'mutbuf'])
        self.case.assertFalse(actual_build['entry_abi']['pointer_ownership_established'])
        for row in actual_build['modules']:
            module_prefix = 'module-' + str(row['module_index'])
            self.case.assertEqual(packet_assembly(payload[module_prefix + '.packet.bin']),
                                  payload[module_prefix + '.hepta'])
            observed_input = row['native_module_frontend_input']
            self.case.assertEqual(observed_input['path'], module_prefix + '.packet.json')
            self.case.assertEqual(observed_input['sha256'],
                                  sha256(payload[module_prefix + '.packet.json']).hexdigest())
        image, descriptor, abi = unpack_linked(
            payload['linked.resource.bin'],
            tuple(payload['module-%d.o' % index] for index in range(2)),
            actual_build['entry_symbol'].encode('ascii'), ('readbuf', 'mutbuf'), 14)
        self.case.assertEqual(image, payload['linked.elf'])
        self.case.assertEqual(descriptor, payload['entry-abi.bin'])
        self.case.assertEqual(abi, actual_build['entry_abi'])
        replay = self.call('hia_emit', args)
        self.case.assertEqual(replay, response)
        self.case.assertEqual(self.read_json(result['build_receipt'],
                                             prefix + '-build-replay'), receipt)
        report = {'schema': 'hepta.audit.resource-workspace-agent-public-flow.v1',
                  'status': 'PASS', 'installation': self.installation,
                  'context': context, 'candidate': candidate,
                  'verification_receipt': verification, 'build_receipt': result['build_receipt'],
                  'workspace_sha256': original['sha256'], 'canonical_sha256': candidate['sha256'],
                  'executable_sha256': sha256(native).hexdigest(),
                  'request_count': len(self.trace),
                  'resource_native_entries': {name: sum(row['resource_native_entries'][name]
                                              for row in self.trace)
                                           for name in COUNTERS},
                  'emit_entries_including_receipt_consumption': [2, 2, 2, 1],
                  'builder_receipt_entries': [1, 2, 2, 1],
                  'verification_replay_entries': [1, 0, 0, 0],
                  'emit_replay_entries': [0, 0, 0, 0],
                  'target_executed': False, 'independent_machine_proof_executed': False,
                  'runtime_stdio_ssh_exercised': False,
                  'counter_scope': 'four resource graph/frontend/object/linker ctypes entries only'}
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
from hepta import hia_agent_service as service_module
from hepta import hia_native_helpers as helpers
from hepta import hia_resource_workspace_agent as bridge
from hepta import hia_resource_workspace_producer as producer
from hepta import hia_resource_modules as modules
from hepta import hia_scalar_module_object_native as graph_images
from hepta import hia_resource_module_native as images
from hepta import hia_borrowed_modules as borrowed
from hepta import hia_core_module_graph_image as graph_image
from hepta import hia_producer_scope_state as scope_state
loaded=(contract,worker,service_module,helpers,bridge,producer,modules,
        graph_images,images,borrowed,graph_image,scope_state)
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
counts={'graph':0,'module_frontend':0,'module_object':0,'resource_linker':0}
role_keys={'graph':'graph','resource-object':'module_object',
           'resource-linker':'resource_linker','resource-module-frontend':'module_frontend'}
mapped=[]
wrapped={}
original_graph_init=graph_images.ModuleImageSelection.__init__
original_resource_init=images.ResourceModuleImageSelection.__init__
def remember(selected):
    identity=dict(selected.identity)
    role=identity['role']
    assert role in role_keys,role
    native=selected.native
    token=id(native)
    if token not in wrapped:
        original=native._entry
        assert isinstance(original,ctypes._CFuncPtr)
        def counted(*values,_original=original,_key=role_keys[role]):
            counts[_key]+=1
            return _original(*values)
        wrapped[token]=(native,original)
        native._entry=counted
    if identity not in mapped:
        mapped.append(identity)
def tracked_graph(self,*args,**kwargs):
    original_graph_init(self,*args,**kwargs)
    remember(self)
def tracked_resource(self,*args,**kwargs):
    original_resource_init(self,*args,**kwargs)
    remember(self)
def forbidden(*args,**kwargs):
    raise AssertionError('compile-only installed worker attempted target/process execution')
code=None
error=None
try:
    with ExitStack() as stack:
        stack.enter_context(patch.object(graph_images.ModuleImageSelection,'__init__',tracked_graph))
        stack.enter_context(patch.object(images.ResourceModuleImageSelection,'__init__',tracked_resource))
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
    report={'schema':'hepta.audit.resource-installed-one-request-entry-counts.v1',
            'worker_returncode':code,'exception':error,'resource_native_entries':counts,
            'mapped_owner_identities':mapped,'locations':locations,
            'tools_or_tests_imported':any(n=='tools' or n.startswith('tools.')
                or n=='tests' or n.startswith('tests.') for n in sys.modules),
            'counter_scope':'four actual ctypes entries only; no success result substituted',
            'runtime_stdio_ssh_exercised':False,'target_execution_requested':False}
    with counter_path.open('x') as stream:
        stream.write(json.dumps(report,sort_keys=True,indent=2,allow_nan=False)+'\n')
raise SystemExit(code)
'''


class ResourceWorkspaceAgentNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cold_name, evidence_name = os.environ.get(COLD), os.environ.get(EVIDENCE)
        if not cold_name or not evidence_name:
            raise RuntimeError('ordinary resource routes require this source cold and fresh evidence')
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
                                ('object', 'resource-module-object'),
                                ('linker', 'resource-module-linker'),
                                ('frontend', 'resource-module-frontend')):
            manifest = build(cls.folder / ('build-' + role), cls.compiler, cls.cold,
                             candidate=candidate)
            cls.manifests[role] = (manifest.as_posix(), sha256(manifest.read_bytes()).hexdigest())
        cls.options = {role + suffix: cls.manifests[role][index]
                       for role in ROLES
                       for index, suffix in enumerate(('_manifest', '_manifest_sha256'))}
        cls.selection = (PROFILE, *(value for role in ROLES for value in cls.manifests[role]))
        cls.selected = {'graph': ModuleImageSelection('graph', *cls.manifests['graph'])}
        for role, selected_role in (('object', 'resource-object'), ('linker', 'resource-linker'),
                                    ('frontend', 'resource-module-frontend')):
            cls.selected[role] = ResourceModuleImageSelection(selected_role, *cls.manifests[role])
        cls.identities = [dict(cls.selected[role].identity) for role in ROLES]
        cls.compiler_sha256 = sha256(cls.compiler.read_bytes()).hexdigest()
        if {item['compiler_sha256'] for item in cls.identities} != {cls.compiler_sha256}:
            raise AssertionError('ordinary Agent four owners did not use the same fresh compiler')
        record(cls.folder / 'selection.json', {
            'schema': 'hepta.audit.resource-workspace-agent-selection.v1',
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
        counts = {'graph': 0, 'module_frontend': 0, 'module_object': 0, 'resource_linker': 0}
        with helpers.native_helpers_scope(resource_workspace_owner=self.selection), \
                producer_module.resource_workspace_producer_scope(PROFILE, **self.options) as producer, \
                ExitStack() as stack:
            composition = helpers.require_resource_workspace_composition(self.selection)
            self.assertIs(producer.composition, composition)
            self.assertEqual([dict(item.identity) for item in composition.selections], self.identities)
            for role, selected in zip(ROLES, composition.selections, strict=True):
                original = selected.native._entry
                self.assertIsInstance(original, ctypes._CFuncPtr)
                def counted(*args, _original=original, _role=COUNTER_BY_ROLE[role]):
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
                self.assertEqual(counts, {'graph': 0, 'module_frontend': 0, 'module_object': 0, 'resource_linker': 0})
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
            self.assertEqual(report['resource_native_entries'],
                             {'graph': 5, 'module_frontend': 2, 'module_object': 2, 'resource_linker': 1})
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
            self.assertFalse(any(service.store.root.glob('resource-workspace-build-*')),
                             'successful raw retention should remove only its own temporary payload')

    def test_service_rejects_foreign_receipts_execution_and_partial_publication(self):
        with self.service_client('service-refusals') as (service, client, counts):
            client.discover()
            context = client.context('refusal')
            workspace = client.examples['workspace']
            candidate, _original, _canonical, binding = client.candidate('one', context, workspace)
            receipt = client.verify('one', context, candidate, binding)
            changed = json.loads(wire(workspace))
            changed['modules'][1]['core']['functions'][0]['blocks'][0]['ops'][-1]['attrs']['value'] = 2
            other, _raw, _core, _binding = client.candidate('other', context, changed)
            foreign = client.call('hia_emit',
                client.emit_arguments('foreign', context, other, receipt), status='rejected')
            self.assertEqual(foreign['error']['code'], 'E_HIA_RECEIPT_BINDING')
            self.assertNotIn('result', foreign)
            unsupported = client.call('hia_verify', {
                'catalog_sha256': client.catalog_sha256, 'request_key': 'no-resource-old-proof',
                'context': context, 'candidate': candidate, 'base_program': other,
                'validation_profile': client.profiles['validation'], 'subject': {'kind': 'core'},
                'claims': ['behavior_equivalence']}, status='rejected')
            self.assertEqual(unsupported['error']['code'], 'E_HIA_RESOURCE_WORKSPACE_PROFILE')
            refused = (
                ('hia_evaluate', {'baseline_artifact': candidate, 'candidate_artifact': other,
                    'build_receipt': receipt, 'verification_receipts': [receipt]}),
                ('hia_adopt', {'target_slot': 'unused', 'expected_current': {
                    'generation': '0', 'epoch': '0'}, 'candidate_artifact': candidate,
                    'evaluation_receipt': receipt, 'verification_receipts': [receipt]}),
                ('hia_rollback', {'target_slot': 'unused', 'expected_current': {
                    'generation': '0', 'epoch': '0'}, 'retained_generation': '0',
                    'reason': 'resource ELF must remain unexecuted'}),
            )
            for name, fields in refused:
                result = client.call(name, {'catalog_sha256': client.catalog_sha256,
                    'request_key': 'deny-' + name, 'context': context, **fields}, status='rejected')
                self.assertEqual(result['error']['code'], 'E_HIA_RESOURCE_WORKSPACE_PROFILE')
            before = dict(counts)
            for function, args in ((service.acquire_slot, ('unused',)),
                                   (service.invoke_lease, ({}, 'entry', [])),
                                   (service.release_slot, ({},))):
                with self.assertRaises(AgentRejected) as denied:
                    function(*args)
                self.assertEqual(denied.exception.code, 'E_HIA_RESOURCE_WORKSPACE_PROFILE')
            self.assertEqual(counts, before)
            emission = client.emit_arguments('late-failure', context, candidate, receipt)
            # Failure-only injection after the real builder/byte owners. No
            # successful native call or output is supplied by this test double.
            with patch.object(bridge, 'read_build',
                              side_effect=ValueError('injected final retained-read refusal')) as late:
                failed = client.call('hia_emit', emission, entries=(2, 2, 2, 1), status='rejected')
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
                'schema': 'hepta.audit.resource-workspace-agent-refusals.v1', 'status': 'PASS',
                'foreign_receipt_byte_entries': 0, 'old_proof_profile_enabled': False,
                'execution_routes_rejected': [name for name, _ in refused],
                'partial_publication_preserved': True, 'approved_build_returned': False,
                'failed_replay_resource_entries': [0, 0, 0, 0],
                'failure_only_injection': 'final bridge.read_build after actual four-owner build',
                'target_executed': False, 'runtime_stdio_ssh_exercised': False})


    def test_real_installed_one_request_worker_binds_four_owners_and_original_replays(self):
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
            'hepta/hia_agent_contract.py', 'hepta/hia_resource_workspace_agent.py',
            'hepta/hia_resource_workspace_producer.py', 'hepta/hia_producer_scope_state.py',
            'hepta/hia_core_module_graph_image.py', 'hepta/hia_resource_modules.py',
            'hepta/hia_resource_module_native.py', 'hepta/hia_borrowed_modules.py',
            'docs/HIA_AGENT_RESOURCE_WORKSPACE_ELF_V1.md',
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
        for name in ('hia_agent_contract', 'hia_agent_worker', 'hia_agent_service', 'hia_native_helpers',
                     'hia_resource_workspace_agent', 'hia_resource_workspace_producer',
                     'hia_resource_modules', 'hia_scalar_module_object_native', 'hia_resource_module_native',
                     'hia_borrowed_modules',
                     'hia_core_module_graph_image', 'hia_producer_scope_state'):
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
            if argv and '--resource-workspace-profile' in argv:
                self.assertEqual(counts['mapped_owner_identities'], self.identities)
            else:
                self.assertEqual(counts['mapped_owner_identities'], [])
            counters.append({'sequence': sequence, 'counter_file': str(count_path),
                             'resource_native_entries': counts['resource_native_entries']})
            return result, counts['resource_native_entries']

        default_query, counts = run_worker(['--installation-manifest'])
        self.assertEqual((default_query.returncode, default_query.stderr), (0, b''))
        self.assertEqual(counts, {'graph': 0, 'module_frontend': 0, 'module_object': 0, 'resource_linker': 0})
        default_installation = json.loads(default_query.stdout)
        selected_query, counts = run_worker([*selected_flags, '--installation-manifest'])
        self.assertEqual((selected_query.returncode, selected_query.stderr), (0, b''))
        self.assertEqual(counts, {'graph': 0, 'module_frontend': 0, 'module_object': 0, 'resource_linker': 0})
        installation = json.loads(selected_query.stdout)
        with self.selected_scope() as (_producer, _composition, actual_counts):
            self.assertEqual(installation, contract.installation_manifest())
            self.assertEqual(actual_counts, {'graph': 0, 'module_frontend': 0, 'module_object': 0, 'resource_linker': 0})
        self.assertEqual(installation['worker_sha256'], default_installation['worker_sha256'])
        self.assertEqual(installation['catalog_sha256'], default_installation['catalog_sha256'])
        self.assertNotEqual(installation['backend_sha256'], default_installation['backend_sha256'])
        self.assertFalse(state.exists(), 'installation query must not create request state')
        pins = []
        for name in ('worker', 'backend', 'catalog'):
            pins.extend(['--expected-' + name + '-sha256', installation[name + '_sha256']])
        operator_binding = {
            'schema': 'hepta.audit.resource-workspace-one-request-profile.v1',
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
        self.assertEqual(counts, {'graph': 0, 'module_frontend': 0, 'module_object': 0, 'resource_linker': 0})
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
        self.assertEqual(flow['resource_native_entries'], {'graph': 5, 'module_frontend': 2, 'module_object': 2, 'resource_linker': 1})
        final_query, counts = run_worker([*selected_flags, '--installation-manifest'])
        self.assertEqual((final_query.returncode, final_query.stderr), (0, b''))
        self.assertEqual(json.loads(final_query.stdout), installation)
        self.assertEqual(counts, {'graph': 0, 'module_frontend': 0, 'module_object': 0, 'resource_linker': 0})
        record(case / 'installed-one-request-summary.json', {
            'schema': 'hepta.audit.resource-workspace-installed-one-request.v1',
            'status': 'PASS', 'installation': installation,
            'default_installation': default_installation,
            'profile_sha256': profile_sha, 'profile_scope': operator_binding['scope'],
            'sdist': {'bytes': sdist.stat().st_size, 'sha256': sha256(sdist.read_bytes()).hexdigest()},
            'wheel': {'bytes': wheel.stat().st_size, 'sha256': sha256(wheel.read_bytes()).hexdigest()},
            'module_identities': modules, 'worker_calls': sequence, 'calls': counters,
            'actual_one_request_worker_exercised': True, 'fresh_process_per_request': True,
            'runtime_stdio_ssh_exercised': False, 'default_profile_changed': False,
            'target_executed': False, 'independent_machine_proof_executed': False,
            'preserved_public_flow': flow})
