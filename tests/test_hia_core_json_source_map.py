"""Original Core JSON locations across the SDK, hosted CLI and MCP."""
from contextlib import redirect_stdout
from copy import deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta import cli
from hepta.hia_core_api import verify_core, verify_core_with_map
from hepta.hia_core_json_source_map import core_json_locations, CoreSourceExpansionUnsupported
from hepta.hia_diagnostics import program_diagnostic, core_rejection
from hepta.hia_json_source_positions import ReferenceJsonPositions, source_positions, SourcePositionsUnavailable
from hepta.hia_program import HIAProgramRejected, verify_program
from tests.test_hia_agent_native_tools import AgentToolCase
from tests.test_hia_program import b, c, f, m, ret
from tests.test_hia_rejection_diagnostics import core_refusal_documents, actual_core_refusal
from tests.test_hia_typed_workspace_installed_pipeline import no_target_processes


def simple_program(version=9, operations=0):
    value = m(f('calculate', [('x', 'u8')], ['u8'], [], [
        b('entry', [('x', 'u8')], [c('value_'+str(index), 'u8', index % 256)
                                  for index in range(operations)], ret('x'))]))
    value['schema'] = 'hepta.hia.program.v'+str(version)
    return value


class CoreJsonSourceMapTests(unittest.TestCase):
    def test_all_primitive_versions_keep_the_same_canonical_core(self):
        for version in range(1, 10):
            with self.subTest(version=version), no_target_processes():
                raw = ('\r\n'+json.dumps(simple_program(version), indent=2).replace('\n', '\r\n')+'\r\n').encode()
                checked, mapping = verify_core_with_map(raw, source_name='original.json')
                self.assertEqual(checked.canonical_bytes, verify_program(raw).canonical_bytes)
                self.assertEqual(mapping['core_sha256'], checked.sha256)
                self.assertEqual(mapping['source_sha256'], sha256(raw).hexdigest())
                self.assertEqual(mapping['schema'], 'hepta.hia.core-source-map.v1')
                self.assertFalse(mapping['mapping_grants_admission'])
                paths = {row['path']: row for row in mapping['nodes']}
                self.assertIn('/functions/0/blocks/0/term/values/0', paths)
                for path in ('/functions/0', '/functions/0/blocks/0',
                             '/functions/0/params/0', '/functions/0/blocks/0/params/0'):
                    span = paths[path]
                    self.assertIsInstance(json.loads(raw[span['byte_start']:span['byte_end']]), str)

    def test_reference_export_retains_original_unicode_and_escaped_keys(self):
        raw = '{\r\n"é":["😀",null],"\\u0061":true,"/~":-0}'.encode()
        positions = ReferenceJsonPositions(raw)
        for path, token in [('/é/0', '"😀"'.encode()), ('/a', b'true'), ('/~1~0', b'-0')]:
            span = positions.span(path)
            self.assertEqual(raw[span['byte_start']:span['byte_end']], token)
            self.assertEqual(span['byte_start'], raw.index(token))
        span = positions.span('/a', key=True)
        self.assertEqual(raw[span['byte_start']:span['byte_end']], b'"\\u0061"')

    def test_position_selection_never_falls_back_after_a_native_selection(self):
        with patch('hepta.hia_json_source_positions.ReferenceJsonPositions', side_effect=AssertionError('fallback')):
            with patch.dict('os.environ', {'HEPTA_HIA_JSON_DECODE_MANIFEST': '/unavailable-owner'}):
                with self.assertRaises(SourcePositionsUnavailable):
                    source_positions(b'{}')
            with patch.dict('os.environ', {'HEPTA_HIA_JSON_SOURCE_POSITIONS_MANIFEST': '/missing-position-owner'}):
                with self.assertRaises(OSError):
                    source_positions(b'{}')

    def test_position_owner_failure_preserves_the_actual_core_refusal(self):
        name, document = next(core_refusal_documents())
        error = actual_core_refusal(document)
        raw = json.dumps(document).encode()
        artifact = {'id': 'input', 'uri': 'hia://artifacts/input', 'sha256': sha256(raw).hexdigest()}
        with patch.dict('os.environ', {'HEPTA_HIA_JSON_SOURCE_POSITIONS_MANIFEST': '/missing-position-owner'}):
            record = core_rejection(error, raw, source_artifact=artifact)
        self.assertEqual(record['diagnostic']['code'], error.code)
        self.assertEqual(record['diagnostic']['source_mapping']['status'], 'failed')
        self.assertIsNone(record['diagnostic']['span'])
        self.assertFalse(record['accepted'])
        self.assertNotIn('core_sha256', record)

    def test_empty_position_or_json_owner_never_enters_reference_positions(self):
        for selector in ('HEPTA_HIA_JSON_SOURCE_POSITIONS_MANIFEST',
                         'HEPTA_HIA_JSON_DECODE_MANIFEST',
                         'HEPTA_HIA_JSON_PREFLIGHT_MANIFEST'):
            with self.subTest(selector=selector):
                with (patch.dict('os.environ', {selector: ''}),
                      patch('hepta.hia_json_source_positions.ReferenceJsonPositions',
                            side_effect=AssertionError('reference position fallback'))):
                    with self.assertRaises(ValueError):
                        source_positions(b'{}')

    def test_mapping_rejects_a_different_or_forged_admitted_core(self):
        from hepta.hia_core_json_source_map import mapping_for_admitted_core
        from hepta.hia_program import VerifiedProgram
        raw = json.dumps(simple_program()).encode()
        other = verify_program(simple_program(operations=1))
        for claimed in (other, VerifiedProgram(b'{}')):
            with self.subTest(claimed=claimed.canonical_bytes), no_target_processes():
                with self.assertRaises(ValueError):
                    mapping_for_admitted_core(claimed, raw, 'original.json')

    def test_closed_native_intake_never_replays_raw_or_maps_an_extra_owner(self):
        from hepta.hia_core_json_source_map import mapping_for_admitted_core
        from hepta import hia_native_helpers as helpers
        raw = json.dumps(simple_program()).encode()
        checked = verify_program(raw)
        for selected in ({}, {'HEPTA_HIA_JSON_SOURCE_POSITIONS_MANIFEST': '/unused-extra-owner'}):
            with self.subTest(selected=bool(selected)):
                with (patch.dict('os.environ', selected),
                      patch.object(helpers, 'core_json_arm64_composition_selected', return_value=True),
                      patch.object(helpers, 'current_core_json_intake', return_value=None),
                      patch('hepta.hia_program.verify_program', side_effect=AssertionError('Core admission replay')),
                      patch('hepta.hia_core_json_source_map.source_positions', side_effect=AssertionError('extra position entry')),
                      patch('json.loads', side_effect=AssertionError('host JSON parse'))):
                    with self.assertRaises(SourcePositionsUnavailable):
                        mapping_for_admitted_core(checked, raw, 'original.json')

    def test_composite_paths_are_not_guessed_as_primitive_origins(self):
        raw = b'{"schema":"hepta.hia.composite.v1","functions":[]}'
        with self.assertRaises(CoreSourceExpansionUnsupported):
            core_json_locations(ReferenceJsonPositions(raw))

    def test_sdk_and_cli_keep_exact_duplicate_value_and_loan_locations(self):
        with tempfile.TemporaryDirectory(prefix='hia-core-json-map-') as folder:
            path = Path(folder)/'original.json'
            for name, document in core_refusal_documents():
                raw = json.dumps(document, indent=2).encode()
                path.write_bytes(raw)
                with self.subTest(context=name), no_target_processes():
                    with self.assertRaises(HIAProgramRejected) as refusal:
                        verify_core(raw, source_name=str(path))
                    expected = program_diagnostic(refusal.exception)
                    stream = io.StringIO()
                    with redirect_stdout(stream):
                        status = cli._reference_hia_main(['verify', str(path)])
                    self.assertEqual(status, 2)
                    actual = json.loads(stream.getvalue())['diagnostics'][0]
                    self.assertEqual(actual, expected)
                    self.assertEqual(actual['source_mapping']['status'], 'located')
                    if name == 'function':
                        self.assertEqual(actual['span']['path'], '/functions/1')
                        self.assertEqual(actual['related'][0]['path'], '/functions/0')
                    elif name == 'value':
                        self.assertEqual(actual['span']['path'], '/functions/0/blocks/0/ops/0/out/0')
                    else:
                        self.assertEqual(actual['span']['path'], '/functions/0/blocks/0/ops/2')
                        self.assertEqual({row['value'] for row in actual['related']}, {'owner', 'reader'})


