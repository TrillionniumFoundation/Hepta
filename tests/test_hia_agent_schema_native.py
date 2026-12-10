"""Check native Agent schemas and discovery against the existing service behavior."""
from __future__ import annotations

import argparse
import ctypes
import json
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_contract import VERSION, catalog, validate
from hepta import hia_agent_describe_answer_native as describe_answer
from hepta import hia_agent_discovery_native as discovery
from hepta import hia_agent_inspection_native as inspection
from hepta.hia_agent_schema_native import SELECTOR, SOURCE, installed_agent_schema
from hepta import hia_agent_payload_schema_native as payloads
from hepta import hia_agent_plan_schema_native as plans
from hepta import hia_agent_response_schema_native as responses
from hepta import hia_agent_verify_response_schema_native as proofs
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected


PREVIOUS_CATALOG_SHA256 = 'faa057a2318d88a0b4cd296f3eaf315c3a1dbbfd98909dc63c8bfa78a8398e74'


class AgentSchemaSourceTests(unittest.TestCase):
    def test_generated_source_matches_catalog(self):
        from hepta.hia_agent_assembly import render_assembly
        from tools.generate_hia_agent_schema import document
        self.assertEqual(SOURCE.read_text(), render_assembly(document()))
        self.assertEqual(responses.SOURCE.read_text(), render_assembly(document(profile='response')))
        self.assertEqual(proofs.SOURCE.read_text(), render_assembly(document(profile='verify')))
        self.assertEqual(payloads.SOURCE.read_text(), render_assembly(document(profile='payload')))
        self.assertEqual(plans.SOURCE.read_text(), render_assembly(document(profile='plan')))
        from tools.generate_hia_sqlite_store import document as rollback_document
        self.assertEqual(SOURCE.with_name('sqlite_rollback_policy.hepta').read_text(),
                         render_assembly(rollback_document('policy')))


    def test_generated_discovery_matches_current_opcodes(self):
        from hepta.hia_agent_assembly import render_assembly
        from tools.generate_hia_agent_discovery import answer_source, document, source_program
        self.assertEqual(discovery.SOURCE.read_text(),
                         render_assembly(document(source_program(), 'agent_discovery')))
        self.assertEqual(describe_answer.SOURCE.read_text(),
                         render_assembly(document(answer_source(), 'agent_describe_answer')))


    def test_generated_inspection_matches_current_core_renderer(self):
        from hepta.hia_agent_assembly import render_assembly
        from tools.generate_hia_agent_inspection import document, source_program
        self.assertEqual(inspection.SOURCE.read_text(),
                         render_assembly(document(source_program(), 'agent_inspection')))


