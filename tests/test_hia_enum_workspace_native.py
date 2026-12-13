"""Actual workspace-v7 HIA owners and an independent finite ELF consumer.
The compiler cold receipt admits that compiler. This separate development gate
does not issue a whole-source, all-input soundness, or deployment claim.
"""
from __future__ import annotations
import argparse
from contextlib import ExitStack
import copy
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import subprocess
import time
import unittest
from unittest.mock import patch
from hepta import hia_enum_workspace_json_native as pipeline
from hepta import hia_chain_workspace_json_native as old_chain
from hepta.hia_core_admission_native import installed_core_admission
from hepta.hia_core_module_graph_native import installed_module_graph
from hepta.hia_nominal_program_native import SELECTOR, PIN_SELECTOR
from hepta.hia_program import HIAProgramRejected
from tests.hia_enum_workspace_cases import mixed_widths, positive_cases, negative_cases, width_case

ROOT = Path(__file__).resolve().parents[1]
COMPONENT = None
OUTPUT = None
OBSERVATIONS = []

def wire(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()
def encoded(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2) + '\n').encode()
def write_new(path, raw):
    with path.open('xb') as stream:
        stream.write(raw)
def pin(raw):
    return {'bytes': len(raw), 'sha256': sha256(raw).hexdigest()}
def allocation(raw):
    _, nm, nt, ni, nx, nr, nf, ne, nd, fields, *_ = struct.unpack_from('<16Q', raw)
    size = 80 + 8 * (nm + nt + ni + nr + ne)
    return size, size + 8 * (nt + nf + nm + nd)

def text_section(raw):
    if raw[:7] != b'\x7fELF\x02\x01\x01' or len(raw) < 64:
        raise AssertionError('independent ELF parser requires little-endian ELF64')
    header = struct.unpack_from('<HHIQQQIHHHHHH', raw, 16)
    if header[0:3] != (3, 62, 1) or header[10] != 64:
        raise AssertionError('independent ELF shared header differs')
    offset, count, names_at = header[5], header[11], header[12]
    if not 0 < count <= 128 or not names_at < count or offset + count * 64 > len(raw):
        raise AssertionError('independent ELF section table range')
    rows = [struct.unpack_from('<IIQQQQIIQQ', raw, offset + i * 64) for i in range(count)]
    names = rows[names_at]
    if names[4] + names[5] > len(raw):
        raise AssertionError('independent ELF string table range')
    strings = raw[names[4]:names[4] + names[5]]
    chosen = []
    for row in rows:
        if row[0] >= len(strings):
            raise AssertionError('independent section name range')
        end = strings.find(b'\0', row[0])
        if end < 0:
            raise AssertionError('independent section name terminator')
        if strings[row[0]:end] == b'.text':
            chosen.append(row)
    if len(chosen) != 1:
        raise AssertionError('one actual text section required')
    row = chosen[0]
    if row[1] != 1 or row[2] & 1 or not row[2] & 4 or row[4] + row[5] > len(raw):
        raise AssertionError('text must be bounded executable and nonwritable')
    return raw[row[4]:row[4] + row[5]]

class EnumWorkspaceNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if type(COMPONENT) is not dict or set(COMPONENT) != {
                'schema', 'roles', 'nominal', 'public', 'legacy_v6',
                'compiler_cold_report_sha256', 'compiler_cold_source_head'}:
            raise ValueError('closed explicit native component configuration required')
        if COMPONENT['schema'] != 'hepta.audit.enum-workspace-components.v1':
            raise ValueError('unknown component configuration')
        roles = COMPONENT['roles']
        if set(roles) != {'framing', 'types', 'functions', 'materializer', 'exports', 'primitive'}:
            raise ValueError('all six exact native roles are required')
        cls.owners = {
            'native_facts': pipeline.installed_typed_json_facts(roles['framing']),
            'native_types': pipeline.installed_enum_types(roles['types']),
            'native_functions': installed_module_graph(roles['functions']),
            'native_materializer': pipeline.installed_typed_json_materializer(roles['materializer']),
            'native_projector': pipeline.installed_typed_json_projector(roles['exports']),
            'native_admission': installed_core_admission(roles['primitive']),
        }
        cls.selections = {}
        for label in ('nominal', 'public'):
            row = COMPONENT[label]
            if type(row) is not dict or set(row) != {'path', 'sha256'}:
                raise ValueError('exact immutable selection path and digest required')
            path = Path(row['path'])
            raw = path.read_bytes()
            if sha256(raw).hexdigest() != row['sha256']:
                raise ValueError('selection bytes differ: ' + label)
            cls.selections[label] = (path, raw)
        cls.output = Path(OUTPUT)
        cls.output.mkdir(mode=0o700)
        cls.consumer = cls.output / 'independent-consumer'
        cls.command_serial = 0
        cls.run_command('consumer-build', ['/usr/bin/gcc', '-std=c11', '-O2', '-Wall',
            '-Wextra', '-Werror', str(ROOT / 'tests/fixtures/hia_enum_workspace_consumer.c'),
            '-ldl', '-o', str(cls.consumer)], timeout=30)

    @classmethod
    def tearDownClass(cls):
        for label, (path, raw) in cls.selections.items():
            if path.read_bytes() != raw:
                raise AssertionError('selected manifest changed: ' + label)

    @classmethod
    def run_command(cls, label, command, *, timeout=30):
        cls.command_serial += 1
        prefix = cls.output / (str(cls.command_serial).zfill(3) + '-' + label)
        started = time.monotonic_ns()
        process = subprocess.run(command, cwd=ROOT, stdin=subprocess.DEVNULL,
                                 stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                                 timeout=timeout, check=False)
        record = {'label': label, 'argv': command, 'returncode': process.returncode,
                  'wall_elapsed_ns': time.monotonic_ns() - started, 'deadline_seconds': timeout,
                  'stdout': pin(process.stdout), 'stderr': pin(process.stderr)}
        write_new(prefix.with_suffix('.stdout'), process.stdout)
        write_new(prefix.with_suffix('.stderr'), process.stderr)
        write_new(prefix.with_suffix('.json'), encoded(record))
        if process.returncode:
            raise AssertionError(str(record) + '\n' + process.stderr.decode('utf-8', errors='replace'))
        return process.stdout, record

    def observe_link(self, name, document):
        raw = wire(document)
        directory = self.output / name
        directory.mkdir(mode=0o700)
        buffers = {'workspace.json': raw}
        observed = {'name': name, 'input': pin(raw), 'source_profile': 'workspace-v7',
                    'new_language_qualified_by_compiler_cold': False, 'completed': False}
        owners = self.owners
        real_facts = owners['native_facts'].capture
        real_types = owners['native_types'].run
        real_functions = owners['native_functions'].run
        real_material = owners['native_materializer'].materialize
        real_project = owners['native_projector'].project
        import hepta.hia_sealed_execution as execution
        real_run = execution._run
        from hepta import hia_program_composite as hosted_composite
        def facts(data):
            result = real_facts(data)
            buffers['type-facts.bin'], buffers['function-facts.bin'] = result
            return result
        def types(data):
            result = real_types(data)
            buffers['type-reply.bin'] = result
            return result
        def functions(data):
            result = real_functions(data)
            buffers['function-reply.bin'] = result
            return result
        def material(*args):
            result = real_material(*args)
            buffers['nominal.json'], buffers['export-selector.bin'] = result
            return result
        def project(raw, selector):
            buffers['unprojected-core.json'] = raw
            result = real_project(raw, selector)
            buffers['linked-core.json'] = result
            return result
        def nominal_run(*args, **kwargs):
            result, capture = real_run(*args, **kwargs)
            self.assertEqual(pin(result), {'bytes': capture['stdout_bytes'],
                                          'sha256': capture['stdout_sha256']})
            label = kwargs.get('argv0')
            self.assertIn(label, ('hia-admit-agent-json', 'hia-verify-core-json'))
            key = label + '.stdout'
            self.assertNotIn(key, buffers)
            buffers[key] = result
            return result, capture
        try:
            with ExitStack() as stack:
                for obj, method, wrapper in (
                        (owners['native_facts'], 'capture', facts),
                        (owners['native_types'], 'run', types),
                        (owners['native_functions'], 'run', functions),
                        (owners['native_materializer'], 'materialize', material),
                        (owners['native_projector'], 'project', project),
                        (execution, '_run', nominal_run)):
                    stack.enter_context(patch.object(obj, method, wrapper))
                stack.enter_context(patch.object(hosted_composite, 'elaborate_program',
                    side_effect=AssertionError('hosted nominal fallback is forbidden')))
                core, receipt = pipeline.link_enum_workspace_json(raw, **owners,
                                                                 nominal_timeout_seconds=30)
            self.assertEqual([row['stage'] for row in receipt['stages']],
                             ['framing', 'types', 'functions', 'materializer', 'nominal', 'exports', 'primitive'])
            self.assertEqual(receipt['nominal_profile'], 4)
            self.assertTrue(receipt['enum_identity_and_payload_rules_checked_by_native_nominal_owner'])
            for flag in ('host_type_or_function_resolver', 'host_nominal_or_primitive_fallback',
                         'fresh_cold_qualified', 'single_native_executable_pipeline'):
                self.assertFalse(receipt[flag])
            self.assertEqual(json.loads(core)['exports'], ['main'])
            self.assertEqual(json.loads(core)['schema'], 'hepta.hia.program.v8')
            self.assertEqual(buffers['type-facts.bin'][:8], b'HIATYP07')
            self.assertEqual(buffers['type-reply.bin'][:8], b'HIATYR07')
            buffers['link-receipt.json'] = encoded(receipt)
            observed.update(accepted=True, completed=True, status=receipt['status'])
            return core, receipt, buffers, directory
        except Exception as error:
            observed.update(accepted=False, error_type=type(error).__name__, error=str(error))
            if hasattr(error, 'typed_json_capture'):
                observed['native_stage_capture'] = error.typed_json_capture
            if hasattr(error, 'capture'):
                observed['native_nominal_refusal'] = error.capture
            raise
        finally:
            observed['buffers'] = {name: pin(data) for name, data in buffers.items()}
            for filename, data in buffers.items():
                write_new(directory / filename, data)
            write_new(directory / 'observation.json', encoded(observed))
            OBSERVATIONS.append(observed)

    def test_all_positive_enums_reach_native_objects_and_independent_C(self):
        from hepta.hia_program_selfhost import build_program_selfhost
        from hepta import hia_program_native as hosted_emitter
        from hepta.hia_program_composite import _Types
        for name, document, profile in positive_cases():
            with self.subTest(case=name):
                core, receipt, buffers, directory = self.observe_link(name, document)
                composite = json.loads(buffers['nominal.json'])
                widths = [len(_Types(composite['types'], recursive_chain=True).resolve(row['name']).flat)
                          for row in composite['types']]
                self.assertEqual(widths, [4, 3] if name == 'nested' else
                                 [1] if profile == 'payloadless' else [6] if profile == 'six' else [3])
                object_path = directory / 'subject.o'
                selection = COMPONENT['public']
                with patch.object(hosted_emitter, 'emit_program_machine',
                                  side_effect=AssertionError('hosted machine production is forbidden')), \
                        patch.object(hosted_emitter, '_emit_program_machine_with_encoding',
                                     side_effect=AssertionError('hosted machine implementation is forbidden')), \
                        patch.object(hosted_emitter, 'build_program_machine',
                                     side_effect=AssertionError('hosted machine build is forbidden')):
                    report = build_program_selfhost(core, object_path, manifest=selection['path'],
                        manifest_sha256=selection['sha256'], timeout_seconds=30)
                self.assertTrue(report['ok'])
                raw_object = object_path.read_bytes()
                self.assertEqual(raw_object[:7], b'\x7fELF\x02\x01\x01')
                self.assertEqual(struct.unpack_from('<HH', raw_object, 16), (1, 62))
                write_new(directory / 'object-receipt.json', encoded(report))
                shared = directory / 'subject.so'
                _, link = self.run_command(name + '-link', ['/usr/bin/ld', '-shared', '-z', 'noexecstack',
                                                              '-o', str(shared), str(object_path)])
                original_shared = shared.read_bytes()
                text = text_section(original_shared)
                output, run = self.run_command(name + '-consumer',
                                               [str(self.consumer), str(shared), profile])
                actual = json.loads(output)
                self.assertIs(actual['passed'], True)
                self.assertEqual(actual['calls'], 1024)
                self.assertEqual(len(actual['observations']), 1024)
                self.assertEqual({row['low_u8'] for row in actual['observations']}, set(range(256)))
                self.assertEqual(len({row['argument_u64'] for row in actual['observations']}), 1024)
                self.assertTrue(all(row['full_rax_u64'] == row['expected_u64']
                                    for row in actual['observations']))
                self.assertEqual(bytes.fromhex(actual['loaded_text_before_hex']), text)
                self.assertEqual(bytes.fromhex(actual['loaded_text_after_hex']), text)
                self.assertTrue(actual['loaded_rx_before'] and actual['loaded_rx_after'])
                self.assertEqual(shared.read_bytes(), original_shared)
                self.assertEqual(object_path.read_bytes(), raw_object)
                write_new(directory / 'consumer.json', output)
                write_new(directory / 'delivery.json', encoded({
                    'object': pin(raw_object), 'linked_shared': pin(original_shared), 'text': pin(text),
                    'external_linker': link, 'external_C_consumer': run,
                    'nominal_layout_slots': widths, 'whole_object_bytes_preserved': True,
                    'whole_linked_text_before_after_equal': True, 'finite_calls': 1024,
                    'all_input_soundness_proved': False, 'target': 'x86_64-unknown-linux-gnu'}))

    def test_invalid_nominal_and_type_programs_refuse_before_object_publication(self):
        for name, document, stage in negative_cases():
            with self.subTest(case=name):
                with self.assertRaises((pipeline.TypedJsonRejected, HIAProgramRejected)) as caught:
                    self.observe_link(name, document)
                error = caught.exception
                self.assertEqual(error.typed_json_capture['failed_stage'], stage)
                self.assertFalse((self.output / name / 'subject.o').exists())
                self.assertNotIn('primitive', [row['stage'] for row in error.typed_json_capture['completed_stages']])
                if stage == 'nominal':
                    self.assertNotEqual(error.capture['admission']['returncode'], 0)
                    self.assertEqual(error.capture['diagnostic']['returncode'], 2)

    def test_enum_tag_is_counted_in_both_retained_flat_signature_limits(self):
        for position, bound in (('params', 16), ('returns', 6)):
            for width in (bound, bound + 1):
                with self.subTest(position=position, flat_slots=width):
                    facts, _ = self.owners['native_facts'].capture(wire(width_case(position, width)))
                    size, scratch = allocation(facts)
                    source = ctypes.create_string_buffer(facts, len(facts))
                    output = ctypes.create_string_buffer(b'\xa5' * (size + 64), size + 64)
                    state = ctypes.create_string_buffer(b'\x6b' * (scratch + 64), scratch + 64)
                    code = int(self.owners['native_types']._entry(
                        source, len(facts), output, size, state, scratch))
                    self.assertEqual(source.raw, facts)
                    self.assertEqual(output.raw[size:], b'\xa5' * 64)
                    self.assertEqual(state.raw[scratch:], b'\x6b' * 64)
                    if width == bound:
                        self.assertEqual(code, size)
                        self.assertEqual(output.raw[:8], b'HIATYR07')
                    else:
                        self.assertEqual(code, 0xffffffec)
                        self.assertEqual(output.raw, b'\xa5' * (size + 64))
                    OBSERVATIONS.append({'name': position + '-' + str(width),
                        'scope': 'NATIVE_TYPE_POLICY_ONLY', 'completed': True,
                        'flat_slots_including_tag': width, 'accepted': width == bound,
                        'returncode': code, 'all_output_and_tail_canaries_checked': True})

    def test_v7_magic_and_schema_are_separate_from_unchanged_v6(self):
        old = COMPONENT['legacy_v6']
        if set(old) != {'framing', 'types', 'materializer'}:
            raise AssertionError('separate unchanged v6 owners required')
        old_types = old_chain.installed_chain_types(old['types'])
        old_facts = old_chain.installed_typed_json_facts(old['framing'])
        facts, _ = self.owners['native_facts'].capture(wire(mixed_widths()))
        with self.assertRaises(Exception) as old_refusal:
            old_types.run(facts)
        self.assertIn('invalid normalized typed facts', str(old_refusal.exception))
        with self.assertRaises(old_chain.TypedJsonRejected):
            old_facts.capture(wire(mixed_widths()))
        for version in range(2, 7):
            with self.subTest(version=version), self.assertRaises(pipeline.TypedJsonRejected):
                self.owners['native_types'].run(('HIATYP0' + str(version)).encode() + facts[8:])
        from tests.hia_chain_workspace_cases import three_modules
        old_document = three_modules()
        prior_facts, prior_graph = old_facts.capture(wire(old_document))
        self.assertEqual(prior_facts[:8], b'HIATYP06')
        self.assertEqual(old_types.run(prior_facts)[:8], b'HIATYR06')
        with self.assertRaises(pipeline.TypedJsonRejected):
            self.owners['native_facts'].capture(wire(old_document))
        upgraded = copy.deepcopy(old_document)
        upgraded['schema'] = 'hepta.hia.core-workspace.v7'
        new_facts, new_graph = self.owners['native_facts'].capture(wire(upgraded))
        self.assertEqual(new_facts[8:], prior_facts[8:])
        self.assertEqual(new_graph, prior_graph)
        self.assertEqual(self.owners['native_types'].run(new_facts)[8:], old_types.run(prior_facts)[8:])
        OBSERVATIONS.append({'name': 'version-isolation-and-original-v6-chain',
            'completed': True, 'old_v6_sources_reused_explicitly': True,
            'five_old_magic_refusals': True, 'original_v6_chain_type_reply_identical': True,
            'whole_old_v2_v6_suite_rerun': False})

    def test_materializer_requires_complete_v7_reply_and_exact_occurrence_identities(self):
        raw = wire(mixed_widths())
        typed, graph = self.owners['native_facts'].capture(raw)
        tr = self.owners['native_types'].run(typed)
        gr = self.owners['native_functions'].run(graph)
        for version in range(2, 7):
            with self.subTest(version=version), self.assertRaises(pipeline.TypedJsonRejected):
                self.owners['native_materializer'].materialize(
                    raw, ('HIATYR0' + str(version)).encode() + tr[8:], gr)
        _, nm, nt, ni, nx, nr = struct.unpack_from('<8s5Q', tr)
        for bad in (0, 17, 4095, 4096 + nt):
            changed = bytearray(tr)
            struct.pack_into('<Q', changed, 80 + 8 * (nm + nt + ni), bad)
            with self.subTest(identity=bad), self.assertRaises(pipeline.TypedJsonRejected):
                self.owners['native_materializer'].materialize(raw, bytes(changed), gr)
        OBSERVATIONS.append({'name': 'exact-v7-materializer-replies', 'completed': True,
                             'old_reply_versions_refused': 5, 'invalid_identities_refused': 4})

    def test_decoded_duplicate_fields_and_open_envelopes_are_rejected_before_type_owner(self):
        raw = wire(mixed_widths())
        marker = b'"kind":"enum"'
        self.assertIn(marker, raw)
        duplicates = [b'{"entry":"app",' + raw[1:],
                      raw.replace(marker, b'"kind":"enum","kind":"enum"', 1),
                      raw.replace(marker, b'"kind":"enum","\\u006bind":"enum"', 1)]
        for bad in duplicates:
            with self.subTest(input=sha256(bad).hexdigest()), \
                    patch.object(self.owners['native_types'], 'run',
                                 side_effect=AssertionError('type owner reached duplicate JSON')), \
                    self.assertRaises(pipeline.TypedJsonRejected) as caught:
                pipeline.link_enum_workspace_json(bad, **self.owners)
            self.assertEqual(caught.exception.stage, 'framing')
        document = mixed_widths()
        document['modules'][2]['core']['types'][0]['unexpected'] = 1
        with self.assertRaises(pipeline.TypedJsonRejected) as caught:
            self.owners['native_facts'].capture(wire(document))
        self.assertEqual(caught.exception.stage, 'framing')
        OBSERVATIONS.append({'name': 'closed-and-decoded-duplicate-JSON', 'completed': True,
                             'duplicate_refusals': 3, 'open_enum_refusals': 1})

    def test_nominal_refusal_prevents_projection_and_primitive_admission(self):
        document = next(value for name, value, stage in negative_cases()
                        if name == 'stored_mutbuf_payload')
        with patch.object(self.owners['native_projector'], 'project',
                          side_effect=AssertionError('projection preceded nominal')), \
                patch.object(self.owners['native_admission'], 'admit',
                             side_effect=AssertionError('primitive preceded nominal')), \
                self.assertRaises(HIAProgramRejected) as caught:
            pipeline.link_enum_workspace_json(wire(document), **self.owners)
        self.assertEqual(caught.exception.typed_json_capture['failed_stage'], 'nominal')
        self.assertEqual(caught.exception.capture['diagnostic']['returncode'], 2)
        OBSERVATIONS.append({'name': 'mandatory-nominal-before-erasure', 'completed': True,
                             'original_refusal': str(caught.exception)})