class AgentCoreJsonSourceMapTests(AgentToolCase):
    def freeze(self):
        self.session.freeze({'schema': 'hepta.hia.agent.workload.v1',
            'cases': [{'function': 'calculate', 'arguments': [0]}],
            'warmup_iterations': 0, 'repetitions': 1})

    def test_accepted_map_pages_bind_original_source_and_same_sdk_core(self):
        self.freeze()
        raw = json.dumps(simple_program(operations=1400), indent=2).encode()
        source = self.service.store.put(raw, 'input')
        request = self.session.arguments(change={'kind': 'import', 'format': 'core-json', 'source': source})
        with no_target_processes():
            response = self.client.result('hia_candidate', request)
            checked, expected = verify_core_with_map(raw, source_name=source['uri'])
        self.assertEqual(self.session.read(response['candidate']), checked.canonical_bytes)
        diagnostics = self.session.read_json(response['diagnostics'])
        index_raw = self.session.read(diagnostics['source_map'])
        self.assertLessEqual(len(index_raw), 256*1024)
        index = json.loads(index_raw)
        self.assertEqual(index['schema'], 'hepta.hia.core-source-map-index.v1')
        self.assertEqual(index['source_sha256'], sha256(raw).hexdigest())
        self.assertEqual(index['core_sha256'], checked.sha256)
        self.assertFalse(index['mapping_grants_admission'])
        self.assertTrue(index['complete'])
        self.assertGreater(len(index['pages']), 1)
        rows = []
        for reference in index['pages']:
            body = self.session.read(reference)
            self.assertLessEqual(len(body), 256*1024)
            page = json.loads(body)
            self.assertEqual(page['schema'], 'hepta.hia.core-source-map-page.v1')
            self.assertEqual(page['source_sha256'], sha256(raw).hexdigest())
            self.assertEqual(page['core_sha256'], checked.sha256)
            rows.extend(page['nodes'])
        self.assertEqual(rows, expected['nodes'])
        self.assertEqual(index['node_count'], len(rows))
        with no_target_processes():
            replay = self.client.result('hia_candidate', deepcopy(request))
        self.assertEqual(replay, response)

    def test_mcp_refusals_share_sdk_positions_and_related_loan_definitions(self):
        self.freeze()
        for name, document in core_refusal_documents():
            raw = json.dumps(document, indent=2).encode()
            source = self.service.store.put(raw, 'input')
            request = self.session.arguments(change={'kind': 'import', 'format': 'core-json', 'source': source})
            with self.subTest(context=name), no_target_processes():
                with self.assertRaises(HIAProgramRejected) as refusal:
                    verify_core(raw, source_name=source['uri'])
                expected = program_diagnostic(refusal.exception)
                response = self.client.call('hia_candidate', request, expected_status='rejected')
                details = self.session.read_json(response['error']['details_artifact'])
                actual = details['diagnostic']
                for key, value in expected.items():
                    self.assertEqual(actual[key], value)
                self.assertFalse(details['accepted'])
                self.assertFalse(details['native_artifact_created'])
                self.assertNotIn('core_sha256', details)


