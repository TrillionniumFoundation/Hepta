"""Source controls for the complete current MCP author profile."""
from __future__ import annotations

import ast
from copy import deepcopy
import importlib.util
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from tools import hia_mcp_author_closure as authors
from tools import qualify_hia_mcp_author_closure as admission
from tools import generate_hia_mcp_json_decode as wire
from tools import generate_hia_json_decode as ordinary
from tools import hia_mcp_service_tool_ordinals as ordinals

ROOT = Path(__file__).resolve().parents[1]


class CurrentMcpAuthorSourceTests(unittest.TestCase):
    def test_contract_reproduces_complete_current_source_domain(self):
        raw = (ROOT / admission.MANIFEST).read_bytes()
        self.assertEqual(raw, admission.encoded(admission.build_manifest(ROOT)))

    def test_runtime_adapters_and_self_references_are_external(self):
        files, _ = admission.source_domain(ROOT)
        self.assertFalse(set(admission.EXTERNAL_ADAPTERS) & set(files))
        self.assertNotIn(admission.MANIFEST, files)
        self.assertNotIn('docs/HIA_SELFHOST_CORE_SUPPORT.json', files)

    def test_complete_role_mapping_keeps_http_supplement_separate(self):
        self.assertEqual(len(authors.ROLE_PATHS), 64)
        self.assertEqual(len(set(authors.ROLE_PATHS.values())), 62)
        http = 'examples/hia_bootstrap/mcp_service_http_session.hepta'
        self.assertIn(http, authors.SOURCE_FILES)
        self.assertNotIn(http, authors.ROLE_PATHS.values())

    def test_ambient_native_selection_is_rejected(self):
        with mock.patch.dict(os.environ, {'HEPTA_HIA_JSON_PREFLIGHT_MANIFEST': 'unused'}):
            with self.assertRaisesRegex(ValueError, 'native selection'):
                admission.capture(ROOT, {})

    def test_missing_member_cannot_be_hidden_by_updating_count(self):
        manifest = admission.build_manifest(ROOT)
        manifest['files'].pop('tools/generate_hia_mcp_sdk_value.py')
        manifest['source_file_count'] = len(manifest['files'])
        with self.assertRaisesRegex(ValueError, 'complete current author manifest differs'):
            admission.capture(ROOT, manifest)

    def test_actual_data_only_catalog_change_is_rejected(self):
        manifest = admission.build_manifest(ROOT)
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            for name in manifest['files']:
                path = root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes((ROOT / name).read_bytes())
                path.chmod(0o644)
            catalog = root / 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json'
            catalog.write_bytes(catalog.read_bytes() + b'\n')
            json.loads(catalog.read_bytes())
            with self.assertRaisesRegex(ValueError, 'complete current author manifest differs'):
                admission.capture(root, manifest)

    def test_fifo_is_rejected_before_read(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'source'
            os.mkfifo(path, 0o644)
            with self.assertRaisesRegex(ValueError, 'source file custody'):
                admission.read_regular(path)

    def test_hardlinked_source_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'source'
            path.write_bytes(b'abc')
            path.chmod(0o644)
            self.assertEqual(admission.read_regular(path), b'abc')
            os.link(path, Path(temporary) / 'alias')
            with self.assertRaisesRegex(ValueError, 'source file custody'):
                admission.read_regular(path)

    def test_symlink_source_is_rejected(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'source').write_bytes(b'abc')
            (root / 'alias').symlink_to(root / 'source')
            with self.assertRaisesRegex(ValueError, 'symlink'):
                admission.unaliased(root / 'alias')

    def test_source_size_bound_is_enforced(self):
        with tempfile.TemporaryDirectory() as temporary:
            path = Path(temporary) / 'source'
            path.write_bytes(b'abcd')
            path.chmod(0o644)
            self.assertEqual(admission.read_regular(path), b'abcd')
            with self.assertRaisesRegex(ValueError, 'source file custody'):
                admission.read_regular(path, limit=3)

    def test_identical_bytes_replacement_still_breaks_custody(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            path = root / 'source.json'
            path.write_bytes(b'{}')
            path.chmod(0o644)
            self.assertEqual(admission.read_regular(path), b'{}')
            captured, stamps = {'source.json': b'{}'}, {'source.json': admission.source_stamp(path)}
            replacement = root / 'replacement'
            replacement.write_bytes(b'{}')
            replacement.chmod(0o644)
            self.assertEqual(admission.read_regular(replacement), b'{}')
            replacement.replace(path)
            with self.assertRaisesRegex(ValueError, 'custody changed'):
                admission.recheck(root, captured, stamps)

    def test_unbound_python_module_is_rejected(self):
        loader = admission.CapturedAuthors(ROOT, {}, [])
        with self.assertRaisesRegex(ModuleNotFoundError, 'unbound current'):
            loader.find_spec('tools.not_admitted')

    def test_import_executes_the_captured_bytes(self):
        with tempfile.TemporaryDirectory() as temporary:
            root = Path(temporary)
            (root / 'tools').mkdir()
            (root / 'tools/probe.py').write_text('VALUE = 99\n')
            loader = admission.CapturedAuthors(root, {'tools/probe.py': b'VALUE = 7\n'}, [])
            spec = loader.find_spec('tools.probe')
            module = importlib.util.module_from_spec(spec)
            loader.exec_module(module)
            self.assertEqual(module.VALUE, 7)

    def test_relative_unbound_data_open_is_rejected(self):
        loader = admission.CapturedAuthors(ROOT, {}, [])
        loader.active = True
        with mock.patch.object(Path, 'cwd', return_value=ROOT):
            with self.assertRaisesRegex(ValueError, 'unbound source data'):
                loader.audit('open', ('missing.json', 'r', 0))

    def test_mcp_wire_profile_has_a_complete_core_inverse(self):
        self.assertEqual(wire.source_program(), ordinary.source_program())
        transformed = wire.source_program(wire_spans=True)
        self.assertTrue(transformed.endswith(wire._WIRE_NUMBER_SOURCE))
        inverse = transformed[:-len(wire._WIRE_NUMBER_SOURCE)]
        inverse = inverse.replace('wire_atom(s, index)', 'atom(s, index)')
        for original, changed in reversed(wire._WIRE_SPAN_EDITS):
            self.assertEqual(inverse.count(changed), 1)
            inverse = inverse.replace(changed, original)
        self.assertEqual(inverse, ordinary.source_program())

    def test_wire_profile_rejects_implicit_selection_and_anchor_drift(self):
        for value in (None, 1, 'yes'):
            with self.subTest(value=value), self.assertRaises(ValueError):
                wire.source_program(wire_spans=value)
        with mock.patch.object(wire, 'DECODER_SOURCE', 'changed'):
            with self.assertRaisesRegex(ValueError, 'prefix changed'):
                wire.source_program(wire_spans=True)

    def test_public_catalog_order_and_duplicate_refusal(self):
        self.assertEqual(ordinals.public_tool_names(), ordinals.PUBLIC_TOOLS)
        self.assertEqual(ordinals.legacy_tool_names(), ordinals.PUBLIC_TOOLS[:-1])
        with mock.patch.object(ordinals, 'tool_names', return_value=(*ordinals.PUBLIC_TOOLS, 'hia_slot_status')):
            with self.assertRaisesRegex(ValueError, 'catalog order differs'):
                ordinals.public_tool_names()

    def test_sdk_generated_table_keeps_metadata_and_slot_ordinals(self):
        from tools import generate_hia_mcp_sdk_request as sdk
        private = (*ordinals.PUBLIC_TOOLS[:-1], 'request_history', 'request_archive',
                   'usage_stats', 'hia_slot_status')
        tokens = tuple(dict.fromkeys((*sdk.KEYS, *sdk.METHODS, *sdk.STANDARD, *private,
            *sdk.VERSIONS, '2.0', 'light', 'dark', 'ref/resource', 'ref/prompt')))
        node = next(node for node in ast.parse(sdk.program()).body
                    if isinstance(node, ast.FunctionDef) and node.name == 'sdk_tool')
        namespace = {'u64': int}
        exec(compile(ast.Module(body=[node], type_ignores=[]), '<sdk ordinal table>', 'exec'), namespace)
        for ordinal, name in enumerate(private, 1):
            self.assertEqual(namespace['sdk_tool'](tokens.index(name) + 1), ordinal)
        self.assertEqual(namespace['sdk_tool'](0), 0)

    def test_explicit_mcp_word64_builders_verify(self):
        from hepta.hia_program import verify_program
        from tools import generate_hia_mcp_service as service
        from tools import generate_hia_mcp_job_bridge as bridge
        from tools import generate_hia_worker_config_json as config
        source = ('def entry(s:readbuf, o:mutbuf, w:mutbuf) -> u32:\n'
                  '    value = word_load(s, 0)\n    word_store(o, 0, value)\n    return 0\n')
        for module in (service, bridge, config):
            with self.subTest(module=module.__name__):
                document = verify_program(module.document(source, 'word64_probe')).as_dict()
                ops = [op['op'] for fn in document['functions'] for block in fn['blocks'] for op in block['ops']]
                self.assertEqual(document['schema'], 'hepta.hia.program.v9')
                self.assertEqual(ops.count('buffer.load.u64.le'), 1)
                self.assertEqual(ops.count('buffer.store.u64.le'), 1)

    def test_word64_store_retains_readonly_buffer_rejection(self):
        from hepta.hia_program import HIAProgramRejected, verify_program
        from tools import generate_hia_mcp_service as service
        from tools import generate_hia_mcp_job_bridge as bridge
        from tools import generate_hia_worker_config_json as config
        source = ('def entry(s:readbuf, o:mutbuf, w:mutbuf) -> u32:\n'
                  '    word_store(s, 0, 7)\n    return 0\n')
        for module in (service, bridge, config):
            with self.subTest(module=module.__name__), self.assertRaises(HIAProgramRejected):
                verify_program(module.document(source, 'invalid_word_store'))


    def test_schema_capture_keeps_six_original_authors_and_four_tracked_sources(self):
        self.assertEqual(admission.SCHEMA_AUTHORED_OUTPUTS, (
            'examples/hia_bootstrap/agent_schema.hepta',
            'examples/hia_bootstrap/agent_response_schema.hepta',
            'examples/hia_bootstrap/agent_verify_response_schema.hepta',
            'examples/hia_bootstrap/agent_payload_schema.hepta',
            'examples/hia_bootstrap/agent_plan_schema.hepta',
            'examples/hia_bootstrap/mcp_input_diagnostic.hepta',
        ))
        self.assertEqual(set(admission.SCHEMA_AUTHORED_OUTPUTS) - set(authors.SOURCE_FILES),
                         set(admission.SCHEMA_BUILD_ONLY_OUTPUTS))
        from hepta.hia_agent_assembly import MAX_SOURCE_BYTES
        self.assertEqual(admission.SCHEMA_SOURCE_BYTES, MAX_SOURCE_BYTES)
        self.assertEqual(len(authors.ROLE_PATHS), 64)
        self.assertEqual(len(set(authors.ROLE_PATHS.values())), 62)

    def test_schema_capture_calls_original_documents_and_checked_renderer(self):
        from hepta import hia_agent_assembly as assembly
        from tools import generate_hia_agent_schema as schema
        from tools import generate_hia_mcp_input_diagnostic as diagnostic
        raw = b'{"fixture":"source routing only"}'
        with mock.patch.object(schema, 'document', side_effect=lambda actual, profile: (
                'schema', actual, profile)) as document, \
             mock.patch.object(diagnostic, 'source_program', return_value='diagnostic source') as program, \
             mock.patch.object(diagnostic, 'document', return_value=('diagnostic',)) as diagnostic_document, \
             mock.patch.object(assembly, 'render_assembly', side_effect=lambda value: repr(value)) as renderer:
            rows = list(admission.schema_authored_sources(raw))
        self.assertEqual([name for name, _ in rows], list(admission.SCHEMA_AUTHORED_OUTPUTS))
        self.assertEqual(document.call_args_list, [
            mock.call(raw, profile=profile) for profile in ('input', 'response', 'verify', 'payload', 'plan')])
        program.assert_called_once_with(raw)
        diagnostic_document.assert_called_once_with('diagnostic source', 'mcp_input_diagnostic')
        self.assertEqual(renderer.call_args_list, [
            mock.call(('schema', raw, profile))
            for profile in ('input', 'response', 'verify', 'payload', 'plan')
        ] + [mock.call(('diagnostic',))])
        self.assertTrue(all(type(value) is bytes for _, value in rows))

    def test_schema_retention_models_matching_bytes_without_qualification(self):
        names = admission.SCHEMA_AUTHORED_OUTPUTS
        rows = [(name, ('source ' + name + '\n').encode()) for name in names]
        captured = {name: raw for name, raw in rows if name not in admission.SCHEMA_BUILD_ONLY_OUTPUTS}
        original = deepcopy(captured)
        retained = []
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            comparisons, differences = admission.retain_schema_authored_sources(
                output, iter(rows), captured, retained)
            self.assertEqual(differences, [])
            self.assertEqual([item['path'] for item in retained], list(names))
            for name, raw in rows:
                path = output / 'generated' / name
                self.assertEqual(path.read_bytes(), raw)
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)
        self.assertEqual(captured, original)
        self.assertEqual(sum(item['tracked'] for item in comparisons), 4)
        self.assertEqual([item['equal'] for item in comparisons if not item['tracked']], [None, None])
        self.assertTrue(all('qualified' not in item for item in comparisons))

    def test_schema_difference_compares_only_after_every_original_is_retained(self):
        names = admission.SCHEMA_AUTHORED_OUTPUTS
        rows = [(name, ('new ' + name + '\n').encode()) for name in names]
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            class ComparedSources(dict):
                def __contains__(mapping, name):
                    for expected, raw in rows:
                        self.assertEqual((output / 'generated' / expected).read_bytes(), raw)
                    return super().__contains__(name)
            captured = ComparedSources({
                name: b'old source\n' for name in names
                if name not in admission.SCHEMA_BUILD_ONLY_OUTPUTS})
            retained = []
            comparisons, differences = admission.retain_schema_authored_sources(
                output, iter(rows), captured, retained)
            self.assertEqual(differences, [
                name for name in names if name not in admission.SCHEMA_BUILD_ONLY_OUTPUTS])
            self.assertEqual(len(retained), 6)
            self.assertFalse(any(item['equal'] for item in comparisons if item['tracked']))

    def test_schema_retention_rejects_short_extra_reordered_and_foreign_outputs(self):
        names = admission.SCHEMA_AUTHORED_OUTPUTS
        rows = [(name, b'source\n') for name in names]
        cases = {
            'short': rows[:-1],
            'extra': rows + [('examples/hia_bootstrap/foreign.hepta', b'extra\n')],
            'reordered': [rows[1], rows[0], *rows[2:]],
            'duplicate': [rows[0], rows[0], *rows[2:]],
            'foreign_path': [('../outside', b'source\n'), *rows[1:]],
            'text_instead_of_bytes': [(names[0], 'source\n'), *rows[1:]],
            'empty': [(names[0], b''), *rows[1:]],
        }
        captured = {name: raw for name, raw in rows
                    if name not in admission.SCHEMA_BUILD_ONLY_OUTPUTS}
        for label, supplied in cases.items():
            with self.subTest(label=label), tempfile.TemporaryDirectory() as temporary:
                with self.assertRaises(ValueError):
                    admission.retain_schema_authored_sources(
                        Path(temporary), iter(supplied), captured, [])
                self.assertFalse((Path(temporary) / 'outside').exists())

    def test_schema_retention_enforces_equal_bound_and_next_byte(self):
        names = admission.SCHEMA_AUTHORED_OUTPUTS
        rows = [(name, b'abcd') for name in names]
        captured = {name: raw for name, raw in rows
                    if name not in admission.SCHEMA_BUILD_ONLY_OUTPUTS}
        with mock.patch.object(admission, 'SCHEMA_SOURCE_BYTES', 4):
            with tempfile.TemporaryDirectory() as temporary:
                _, differences = admission.retain_schema_authored_sources(
                    Path(temporary), iter(rows), captured, [])
                self.assertEqual(differences, [])
            with tempfile.TemporaryDirectory() as temporary:
                with self.assertRaisesRegex(ValueError, 'source bound'):
                    admission.retain_schema_authored_sources(
                        Path(temporary), iter([(names[0], b'abcde'), *rows[1:]]), captured, [])
                self.assertFalse((Path(temporary) / 'generated' / names[0]).exists())

    def test_schema_retention_never_overwrites_an_original(self):
        names = admission.SCHEMA_AUTHORED_OUTPUTS
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            target = output / 'generated' / names[0]
            target.parent.mkdir(parents=True)
            target.write_bytes(b'preserved original\n')
            with self.assertRaises(FileExistsError):
                admission.retain_schema_authored_sources(
                    output, iter((name, b'new source\n') for name in names), {}, [])
            self.assertEqual(target.read_bytes(), b'preserved original\n')

    def test_schema_retention_rejects_missing_tracked_baseline_after_six_writes(self):
        names = admission.SCHEMA_AUTHORED_OUTPUTS
        rows = [(name, b'source\n') for name in names]
        captured = {name: raw for name, raw in rows
                    if name not in admission.SCHEMA_BUILD_ONLY_OUTPUTS}
        del captured[names[0]]
        retained = []
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            with self.assertRaisesRegex(ValueError, 'required tracked schema source'):
                admission.retain_schema_authored_sources(output, iter(rows), captured, retained)
            self.assertEqual(len(retained), 6)
            self.assertTrue(all((output / 'generated' / name).is_file() for name in names))

    def test_schema_capture_rejects_evidence_inside_source_before_generation(self):
        with mock.patch.object(admission, 'build_manifest') as build, \
             mock.patch.object(admission, 'schema_authored_sources') as generate:
            with self.assertRaisesRegex(ValueError, 'evidence must be outside source'):
                admission.capture_schema_sources(ROOT, ROOT / 'unused-schema-evidence')
        build.assert_not_called()
        generate.assert_not_called()

    def test_schema_capture_requires_a_new_evidence_directory(self):
        with tempfile.TemporaryDirectory() as temporary, \
             mock.patch.object(admission, 'build_manifest') as build, \
             mock.patch.object(admission, 'schema_authored_sources') as generate:
            output = Path(temporary)
            marker = output / 'preserved'
            marker.write_bytes(b'old evidence')
            with self.assertRaises(FileExistsError):
                admission.capture_schema_sources(ROOT, output)
            self.assertEqual(marker.read_bytes(), b'old evidence')
        build.assert_not_called()
        generate.assert_not_called()


    def test_schema_author_metadata_is_in_the_explicit_captured_domain(self):
        self.assertEqual(admission.SCHEMA_AUTHOR_METADATA, (
            'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',
            'docs/HIA_AGENT_NATIVE_CONTRACT_SCHEMA_CHECK.json',
        ))
        self.assertTrue(set(admission.SCHEMA_AUTHOR_METADATA) <= set(authors.SOURCE_FILES))
        self.assertEqual(admission.SCHEMA_METADATA_BYTES, 1 << 20)
        self.assertEqual(len(authors.ROLE_PATHS), 64)
        self.assertEqual(len(set(authors.ROLE_PATHS.values())), 62)

    def test_schema_author_metadata_keeps_complete_original_bytes_and_claims(self):
        catalog, report = admission.SCHEMA_AUTHOR_METADATA
        captured = {
            catalog: b'{"fixture_only":true,"maximum":18446744073709551615}\n',
            report: b'{\n  "fixture_only": true, "jsonschema_version": "model",\n'
                    b'  "checks": [{"case": "model", "passed": true}]\n}\n',
        }
        original = deepcopy(captured)
        retained = []
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            self.assertIs(admission.retain_schema_author_metadata(output, captured, retained), retained)
            self.assertEqual([row['path'] for row in retained], [catalog, report])
            for name, raw in captured.items():
                path = output / 'author-metadata' / name
                self.assertEqual(path.read_bytes(), raw)
                self.assertEqual(path.stat().st_mode & 0o777, 0o600)
                row = next(row for row in retained if row['path'] == name)
                self.assertEqual({key: row[key] for key in ('bytes', 'sha256')}, admission.pin(raw))
        self.assertEqual(captured, original)
        self.assertTrue(all(set(row) == {'path', 'bytes', 'sha256'} for row in retained))

    def test_schema_author_metadata_refuses_missing_invalid_and_over_bound_inputs(self):
        catalog, report = admission.SCHEMA_AUTHOR_METADATA
        cases = {
            'missing_catalog': {report: b'abcd'},
            'missing_report': {catalog: b'abcd'},
            'text_catalog': {catalog: 'abcd', report: b'abcd'},
            'empty_catalog': {catalog: b'', report: b'abcd'},
            'catalog_next_byte': {catalog: b'abcde', report: b'abcd'},
            'report_next_byte': {catalog: b'abcd', report: b'abcde'},
        }
        with mock.patch.object(admission, 'SCHEMA_METADATA_BYTES', 4):
            with tempfile.TemporaryDirectory() as temporary:
                retained = []
                admission.retain_schema_author_metadata(
                    Path(temporary), {catalog: b'abcd', report: b'abcd'}, retained)
                self.assertEqual([row['bytes'] for row in retained], [4, 4])
            for label, captured in cases.items():
                with self.subTest(label=label), tempfile.TemporaryDirectory() as temporary:
                    retained = []
                    with self.assertRaises(ValueError):
                        admission.retain_schema_author_metadata(Path(temporary), captured, retained)
                    for row in retained:
                        self.assertEqual(
                            (Path(temporary) / 'author-metadata' / row['path']).read_bytes(),
                            captured[row['path']])

    def test_schema_author_metadata_never_overwrites_retained_originals(self):
        catalog, report = admission.SCHEMA_AUTHOR_METADATA
        with tempfile.TemporaryDirectory() as temporary:
            output = Path(temporary)
            target = output / 'author-metadata' / catalog
            target.parent.mkdir(parents=True)
            target.write_bytes(b'preserve original')
            retained = []
            with self.assertRaises(FileExistsError):
                admission.retain_schema_author_metadata(
                    output, {catalog: b'new catalog', report: b'new report'}, retained)
            self.assertEqual(target.read_bytes(), b'preserve original')
            self.assertEqual(retained, [])


if __name__ == '__main__':
    unittest.main()