def main():
    global COMPONENT, OUTPUT
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--component', type=Path, required=True)
    parser.add_argument('--output', type=Path, required=True)
    parser.add_argument('--result', type=Path, required=True)
    args = parser.parse_args()
    inherited = [key for key in os.environ if key.startswith(('HEPTA_HIA_', 'HIA_SAFE_CORE_ARTIFACT_'))]
    if inherited:
        raise ValueError('qualification refuses inherited HIA selectors: ' + ','.join(sorted(inherited)))
    raw_config = args.component.read_bytes()
    COMPONENT, OUTPUT = json.loads(raw_config), args.output
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(EnumWorkspaceNativeTests)
    expected = 7
    if suite.countTestCases() != expected:
        raise ValueError('finite qualification method inventory differs')
    selection = COMPONENT['nominal']
    started = time.monotonic_ns()
    with patch.dict(os.environ, {SELECTOR: selection['path'], PIN_SELECTOR: selection['sha256']}):
        result = unittest.TextTestRunner(verbosity=2).run(suite)
    if args.component.read_bytes() != raw_config:
        raise ValueError('qualification component configuration changed')
    report = {'schema': 'hepta.hia.enum-workspace-native-development-tests.v1',
              'scope': 'FINITE_EXPLICIT_V7_COMPONENT_AND_X86_64_CONSUMER',
              'passed': result.wasSuccessful() and result.testsRun == expected
                        and not result.skipped and not result.expectedFailures
                        and not result.unexpectedSuccesses,
              'tests_run': result.testsRun, 'expected_methods': expected,
              'skipped': result.skipped, 'failures': [(str(t), text) for t, text in result.failures],
              'errors': [(str(t), text) for t, text in result.errors],
              'wall_elapsed_ns': time.monotonic_ns() - started,
              'components': pin(raw_config), 'observations': OBSERVATIONS,
              'new_language_qualified_by_compiler_cold': False,
              'whole_source_cold_qualified': False, 'whole_language_qualified': False,
              'single_native_executable_pipeline': False, 'production_activated': False}
    write_new(args.result, encoded(report))
    return 0 if report['passed'] else 1

if __name__ == '__main__':
    raise SystemExit(main())