class AgentInspectionNativeTests(unittest.TestCase):
    manifest = None
    native_release = None
    test_root = None

    def setUp(self):
        if self.manifest is None:
            self.skipTest('provide the matching native Agent inspection image')

    def test_ordinary_lowering_reports_use_exact_native_text_digest_and_store_refs(self):
        from tools.hia_agent_native_qualification import (
            Session, ToolClient, add_program, branch_program, exhaustive_u8_workload,
        )

        with tempfile.TemporaryDirectory(dir=self.test_root) as temporary:
            service = HIAAgentService(Path(temporary) / 'state')
            try:
                session = Session(ToolClient(service.call, validate=False))
                session.freeze(exhaustive_u8_workload())
                store_json = service.store.json

                def forbid_host_projection(value, kind):
                    self.assertNotEqual(kind, 'inspection', 'hosted lowering serialization entered')
                    return store_json(value, kind)

                for source in (add_program(), branch_program()):
                    args = session.arguments(mutable=False, program=session.artifact(source), view='lowering')
                    reference = service.call('hia_inspect', args)
                    self.assertEqual(reference['status'], 'completed', reference)
                    with (patch.dict('os.environ', {inspection.SELECTOR: str(self.manifest)}),
                          patch.object(service.store, 'json', side_effect=forbid_host_projection)):
                        selected = service.call('hia_inspect', args)
                    self.assertEqual(selected, reference)
                    result = selected['result']['view_artifact']
                    receipt, _ = service.store.get_json(result, kind='inspection')
                    artifact, _ = service.store.get(receipt['object'], kind='lowering-object')
                    self.assertTrue(artifact.startswith(b'\x7fELF'))
            finally:
                service.close()

    def test_ordinary_summary_retains_exact_nominal_origin_without_hosted_renderer(self):
        from tools.hia_agent_native_qualification import (
            Session, ToolClient, add_program, exhaustive_u8_workload,
        )
        root = Path(__file__).resolve().parents[1]
        nominal = (root / 'examples/hia_program/generic_owned_enum.hepta').read_bytes()
        with tempfile.TemporaryDirectory(dir=self.test_root) as temporary:
            service = HIAAgentService(Path(temporary) / 'state')
            try:
                session = Session(ToolClient(service.call, validate=False))
                session.freeze(exhaustive_u8_workload())
                sources = (session.artifact(add_program()), service.store.put(nominal, 'input'))
                for source in sources:
                    args = session.arguments(mutable=False, program=source, view='summary')
                    reference = service.call('hia_inspect', args)
                    self.assertEqual(reference['status'], 'completed', reference)
                    with (patch.dict('os.environ', {inspection.SELECTOR: str(self.manifest)}),
                          patch('hepta.hia_program_tools.inspect_program',
                                side_effect=AssertionError('hosted summary entered'))):
                        self.assertEqual(service.call('hia_inspect', args), reference)
            finally:
                service.close()

    def test_ordinary_candidate_ingress_and_diagnostics_without_hosted_admission(self):
        if self.native_release is None:
            self.skipTest('provide the matching release for candidate import')
        from hashlib import sha256
        from hepta.hia_agent_assembly import render_assembly
        from hepta.hia_agent_candidate_native import NativeAgentCandidateImport, IMPORT_EXECUTABLES
        from hepta.hia_agent_store_native import capture_release_image
        from hepta import hia_program
        from hepta.hia_program import HIAProgramRejected, VerifiedProgram, native_verified_program_scope, verify_program
        from tools.hia_agent_native_qualification import (
            Session, ToolClient, add_program, exhaustive_u8_workload,
        )
        root = Path(__file__).resolve().parents[1]
        captures = []
        for name, limit in IMPORT_EXECUTABLES.values():
            pin = sha256((self.native_release / name).read_bytes()).hexdigest()
            captures.append(capture_release_image(self.native_release, name, limit, pin))
        importer = NativeAgentCandidateImport(*captures, str(self.manifest))
        nominal = (root / 'examples/hia_program/generic_owned_enum.hepta').read_text()
        primitive = {**add_program(), 'schema': 'hepta.hia.program.v6'}
        sources = ((primitive, 'core-json'), (render_assembly(primitive), 'hia-asm.v1'),
                   (nominal, 'core-json'), ('{"a":1,"a":2}', 'core-json'),
                   ('invalid assembly', 'hia-asm.v1'), ('', 'hia-asm.v1'),
                   ({**primitive, 'schema': 'not-admitted'}, 'core-json'),
                   ({key: value for key, value in primitive.items() if key != 'functions'}, 'core-json'))
        with tempfile.TemporaryDirectory(dir=self.test_root) as temporary:
            state = Path(temporary) / 'state'
            ordinary = HIAAgentService(state)
            try:
                session = Session(ToolClient(ordinary.call, validate=False))
                session.freeze(exhaustive_u8_workload())
                controls = []
                nominal_ref = session.artifact(nominal)
                nominal_program = verify_program(nominal)
                primitive_ref = session.artifact(primitive)
                lowering = session.arguments(mutable=False, program=primitive_ref, view='lowering')
                expected_lowering = ordinary.call('hia_inspect', lowering)
                self.assertEqual(expected_lowering['status'], 'completed', expected_lowering)
                for raw, source_format in sources:
                    source = session.artifact(raw)
                    args = session.arguments(change={'kind': 'import', 'format': source_format, 'source': source})
                    reply = ordinary.call('hia_candidate', args)
                    controls.append((args, reply))
            finally:
                ordinary.close()
            selected = HIAAgentService(state, native_candidate_import=importer)
            try:
                with patch.object(HIAAgentService, '_reference_import',
                                  side_effect=AssertionError('hosted retained Core entered')):
                    confirmed = selected._program(nominal_ref)
                    self.assertEqual(confirmed, nominal_program)
                    explanation = selected.call('hia_inspect', session.arguments(
                        mutable=False, program=nominal_ref, view='summary'))
                    self.assertEqual(explanation['status'], 'completed', explanation)

                reference = hia_program._verify_program_reference

                def forbid_host_consumer_recheck(program):
                    self.assertNotIsInstance(program, VerifiedProgram, 'hosted consumer Core recheck entered')
                    return reference(program)

                with patch.object(hia_program, '_verify_program_reference',
                                  side_effect=forbid_host_consumer_recheck):
                    self.assertEqual(selected.call('hia_inspect', lowering), expected_lowering)
                    with (patch.object(importer, 'retained_program', wraps=importer.retained_program) as owner,
                          native_verified_program_scope(importer.recheck_for_request())):
                        self.assertEqual(verify_program(nominal_program), nominal_program)
                        self.assertEqual(verify_program(nominal_program), nominal_program)
                        forged = VerifiedProgram(verify_program(primitive).canonical_bytes,
                                                 nominal_program.structured_bytes)
                        with self.assertRaisesRegex(HIAProgramRejected, 'structured input and executable core differ'):
                            verify_program(forged)
                        owner.assert_called_once_with(nominal_program.structured_bytes)
                for index, (args, expected) in enumerate(controls):
                    args = {**args, 'request_key': args['request_key'] + '/native'}
                    if index < 3:
                        self.assertEqual(expected['status'], 'completed', expected)
                        with patch.object(HIAAgentService, '_reference_import',
                                          side_effect=AssertionError('hosted import entered')):
                            result = selected.call('hia_candidate', args)
                        self.assertEqual(result['result'], expected['result'])
                    else:
                        self.assertEqual(expected['status'], 'rejected', expected)
                        if index == 3:
                            result = selected.call('hia_candidate', args)
                        else:
                            with patch.object(HIAAgentService, '_reference_import',
                                              side_effect=AssertionError('hosted refusal entered')):
                                result = selected.call('hia_candidate', args)
                        self.assertEqual(result['error'], expected['error'])
            finally:
                selected.close()

    def test_ordinary_function_and_block_artifact_bytes_without_host_projection(self):
        from hepta.hia_agent_store import wire
        from hepta.hia_program import VerifiedProgram, verify_program
        from tools.hia_agent_native_qualification import (
            Session, ToolClient, add_program, branch_program, exhaustive_u8_workload,
        )
        with tempfile.TemporaryDirectory(dir=self.test_root) as root:
            service = HIAAgentService(Path(root) / 'state')
            try:
                session = Session(ToolClient(service.call, validate=False))
                session.freeze(exhaustive_u8_workload())
                for source in (add_program(), branch_program()):
                    verified = verify_program(source)
                    issued = service.store.put(verified.canonical_bytes, 'core')
                    fn = source['functions'][0]
                    shared = session.arguments(mutable=False, program=issued)
                    cases = [
                        (dict(shared, view='function', selector={'function': fn['name']}), fn),
                        (dict(shared, view='function', selector={'function': fn['name'] + ' '}),
                         'function is not in this program'),
                        (dict(shared, view='block', selector={'block': 'entry'}),
                         'function view requires an exact function'),
                        (dict(shared, view='block', selector={'function': fn['name'], 'block': '否' * 128}),
                         'block is not in this function'),
                        (dict(shared, view='block', selector={'function': fn['name']}),
                         'block is not in this function'),
                    ]
                    cases.extend((dict(shared, view='block', selector={'function': fn['name'], 'block': b['id']}), b)
                                 for b in fn['blocks'])
                    expected = [service.call('hia_inspect', args) for args, _ in cases]
                    with (patch.dict('os.environ', {inspection.SELECTOR: str(self.manifest)}),
                          patch.object(VerifiedProgram, 'as_dict',
                                       side_effect=AssertionError('hosted projection entered'))):
                        for (args, body), reference in zip(cases, expected):
                            with self.subTest(args=args):
                                result = service.call('hia_inspect', args)
                                self.assertEqual(result, reference)
                                if type(body) is str:
                                    self.assertEqual(result['error']['message'], body)
                                else:
                                    raw, _ = service.store.get(result['result']['view_artifact'], kind='inspection')
                                    self.assertEqual(raw, wire(body))
            finally:
                service.close()


