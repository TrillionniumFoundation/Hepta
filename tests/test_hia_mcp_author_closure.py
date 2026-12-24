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

class JournalOriginalCaptureDataTests(unittest.TestCase):
    def fixture(self, parent):
        from hashlib import sha256
        from tools import capture_hia_agent_journal_generation as capture
        root = parent / 'source'
        root.mkdir()
        originals = {}
        for name in sorted(capture.REQUIRED_INPUTS | {
                'hepta/__init__.py', 'hepta/journal_dependency.py', 'docs/unrelated.txt'}):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            raw = (('complete original input: ' + name + '\n').encode()
                   if name != 'hepta/__init__.py' else b'')
            if name == capture.CATALOG:
                raw = b'{"complete":"original catalog bytes","integer":18446744073709551615}\n'
            path.write_bytes(raw)
            originals[name] = raw
        declared = {name: sha256(raw).hexdigest() for name, raw in originals.items()}
        support = {
            'schema': 'hepta.hia.selfhost-core-support.v1',
            'profile': capture.PROFILE, 'source_identity': {'files': declared}}
        support_raw = (json.dumps(support, sort_keys=True) + '\n').encode()
        (root / capture.SUPPORT).write_bytes(support_raw)
        originals[capture.SUPPORT] = support_raw
        for name in capture.SOURCES:
            generated = ('complete original author output retained as data: ' + name + '\n').encode()
            (root / name).write_bytes(generated)
            originals[name] = generated
        return capture, root, parent / 'journal-evidence', support, originals

    def assert_failed_only(self, capture, output):
        self.assertFalse((output / capture.SUCCESS_NAME).exists())
        failure = json.loads((output / capture.FAILURE_NAME).read_bytes())
        self.assertEqual(failure['status'], 'FAILED')
        self.assertFalse(failure['diagnostic_ready'])
        self.assertFalse(failure['qualification_granted'])
        return failure

    def test_journal_capture_retains_complete_raw_and_all_declared_python_inputs(self):
        import io
        from hashlib import sha256
        with tempfile.TemporaryDirectory() as temporary:
            capture, root, output, support, originals = self.fixture(Path(temporary))
            stdout = io.StringIO()
            with mock.patch.object(capture, '__file__', str(root / capture.SELF)), \
                    mock.patch.dict(capture.os.environ, {'GITHUB_SHA': 'a' * 40}, clear=True), \
                    mock.patch('sys.stdout', stdout):
                self.assertEqual(capture.main(['--output', str(output)]), 0)
            result_raw = (output / capture.SUCCESS_NAME).read_bytes()
            result = json.loads(result_raw)
            self.assertEqual(result['status'], 'CAPTURED_COMPLETE_ORIGINALS')
            self.assertEqual(result['required_original_count'], 2)
            self.assertEqual(set(result['same_as_declared_tracked_sources']), set(capture.SOURCES))
            self.assertTrue(all(value is False
                                for value in result['same_as_declared_tracked_sources'].values()))
            self.assertFalse(result['scope']['qualification_granted'])
            self.assertFalse(result['scope']['author_invoked_by_capture'])
            self.assertFalse(result['scope']['compiler_invoked_by_capture'])
            self.assertFalse(result['scope']['project_imported_by_capture'])
            self.assertFalse(result['scope']['runtime_import_trace_claimed'])
            self.assertTrue(result['scope']['input_observation_is_after_original_author_loop'])
            self.assertTrue(result['scope']['original_ci_log_required_for_author_invocation'])
            manifest_raw = (output / 'INPUT_SOURCE_MANIFEST.json').read_bytes()
            manifest = json.loads(manifest_raw)
            expected = {name for name in support['source_identity']['files']
                        if name.endswith('.py') and name.startswith(('hepta/', 'tools/'))}
            expected.update((capture.CATALOG, capture.WORKFLOW))
            self.assertEqual(set(manifest['files']), expected)
            self.assertEqual(manifest['observed_input_count'], len(expected))
            self.assertIn('hepta/journal_dependency.py', manifest['files'])
            self.assertEqual(manifest['files']['hepta/__init__.py']['bytes'], 0)
            self.assertNotIn('docs/unrelated.txt', manifest['files'])
            self.assertEqual(set(manifest['generated_sources']), set(capture.SOURCES))
            self.assertEqual(set(manifest['authors']), set(capture.AUTHORS.values()))
            self.assertEqual(set(result['generated']), set(capture.OUTPUT_NAMES.values()))
            for source in capture.SOURCES:
                retained_name = capture.OUTPUT_NAMES[source]
                author = capture.AUTHORS[source]
                raw = originals[source]
                self.assertEqual((output / retained_name).read_bytes(), raw)
                row = manifest['generated_sources'][source]
                self.assertEqual(row['retained_path'], retained_name)
                self.assertEqual(row['author_path'], author)
                self.assertEqual(row['bytes'], len(raw))
                self.assertEqual(row['sha256'], sha256(raw).hexdigest())
                self.assertEqual(set(row['stamp']), set(capture.STAMP_FIELDS))
                self.assertEqual(row['declared_tracked_sha256'],
                                 support['source_identity']['files'][source])
                self.assertIs(row['same_as_declared_tracked_source'], False)
                self.assertEqual(result['source_declared_sha256'][source],
                                 support['source_identity']['files'][source])
                self.assertEqual(result['generated'][retained_name],
                                 {'source_path': source, 'author_path': author,
                                  'bytes': len(raw), 'sha256': sha256(raw).hexdigest()})
                self.assertEqual(manifest['authors'][author], manifest['files'][author])
                self.assertEqual(result['authors'][author],
                                 {'bytes': len(originals[author]),
                                  'sha256': sha256(originals[author]).hexdigest()})
            for name, identity in manifest['files'].items():
                self.assertEqual(identity['sha256'], sha256(originals[name]).hexdigest())
                self.assertEqual(identity['bytes'], len(originals[name]))
            self.assertEqual(result['input_manifest']['sha256'], sha256(manifest_raw).hexdigest())
            selected = list(output.iterdir())
            self.assertEqual({path.name for path in selected},
                {*capture.OUTPUT_NAMES.values(), 'INPUT_SOURCE_MANIFEST.json', capture.SUCCESS_NAME})
            self.assertTrue(all(path.stat().st_mode & 0o777 == 0o400 for path in selected))
            self.assertLessEqual(sum(path.stat().st_size for path in selected), 2 << 20)
            self.assertTrue(all(path.stat().st_size <= 1 << 20 for path in selected))
            self.assertEqual({name: (root / name).read_bytes() for name in originals}, originals)
            ready = [json.loads(line) for line in stdout.getvalue().splitlines()]
            self.assertEqual(ready, [{
                'diagnostic_ready': True, 'status': result['status'],
                'generated': result['generated'], 'input_manifest': result['input_manifest'],
                'generation_receipt': {'path': capture.SUCCESS_NAME,
                    'bytes': len(result_raw), 'sha256': sha256(result_raw).hexdigest()},
                'qualification_granted': False}])

    def test_journal_capture_refuses_existing_destination_without_overwrite(self):
        with tempfile.TemporaryDirectory() as temporary:
            capture, root, output, _support, _originals = self.fixture(Path(temporary))
            output.mkdir()
            original = output / 'agent_journal.hepta'
            original.write_bytes(b'keep the first original')
            with self.assertRaises(FileExistsError):
                capture.capture(root, output, {})
            self.assertEqual(original.read_bytes(), b'keep the first original')
            self.assertEqual([path.name for path in output.iterdir()], ['agent_journal.hepta'])

    def test_journal_capture_refuses_catalog_author_and_transitive_input_drift(self):
        names = ('docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json',
                 'tools/generate_hia_agent_journal.py',
                 'tools/generate_hia_slot_result.py', 'hepta/journal_dependency.py')
        for name in names:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temporary:
                capture, root, output, _support, originals = self.fixture(Path(temporary))
                (root / name).write_bytes(originals[name] + b'changed')
                with self.assertRaisesRegex(ValueError, 'support-bound input differs'):
                    capture.capture(root, output, {})
                self.assert_failed_only(capture, output)
                self.assertTrue(all(not (output / member).exists()
                                    for member in capture.OUTPUT_NAMES.values()))
                self.assertFalse((output / 'INPUT_SOURCE_MANIFEST.json').exists())

    def test_journal_capture_refuses_symlink_hardlink_and_fifo_inputs(self):
        members = ('hepta/journal_dependency.py',
                   'examples/hia_bootstrap/agent_journal.hepta',
                   'examples/hia_bootstrap/slot_status_result.hepta')
        for kind in ('symlink', 'hardlink', 'fifo'):
            for name in members:
                with self.subTest(kind=kind, name=name), tempfile.TemporaryDirectory() as temporary:
                    capture, root, output, _support, originals = self.fixture(Path(temporary))
                    path = root / name
                    path.unlink()
                    outside = Path(temporary) / 'replacement'
                    outside.write_bytes(originals[name])
                    if kind == 'symlink':
                        path.symlink_to(outside)
                    elif kind == 'hardlink':
                        os.link(outside, path)
                    else:
                        os.mkfifo(path)
                    with self.assertRaises(ValueError):
                        capture.capture(root, output, {})
                    self.assert_failed_only(capture, output)
                    self.assertTrue(all(not (output / member).exists()
                                        for member in capture.OUTPUT_NAMES.values()))

    def test_journal_capture_refuses_incomplete_ambiguous_and_unbounded_support(self):
        kinds = ('missing_journal_source', 'missing_slot_source', 'missing_journal_author',
                 'missing_slot_author', 'digest_type', 'digest_text', 'parent',
                 'duplicate', 'partial', 'count')
        for kind in kinds:
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as temporary:
                capture, root, output, support, _originals = self.fixture(Path(temporary))
                files = support['source_identity']['files']
                missing = {
                    'missing_journal_source': capture.SOURCES[0],
                    'missing_slot_source': capture.SOURCES[1],
                    'missing_journal_author': capture.AUTHORS[capture.SOURCES[0]],
                    'missing_slot_author': capture.AUTHORS[capture.SOURCES[1]],
                }
                author = capture.AUTHORS[capture.SOURCES[1]]
                if kind in missing:
                    del files[missing[kind]]
                elif kind == 'digest_type':
                    files[author] = True
                elif kind == 'digest_text':
                    files[author] = '0' * 63
                elif kind == 'parent':
                    files['../outside.py'] = '0' * 64
                elif kind == 'count':
                    files.update({'hepta/extra_' + str(i) + '.py': '0' * 64
                                  for i in range(capture.MEMBER_COUNT_LIMIT)})
                raw = (json.dumps(support, sort_keys=True) + '\n').encode()
                if kind == 'duplicate':
                    raw = raw[:-2] + b',"schema":"duplicate"}\n'
                elif kind == 'partial':
                    raw = b'{"source_identity":'
                (root / capture.SUPPORT).write_bytes(raw)
                with self.assertRaises(ValueError):
                    capture.capture(root, output, {})
                self.assert_failed_only(capture, output)
                self.assertTrue(all(not (output / member).exists()
                                    for member in capture.OUTPUT_NAMES.values()))

    def test_journal_capture_enforces_original_and_whole_group_limits_before_retaining(self):
        from contextlib import ExitStack
        for kind in ('journal_next_byte', 'slot_next_byte', 'input_total', 'joint_retained_total'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as temporary:
                capture, root, output, _support, _originals = self.fixture(Path(temporary))
                self.assertEqual(capture.MEMBER_LIMIT, 1 << 20)
                self.assertEqual(capture.RETAINED_TOTAL_LIMIT, 2 << 20)
                actual_capture = capture.capture_regular
                reads = []

                def observed(path, limit, expected=None):
                    reads.append(path)
                    return actual_capture(path, limit, expected)

                with ExitStack() as scope:
                    scope.enter_context(mock.patch.object(capture, 'capture_regular', side_effect=observed))
                    if kind in ('journal_next_byte', 'slot_next_byte'):
                        source = capture.SOURCES[int(kind == 'slot_next_byte')]
                        (root / source).write_bytes(b'x' * ((1 << 20) + 1))
                    elif kind == 'input_total':
                        scope.enter_context(mock.patch.object(capture, 'INPUT_TOTAL_LIMIT', 1))
                    else:
                        for source in capture.SOURCES:
                            (root / source).write_bytes(b'x' * (1 << 20))
                    with self.assertRaises(ValueError):
                        capture.capture(root, output, {})
                if kind in ('journal_next_byte', 'slot_next_byte', 'input_total'):
                    self.assertEqual([path for path in reads if path.is_relative_to(root)],
                                     [root / capture.SUPPORT])
                self.assert_failed_only(capture, output)
                self.assertTrue(all(not (output / member).exists()
                                    for member in capture.OUTPUT_NAMES.values()))
                self.assertFalse((output / 'INPUT_SOURCE_MANIFEST.json').exists())

    def test_journal_capture_binds_predeclared_inode_before_reading_changed_member(self):
        targets = ('tools/generate_hia_agent_journal.py', 'tools/generate_hia_slot_result.py',
                   'examples/hia_bootstrap/agent_journal.hepta',
                   'examples/hia_bootstrap/slot_status_result.hepta')
        for name in targets:
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temporary:
                capture, root, output, _support, originals = self.fixture(Path(temporary))
                original_capture = capture.capture_regular
                original_read = os.read
                changed, in_changed_read, changed_reads = [], [], []
                target = root / name

                def observed_read(descriptor, size):
                    if in_changed_read:
                        changed_reads.append(descriptor)
                    return original_read(descriptor, size)

                def replace_before_read(path, limit, expected=None):
                    if path == target and expected is not None and not changed:
                        replacement = Path(temporary) / 'replacement'
                        replacement.write_bytes(originals[name])
                        os.replace(replacement, target)
                        changed.append(True)
                        in_changed_read.append(True)
                        try:
                            return original_capture(path, limit, expected)
                        finally:
                            in_changed_read.clear()
                    return original_capture(path, limit, expected)

                with mock.patch.object(capture, 'capture_regular', side_effect=replace_before_read), \
                        mock.patch.object(capture.os, 'read', side_effect=observed_read):
                    with self.assertRaisesRegex(ValueError, 'complete group admission'):
                        capture.capture(root, output, {})
                self.assertEqual(changed, [True])
                self.assertEqual(changed_reads, [])
                self.assert_failed_only(capture, output)
                self.assertTrue(all(not (output / member).exists()
                                    for member in capture.OUTPUT_NAMES.values()))

    def test_journal_capture_late_changes_or_write_failure_cannot_emit_ready(self):
        import io
        sources = ('examples/hia_bootstrap/agent_journal.hepta',
                   'examples/hia_bootstrap/slot_status_result.hepta')
        kinds = ('input_after_write', 'source_after_write', 'retained_after_write',
                 'retained_replaced', 'source_after_success', 'write_error', 'interrupt')
        for source in sources:
            for kind in kinds:
                with self.subTest(source=source, kind=kind), tempfile.TemporaryDirectory() as temporary:
                    capture, root, output, _support, originals = self.fixture(Path(temporary))
                    original_write = capture.write_new
                    changed = []
                    member = capture.OUTPUT_NAMES[source]

                    def fault(path, raw):
                        if kind == 'write_error' and path.name == member:
                            raise OSError('original evidence write failed')
                        if kind == 'interrupt' and path.name == member:
                            raise KeyboardInterrupt('evidence custody interrupted')
                        identity = original_write(path, raw)
                        if path.name == member and not changed:
                            if kind == 'input_after_write':
                                target = root / capture.AUTHORS[source]
                                target.write_bytes(originals[capture.AUTHORS[source]] + b'late change')
                                changed.append(True)
                            elif kind == 'source_after_write':
                                (root / source).write_bytes(originals[source] + b'late change')
                                changed.append(True)
                            elif kind == 'retained_after_write':
                                path.chmod(0o600)
                                path.write_bytes(raw + b'late change')
                                path.chmod(0o400)
                                changed.append(True)
                            elif kind == 'retained_replaced':
                                replacement = Path(temporary) / 'replaced-original'
                                replacement.write_bytes(raw)
                                replacement.chmod(0o400)
                                os.replace(replacement, path)
                                changed.append(True)
                        if kind == 'source_after_success' and path.name == capture.SUCCESS_NAME:
                            (root / source).write_bytes(originals[source] + b'late change')
                            changed.append(True)
                        return identity

                    stdout = io.StringIO()
                    with mock.patch.object(capture, '__file__', str(root / capture.SELF)), \
                            mock.patch.object(capture, 'write_new', side_effect=fault), \
                            mock.patch('sys.stdout', stdout):
                        if kind == 'interrupt':
                            with self.assertRaises(KeyboardInterrupt):
                                capture.main(['--output', str(output)])
                            self.assertEqual(stdout.getvalue(), '')
                        else:
                            self.assertEqual(capture.main(['--output', str(output)]), 1)
                            rows = [json.loads(line) for line in stdout.getvalue().splitlines()]
                            self.assertEqual(len(rows), 1)
                            self.assertIs(rows[0]['diagnostic_ready'], False)
                            self.assertEqual(rows[0]['status'], 'HOLD')
                    failure = json.loads((output / capture.FAILURE_NAME).read_bytes())
                    self.assertEqual(failure['status'], 'FAILED')
                    self.assertIs(failure['diagnostic_ready'], False)
                    self.assertFalse(failure['qualification_granted'])
                    self.assertEqual((output / capture.SUCCESS_NAME).exists(),
                                     kind == 'source_after_success')



class AssemblyCoreOriginalCaptureDataTests(unittest.TestCase):
    def fixture(self, parent):
        from hashlib import sha256
        from tools import capture_hia_agent_journal_generation as capture
        root = parent / 'source'
        root.mkdir()
        originals = {}
        names = capture.REQUIRED_INPUTS | capture.ASSEMBLY_REQUIRED_INPUTS | {
            'hepta/__init__.py', 'hepta/assembly_dependency.py', 'docs/unrelated.txt'}
        for name in sorted(names):
            path = root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            raw = (('complete original input: ' + name + '\n').encode()
                   if name != 'hepta/__init__.py' else b'')
            if name == capture.CATALOG:
                raw = b'{"integer":18446744073709551615,"catalog":"original"}\n'
            path.write_bytes(raw)
            originals[name] = raw
        support = {
            'schema': 'hepta.hia.selfhost-core-support.v1', 'profile': capture.PROFILE,
            'source_identity': {
                'files': {name: sha256(raw).hexdigest() for name, raw in originals.items()}}}
        support_raw = (json.dumps(support, sort_keys=True) + '\n').encode()
        (root / capture.SUPPORT).write_bytes(support_raw)
        originals[capture.SUPPORT] = support_raw
        source = capture.ASSEMBLY_SOURCES[0]
        # Opaque bytes demonstrate that capture is not a parser or source author.
        originals[source] = b'complete authored frontend\r\n\xc2\xa0\x00\xff\n'
        (root / source).write_bytes(originals[source])
        return capture, root, parent / 'assembly-evidence', support, originals

    def assert_failed_only(self, capture, output):
        self.assertFalse((output / capture.ASSEMBLY_SUCCESS_NAME).exists())
        failure = json.loads((output / capture.ASSEMBLY_FAILURE_NAME).read_bytes())
        self.assertEqual(failure['status'], 'FAILED')
        self.assertIs(failure['diagnostic_ready'], False)
        self.assertIs(failure['qualification_granted'], False)
        return failure

    def test_assembly_capture_retains_one_original_full_inputs_and_unique_ready(self):
        import io
        from hashlib import sha256
        with tempfile.TemporaryDirectory() as temporary:
            capture, root, output, support, originals = self.fixture(Path(temporary))
            source = capture.ASSEMBLY_SOURCES[0]
            member = capture.ASSEMBLY_OUTPUT_NAMES[source]
            author = capture.ASSEMBLY_AUTHORS[source]
            before = {name: capture.stamp((root / name).lstat()) for name in originals}
            reads = []
            original_read = capture.capture_regular

            def observed(path, limit, expected=None):
                reads.append(path)
                return original_read(path, limit, expected)

            context = {'GITHUB_SHA': 'a' * 40, 'GITHUB_RUN_ID': '17', 'GITHUB_RUN_ATTEMPT': '1'}
            stdout = io.StringIO()
            with mock.patch.object(capture, '__file__', str(root / capture.SELF)), \
                    mock.patch.object(capture, 'capture_regular', side_effect=observed), \
                    mock.patch.object(capture, 'capture', side_effect=AssertionError('old capture entered')), \
                    mock.patch.dict(capture.os.environ, context, clear=True), \
                    mock.patch('sys.stdout', stdout):
                self.assertEqual(capture.main([
                    '--assembly-core-frontend', '--output', str(output)]), 0)
            result_raw = (output / capture.ASSEMBLY_SUCCESS_NAME).read_bytes()
            result = json.loads(result_raw)
            manifest_raw = (output / 'INPUT_SOURCE_MANIFEST.json').read_bytes()
            manifest = json.loads(manifest_raw)
            self.assertEqual(result['schema'], capture.ASSEMBLY_SCHEMA)
            self.assertEqual(result['status'], 'CAPTURED_COMPLETE_ORIGINALS')
            self.assertEqual(result['required_original_count'], 1)
            self.assertEqual(set(result['generated']), {member})
            self.assertEqual(result['generated'][member], {
                'source_path': source, 'author_path': author,
                'bytes': len(originals[source]), 'sha256': sha256(originals[source]).hexdigest()})
            self.assertEqual((output / member).read_bytes(), originals[source])
            self.assertEqual(set(manifest['generated_sources']), {source})
            self.assertEqual(set(manifest['authors']), {author})
            self.assertEqual(manifest['generated_sources'][source]['declared_tracked_sha256'],
                             support['source_identity']['files'][source])
            self.assertIs(manifest['generated_sources'][source]['same_as_declared_tracked_source'],
                          False)
            self.assertEqual(result['same_as_declared_tracked_sources'], {source: False})
            expected = {name for name in support['source_identity']['files']
                        if name.endswith('.py') and name.startswith(('hepta/', 'tools/'))}
            expected.update((capture.CATALOG, capture.WORKFLOW))
            self.assertEqual(set(manifest['files']), expected)
            self.assertEqual(manifest['observed_input_count'], len(expected))
            self.assertEqual(manifest['files']['hepta/__init__.py']['bytes'], 0)
            for name, row in manifest['files'].items():
                self.assertEqual(row['bytes'], len(originals[name]))
                self.assertEqual(row['sha256'], sha256(originals[name]).hexdigest())
                self.assertEqual(set(row['stamp']), set(capture.STAMP_FIELDS))
            self.assertEqual(manifest['authors'][author], manifest['files'][author])
            self.assertTrue(all(root / name not in reads for name in capture.SOURCES))
            self.assertEqual({path.name for path in output.iterdir()},
                             {member, 'INPUT_SOURCE_MANIFEST.json', capture.ASSEMBLY_SUCCESS_NAME})
            self.assertTrue(all(path.stat().st_mode & 0o777 == 0o400 for path in output.iterdir()))
            self.assertTrue(all(path.stat().st_size <= 1 << 20 for path in output.iterdir()))
            self.assertLessEqual(sum(path.stat().st_size for path in output.iterdir()), 2 << 20)
            self.assertEqual({name: (root / name).read_bytes() for name in originals}, originals)
            self.assertEqual({name: capture.stamp((root / name).lstat()) for name in originals}, before)
            for key in ('qualification_granted', 'author_invoked_by_capture',
                        'compiler_invoked_by_capture', 'project_imported_by_capture',
                        'assembly_parsed_by_capture', 'runtime_import_trace_claimed',
                        'original_source_rewritten', 'six_schema_capture_changed',
                        'catalog_capture_changed', 'sourcekit_capture_changed'):
                self.assertIs(result['scope'][key], False)
            self.assertIs(result['scope']['input_observation_is_after_original_author_loop'], True)
            self.assertIs(result['scope']['original_ci_log_required_for_author_invocation'], True)
            ready = [json.loads(line) for line in stdout.getvalue().splitlines()]
            self.assertEqual(ready, [{
                'schema': capture.ASSEMBLY_SCHEMA, 'diagnostic_ready': True,
                'status': result['status'], 'generated': result['generated'],
                'input_manifest': {'path': 'INPUT_SOURCE_MANIFEST.json',
                    'bytes': len(manifest_raw), 'sha256': sha256(manifest_raw).hexdigest()},
                'generation_receipt': {'path': capture.ASSEMBLY_SUCCESS_NAME,
                    'bytes': len(result_raw), 'sha256': sha256(result_raw).hexdigest()},
                'ci_environment_observation': context, 'qualification_granted': False}])

    def test_assembly_capture_binds_required_authors_and_every_observed_input(self):
        paths = (
            'examples/hia_bootstrap/assembly_core_frontend.hepta',
            'tools/generate_hia_assembly_core_frontend.py',
            'tools/generate_hia_assembly_v2_frontend.py',
            'tools/generate_hia_json_preflight.py', 'tools/generate_hia_selfhost.py')
        for name in paths:
            with self.subTest(missing=name), tempfile.TemporaryDirectory() as temporary:
                capture, root, output, support, _originals = self.fixture(Path(temporary))
                del support['source_identity']['files'][name]
                (root / capture.SUPPORT).write_text(json.dumps(support))
                with self.assertRaises(ValueError):
                    capture.capture_assembly_core(root, output, {})
                self.assert_failed_only(capture, output)
                self.assertEqual({path.name for path in output.iterdir()},
                                 {capture.ASSEMBLY_FAILURE_NAME})
        for name in (*paths[1:], 'hepta/assembly_dependency.py',
                     'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json', '.github/workflows/hia-core.yml',
                     'tools/capture_hia_agent_journal_generation.py'):
            with self.subTest(changed=name), tempfile.TemporaryDirectory() as temporary:
                capture, root, output, _support, originals = self.fixture(Path(temporary))
                (root / name).write_bytes(originals[name] + b'changed input')
                with self.assertRaisesRegex(ValueError, 'support-bound input differs'):
                    capture.capture_assembly_core(root, output, {})
                self.assert_failed_only(capture, output)
                self.assertEqual({path.name for path in output.iterdir()},
                                 {capture.ASSEMBLY_FAILURE_NAME})

    def test_assembly_capture_rejects_existing_inside_and_aliased_destinations(self):
        with tempfile.TemporaryDirectory() as temporary:
            capture, root, output, _support, _originals = self.fixture(Path(temporary))
            output.mkdir()
            original = output / 'assembly_core_frontend.hepta'
            original.write_bytes(b'keep existing original')
            with self.assertRaises(FileExistsError):
                capture.capture_assembly_core(root, output, {})
            self.assertEqual(original.read_bytes(), b'keep existing original')
            self.assertEqual({path.name for path in output.iterdir()}, {original.name})
            inside = root / 'new-evidence'
            with self.assertRaisesRegex(ValueError, 'outside the original source tree'):
                capture.capture_assembly_core(root, inside, {})
            self.assertFalse(inside.exists())
            target = Path(temporary) / 'real-parent'
            target.mkdir()
            alias = Path(temporary) / 'aliased-parent'
            alias.symlink_to(target, target_is_directory=True)
            with self.assertRaisesRegex(ValueError, 'traverses a symlink'):
                capture.capture_assembly_core(root, alias / 'new-evidence', {})
            self.assertEqual(list(target.iterdir()), [])

    def test_assembly_capture_refuses_symlink_hardlink_and_fifo_inputs(self):
        for kind in ('symlink', 'hardlink', 'fifo'):
            for name in ('examples/hia_bootstrap/assembly_core_frontend.hepta',
                         'tools/generate_hia_assembly_core_frontend.py',
                         'hepta/assembly_dependency.py'):
                with self.subTest(kind=kind, name=name), tempfile.TemporaryDirectory() as temporary:
                    capture, root, output, _support, originals = self.fixture(Path(temporary))
                    path = root / name
                    path.unlink()
                    outside = Path(temporary) / 'replacement'
                    outside.write_bytes(originals[name])
                    if kind == 'symlink':
                        path.symlink_to(outside)
                    elif kind == 'hardlink':
                        os.link(outside, path)
                    else:
                        os.mkfifo(path)
                    with self.assertRaises(ValueError):
                        capture.capture_assembly_core(root, output, {})
                    self.assert_failed_only(capture, output)
                    self.assertEqual({path.name for path in output.iterdir()},
                                     {capture.ASSEMBLY_FAILURE_NAME})

    def test_assembly_capture_enforces_member_and_whole_group_boundaries(self):
        from contextlib import ExitStack
        for kind in ('empty', 'next_byte', 'input_total'):
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as temporary:
                capture, root, output, _support, _originals = self.fixture(Path(temporary))
                self.assertEqual(capture.MEMBER_LIMIT, 1 << 20)
                self.assertEqual(capture.RETAINED_TOTAL_LIMIT, 2 << 20)
                source = capture.ASSEMBLY_SOURCES[0]
                if kind != 'input_total':
                    (root / source).write_bytes(b'' if kind == 'empty' else b'x' * ((1 << 20) + 1))
                reads = []
                original_read = capture.capture_regular

                def observed(path, limit, expected=None):
                    reads.append(path)
                    return original_read(path, limit, expected)

                with ExitStack() as scope:
                    scope.enter_context(mock.patch.object(capture, 'capture_regular', side_effect=observed))
                    if kind == 'input_total':
                        scope.enter_context(mock.patch.object(capture, 'INPUT_TOTAL_LIMIT', 1))
                    with self.assertRaises(ValueError):
                        capture.capture_assembly_core(root, output, {})
                self.assertEqual([path for path in reads if path.is_relative_to(root)],
                                 [root / capture.SUPPORT])
                self.assert_failed_only(capture, output)
                self.assertEqual({path.name for path in output.iterdir()},
                                 {capture.ASSEMBLY_FAILURE_NAME})
        with tempfile.TemporaryDirectory() as temporary:
            capture, root, output, _support, _originals = self.fixture(Path(temporary))
            source = capture.ASSEMBLY_SOURCES[0]
            raw = b'x' * (1 << 20)
            (root / source).write_bytes(raw)
            result = capture.capture_assembly_core(root, output, {})
            self.assertEqual(result['status'], 'CAPTURED_COMPLETE_ORIGINALS')
            self.assertEqual((output / capture.ASSEMBLY_OUTPUT_NAMES[source]).read_bytes(), raw)
        for excess in (0, 1):
            with self.subTest(group_excess=excess), tempfile.TemporaryDirectory() as temporary:
                capture, root, output, _support, originals = self.fixture(Path(temporary))
                original_encode = capture.encoded
                manifest_size, group_size = [], []

                def bounded_encoding(value):
                    raw = original_encode(value)
                    if value.get('schema') == 'hepta.hia.assembly-core-post-generation-inputs.v1':
                        manifest_size.append(len(raw))
                    if (value.get('schema') == capture.ASSEMBLY_SCHEMA
                            and value.get('status') == 'CAPTURED_COMPLETE_ORIGINALS'):
                        self.assertEqual(len(manifest_size), 1)
                        size = len(originals[capture.ASSEMBLY_SOURCES[0]]) + manifest_size[0] + len(raw)
                        group_size.append(size)
                        capture.RETAINED_TOTAL_LIMIT = size - excess
                    return raw

                with mock.patch.object(capture, 'RETAINED_TOTAL_LIMIT', 2 << 20), \
                        mock.patch.object(capture, 'encoded', side_effect=bounded_encoding):
                    if excess:
                        with self.assertRaisesRegex(ValueError, 'evidence group exceeds'):
                            capture.capture_assembly_core(root, output, {})
                        self.assert_failed_only(capture, output)
                        self.assertEqual({path.name for path in output.iterdir()},
                                         {capture.ASSEMBLY_FAILURE_NAME})
                    else:
                        result = capture.capture_assembly_core(root, output, {})
                        self.assertEqual(result['status'], 'CAPTURED_COMPLETE_ORIGINALS')
                        self.assertEqual(sum(path.stat().st_size for path in output.iterdir()),
                                         group_size[0])
                    self.assertEqual(len(group_size), 1)
                self.assertEqual(capture.RETAINED_TOTAL_LIMIT, 2 << 20)

    def test_assembly_capture_rechecks_predeclared_inode_before_body_read(self):
        for name in ('tools/generate_hia_assembly_core_frontend.py',
                     'examples/hia_bootstrap/assembly_core_frontend.hepta'):
            with self.subTest(name=name), tempfile.TemporaryDirectory() as temporary:
                capture, root, output, _support, originals = self.fixture(Path(temporary))
                original_capture = capture.capture_regular
                original_read = os.read
                changed, entered, reads = [], [], []
                target = root / name

                def observed_read(descriptor, size):
                    if entered:
                        reads.append(descriptor)
                    return original_read(descriptor, size)

                def replaced(path, limit, expected=None):
                    if path == target and expected is not None and not changed:
                        replacement = Path(temporary) / 'same-bytes-replacement'
                        replacement.write_bytes(originals[name])
                        os.replace(replacement, target)
                        changed.append(True)
                        entered.append(True)
                        try:
                            return original_capture(path, limit, expected)
                        finally:
                            entered.clear()
                    return original_capture(path, limit, expected)

                with mock.patch.object(capture, 'capture_regular', side_effect=replaced), \
                        mock.patch.object(capture.os, 'read', side_effect=observed_read):
                    with self.assertRaisesRegex(ValueError, 'complete group admission'):
                        capture.capture_assembly_core(root, output, {})
                self.assertEqual(changed, [True])
                self.assertEqual(reads, [])
                self.assert_failed_only(capture, output)

    def test_assembly_capture_late_failure_or_interrupt_has_no_ready(self):
        import io
        kinds = ('input_after_write', 'source_after_write', 'retained_after_write',
                 'retained_replaced', 'source_after_success', 'report_after_success',
                 'write_error', 'interrupt')
        for kind in kinds:
            with self.subTest(kind=kind), tempfile.TemporaryDirectory() as temporary:
                capture, root, output, _support, originals = self.fixture(Path(temporary))
                source = capture.ASSEMBLY_SOURCES[0]
                member = capture.ASSEMBLY_OUTPUT_NAMES[source]
                author = capture.ASSEMBLY_AUTHORS[source]
                original_write = capture.write_new
                changed = []

                def fault(path, raw):
                    if kind == 'write_error' and path.name == member:
                        raise OSError('original evidence write failed')
                    if kind == 'interrupt' and path.name == member:
                        raise KeyboardInterrupt('original evidence interrupted')
                    identity = original_write(path, raw)
                    if path.name == member and not changed:
                        if kind == 'input_after_write':
                            (root / author).write_bytes(originals[author] + b'late input change')
                            changed.append(True)
                        elif kind == 'source_after_write':
                            (root / source).write_bytes(originals[source] + b'late original change')
                            changed.append(True)
                        elif kind == 'retained_after_write':
                            path.chmod(0o600)
                            try:
                                path.write_bytes(raw + b'late retained change')
                            finally:
                                path.chmod(0o400)
                            changed.append(True)
                        elif kind == 'retained_replaced':
                            replacement = Path(temporary) / 'same-bytes-retained'
                            replacement.write_bytes(raw)
                            replacement.chmod(0o400)
                            os.replace(replacement, path)
                            changed.append(True)
                    if path.name == capture.ASSEMBLY_SUCCESS_NAME:
                        if kind == 'source_after_success':
                            (root / source).write_bytes(originals[source] + b'after success record')
                            changed.append(True)
                        elif kind == 'report_after_success':
                            path.chmod(0o600)
                            try:
                                path.write_bytes(raw + b'changed report')
                            finally:
                                path.chmod(0o400)
                            changed.append(True)
                    return identity

                stdout = io.StringIO()
                with mock.patch.object(capture, '__file__', str(root / capture.SELF)), \
                        mock.patch.object(capture, 'write_new', side_effect=fault), \
                        mock.patch('sys.stdout', stdout):
                    if kind == 'interrupt':
                        with self.assertRaises(KeyboardInterrupt):
                            capture.main(['--assembly-core-frontend', '--output', str(output)])
                        self.assertEqual(stdout.getvalue(), '')
                    else:
                        self.assertEqual(capture.main([
                            '--assembly-core-frontend', '--output', str(output)]), 1)
                        rows = [json.loads(line) for line in stdout.getvalue().splitlines()]
                        self.assertEqual(len(rows), 1)
                        self.assertIs(rows[0]['diagnostic_ready'], False)
                        self.assertEqual(rows[0]['status'], 'HOLD')
                        self.assertEqual(rows[0]['schema'], capture.ASSEMBLY_SCHEMA)
                failure = json.loads((output / capture.ASSEMBLY_FAILURE_NAME).read_bytes())
                self.assertEqual(failure['status'], 'FAILED')
                self.assertIs(failure['diagnostic_ready'], False)
                self.assertIs(failure['qualification_granted'], False)
                self.assertEqual((output / capture.ASSEMBLY_SUCCESS_NAME).exists(),
                                 kind in ('source_after_success', 'report_after_success'))


if __name__ == '__main__':
    unittest.main()
