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


if __name__ == '__main__':
    unittest.main()