class AgentDiscoveryNativeTests(unittest.TestCase):
    manifest = None
    answer_manifest = None
    test_root = None

    def setUp(self):
        if self.manifest is None:
            self.skipTest('provide the matching native Agent discovery image')

    def test_profiles_initialize_and_reopen_without_hosted_discovery_documents(self):
        from hepta.hia_agent_store import wire
        from hepta.hia_schema import schema_registry

        expected_registry = wire(schema_registry())
        with tempfile.TemporaryDirectory(dir=self.test_root) as root:
            state = Path(root) / 'state'
            roots = (Path(root) / 'input', Path(root) / '制品')
            for path in roots:
                path.mkdir()

            def startup_documents(service):
                refs = (service.manifest, *service.profile_artifacts.values(), *service.resources.values())
                return {ref['id']: service.store.get(ref)[0] for ref in refs}

            original = HIAAgentService(state, artifact_roots=roots)
            try:
                expected_refs = (original.manifest, original.profiles, original.profile_artifacts, original.resources)
                expected_documents = startup_documents(original)
            finally:
                original.close()

            with (patch.dict('os.environ', {discovery.SELECTOR: str(self.manifest)}),
                  patch('hepta.hia_schema.schema_registry', side_effect=AssertionError('hosted registry used')),
                  patch('hepta.hia_opcodes.opcode_catalog', side_effect=AssertionError('hosted opcodes used')),
                  patch('hepta.hia_agent_service._profile_documents', side_effect=AssertionError('hosted profiles used')),
                  patch('hepta.hia_agent_service._manifest_document', side_effect=AssertionError('hosted manifest used')),
                  patch('hepta.hia_agent_service._verification_examples_document',
                        side_effect=AssertionError('hosted verification examples used')),
                  patch.object(HIAAgentService, '_reference_resource_documents',
                               side_effect=AssertionError('hosted discovery resources used')),
                  patch('hepta.hia_agent_macro_discovery.macro_policy_guidance',
                        side_effect=AssertionError('hosted macro guidance used'))):
                for _ in range(2):
                    service = HIAAgentService(state, artifact_roots=roots)
                    try:
                        self.assertEqual((service.manifest, service.profiles, service.profile_artifacts,
                                          service.resources), expected_refs)
                        self.assertEqual(startup_documents(service), expected_documents)
                        reply = service.call('hia_describe', {'section': 'language'})
                        self.assertEqual(reply['status'], 'completed', reply)
                        ref = reply['result']['resources'][0]
                        self.assertEqual(ref, service.resources['schema_registry'])
                        raw, _ = service.store.get(ref, kind='discovery')
                        self.assertEqual(raw, expected_registry)
                    finally:
                        service.close()

    def test_exact_issued_resources_and_canonical_catalog_for_all_versions(self):
        from hepta.hia_agent_store import wire
        from hepta.hia_opcodes import opcode_catalog
        sections = ('manifest', 'language', 'backend', 'examples', 'diagnostics', 'plans')
        with tempfile.TemporaryDirectory(dir=self.test_root) as root:
            service = HIAAgentService(Path(root) / 'state')
            try:
                backend = service.profiles['backend']['id']
                cases = [{'section': section, 'language_schema': version,
                          'backend_profile': backend, 'max_bytes': 512}
                         for version in discovery.VERSIONS for section in sections]
                cases.extend({'section': section} for section in sections)
                cases += [
                    {'section': 'language', 'language_schema': '否' * 128},
                    {'section': 'language', 'backend_profile': '不存在', 'language_schema': 'bad'},
                    {'section': 'language', 'backend_profile': 'bad',
                     'language_schema': 'bad', 'cursor': 'cursor'},
                ]
                reference = [service.call('hia_describe', case) for case in cases]
                catalogs = {version: wire(opcode_catalog(version)) for version in discovery.VERSIONS}
                selectors = {discovery.SELECTOR: str(self.manifest)}
                if self.answer_manifest is not None:
                    selectors[describe_answer.SELECTOR] = str(self.answer_manifest)
                with (patch.dict('os.environ', selectors),
                      patch.object(service, '_reference_describe', side_effect=AssertionError('host routing used')),
                      patch('hepta.hia_opcodes.opcode_catalog', side_effect=AssertionError('host catalog used'))):
                    for args, expected in zip(cases, reference):
                        with self.subTest(args=args):
                            result = service.call('hia_describe', args)
                            self.assertEqual(result, expected)
                            if args['section'] == 'language' and result['status'] == 'completed':
                                body = result['result']
                                raw, _ = service.store.get(body['resources'][-1], kind='profile')
                                self.assertEqual(raw, catalogs[body['language_catalogs'][0]['id']])
            finally:
                service.close()


