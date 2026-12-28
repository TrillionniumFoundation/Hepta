"""Actual matching-cold v4 six-owner entries and ordinary Agent publication.

The extra decoder is built beside the unchanged v3 fixture for differential
controls; each selected composition still contains exactly six images.
"""
from __future__ import annotations

from collections import Counter
from contextlib import contextmanager, ExitStack
from copy import deepcopy
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import unittest
from unittest.mock import patch

from hepta import hia_native_helpers as helpers
from hepta import hia_core_json_intake_native as intake
from hepta import hia_core_json_decode_positions_native as decoder
from hepta import hia_json_decode_native as legacy_decoder
from hepta import hia_json_canonical_native as canonicalizer
from hepta import hia_core_admission_native as core_owner
from hepta import hia_arm64_scalar_lowering_native as lowering
from hepta import hia_arm64_object_container_native as container
from hepta import hia_arm64_scalar_packet_native as packet_owner
from hepta import hia_hosted_scalar_producer as producer
from hepta import hia_arm64_scalar_core_json_positions_native as candidate
from hepta.hia_agent_service import _admit_raw_core_artifact
from hepta.hia_core_json_source_map import mapping_for_admitted_core
from hepta.hia_json_source_positions import SourcePositionsUnavailable, ReferenceJsonPositions
from hepta.hia_program import verify_program, VerifiedProgram, HIAProgramRejected
from hepta.hia_program_tools import decode_json, HIAEditRejected
from tests import test_hia_core_json_arm64_composition_native as legacy
from tests.test_hia_core_json_source_map import simple_program
from tests.test_hia_returned_loan_interfaces import choose_loan
from tests.test_hia_rejection_diagnostics import core_refusal_documents

PROFILE = intake.POSITION_PROFILE
EVIDENCE = 'HEPTA_HIA_CORE_JSON_POSITION_INTAKE_EVIDENCE'


@contextmanager
def forbid_payload_parse(raw, canonical):
    loads = json.loads
    def check(value, *args, **kwargs):
        data = value.encode() if type(value) is str else value
        if data in (raw, canonical):
            raise AssertionError('submitted/canonical Core reached the hosted JSON parser')
        return loads(value, *args, **kwargs)
    with (patch.object(json, 'loads', check),
          patch('hepta.hia_json_source_positions.ReferenceJsonPositions',
                side_effect=AssertionError('native intake used reference source positions'))):
        yield