class CoreJsonDiagnosticRebindingTests(unittest.TestCase):
    def _original_refusal(self):
        _name, document = next(core_refusal_documents())
        original = json.dumps(document, indent=2).encode()
        changed = ("\n\n" + json.dumps(document, indent=4) + "\n").encode()
        with self.assertRaises(HIAProgramRejected) as caught:
            verify_core(original, source_name="old.json")
        error = caught.exception
        self.assertIsNotNone(program_diagnostic(error)["span"])
        self.assertNotEqual(original, changed)
        return error, changed

    def _unavailable_rebind(self, failure, expected_status):
        with no_target_processes():
            error, changed = self._original_refusal()
            original = (error.code, str(error), deepcopy(error.location),
                        deepcopy(error.related_values))
            artifact = {"id": "current", "uri": "hia://artifacts/current",
                        "sha256": sha256(changed).hexdigest()}
            with patch("hepta.hia_core_json_source_map.source_positions", side_effect=failure):
                result = core_rejection(error, changed, source_artifact=artifact)
        diagnostic = result["diagnostic"]
        self.assertEqual((error.code, str(error), error.location, error.related_values), original)
        self.assertEqual(diagnostic["source_name"], artifact["uri"])
        self.assertEqual(diagnostic["source_sha256"], sha256(changed).hexdigest())
        self.assertEqual(diagnostic["source_bytes"], len(changed))
        self.assertEqual(diagnostic["source_mapping"]["status"], expected_status)
        self.assertIsNone(diagnostic["line"])
        self.assertIsNone(diagnostic["column"])
        self.assertIsNone(diagnostic["span"])
        self.assertEqual(diagnostic["related"], [])
        self.assertFalse(result["accepted"])
        self.assertFalse(result["native_artifact_created"])
        self.assertNotIn("core_sha256", result)

    def test_rebinding_refusal_discards_previous_spans_when_owner_unavailable(self):
        self._unavailable_rebind(SourcePositionsUnavailable("selected position owner unavailable"),
                                 "unavailable")

    def test_rebinding_refusal_discards_previous_spans_when_mapper_fails(self):
        self._unavailable_rebind(RuntimeError("selected position owner failed"), "failed")

    def test_successful_rebinding_uses_exact_current_positions(self):
        with no_target_processes():
            error, changed = self._original_refusal()
            original_span = deepcopy(program_diagnostic(error)["span"])
            artifact = {"id": "current", "uri": "hia://artifacts/current",
                        "sha256": sha256(changed).hexdigest()}
            with self.assertRaises(HIAProgramRejected) as caught:
                verify_core(changed, source_name=artifact["uri"])
            expected = program_diagnostic(caught.exception)
            actual = core_rejection(error, changed, source_artifact=artifact)["diagnostic"]
        for key, value in expected.items():
            self.assertEqual(actual[key], value)
        self.assertNotEqual(actual["span"], original_span)
        self.assertEqual(actual["source_mapping"]["status"], "located")


if __name__ == '__main__':
    unittest.main()