class AgentSchemaNativeTests(unittest.TestCase):
    manifest = None
    payload_manifest = None
    plan_manifest = None
    response_manifest = None
    proof_manifest = None
    test_root = None

    def setUp(self):
        if self.manifest is None:
            self.skipTest('provide the matching native Agent input schema image')
        self.image = installed_agent_schema(str(self.manifest))


    def test_all_published_import_formats_are_admitted_natively(self):
        doc, pin = catalog()
        role, tool = next((role, tool) for role, tool in enumerate(doc['tools'], 1)
                          if tool['name'] == 'hia_candidate')
        formats = tool['inputSchema']['properties']['change']['oneOf'][0]['properties']['format']['enum']
        self.assertIn('typed-workspace-json.v6', formats)
        ref = {'id': 'fixture:source', 'sha256': 'a' * 64,
               'uri': 'hia://artifacts/fixture-source'}
        arguments = {'catalog_sha256': pin, 'request_key': 'fixture:request',
                     'context': {'id': 'fixture:context', 'sha256': 'b' * 64},
                     'change': {'kind': 'import', 'source': ref}}
        for format_name in formats:
            value = dict(arguments, change=dict(arguments['change'], format=format_name))
            validate(value, tool['inputSchema'])
            with self.subTest(format=format_name):
                self.assertTrue(self.image.accepts(value, role, pin))
        for format_name in ('typed-workspace-json.v5', 'typed-workspace-json.v7',
                            'typed-workspace-json.V6', 'typed-workspace-json.v6\n'):
            self.assertNotIn(format_name, formats)
            value = dict(arguments, change=dict(arguments['change'], format=format_name))
            with self.subTest(rejected_format=format_name):
                self.assertFalse(self.image.accepts(value, role, pin))
        self.assertFalse(self.image.accepts(arguments, role, pin))

    def test_all_five_schema_profiles_bind_only_the_current_catalog(self):
        if any(path is None for path in (self.payload_manifest, self.plan_manifest,
                                         self.response_manifest, self.proof_manifest)):
            self.skipTest('provide all five matching catalog schema images')
        doc, pin = catalog()
        self.assertNotEqual(pin, PREVIOUS_CATALOG_SHA256)
        roles = {tool['name']: role for role, tool in enumerate(doc['tools'], 1)}
        rejected = {'contract_version': VERSION, 'request_id': 'test',
                    'status': 'rejected', 'error': {
                        'code': 'E_HIA_PROOF_SCOPE', 'phase': 'verification',
                        'message': 'A declared proof obligation is missing',
                        'retry_action': 'correct_input', 'details_artifact': None}}
        layout = {'schema': 'hepta.hia.agent.block-layout.v1', 'core_sha256': 'a' * 64,
                  'block_order': {'choose': ['entry', 'yes', 'no']}}
        cases = (
            ('input', self.image, {'section': 'manifest'}, roles['hia_describe']),
            ('response', responses.installed_agent_response_schema(str(self.response_manifest)),
             rejected, roles['hia_describe']),
            ('verify', proofs.installed_agent_verify_response_schema(str(self.proof_manifest)),
             rejected, roles['hia_verify']),
            ('payload', payloads.installed_agent_payload_schema(str(self.payload_manifest)),
             HIAAgentService._examples()['workload'], payloads.WORKLOAD_ROLE),
            ('plan', plans.installed_agent_plan_schema(str(self.plan_manifest)),
             layout, plans.PLAN_ROLE),
        )
        for label, image, value, role in cases:
            with self.subTest(profile=label):
                self.assertTrue(image.accepts(value, role, pin))
                for stale in (PREVIOUS_CATALOG_SHA256, '0' * 64, 'f' * 64):
                    with self.subTest(rejected_catalog=stale):
                        with self.assertRaisesRegex(ValueError, 'authenticate'):
                            image.accepts(value, role, stale)
                self.assertTrue(image.accepts(value, role, pin))

    def test_every_tool_valid_and_mutated_arguments_match_reference(self):
        doc, pin = catalog()
        common = {'catalog_sha256': pin, 'request_key': 'fixture:request'}
        context = {'id': 'fixture:context', 'sha256': 'c' * 64}
        profile = {'id': 'fixture:profile', 'sha256': 'b' * 64}
        ref = {'id': 'fixture:artifact', 'sha256': 'a' * 64,
               'uri': 'hia://artifacts/fixture-artifact'}
        current = {'generation': '1', 'epoch': '2'}
        bound = {**common, 'context': context}
        tools = {
            'hia_describe': {'section': 'manifest'},
            'hia_artifact': {**common, 'artifact_profile': profile,
                             'source': {'kind': 'utf8', 'text': '葡萄'}},
            'hia_read': {'catalog_sha256': pin, 'artifact': ref, 'max_bytes': 512.0},
            'hia_context': {**common, 'compiler_profile': profile, 'target_profile': profile,
                             'baseline_program': None, 'workload': ref, 'objective': ref,
                             'budget': {'max_candidates': 8, 'max_model_tokens': -0.0,
                                        'max_total_wall_ms': 60000, 'max_native_wall_ms': 1000,
                                        'max_memory_bytes': '16777216', 'cost_policy': ref}},
            'hia_inspect': {'catalog_sha256': pin, 'context': context,
                             'program': ref, 'view': 'summary'},
            'hia_candidate': {**bound, 'change': {'kind': 'patch', 'base_program': ref,
                             'patch_schema': 'hepta.hia.patch.v2', 'patch': ref}},
            'hia_verify': {**bound, 'candidate': ref, 'base_program': ref,
                           'validation_profile': profile, 'subject': {'kind': 'core'},
                           'claims': ['core_admission', 'behavior_equivalence']},
            'hia_emit': {**bound, 'candidate': ref, 'backend_profile': profile, 'output_kind': 'object',
                         'codegen': {'kind': 'canonical', 'lowering_profile': profile},
                         'verification_receipts': [ref]},
            'hia_evaluate': {**bound, 'baseline_artifact': ref, 'candidate_artifact': ref,
                             'build_receipt': ref, 'verification_receipts': [ref]},
            'hia_adopt': {**bound, 'target_slot': 'fixture:slot', 'expected_current': current,
                          'candidate_artifact': ref, 'evaluation_receipt': ref,
                          'verification_receipts': [ref]},
            'hia_rollback': {**bound, 'target_slot': 'fixture:slot', 'expected_current': current,
                             'retained_generation': '1', 'reason': 'fixture only'},
        }
        self.assertEqual(set(tools), {tool['name'] for tool in doc['tools']})
        for role, tool in enumerate(doc['tools'], 1):
            name, schema = tool['name'], tool['inputSchema']
            args = tools[name]
            self.assertTrue(self.image.accepts(args, role, pin), name)
            cases = [args, [], None, dict(args, not_a_catalog_field=3)]
            for key in args:
                cases.append({k: v for k, v in args.items() if k != key})
                cases += [dict(args, **{key: value}) for value in (None, [], {}, False, '\n', 512.5)]
            if name == 'hia_read':
                cases.extend(dict(args, max_bytes=value) for value in (0, 511.99, 512, 65536.0,
                             65536.00000000001, True, 1 << 91, 5e-324))
                cases.append(dict(args, artifact=dict(ref, sha256='a' * 64 + '\n')))
            if name == 'hia_verify':
                cases += [dict(args, claims=['core_admission', 'core_admission']),
                          dict(args, claims=['behavior_equivalence'], base_program=None)]
            for case in cases:
                try:
                    validate(case, schema)
                except AgentRejected:
                    expected = False
                else:
                    expected = True
                with self.subTest(name=name, case=case):
                    self.assertEqual(self.image.accepts(case, role, pin), expected)
        with self.assertRaisesRegex(ValueError, 'authenticate'):
            self.image.accepts(tools['hia_describe'], 1, '0' * 64)

    def test_issued_evaluation_inputs_match_reference(self):
        from hepta.hia_agent_contract import COST_POLICY_SCHEMA, OBJECTIVE_SCHEMA, WORKLOAD_SCHEMA
        from hepta.hia_agent_payload_schema_native import COST_POLICY_ROLE, OBJECTIVE_ROLE, WORKLOAD_ROLE
        from hepta.hia_agent_store import decode_data, wire

        if self.payload_manifest is None:
            self.skipTest('provide the matching evaluation payload image')
        image = payloads.installed_agent_payload_schema(str(self.payload_manifest))
        _, pin = catalog()
        example = HIAAgentService._examples()
        workload, objective, policy = (example[name] for name in ('workload', 'objective', 'cost_policy'))
        case = workload['cases'][0]
        buffer = {'function': 'take', 'arguments': [{'bytes_hex': '00ff'}]}
        buffers = {**workload, 'schema': 'hepta.hia.agent.workload.v2', 'cases': [buffer],
                   'foreign_buffer_exports': [{'function': 'take', 'max_buffer_bytes': 1048576}]}
        cases = (
            (WORKLOAD_ROLE, WORKLOAD_SCHEMA, [
                workload, buffers, dict(workload, cases=[]),
                *(dict(workload, cases=[dict(case, arguments=[n, -n])])
                  for n in (0.0, 1.0, 1.5, 2.**52 - 0.5, 2.**53, 1e300, 10**100, 5e-324)),
                *(dict(buffers, cases=[dict(buffer, arguments=[{'bytes_hex': data}])])
                  for data in ('', 'ff', 'f', 'FF', '00 ff', '00\n', '0\n', '00\n\n')),
                dict(buffers, cases=[dict(buffer, arguments=[{'byte_length': 1048577, 'fill_byte': 0}])]),
                dict(buffers, cases=[dict(buffer, arguments=[{'byte_length': 1048576.0, 'fill_byte': 255}])]),
            ]),
            (OBJECTIVE_ROLE, OBJECTIVE_SCHEMA, [
                objective, dict(objective, required_claims=['encoding_check']),
                dict(objective, required_claims=['core_admission', 'core_admission']),
                *(dict(objective, min_improvement_ratio=n)
                  for n in (False, -0.0, -5e-324, 5e-324, 0.5, 1, 1.0000000000000002, 1 << 80)),
            ]),
            (COST_POLICY_ROLE, COST_POLICY_SCHEMA, [
                policy, dict(policy, expected_invocations='09'),
                dict(policy, external_costs={**policy['external_costs'], 'model_tokens': 1e8}),
                dict(policy, external_costs={**policy['external_costs'], 'model_tokens': 1e8 + 1}),
            ]),
        )
        for role, schema, values in cases:
            for value in values:
                raw = b' \n' + wire(value) + b'\n '
                with self.subTest(role=role, value=value):
                    try:
                        validate(decode_data(raw), schema)
                    except AgentRejected:
                        expected = False
                    else:
                        expected = True
                    self.assertEqual(image.accepts_wire(raw, role, pin), expected)

    def test_issued_machine_plan_schema_matches_all_four_shapes(self):
        from hepta.hia_agent_contract import PLAN_SCHEMA
        from hepta.hia_agent_store import decode_data, wire

        if self.plan_manifest is None:
            self.skipTest('provide the matching machine-plan schema image')
        image = plans.installed_agent_plan_schema(str(self.plan_manifest))
        _, pin = catalog()
        layout = {'schema': 'hepta.hia.agent.block-layout.v1', 'core_sha256': 'a' * 64,
                  'block_order': {'choose': ['entry', 'yes', 'no']}}
        explicit = dict(layout, schema='hepta.hia.agent.machine-plan.v2',
                        function_order=['choose'], scratch_registers={'r10': 'r11', 'r11': 'r10'},
                        instruction_selection={'move_immediate': 'mov32_if_exact',
                                               'alu_immediate': 'imm8_if_exact'},
                        function_alignment=32)
        scalar = dict(explicit, schema='hepta.hia.agent.machine-plan.v3',
                      instruction_selection=dict(explicit['instruction_selection'], scalar_select='branch'),
                      value_registers={'choose': {'cond': 'r12'}})
        leaf = dict(scalar, schema='hepta.hia.agent.machine-plan.v4',
                    value_registers={'choose': {'cond': 'r8'}})
        large = [f'{index:04x}' + 'x' * 124 for index in reversed(range(4096))]
        cases = {
            'layout': layout, 'explicit': explicit, 'scalar': scalar, 'leaf': leaf,
            'empty layout': dict(layout, block_order={}),
            'empty explicit layout': dict(explicit, block_order={}),
            'missing type': {k: v for k, v in layout.items() if k != 'schema'},
            'unknown field': dict(scalar, extra=True),
            'unknown type': dict(leaf, schema='hepta.hia.agent.machine-plan.v5'),
            'empty block list': dict(layout, block_order={'choose': []}),
            'non-string block': dict(layout, block_order={'choose': ['entry', 2]}),
            'wide block name': dict(layout, block_order={'choose': ['a' * 129]}),
            'duplicate block': dict(layout, block_order={'choose': ['entry', 'yes', 'entry']}),
            'duplicate function': dict(explicit, function_order=['a', 'b', 'a']),
            'layout property limit': dict(layout, block_order={str(i): ['entry'] for i in range(1025)}),
            'invalid scalar register': dict(scalar, value_registers=leaf['value_registers']),
            'incorrect register type': dict(leaf, value_registers={'choose': {'cond': ['r8']}}),
            'maximum unique blocks': dict(layout, block_order={'choose': large}),
            'distant duplicate blocks': dict(layout, block_order={'choose': large[:-1] + large[:1]}),
            'over maximum blocks': dict(layout, block_order={'choose': large + ['extra']}),
            'Unicode exact distinctness': dict(layout, block_order={'choose': ['é', 'é', '😀', '😃']}),
        }
        for number in (False, 1, 16, 16.0, 32, 64, 128, None, '16'):
            cases['alignment ' + repr(number)] = dict(explicit, function_alignment=number)
        wires = {name: wire(value) for name, value in cases.items()}
        wires['exponent alignment'] = wire(explicit).replace(b'"function_alignment":32', b'"function_alignment":32e0')
        wires['escaped duplicate'] = wire(dict(layout, block_order={'choose': ['X', 'X']})).replace(
            b'["X","X"]', b'["X","\\u0058"]')
        for label, raw in wires.items():
            with self.subTest(case=label):
                try:
                    validate(decode_data(raw), PLAN_SCHEMA)
                except AgentRejected:
                    expected = False
                else:
                    expected = True
                self.assertEqual(image.accepts_wire(b' \n' + raw, plans.PLAN_ROLE, pin), expected)
        with self.assertRaisesRegex(ValueError, 'authenticate'):
            image.accepts_wire(wires['layout'], 2, pin)

    def test_selected_service_admits_frozen_evaluation_inputs_natively(self):
        from tools.hia_agent_native_qualification import Session, ToolClient

        if self.payload_manifest is None:
            self.skipTest('provide the matching evaluation payload image')
        with tempfile.TemporaryDirectory(dir=self.test_root) as root:
            service = HIAAgentService(Path(root) / 'state')
            try:
                session = Session(ToolClient(service.call, validate=False))
                example = service._examples()

                def result_only(value, schema, label='arguments'):
                    if label != 'result':
                        raise AssertionError('hosted validator selected for admitted evaluation input: ' + label)
                    return validate(value, schema, label)

                with (patch.dict('os.environ', {SELECTOR: str(self.manifest),
                                                payloads.SELECTOR: str(self.payload_manifest)}),
                      patch('hepta.hia_agent_service.validate', result_only)):
                    session.freeze(example['workload'], objective=example['objective'])
                    self.assertEqual(service._context(session.context)['ref'], session.context)
            finally:
                service.close()

    def test_selected_ordinary_service_uses_native_decisions(self):
        with tempfile.TemporaryDirectory(dir=self.test_root) as root:
            service = HIAAgentService(Path(root) / 'state')
            try:
                bad = {'section': 'nonsense'}
                old = service.call('hia_describe', bad)
                with patch.dict('os.environ', {SELECTOR: str(self.manifest)}):
                    self.assertEqual(service.call('hia_describe', bad), old)

                    def output_only(value, schema, label='arguments'):
                        if label != 'result':
                            raise AssertionError('hosted input validator selected for admitted request')
                        return validate(value, schema, label)

                    with patch('hepta.hia_agent_service.validate', output_only):
                        result = service.call('hia_describe', {'section': 'manifest'})
                        self.assertEqual(result['status'], 'completed', result)
                with patch.dict('os.environ', {SELECTOR: str(Path(root) / 'missing.json')}):
                    result = service.call('hia_describe', {'section': 'manifest'})
                    self.assertEqual(result['status'], 'rejected')
            finally:
                service.close()