class CoreJsonPositionIntakeNativeTests(unittest.TestCase):
    write_record = classmethod(legacy.CoreJsonArm64CompositionNativeTests.write_record.__func__)
    options = legacy.CoreJsonArm64CompositionNativeTests.options
    prepare_mcp = legacy.CoreJsonArm64CompositionNativeTests.prepare_mcp
    assert_packet_observation = legacy.CoreJsonArm64CompositionNativeTests.assert_packet_observation

    @classmethod
    def setUpClass(cls):
        environment = {}
        if os.environ.get(EVIDENCE):
            environment[legacy.EVIDENCE] = os.environ[EVIDENCE]
        with patch.dict(os.environ, environment):
            legacy.CoreJsonArm64CompositionNativeTests.setUpClass.__func__(cls)
        cls.legacy_fields = cls.owner_fields
        cls.legacy_owners = cls.owners
        cls.legacy_decode_manifest, cls.legacy_decode_pin = cls.decode_manifest, cls.decode_pin
        from tools.build_hia_core_json_decode_positions import build
        cold = Path(os.environ[legacy.COLD])
        report = json.loads(cold.read_bytes())
        nested = json.loads(Path(report['nested_report']).read_bytes())
        compiler = Path(nested['generations'][-1]['produced_image'])
        cls.decode_manifest = build(cls.folder / 'qualified-decode-positions', compiler, cold)
        cls.decode_pin = sha256(cls.decode_manifest.read_bytes()).hexdigest()
        cls.owner_fields = (PROFILE, *cls.legacy_fields[1:7], str(cls.decode_manifest), cls.decode_pin,
                            *cls.legacy_fields[9:])
        with helpers.native_helpers_scope(core_arm64_object_owner=cls.owner_fields):
            cls.owners = helpers.require_core_arm64_composition(cls.owner_fields)
            selected = intake.CoreJsonPositionDecoderSelection(str(cls.decode_manifest), cls.decode_pin)
            if (type(selected.decoder) is not decoder.NativeCoreJsonPositionDecoder
                    or not isinstance(selected.decoder._entry, ctypes._CFuncPtr)):
                raise AssertionError('position decoder did not map its actual native entry')
        cls.scope = 'MATCHING_SOURCE_COLD_SIX_OWNER_SAME_CALL_JSON_POSITIONS'
        cls.write_record('position-selection.json', {'scope': cls.scope, 'owner_profile': PROFILE,
            'owner_binding': cls.owners, 'legacy_owner_binding': cls.legacy_owners,
            'cold_report_sha256': sha256(cold.read_bytes()).hexdigest(),
            'compiler_sha256': sha256(compiler.read_bytes()).hexdigest(),
            'selected_owner_count': 6, 'target_native_calls': 0,
            'whole_backend_self_hosted': False, 'machine_refinement_claimed': False})

    @contextmanager
    def observe_entries(self):
        calls, records = Counter(), []
        def wrap(role, original):
            def actual(owner, *arguments, **kwargs):
                self.assertIsInstance(owner._entry, ctypes._CFuncPtr)
                calls[role] += 1
                row = {'role': role, 'image_sha256': owner.image_sha256,
                       'source_sha256': owner.admitted_source_sha256, 'completed': False}
                if arguments and type(arguments[0]) is bytes:
                    row.update(input_bytes=len(arguments[0]), input_sha256=sha256(arguments[0]).hexdigest())
                records.append(row)
                result = original(owner, *arguments, **kwargs)
                row['completed'] = True
                output = result._arena if hasattr(result, '_arena') else result
                if type(output) is bytes:
                    row.update(output_bytes=len(output), output_sha256=sha256(output).hexdigest())
                if role == 'decode' and hasattr(result, '_arena'):
                    number = getattr(self, '_arena_number', 0)
                    self._arena_number = number + 1
                    prefix = self.id().rsplit('.', 1)[-1] + '-' + str(number)
                    (self.folder / (prefix + '.raw')).write_bytes(arguments[0])
                    (self.folder / (prefix + '.arena')).write_bytes(output)
                    row.update(raw_file=prefix + '.raw', arena_file=prefix + '.arena')
                return result
            return actual
        with ExitStack() as stack:
            for role, factory, method in (
                    ('decode', decoder.NativeCoreJsonPositionDecoder, 'decode_positioned'),
                    ('decode', legacy_decoder.NativeJsonDecoder, 'decode'),
                    ('canonical', canonicalizer.NativeJsonCanonicalizer, 'canonicalize'),
                    ('core', core_owner.NativeCoreAdmission, 'admit'),
                    ('packet', packet_owner.NativeArm64ScalarPacket, 'pack_core'),
                    ('lowering', lowering.NativeArm64ScalarLowering, 'lower_packet'),
                    ('container', container.NativeArm64ObjectContainer, 'wrap')):
                stack.enter_context(patch.object(factory, method, wrap(role, getattr(factory, method))))
            yield calls, records

    @contextmanager
    def selected_mcp(self, label, target):
        from hepta.hia_agent_service import HIAAgentService
        from tools.hia_agent_native_qualification import Session, ToolClient
        profile = producer.MACOS_PROFILE if target == legacy.TARGETS[0] else producer.ANDROID_PROFILE
        options = self.options(target)
        del options['target']
        with (helpers.native_helpers_scope(core_arm64_object_owner=self.owner_fields),
              producer.hosted_scalar_producer_scope(profile, owner_profile=PROFILE, **options)):
            service = HIAAgentService(self.folder / label)
            client = ToolClient(service.call)
            try:
                yield service, Session(client, prefix=label)
            finally:
                self.write_record(label + '-calls.json', client.records)
                service.close()

    def assert_positioned_intake(self, receipt, raw, checked, ref, payload, entries):
        candidate.validate_retained_positioned_json_intake(receipt, raw, checked.canonical_bytes, ref, self.owners)
        self.assertIs(type(payload), bytes)
        mapping = json.loads(payload)
        self.assertEqual(mapping['source_sha256'], sha256(raw).hexdigest())
        self.assertEqual(mapping['core_sha256'], checked.sha256)
        self.assertFalse(mapping['mapping_grants_admission'])
        self.assertEqual(mapping['native_intake_positions'], receipt['source_positions'])
        self.assertEqual(receipt['source_positions']['arena_sha256'], entries[1]['output_sha256'])
        self.assertEqual([entry['role'] for entry in entries], ['decode', 'decode', 'canonical', 'decode', 'core'])
        return mapping

    def test_actual_v1_through_v9_preserve_canonical_and_original_spans(self):
        rows = []
        for version in range(1, 10):
            document = simple_program(version)
            canonical = verify_program(document).canonical_bytes
            raw = ('\r\n ' + json.dumps(document, indent=2).replace('\n', '\r\n') + '\r\n').encode()
            reference = ReferenceJsonPositions(raw)
            for caller in intake.CALLERS:
                ref = {'id': str(version), 'uri': 'fixture:original', 'sha256': sha256(raw).hexdigest()}
                with (self.subTest(version=version, caller=caller),
                      helpers.native_helpers_scope(core_arm64_object_owner=self.owner_fields),
                      self.observe_entries() as (calls, entries), legacy.forbid_hosted_core(),
                      legacy.forbid_hosted_packet(), forbid_payload_parse(raw, canonical)):
                    checked, receipt, payload = _admit_raw_core_artifact(raw, ref, caller, with_source_map=True)
                self.assertEqual(calls, {'decode': 3, 'canonical': 1, 'core': 1})
                self.assertEqual(checked.canonical_bytes, canonical)
                mapping = self.assert_positioned_intake(receipt, raw, checked, ref, payload, entries)
                for row in mapping['nodes']:
                    expected = reference.span(row['source_path'])
                    for field in ('byte_start', 'byte_end', 'line', 'column', 'end_line', 'end_column'):
                        self.assertEqual(row[field], expected[field])
                rows.append({'version': version, 'caller': caller, 'receipt': receipt,
                             'mapping': mapping, 'actual_entries': entries})
        self.write_record('position-all-primitive-versions.json', {'scope': self.scope, 'rows': rows})

    def test_actual_v8_v9_returned_loans_keep_original_origins_and_related_values(self):
        rows = []
        for version in (8, 9):
            document = choose_loan(version)
            canonical = verify_program(document).canonical_bytes
            raw = json.dumps(document, indent=2).encode()
            ref = {'id': 'loans', 'uri': 'fixture:loans', 'sha256': sha256(raw).hexdigest()}
            with (helpers.native_helpers_scope(core_arm64_object_owner=self.owner_fields),
                  self.observe_entries() as (calls, entries), legacy.forbid_hosted_core(),
                  forbid_payload_parse(raw, canonical)):
                checked, receipt, payload = _admit_raw_core_artifact(raw, ref, 'agent_program', with_source_map=True)
            mapping = self.assert_positioned_intake(receipt, raw, checked, ref, payload, entries)
            by_path = {row['path']: row for row in mapping['nodes']}
            origin = by_path['/functions/1/return_loans/0']
            self.assertEqual(origin['value'], 'left')
            self.assertEqual(raw[origin['byte_start']:origin['byte_end']], b'"left"')
            self.assertEqual(calls, {'decode': 3, 'canonical': 1, 'core': 1})
            rows.append({'version': version, 'receipt': receipt, 'mapping': mapping, 'actual_entries': entries})
        self.write_record('position-returned-loans.json', {'scope': self.scope, 'rows': rows})

    def test_actual_core_refusals_keep_same_error_and_locations_without_reparse(self):
        rows = []
        for name, document in core_refusal_documents():
            raw = json.dumps(document, indent=2).encode()
            canonical = json.dumps(document, sort_keys=True, separators=(',', ':')).encode()
            ref = {'id': name, 'uri': 'fixture:' + name, 'sha256': sha256(raw).hexdigest()}
            legacy_error = None
            with helpers.native_helpers_scope(core_arm64_object_owner=self.legacy_fields):
                with self.assertRaises(HIAProgramRejected) as failure:
                    _admit_raw_core_artifact(raw, ref, 'agent_candidate_import')
                legacy_error = failure.exception
            with (helpers.native_helpers_scope(core_arm64_object_owner=self.owner_fields),
                  self.observe_entries() as (calls, entries), legacy.forbid_hosted_core(),
                  forbid_payload_parse(raw, canonical)):
                with self.assertRaises(HIAProgramRejected) as failure:
                    _admit_raw_core_artifact(raw, ref, 'agent_candidate_import', with_source_map=True)
                actual = failure.exception
                self.assertEqual(actual.code, legacy_error.code)
                self.assertEqual(actual.location, legacy_error.location)
                self.assertEqual(actual.related_values, legacy_error.related_values)
                diagnostic = actual.pending_core_diagnostic['diagnostic']
                self.assertEqual(diagnostic['source_mapping']['status'], 'located')
                self.assertEqual(diagnostic['source_sha256'], sha256(raw).hexdigest())
                self.assertIsNone(helpers._CORE_ARM64_BINDING._last_admission)
                self.assertIsNone(helpers.current_core_json_intake())
            rows.append({'case': name, 'diagnostic': actual.pending_core_diagnostic,
                         'actual_entries': entries, 'actual_counts': dict(calls)})
        self.write_record('position-semantic-refusals.json', {'scope': self.scope, 'rows': rows})

    def test_actual_syntax_and_depth_failures_keep_original_first_gate(self):
        rows = []
        for raw in (b'{"schema":1,"schema":2}', b'"\xff"', b'[' * 80 + b'0' + b']' * 80):
            ref = {'id': 'bad', 'uri': 'fixture:bad', 'sha256': sha256(raw).hexdigest()}
            observed = []
            for fields in (self.legacy_fields, self.owner_fields):
                with (helpers.native_helpers_scope(core_arm64_object_owner=fields),
                      self.observe_entries() as (calls, entries), forbid_payload_parse(raw, b'not-canonical')):
                    with self.assertRaises((HIAEditRejected, HIAProgramRejected)) as failure:
                        _admit_raw_core_artifact(raw, ref, 'agent_program', with_source_map=fields == self.owner_fields)
                    error = failure.exception
                    detail = {'type': type(error).__name__, 'message': str(error)}
                    if not isinstance(error, HIAEditRejected):
                        detail['code'] = error.code
                    observed.append((detail, dict(calls)))
                    self.assertIsNone(helpers._CORE_ARM64_BINDING._last_admission)
                rows.append({'profile': fields[0], 'input_hex': raw.hex(), 'outcome': observed[-1], 'actual_entries': entries})
            self.assertEqual(observed[0], observed[1])
        self.write_record('position-syntax-depth-refusals.json', {'scope': self.scope, 'rows': rows})

    def test_actual_admitted_object_cannot_be_forged_reused_or_mapped_after_scope(self):
        raw = json.dumps(simple_program()).encode()
        canonical = verify_program(raw).canonical_bytes
        ref = {'id': 'live', 'uri': 'fixture:live', 'sha256': sha256(raw).hexdigest()}
        retained = None
        with (helpers.native_helpers_scope(core_arm64_object_owner=self.owner_fields),
              self.observe_entries() as (calls, entries), forbid_payload_parse(raw, canonical)):
            for index in range(2):
                with helpers.raw_core_artifact_intake_scope(raw, artifact_ref=ref, caller='agent_program') as selected:
                    with selected.phase('edit_decode'):
                        decode_json(raw)
                    with selected.phase('core_verify'):
                        checked = verify_program(raw)
                    for forged in (VerifiedProgram(checked.canonical_bytes), retained):
                        if forged is not None:
                            with self.assertRaises(ValueError):
                                mapping_for_admitted_core(forged, raw, ref['uri'])
                    copied = selected.mapping_bytes(checked, raw, ref['uri'])
                    selected.finish(checked.canonical_bytes, primitive_document=True)
                    self.assertIsNone(selected._submitted_positions)
                    self.assertIsNone(selected._verified_program)
                with self.assertRaises(SourcePositionsUnavailable):
                    mapping_for_admitted_core(checked, raw, ref['uri'])
                retained = checked
                self.assertEqual(json.loads(copied)['core_sha256'], checked.sha256)
            self.assertEqual(calls, {'decode': 6, 'canonical': 2, 'core': 2})
        self.write_record('position-live-object-controls.json', {'scope': self.scope, 'actual_entries': entries})

    def test_actual_decoder_selection_and_file_drift_fail_before_entry(self):
        for fields in ((PROFILE, *self.legacy_fields[1:]),
                       (intake.PROFILE, *self.owner_fields[1:])):
            with self.observe_entries() as (calls, entries):
                with self.assertRaises(ValueError):
                    with helpers.native_helpers_scope(core_arm64_object_owner=fields):
                        self.fail('cross-version decoder entered')
                self.assertEqual(calls, {})
        original = self.decode_manifest.read_bytes()
        with self.assertRaises(ValueError):
            with helpers.native_helpers_scope(core_arm64_object_owner=self.owner_fields):
                try:
                    self.decode_manifest.write_bytes(original + b' ')
                    with self.observe_entries() as (calls, entries):
                        raw = json.dumps(simple_program()).encode()
                        ref = {'id': 'changed', 'uri': 'fixture:changed', 'sha256': sha256(raw).hexdigest()}
                        _admit_raw_core_artifact(raw, ref, 'agent_program', with_source_map=True)
                finally:
                    self.decode_manifest.write_bytes(original)
        self.assertEqual(calls, {})
        for fields in (self.legacy_fields, self.owner_fields):
            with patch.dict(os.environ, {'HEPTA_HIA_JSON_SOURCE_POSITIONS_MANIFEST': str(self.decode_manifest)}):
                with self.assertRaises(ValueError):
                    with helpers.native_helpers_scope(core_arm64_object_owner=fields):
                        self.fail('a seventh ambient position owner entered')

    def test_ordinary_mcp_map_object_and_original_replay_preserve_six_owner_binding(self):
        rows = []
        for index, target in enumerate(legacy.TARGETS):
            label = 'position-mcp-' + str(index)
            with (self.observe_entries() as (calls, entries), legacy.forbid_hosted_core(),
                  legacy.forbid_hosted_packet(), self.selected_mcp(label, target) as (service, session)):
                program, admitted = self.prepare_mcp(session)
                imported = [row for row in session.client.records if row.get('tool') == 'hia_candidate'][-1]['response']['result']
                diagnostic = session.read_json(imported['diagnostics'])
                receipt = diagnostic['raw_core_intake_observation']
                index_document = session.read_json(diagnostic['source_map'])
                self.assertEqual(index_document['native_intake_positions'], receipt['source_positions'])
                self.assertTrue(index_document['complete'])
                self.assertGreater(index_document['node_count'], 0)
                nodes = [node for page in index_document['pages'] for node in session.read_json(page)['nodes']]
                self.assertEqual(len(nodes), index_document['node_count'])
                self.assertEqual(admitted['hosted_scalar_object_owner_profile'], PROFILE)
                arguments = session.arguments(candidate=program, backend_profile=session.backend,
                    output_kind='object', codegen={'kind': 'canonical', 'lowering_profile': session.profiles['lowering']},
                    verification_receipts=[admitted['verification_receipt']])
                response = session.client.call('hia_emit', arguments)
                built = session.read_json(response['result']['build_receipt'])
                self.assertEqual(built['schema'], producer.POSITION_CORE_NATIVE_RECEIPT_SCHEMA)
                actual = session.read(response['result']['native_artifact'])
                self.assertEqual(sha256(actual).hexdigest(), built['native_build']['producer_receipt']['artifact_sha256'])
                self.assert_packet_observation(built['native_build']['producer_receipt'], session.read(program), entries)
                before = calls.copy()
                with patch.object(producer.HostedScalarObjectProducer, 'build', side_effect=AssertionError('re-emission')):
                    self.assertEqual(service.call('hia_emit', arguments), response)
                for role in ('packet', 'lowering', 'container'):
                    self.assertEqual(calls[role], before[role])
                (self.folder / (label + '.o')).write_bytes(actual)
                rows.append({'target': target, 'response': response, 'build': built,
                             'import_diagnostic': diagnostic, 'map_index': index_document,
                             'map_nodes': nodes, 'actual_entries': entries})
        self.write_record('position-ordinary-mcp.json', {'scope': self.scope, 'rows': rows,
            'target_native_calls': 0, 'machine_refinement_claimed': False})

    def test_actual_sdist_wheel_installed_same_call_positions_without_checkout(self):
        from hepta import hia_agent_contract as contract
        root = Path(__file__).resolve().parents[1]
        case = self.folder / 'installed-positions'
        case.mkdir()
        source = case / 'source'
        source.mkdir()
        shutil.copytree(root / 'hepta', source / 'hepta',
                        ignore=shutil.ignore_patterns('__pycache__'))
        resources = {'docs/' + name for name in contract.DISCOVERY_FILES}
        for name in ('NATIVE_SOURCE_FILES', 'SOURCE_BUILD_FILES', 'COMPILER_BUILD_FILES',
                     'BACKEND_BUILD_FILES', 'SCALAR_LEAF_BUILD_FILES', 'PUBLICATION_BUILD_FILES',
                     'EMITTER_BUILD_FILES', 'BYTE_WRAPPER_BUILD_FILES', 'MACHINE_OBJECT_BUILD_FILES',
                     'EXECUTION_OBSERVATION_BUILD_FILES', 'CONTINUATION_BUILD_FILES',
                     'OBJECT_VALIDATION_FILES'):
            resources.update(getattr(contract, name))
        for line in (root / 'MANIFEST.in').read_text().splitlines():
            if line.startswith('include '):
                resources.add(line.removeprefix('include ').strip())
        for name in sorted(resources | {'setup.py', 'pyproject.toml', 'MANIFEST.in'}):
            destination = source / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(root / name, destination)
        records = []
        def command(argv, label, cwd=case):
            try:
                result = subprocess.run(argv, cwd=cwd, capture_output=True, timeout=120)
            except subprocess.TimeoutExpired as error:
                (case / (label + '.stdout')).write_bytes(error.stdout or b'')
                (case / (label + '.stderr')).write_bytes(error.stderr or b'')
                records.append({'argv': argv, 'status': 'TIMEOUT', 'timeout_seconds': 120})
                (case / 'processes.json').write_text(json.dumps(records, indent=2) + '\n')
                raise
            (case / (label + '.stdout')).write_bytes(result.stdout)
            (case / (label + '.stderr')).write_bytes(result.stderr)
            records.append({'argv': argv, 'returncode': result.returncode, 'timeout_seconds': 120,
                'stdout_sha256': sha256(result.stdout).hexdigest(),
                'stderr_sha256': sha256(result.stderr).hexdigest()})
            (case / 'processes.json').write_text(json.dumps(records, indent=2, sort_keys=True) + '\n')
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            return result
        sdists, wheels, installed = case / 'sdists', case / 'wheels', case / 'installed'
        command([sys.executable, '-B', 'setup.py', 'sdist', '--dist-dir', str(sdists)], 'sdist', source)
        sdist, = sdists.glob('*.tar.gz')
        module_names = (
            'hia_core_json_decode_positions_native', 'hia_core_json_source_map_intake',
            'hia_core_json_source_map', 'hia_core_json_intake_native',
            'hia_json_source_positions', 'hia_json_source_positions_native',
            'hia_native_helpers', 'hia_program', 'hia_agent_service',
            'hia_core_admission_native', 'hia_json_canonical_native',
            'hia_arm64_scalar_core_json_positions_native',
        )
        module_pins = {name: sha256((root / 'hepta' / (name + '.py')).read_bytes()).hexdigest()
                       for name in module_names}
        with tarfile.open(sdist, 'r:gz') as archive:
            prefix, = {member.name.split('/', 1)[0] for member in archive.getmembers()}
            for name, digest in module_pins.items():
                member = archive.extractfile(prefix + '/hepta/' + name + '.py')
                self.assertIsNotNone(member)
                with member:
                    self.assertEqual(sha256(member.read()).hexdigest(), digest)
            for owner in (decoder, canonicalizer, core_owner, packet_owner, lowering, container):
                relative = owner.SOURCE.relative_to(root).as_posix()
                member = archive.extractfile(prefix + '/' + relative)
                self.assertIsNotNone(member)
                with member:
                    self.assertEqual(member.read(), owner.SOURCE.read_bytes())
        command([sys.executable, '-B', '-m', 'pip', 'wheel', '--no-cache-dir', '--no-deps',
                 '--no-index', '--no-build-isolation', '--wheel-dir', str(wheels), str(sdist)], 'wheel')
        wheel, = wheels.glob('*.whl')
        command([sys.executable, '-B', '-m', 'pip', 'install', '--no-cache-dir', '--no-deps',
                 '--no-index', '--target', str(installed), str(wheel)], 'install')
        raw = ('\r\n' + json.dumps(choose_loan(9), indent=2).replace('\n', '\r\n') + '\r\n').encode()
        canonical = verify_program(raw).canonical_bytes
        (case / 'original.json').write_bytes(raw)
        (case / 'canonical.json').write_bytes(canonical)
        configuration = {'owner_fields': self.owner_fields, 'module_pins': module_pins,
                         'raw_sha256': sha256(raw).hexdigest(),
                         'canonical_sha256': sha256(canonical).hexdigest()}
        (case / 'configuration.json').write_text(json.dumps(configuration, sort_keys=True) + '\n')
        child = r'''import ctypes,importlib,importlib.abc,json,sys
from collections import Counter
from hashlib import sha256
from pathlib import Path
installed=Path(sys.argv[1]).resolve(strict=True)
case=Path(sys.argv[2]).resolve(strict=True)
sys.path.insert(0,str(installed))
class NoCheckout(importlib.abc.MetaPathFinder):
    def find_spec(self,fullname,path=None,target=None):
        if fullname in {'tools','tests'} or fullname.startswith(('tools.','tests.')):
            raise AssertionError('installed position intake imported authoring code')
sys.meta_path.insert(0,NoCheckout())
config=json.loads((case/'configuration.json').read_bytes())
modules={name:importlib.import_module('hepta.'+name) for name in config['module_pins']}
locations={}
for name,module in modules.items():
    path=Path(module.__file__).resolve(strict=True)
    assert installed in path.parents
    assert sha256(path.read_bytes()).hexdigest()==config['module_pins'][name]
    locations[name]={'path':str(path),'sha256':sha256(path.read_bytes()).hexdigest()}
from hepta import hia_arm64_scalar_lowering_native as lowering
from hepta import hia_arm64_object_container_native as container
from hepta import hia_arm64_scalar_packet_native as packet
decoder=modules['hia_core_json_decode_positions_native']
canonicalizer=modules['hia_json_canonical_native']
core=modules['hia_core_admission_native']
helpers=modules['hia_native_helpers']
program=modules['hia_program']
source_positions=modules['hia_json_source_positions']
service=modules['hia_agent_service']
for module in (decoder,canonicalizer,core,packet,lowering,container):
    assert installed in module.SOURCE.resolve(strict=True).parents
raw=(case/'original.json').read_bytes()
canonical=(case/'canonical.json').read_bytes()
assert sha256(raw).hexdigest()==config['raw_sha256']
assert sha256(canonical).hexdigest()==config['canonical_sha256']
def forbidden(*args,**kwargs):
    raise AssertionError('installed v4 intake used hosted Core parsing or policy')
for name in ('_primitive_structure','_function_interfaces','_verify_function'):
    setattr(program,name,forbidden)
source_positions.ReferenceJsonPositions=forbidden
loads=json.loads
def metadata_only(value,*args,**kwargs):
    wire=value.encode() if type(value) is str else value
    assert wire not in (raw,canonical),'installed raw Core reached hosted json.loads'
    return loads(value,*args,**kwargs)
json.loads=metadata_only
counts=Counter()
entries=[]
def observe(role,method):
    def actual(owner,*args,**kwargs):
        assert isinstance(owner._entry,ctypes._CFuncPtr)
        counts[role]+=1
        row={'role':role,'input_sha256':sha256(args[0]).hexdigest(),
             'image_sha256':owner.image_sha256,'source_sha256':owner.admitted_source_sha256,
             'completed':False}
        entries.append(row)
        result=method(owner,*args,**kwargs)
        row['completed']=True
        output=result._arena if hasattr(result,'_arena') else result
        if type(output) is bytes:row['output_sha256']=sha256(output).hexdigest()
        return result
    return actual
for role,factory,name in (
        ('decode',decoder.NativeCoreJsonPositionDecoder,'decode_positioned'),
        ('canonical',canonicalizer.NativeJsonCanonicalizer,'canonicalize'),
        ('core',core.NativeCoreAdmission,'admit')):
    setattr(factory,name,observe(role,getattr(factory,name)))
fields=tuple(config['owner_fields'])
ref={'id':'installed','uri':'fixture:installed-original','sha256':sha256(raw).hexdigest()}
with helpers.native_helpers_scope(core_arm64_object_owner=fields):
    owners=helpers.require_core_arm64_composition(fields)
    checked,receipt,payload=service._admit_raw_core_artifact(
        raw,ref,'agent_candidate_import',with_source_map=True)
    assert checked.canonical_bytes==canonical
assert counts=={'decode':3,'canonical':1,'core':1}
assert [row['role'] for row in entries]==['decode','decode','canonical','decode','core']
assert all(row['completed'] for row in entries)
assert len(owners)==7 and 'compiler_sha256' in owners
mapping=json.loads(payload)
assert mapping['source_sha256']==sha256(raw).hexdigest()
assert mapping['core_sha256']==sha256(canonical).hexdigest()
assert mapping['native_intake_positions']==receipt['source_positions']
assert mapping['native_intake_positions']['arena_sha256']==entries[1]['output_sha256']
origin=next(row for row in mapping['nodes'] if row['path']=='/functions/1/return_loans/0')
assert origin['value']=='left' and raw[origin['byte_start']:origin['byte_end']]==b'"left"'
(case/'installed-map.json').write_bytes(payload)
report={'status':'INSTALLED_SIX_OWNER_POSITION_INTAKE_PASS','module_locations':locations,
        'owner_binding':owners,'receipt':receipt,'actual_counts':dict(counts),
        'actual_entries':entries,'raw_sha256':sha256(raw).hexdigest(),
        'canonical_sha256':sha256(canonical).hexdigest(),'map_sha256':sha256(payload).hexdigest(),
        'target_native_calls':0,'whole_backend_self_hosted':False}
(case/'installed-report.json').write_text(json.dumps(report,sort_keys=True,indent=2)+'\n')
print(json.dumps({'status':report['status'],'actual_counts':dict(counts),'module_count':len(locations)}))
'''
        (case / 'installed_child.py').write_text(child)
        result = command([sys.executable, '-I', '-B', '-c', child, str(installed), str(case)], 'installed-child')
        self.assertEqual(json.loads(result.stdout)['status'], 'INSTALLED_SIX_OWNER_POSITION_INTAKE_PASS')
        report = json.loads((case / 'installed-report.json').read_bytes())
        self.assertEqual(report['actual_counts'], {'decode': 3, 'canonical': 1, 'core': 1})
        self.assertEqual(report['receipt']['source_positions']['raw_input_sha256'], sha256(raw).hexdigest())
        self.assertEqual(report['module_locations'].keys(), module_pins.keys())
        self.write_record('position-installed-summary.json', {'scope': self.scope,
            'sdist_sha256': sha256(sdist.read_bytes()).hexdigest(),
            'wheel_sha256': sha256(wheel.read_bytes()).hexdigest(), 'report': report})

    def test_actual_complete_metadata_uses_original_five_entries_for_all_core_versions(self):
        observations = []
        for version in range(1, 10):
            document = simple_program(version)
            raw = ('\r\n' + json.dumps(document, indent=2).replace('\n', '\r\n') + '\r\n').encode()
            canonical = verify_program(document).canonical_bytes
            ref = {'id': str(version), 'uri': 'fixture:complete-original', 'sha256': sha256(raw).hexdigest()}
            with (helpers.native_helpers_scope(core_arm64_object_owner=self.owner_fields),
                  self.observe_entries() as (calls, entries), legacy.forbid_hosted_core(),
                  legacy.forbid_hosted_packet(), forbid_payload_parse(raw, canonical)):
                checked, receipt, legacy_payload, complete = _admit_raw_core_artifact(
                    raw, ref, 'agent_program', with_source_map=True, with_complete_source_map=True)
            self.assertEqual(calls, {'decode': 3, 'canonical': 1, 'core': 1})
            self.assertEqual(checked.canonical_bytes, canonical)
            self.assertEqual(complete['status'], 'complete')
            mapping = json.loads(complete['payload'])
            self.assertTrue(mapping['complete'])
            self.assertEqual(mapping['source_sha256'], sha256(raw).hexdigest())
            self.assertEqual(mapping['core_sha256'], checked.sha256)
            self.assertEqual(mapping['metadata_owner']['native_intake_positions'], receipt['source_positions'])
            self.assertEqual(receipt['source_positions']['arena_sha256'], entries[1]['output_sha256'])
            index = {row['id']: row for row in mapping['nodes']}
            for domain in ('source', 'core'):
                for path in ('/functions/0', '/functions/0/blocks/0',
                             '/functions/0/blocks/0/params/0', '/functions/0/blocks/0/term/values/0'):
                    self.assertIn(domain + ':' + path, index)
            self.assertTrue(any(row.get('relation') == 'definition_use' for row in index.values()))
            self.assertFalse(mapping['mapping_grants_admission'])
            self.assertFalse(mapping['mapping_grants_execution'])
            self.assert_positioned_intake(receipt, raw, checked, ref, legacy_payload, entries)
            observations.append({'version': version, 'receipt': receipt, 'mapping': mapping,
                                 'actual_entries': entries, 'counts': dict(calls)})
        self.write_record('complete-position-all-versions.json', {'scope': self.scope, 'rows': observations})

    def test_actual_complete_returned_loan_graph_has_no_hosted_replay(self):
        from hepta.hia_core_api import complete_map_for_live_core_intake
        from hepta.hia_complete_source_map import CompleteSourceMapUnavailable
        observed = []
        for version in (8, 9):
            document = choose_loan(version)
            raw = json.dumps(document, indent=2).encode()
            canonical = verify_program(document).canonical_bytes
            ref = {'id': 'complete-loan', 'uri': 'fixture:complete-loan', 'sha256': sha256(raw).hexdigest()}
            with (helpers.native_helpers_scope(core_arm64_object_owner=self.owner_fields),
                  self.observe_entries() as (calls, entries), legacy.forbid_hosted_core(),
                  forbid_payload_parse(raw, canonical)):
                checked, receipt, _, complete = _admit_raw_core_artifact(
                    raw, ref, 'agent_candidate_import', with_source_map=True, with_complete_source_map=True)
                with self.assertRaises(CompleteSourceMapUnavailable):
                    complete_map_for_live_core_intake(checked, raw)
            self.assertEqual(calls, {'decode': 3, 'canonical': 1, 'core': 1})
            mapping = json.loads(complete['payload'])
            index = {row['id']: row for row in mapping['nodes']}
            origin = index['source:/functions/1/return_loans/0']
            self.assertEqual(raw[origin['span']['byte_start']:origin['span']['byte_end']], b'"left"')
            self.assertTrue(any(row.get('relation') == 'returned_loan_parameter' for row in mapping['nodes'])
                            or any(row.get('relation') == 'returned_loan_origin' for row in mapping['nodes']))
            for row in mapping['nodes']:
                if row['kind'] == 'relation':
                    self.assertIn(row['from'], index)
                    self.assertIn(row['to'], index)
            observed.append({'version': version, 'mapping': mapping, 'receipt': receipt,
                             'actual_entries': entries})
        self.write_record('complete-position-returned-loans.json', {'scope': self.scope, 'rows': observed})

    def test_actual_mcp_publishes_complete_map_from_same_native_intake(self):
        rows = []
        for index, target in enumerate(legacy.TARGETS):
            label = 'complete-position-mcp-' + str(index)
            with (self.observe_entries() as (calls, entries), legacy.forbid_hosted_core(),
                  legacy.forbid_hosted_packet(), self.selected_mcp(label, target) as (service, session)):
                program, admitted = self.prepare_mcp(session)
                imported = [row for row in session.client.records if row.get('tool') == 'hia_candidate'][-1]['response']['result']
                diagnostic = session.read_json(imported['diagnostics'])
                receipt = diagnostic['raw_core_intake_observation']
                index_document = session.read_json(diagnostic['complete_source_map'])
                self.assertEqual(diagnostic['complete_source_mapping']['status'], 'complete')
                self.assertTrue(diagnostic['complete_source_mapping']['same_native_intake'])
                self.assertEqual(index_document['source_sha256'], receipt['raw_input_sha256'])
                self.assertEqual(index_document['core_sha256'], receipt['canonical_core_sha256'])
                self.assertEqual(index_document['metadata_owner']['native_intake_positions'], receipt['source_positions'])
                nodes = [node for page in index_document['pages'] for node in session.read_json(page)['nodes']]
                self.assertEqual(len(nodes), index_document['node_count'])
                self.assertTrue(any(row.get('relation') == 'definition_use' for row in nodes))
                self.assertEqual(admitted['hosted_scalar_object_owner_profile'], PROFILE)
                rows.append({'target': target, 'diagnostic': diagnostic, 'map_index': index_document,
                             'map_nodes': nodes, 'actual_entries': entries, 'counts': dict(calls)})
        self.write_record('complete-position-ordinary-mcp.json', {'scope': self.scope, 'rows': rows,
            'target_native_calls': 0, 'machine_refinement_claimed': False})


if __name__ == '__main__':
    unittest.main()