class AgentResponseSchemaNativeTests(unittest.TestCase):
    manifest = None
    response_manifest = None
    proof_manifest = None
    test_root = None

    def setUp(self):
        if self.response_manifest is None or self.proof_manifest is None:
            self.skipTest('provide both matching native response schema images')

    def test_response_shape_and_rejected_proof_shape_match_catalog(self):
        response = responses.installed_agent_response_schema(str(self.response_manifest))
        proof = proofs.installed_agent_verify_response_schema(str(self.proof_manifest))
        doc, pin = catalog()
        rejected = {'contract_version': VERSION, 'request_id': 'test',
                    'status': 'rejected', 'error': {
                        'code': 'E_HIA_PROOF_SCOPE', 'phase': 'verification',
                        'message': 'A declared proof obligation is missing',
                        'retry_action': 'correct_input', 'details_artifact': None}}
        for role, tool in enumerate(doc['tools'], 1):
            checker = proof if tool['name'] == 'hia_verify' else response
            schema = tool['outputSchema']
            self.assertTrue(checker.accepts(rejected, role, pin))
            for value in ([], dict(rejected, status='completed'),
                          dict(rejected, result={}), dict(rejected, extra=1),
                          dict(rejected, error=dict(rejected['error'], phase=False))):
                with self.assertRaises(AgentRejected):
                    validate(value, schema, 'result')
                self.assertFalse(checker.accepts(value, role, pin))

    def test_retained_receipt_validation_uses_the_native_role_and_keeps_diagnostics(self):
        from tools.hia_agent_native_qualification import Session, ToolClient, add_program, exhaustive_u8_workload

        paths = {proofs.SELECTOR: str(self.proof_manifest)}
        with tempfile.TemporaryDirectory(dir=self.test_root) as root:
            service = HIAAgentService(Path(root) / 'state')
            try:
                session = Session(ToolClient(service.call, validate=False))
                session.freeze(exhaustive_u8_workload())
                candidate = session.import_program(add_program())
                result = session.verify(candidate)
                receipt = result['verification_receipt']
                record, _ = service.store.get_json(receipt, kind='verification-receipt')

                def forbid_host_checks(value, schema, label='arguments'):
                    if label == 'verification.checks':
                        raise AssertionError('hosted retained receipt checker entered')
                    return validate(value, schema, label)

                with (patch.dict('os.environ', paths),
                      patch('hepta.hia_agent_service.validate', forbid_host_checks)):
                    self.assertEqual(service._verification(receipt, session.context, candidate), record)
                    emitted = session.emit(candidate, receipts=[receipt])
                    self.assertEqual(emitted['candidate'], candidate)

                check, = record['checks']
                cases = {
                    'repeated proof property': [check, check],
                    'invalid scope': [dict(check, subject=False)],
                    'empty checks': [],
                }
                for label, checks in cases.items():
                    with self.subTest(kind=label):
                        bad = service.store.json(dict(record, checks=checks), 'verification-receipt')
                        with self.assertRaises(AgentRejected) as expected:
                            service._verification(bad, session.context, candidate)
                        with patch.dict('os.environ', paths), self.assertRaises(AgentRejected) as actual:
                            service._verification(bad, session.context, candidate)
                        self.assertEqual(str(actual.exception), str(expected.exception))
            finally:
                service.close()


    def test_selected_service_uses_native_schemas_for_completed_result(self):
        paths = {SELECTOR: str(self.manifest), responses.SELECTOR: str(self.response_manifest),
                 proofs.SELECTOR: str(self.proof_manifest)}
        with tempfile.TemporaryDirectory(dir=self.test_root) as root:
            service = HIAAgentService(Path(root) / 'state')
            try:
                arguments = {'section': 'manifest'}
                original = service.call('hia_describe', arguments)
                self.assertEqual(original['status'], 'completed', original)
                with (patch.dict('os.environ', paths),
                      patch('hepta.hia_agent_service.validate',
                            side_effect=AssertionError('hosted schema validator selected'))):
                    self.assertEqual(service.call('hia_describe', arguments), original)
                bad = dict(original, result=dict(original['result'], resources=False))
                with self.assertRaises(AgentRejected) as expected:
                    service._validate_tool_response('hia_describe', bad)
                with patch.dict('os.environ', paths), self.assertRaises(AgentRejected) as actual:
                    service._validate_tool_response('hia_describe', bad)
                self.assertEqual(str(actual.exception), str(expected.exception))
            finally:
                service.close()



class RollbackCatalogNativeTests(unittest.TestCase):
    manifest = None

    def setUp(self):
        if self.manifest is None:
            self.skipTest('provide the matching native rollback policy image')
        from hepta.hia_json_preflight_native import NativeHiaJsonImage, _installed_json_image
        self.image = _installed_json_image(
            str(self.manifest), SOURCE.with_name('sqlite_rollback_policy.hepta'),
            'hepta.hia.sqlite-rollback-policy-native.v1', NativeHiaJsonImage)

    def call_policy(self, arguments):
        from hepta.hia_agent_store import wire
        raw = wire({'tool': 'hia_rollback', 'arguments': arguments})
        source = ctypes.create_string_buffer(raw)
        output = ctypes.create_string_buffer(4194304)
        nodes = min(((len(raw) + 1) >> 1) + 1, 262144)
        scratch = ctypes.create_string_buffer(64 + nodes * 56 + len(raw) + 32768)
        size = self.image._entry(source, len(raw), output, len(output), scratch, len(scratch))
        self.assertGreaterEqual(size, 64)
        self.assertLessEqual(size, len(output))
        body = bytes(output[:size])
        magic, status, fields, payload_size = struct.unpack_from('<8s3Q', body)
        self.assertEqual(magic, b'HIASQPL1')
        self.assertEqual(payload_size, len(body) - 64)
        return status, fields, body

    def test_current_catalog_is_admitted_and_stale_identity_keeps_exact_refusal(self):
        _, pin = catalog()
        self.assertNotEqual(pin, PREVIOUS_CATALOG_SHA256)
        arguments = {'catalog_sha256': pin, 'request_key': 'fixture:request',
                     'context': {'id': 'fixture:context', 'sha256': 'b' * 64},
                     'target_slot': 'fixture:slot',
                     'expected_current': {'generation': '1', 'epoch': '2'},
                     'retained_generation': '1', 'reason': 'fixture only'}
        status, fields, body = self.call_policy(arguments)
        self.assertEqual((status, fields), (0, 9))
        self.assertEqual(struct.unpack_from('<Q', body, 64)[0], 64)
        self.assertEqual(body[136:200], pin.encode('ascii'))
        for stale in (PREVIOUS_CATALOG_SHA256, '0' * 64, 'f' * 64):
            with self.subTest(rejected_catalog=stale):
                status, fields, body = self.call_policy(dict(arguments, catalog_sha256=stale))
                self.assertEqual((status, fields), (1, 0))
                error = json.loads(body[64:])
                self.assertEqual(error['code'], 'E_HIA_CATALOG_STALE')
                self.assertEqual(error['phase'], 'admission')
                self.assertEqual(error['retry_action'], 'correct_input')
        status, fields, body = self.call_policy(dict(arguments, extra=True))
        self.assertEqual((status, fields), (1, 0))
        self.assertEqual(json.loads(body[64:])['code'], 'E_HIA_SCHEMA')
        status, fields, _ = self.call_policy(arguments)
        self.assertEqual((status, fields), (0, 9))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--manifest', type=Path, required=True)
    parser.add_argument('--test-root', type=Path, required=True)
    parser.add_argument('--payload-manifest', type=Path)
    parser.add_argument('--plan-manifest', type=Path)
    parser.add_argument('--response-manifest', type=Path)
    parser.add_argument('--proof-manifest', type=Path)
    parser.add_argument('--rollback-policy-manifest', type=Path)
    parser.add_argument('--discovery-manifest', type=Path)
    parser.add_argument('--describe-answer-manifest', type=Path)
    parser.add_argument('--inspection-manifest', type=Path)
    parser.add_argument('--native-release', type=Path)
    args = parser.parse_args()
    AgentSchemaNativeTests.manifest = args.manifest.resolve()
    AgentSchemaNativeTests.payload_manifest = args.payload_manifest
    AgentSchemaNativeTests.plan_manifest = args.plan_manifest
    AgentSchemaNativeTests.response_manifest = args.response_manifest
    AgentSchemaNativeTests.proof_manifest = args.proof_manifest
    RollbackCatalogNativeTests.manifest = args.rollback_policy_manifest
    AgentSchemaNativeTests.test_root = args.test_root.resolve()
    AgentResponseSchemaNativeTests.manifest = AgentSchemaNativeTests.manifest
    AgentResponseSchemaNativeTests.response_manifest = args.response_manifest
    AgentResponseSchemaNativeTests.proof_manifest = args.proof_manifest
    AgentResponseSchemaNativeTests.test_root = AgentSchemaNativeTests.test_root
    AgentDiscoveryNativeTests.manifest = args.discovery_manifest
    AgentDiscoveryNativeTests.answer_manifest = args.describe_answer_manifest
    AgentDiscoveryNativeTests.test_root = AgentSchemaNativeTests.test_root
    AgentInspectionNativeTests.manifest = args.inspection_manifest
    AgentInspectionNativeTests.test_root = AgentSchemaNativeTests.test_root
    AgentInspectionNativeTests.native_release = args.native_release
    loader = unittest.defaultTestLoader
    suite = unittest.TestSuite(loader.loadTestsFromTestCase(cls)
                              for cls in (AgentSchemaSourceTests, AgentSchemaNativeTests,
                                          AgentResponseSchemaNativeTests, AgentDiscoveryNativeTests,
                                          AgentInspectionNativeTests, RollbackCatalogNativeTests))
    return 0 if unittest.TextTestRunner(verbosity=2).run(suite).wasSuccessful() else 1


if __name__ == '__main__':
    raise SystemExit(main())
