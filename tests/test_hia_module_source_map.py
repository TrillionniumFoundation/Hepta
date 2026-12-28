"""Same-invocation module origins, source controls and actual native observations."""
from copy import deepcopy
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_core_api import link_module_workspace, link_module_workspace_with_map
from hepta.hia_core_module_graph_native import NativeCoreModuleGraph, SOURCE as GRAPH_SOURCE
from hepta.hia_diagnostics import program_diagnostic
from hepta.hia_json_source_positions import ReferenceJsonPositions, SELECTOR, SourcePositionsUnavailable
from hepta.hia_json_source_positions_native import SOURCE as POSITION_SOURCE, SCHEMA, installed_source_positions
from hepta.hia_module_interface import (
    INTERFACE_SCHEMA, WORKSPACE_SCHEMA, TARGET, ModuleInterfaceRejected,
    adapt_workspace_interfaces, module_interface_profile,
)
from hepta.hia_module_source_map import _locations, _bind_refusal, module_source_map_profile
from hepta.hia_program import HIAProgramRejected
from tests.test_hia_core_module_graph_native import project
from tests.test_hia_module_interface import returned_loan_workspace
from tests.test_hia_program import b, c, f, m, ret
from tests.test_hia_rejection_diagnostics import core_refusal_documents


def wrapper(core, *, namespace='app', exports=None):
    core = deepcopy(core)
    core['module'] = namespace
    exports = [core['functions'][0]['name']] if exports is None else exports
    rows = []
    for fn in core['functions']:
        if fn['name'] not in exports:
            continue
        params = {value['name']: index for index, value in enumerate(fn['params'])}
        rows.append({'symbol': fn['name'], 'params': [value['type'] for value in fn['params']],
                     'results': fn['returns'], 'effects': fn['effects'],
                     'return_loans': [None if value is None else params[value]
                                      for value in fn.get('return_loans', [None] * len(fn['returns']))]})
    interface = {'schema': INTERFACE_SCHEMA, 'namespace': namespace,
                 'core_schema': core['schema'], 'targets': [TARGET], 'imports': [], 'exports': rows}
    return {'schema': WORKSPACE_SCHEMA, 'target': TARGET, 'entry': namespace,
            'modules': [{'core': core, 'interface': interface}]}


def simple(version=9, operations=0):
    doc = m(f('work', [('x', 'u8')], ['u8'], [], [
        b('entry', [('x', 'u8')], [c('constant_' + str(i), 'u8', i % 256)
                                  for i in range(operations)], ret('x'))]))
    doc['schema'] = 'hepta.hia.program.v' + str(version)
    return wrapper(doc)


def wire(value):
    return ('\r\n' + json.dumps(value, indent=2).replace('\n', '\r\n') + '\r\n').encode()


def pointer(value, path):
    for part in path.split('/')[1:] if path else ():
        part = part.replace('~1', '/').replace('~0', '~')
        value = value[int(part)] if type(value) is list else value[part]
    return value


class ModuleSourceMapSourceTests(unittest.TestCase):
    def test_discovery_is_detached_and_preserves_typed_owner_scope(self):
        first = module_interface_profile()['source_maps']
        self.assertEqual(first, module_source_map_profile())
        self.assertTrue(first['mcp_typed_producer_map_enabled'])
        self.assertFalse(first['mcp_additional_native_owner'])
        self.assertFalse(first['canonical_core_changed'])
        first['node_kinds'].clear()
        self.assertIn('call_target', module_source_map_profile()['node_kinds'])

    def test_immutable_wire_and_explicit_target_are_required_before_owners(self):
        with patch('hepta.hia_module_source_map.source_positions', side_effect=AssertionError('owner entry')):
            for value in ({}, bytearray(b'{}'), '{}'):
                with self.subTest(type=type(value).__name__), self.assertRaises(TypeError):
                    link_module_workspace_with_map(value, native=None, target=TARGET)
            with self.assertRaisesRegex(ModuleInterfaceRejected, 'E_HIA_MODULE_TARGET'):
                link_module_workspace_with_map(b'{}', native=None, target='aarch64-linux-android')

    def test_missing_selected_position_owner_never_falls_back_or_calls_graph(self):
        with (patch('hepta.hia_module_source_map._link_adapted_workspace',
                    side_effect=AssertionError('graph entry')),
              patch('hepta.hia_json_source_positions.ReferenceJsonPositions',
                    side_effect=AssertionError('host fallback'))):
            with patch.dict(os.environ, {'HEPTA_HIA_JSON_DECODE_MANIFEST': '/missing-decoder'}):
                with self.assertRaises(SourcePositionsUnavailable):
                    link_module_workspace_with_map(wire(simple()), native=None, target=TARGET)
            with patch.dict(os.environ, {SELECTOR: '/missing-position-owner'}):
                with self.assertRaises(OSError):
                    link_module_workspace_with_map(wire(simple()), native=None, target=TARGET)

    def test_closed_core_intake_refuses_before_explicit_extra_position_owner(self):
        from hepta import hia_native_helpers as helpers
        with (patch.dict(os.environ, {SELECTOR: '/not-an-extra-owner'}),
              patch.object(helpers, 'core_json_arm64_composition_selected', return_value=True),
              patch('hepta.hia_module_source_map.source_positions',
                    side_effect=AssertionError('extra native owner')),
              patch('hepta.hia_module_source_map._link_adapted_workspace',
                    side_effect=AssertionError('closed intake replay'))):
            with self.assertRaises(SourcePositionsUnavailable):
                link_module_workspace_with_map(wire(simple()), native=None, target=TARGET)

    def test_typed_positions_never_load_a_selected_fourth_owner_or_use_reference_fallback(self):
        from hepta.hia_module_source_map import typed_module_positions
        raw = wire(simple())
        self.assertEqual(typed_module_positions(raw).value, json.loads(raw))
        for selector in (SELECTOR, 'HEPTA_HIA_JSON_DECODE_MANIFEST', 'HEPTA_HIA_JSON_PREFLIGHT_MANIFEST'):
            with self.subTest(selector=selector), patch.dict(os.environ, {selector: '/unavailable-owner'}), \
                    patch('hepta.hia_json_source_positions.ReferenceJsonPositions',
                          side_effect=AssertionError('host fallback')), \
                    patch('hepta.hia_json_source_positions.installed_source_positions',
                          side_effect=AssertionError('fourth native owner')):
                with self.assertRaises(SourcePositionsUnavailable):
                    typed_module_positions(raw)

    def test_unavailable_module_refusal_serialization_cannot_reopen_a_position_owner(self):
        from hepta.hia_module_source_map import module_rejection
        raw = wire(simple())
        error = HIAProgramRejected('original refusal', 'E_HIA_LOAN',
                                   location={'function': 'work', 'kind': 'function'}, related_values=['x'])
        error.source_span = {'byte_start': 0, 'byte_end': 1, 'from_another_source': True}
        original_message = str(error)
        artifact = {'id': 'original', 'uri': 'hia://artifacts/original', 'sha256': sha256(raw).hexdigest()}
        with (patch.dict(os.environ, {SELECTOR: '/unavailable-owner'}),
              patch('hepta.hia_json_source_positions.installed_source_positions',
                    side_effect=AssertionError('fourth native owner')),
              patch('hepta.hia_diagnostics.bind_core_diagnostic',
                    side_effect=AssertionError('Core source replay'))):
            result = module_rejection(error, raw, positioned=None, source_artifact=artifact,
                                      target=TARGET, unavailable='explicit position route unavailable')
        self.assertEqual(result['diagnostic']['message'], original_message)
        self.assertEqual(result['diagnostic']['core_related_values'], ['x'])
        self.assertIsNone(result['diagnostic']['span'])
        self.assertEqual(result['diagnostic']['source_mapping']['status'], 'unavailable')
        self.assertFalse(result['accepted'])
        self.assertNotIn('core_sha256', result)

    def test_mapping_controls_refuse_changed_origin_order_or_admitted_body(self):
        value = simple()
        positions = ReferenceJsonPositions(wire(value))
        names = [{'module_index': 0, 'source_name': 'work', 'linked_name': 'work'}]
        canonical = {'functions': deepcopy(value['modules'][0]['core']['functions'])}
        actual = _locations(positions, names, canonical=canonical)
        self.assertTrue(any(row['kind'] == 'value_use' for row in actual))
        for field, changed in (('module_index', True), ('source_name', 'other'), ('linked_name', 'other')):
            broken = deepcopy(names)
            broken[0][field] = changed
            with self.subTest(field=field), self.assertRaises(ModuleInterfaceRejected):
                _locations(positions, broken, canonical=canonical)
        changed = deepcopy(canonical)
        changed['functions'][0]['blocks'][0]['term']['values'] = []
        with self.assertRaises(ModuleInterfaceRejected):
            _locations(positions, names, canonical=changed)

    def test_refusal_without_matching_origin_keeps_actual_error(self):
        from hepta.hia_module_interface import _adapt_typed
        raw = wire(simple())
        legacy, _, _ = _adapt_typed(raw, TARGET)
        error = HIAProgramRejected('original semantic refusal', 'E_HIA_LOAN',
                                   location={'function': 'work', 'kind': 'function'})
        original_message = str(error)
        error.workspace_source_origins = {'workspace_sha256': '0' * 64, 'function_names': []}
        _bind_refusal(error, ReferenceJsonPositions(raw), legacy, 'original.json')
        self.assertEqual(error.code, 'E_HIA_LOAN')
        self.assertEqual(str(error), original_message)
        self.assertEqual(error.source_mapping['status'], 'failed')
        self.assertFalse(hasattr(error, 'core_sha256'))

    def test_complete_module_map_pages_retain_original_nodes_with_framing_budget(self):
        from hepta.hia_agent_store import AgentStore
        from hepta.hia_source_map import publish_source_map
        value = simple(operations=900)
        raw = wire(value)
        rows = _locations(ReferenceJsonPositions(raw), [
            {'module_index': 0, 'source_name': 'work', 'linked_name': 'work'}])
        mapping = {'schema': 'hepta.hia.module-source-map.v1', 'source_sha256': sha256(raw).hexdigest(),
                   'core_sha256': '0' * 64, 'nodes': rows, 'mapping_grants_admission': False}
        with tempfile.TemporaryDirectory(prefix='hia-module-source-map-pages-') as directory:
            store = AgentStore(directory)
            ref = publish_source_map(store, mapping)
            index, _ = store.get_json(ref, kind='source-map')
            self.assertEqual(index['schema'], 'hepta.hia.module-source-map-index.v1')
            self.assertGreater(len(index['pages']), 1)
            observed = []
            for page_ref in index['pages']:
                page_raw, _ = store.get(page_ref, kind='source-map')
                self.assertLessEqual(len(page_raw), 256 * 1024)
                page = json.loads(page_raw)
                self.assertEqual(page['source_sha256'], mapping['source_sha256'])
                self.assertEqual(page['core_sha256'], mapping['core_sha256'])
                observed.extend(page['nodes'])
            self.assertEqual(observed, rows)
            self.assertEqual(index['node_count'], len(rows))
            self.assertTrue(index['complete'])


_NATIVE = platform.system() == 'Linux' and platform.machine() == 'x86_64' and shutil.which('ld')


@unittest.skipUnless(_NATIVE, 'actual native graph and position images require Linux x86-64 and ld')
class ModuleSourceMapNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        from tools.qualify_hia_selfhost import build_seed, compile_stage
        keep = os.environ.get('HIA_MODULE_SOURCE_MAP_EVIDENCE_DIR')
        cls.temporary = None if keep else tempfile.TemporaryDirectory(prefix='hia-module-source-map-native-')
        cls.folder = Path(keep if keep else cls.temporary.name)
        if keep:
            cls.folder.mkdir(parents=True, exist_ok=False)
        seed, seed_receipt = build_seed(cls.folder)
        graph_image, graph_receipt = compile_stage(
            cls.folder, 'graph', seed, GRAPH_SOURCE.read_bytes(), image_format='seed-shared')
        positions_image, position_receipt = compile_stage(
            cls.folder, 'positions', seed, POSITION_SOURCE.read_bytes(), image_format='seed-shared')
        cls.graph = NativeCoreModuleGraph(graph_image.read_bytes(), sha256(graph_image.read_bytes()).hexdigest())
        cls.manifest = cls.folder / 'positions.json'
        cls.manifest.write_text(json.dumps({'schema': SCHEMA,
            'source_sha256': sha256(POSITION_SOURCE.read_bytes()).hexdigest(),
            'image_path': positions_image.name, 'image_sha256': sha256(positions_image.read_bytes()).hexdigest(),
            'compiler_sha256': sha256(seed.read_bytes()).hexdigest()}))
        cls.positions = installed_source_positions(str(cls.manifest))
        cls.calls = []
        for role, owner in (('graph', cls.graph), ('positions', cls.positions)):
            actual_entry = owner._entry

            def observed(source, source_size, output, output_size, workspace, workspace_size,
                         role=role, actual_entry=actual_entry):
                raw = ctypes.string_at(source, source_size)
                result = actual_entry(source, source_size, output, output_size, workspace, workspace_size)
                returned = ctypes.string_at(output, result) if 64 <= result <= output_size else b''
                ordinal = len(cls.calls)
                stem = f'{ordinal:03d}-{role}'
                (cls.folder / (stem + '.input')).write_bytes(raw)
                (cls.folder / (stem + '.output')).write_bytes(returned)
                cls.calls.append({'role': role, 'ordinal': ordinal, 'status': result,
                                  'input_sha256': sha256(raw).hexdigest(), 'input_bytes': len(raw),
                                  'output_sha256': sha256(returned).hexdigest(), 'output_bytes': len(returned),
                                  'output_capacity': output_size, 'workspace_capacity': workspace_size})
                return result

            owner._entry = observed
        cls.receipts = {'seed': seed_receipt, 'graph': graph_receipt, 'positions': position_receipt}

    @classmethod
    def tearDownClass(cls):
        (cls.folder / 'ACTUAL_NATIVE_CALLS.json').write_text(json.dumps({
            'schema': 'hepta.module-source-map-native-observations.v1', 'calls': cls.calls,
            'compile_receipts': cls.receipts, 'cold_selfhosting_qualified': False,
            'installed_typed_mcp_qualified': False, 'whole_product_qualified': False,
        }, indent=2) + '\n')
        if cls.temporary is not None:
            cls.temporary.cleanup()

    def mapped(self, raw):
        with (patch.dict(os.environ, {SELECTOR: str(self.manifest)}),
              patch.object(self.graph, 'run', wraps=self.graph.run) as observed):
            result = link_module_workspace_with_map(
                raw, native=self.graph, target=TARGET, source_name='原始模块.json')
        self.assertEqual(observed.call_count, 1)
        self.assertEqual(result[2]['source_sha256'], sha256(raw).hexdigest())
        document = json.loads(raw)
        for row in result[2]['nodes']:
            self.assertEqual(json.loads(raw[row['byte_start']:row['byte_end']]),
                             pointer(document, row['source_path']))
        return result

    def test_original_escaped_tokens_crlf_and_actual_call_targets(self):
        typed, _ = adapt_workspace_interfaces(project(), native=self.graph, target=TARGET)
        raw = wire(typed).replace(b'"module"', b'"\\u006dodule"').replace(b'"work"', b'"\\u0077ork"')
        ordinary, original = link_module_workspace(raw, native=self.graph, target=TARGET)
        checked, receipt, mapping = self.mapped(raw)
        self.assertEqual(checked.canonical_bytes, ordinary.canonical_bytes)
        self.assertEqual(receipt, original)
        self.assertEqual(mapping['native_graph_result_sha256'], receipt['graph']['native_graph_result_sha256'])
        functions = [row for row in mapping['nodes'] if row['kind'] == 'function']
        self.assertEqual([(row['path'], row['function'], row['source_function']) for row in functions],
                         [('/functions/0', 'work', 'work'), ('/functions/1', 'f1', 'work')])
        self.assertEqual(functions[1]['source_path'], '/modules/1/core/functions/0/name')
        self.assertEqual(raw[functions[1]['byte_start']:functions[1]['byte_end']], b'"\\u0077ork"')
        call = next(row for row in mapping['nodes'] if row['kind'] == 'call_target')
        self.assertEqual((call['value'], call['source_value']), ('f1', 'use'))
        self.assertEqual(raw[call['byte_start']:call['byte_end']], b'"use"')
        self.assertGreater(call['line'], 1)
        self.assertFalse(mapping['mapping_grants_admission'])

    def test_native_public_name_collision_uses_actual_generated_name(self):
        value = project()
        value['modules'][0]['core']['functions'][0]['name'] = 'f1'
        value['modules'][0]['exports'] = ['f1']
        typed, _ = adapt_workspace_interfaces(value, native=self.graph, target=TARGET)
        checked, _, mapping = self.mapped(wire(typed))
        self.assertEqual([fn['name'] for fn in checked.as_dict()['functions']], ['f1', 'f2'])
        self.assertEqual(next(row for row in mapping['nodes'] if row['kind'] == 'call_target')['value'], 'f2')
        source_function = [row for row in mapping['nodes'] if row['kind'] == 'function'][1]
        self.assertEqual((source_function['function'], source_function['source_function']), ('f2', 'work'))

    def test_all_primitive_versions_preserve_identical_admitted_core(self):
        for version in range(1, 10):
            with self.subTest(version=version):
                raw = wire(simple(version))
                checked, receipt, mapping = self.mapped(raw)
                ordinary, original = link_module_workspace(raw, native=self.graph, target=TARGET)
                self.assertEqual(checked.canonical_bytes, ordinary.canonical_bytes)
                self.assertEqual(receipt, original)
                self.assertEqual(mapping['core_sha256'], checked.sha256)

    def test_returned_loans_keep_original_parameter_origins(self):
        for version in (8, 9):
            with self.subTest(version=version):
                typed, _ = adapt_workspace_interfaces(returned_loan_workspace(version),
                                                       native=self.graph, target=TARGET)
                raw = wire(typed)
                checked, _, mapping = self.mapped(raw)
                rows = [row for row in mapping['nodes'] if '/return_loans/' in row['path']]
                self.assertTrue(rows)
                for row in rows:
                    self.assertEqual(pointer(checked.as_dict(), row['path']), row['value'])
                    self.assertEqual(pointer(typed, row['source_path']), row['value'])

    def test_original_ssa_and_loan_refusals_locate_second_module_and_related_values(self):
        for label, invalid in core_refusal_documents():
            if label == 'function':
                continue  # Duplicate names are the native graph's own earlier refusal.
            value = simple()
            invalid_module = wrapper(invalid, namespace='lib', exports=[])['modules'][0]
            value['modules'].append(invalid_module)
            raw = wire(value)
            with self.subTest(label=label):
                with self.assertRaises(HIAProgramRejected) as ordinary:
                    link_module_workspace(raw, native=self.graph, target=TARGET)
                with (patch.dict(os.environ, {SELECTOR: str(self.manifest)}),
                      patch.object(self.graph, 'run', wraps=self.graph.run) as observed):
                    with self.assertRaises(HIAProgramRejected) as refusal:
                        link_module_workspace_with_map(raw, native=self.graph, target=TARGET,
                                                       source_name='original.json')
                self.assertEqual(observed.call_count, 1)
                error = refusal.exception
                self.assertEqual((error.code, str(error), error.location),
                                 (ordinary.exception.code, str(ordinary.exception), ordinary.exception.location))
                diagnostic = program_diagnostic(error)
                self.assertEqual(diagnostic['source_mapping']['status'], 'located')
                self.assertTrue(diagnostic['span']['source_path'].startswith('/modules/1/core/functions/0/'))
                self.assertTrue(diagnostic['span']['path'].startswith('/functions/1/'))
                self.assertEqual(diagnostic['span']['source_function'], 'calculate')
                self.assertEqual(diagnostic['span']['function'], 'f1')
                self.assertEqual(diagnostic['source_sha256'], sha256(raw).hexdigest())
                if label == 'loan':
                    self.assertEqual({row['value'] for row in diagnostic['related']}, {'owner', 'reader'})
                self.assertFalse(hasattr(error, 'core_sha256'))

    def test_complete_ids_use_the_same_actual_graph_and_original_tokens(self):
        from hepta.hia_core_api import link_module_workspace_with_complete_map
        typed, _ = adapt_workspace_interfaces(project(), native=self.graph, target=TARGET)
        raw = wire(typed).replace(b'"module"', b'"\\u006dodule"').replace(b'"work"', b'"\\u0077ork"')
        ordinary, original = link_module_workspace(raw, native=self.graph, target=TARGET)
        with (patch.dict(os.environ, {SELECTOR: str(self.manifest)}),
              patch.object(self.graph, 'run', wraps=self.graph.run) as observed):
            checked, receipt, mapping = link_module_workspace_with_complete_map(
                raw, native=self.graph, target=TARGET, source_name='原始模块.json')
        self.assertEqual(observed.call_count, 1)
        self.assertEqual(checked.canonical_bytes, ordinary.canonical_bytes)
        self.assertEqual(receipt, original)
        self.assertTrue(mapping['complete'])
        self.assertFalse(mapping['mapping_grants_execution'])
        index = {row['id']: row for row in mapping['nodes']}
        for fi, prefix in enumerate(('/modules/0/core/functions/0', '/modules/1/core/functions/0')):
            for suffix in ('', '/blocks/0'):
                self.assertIn('source:' + prefix + suffix, index)
                self.assertIn('core:/functions/' + str(fi) + suffix, index)
        self.assertEqual(raw[index['source:/modules/1/core/functions/0']['span']['byte_start']:
                             index['source:/modules/1/core/functions/0']['span']['byte_end']], b'"\\u0077ork"')
        self.assertTrue(any(row.get('relation') == 'module_interface_binding' for row in mapping['nodes']))
        self.assertTrue(any(row.get('relation') == 'definition_use' for row in mapping['nodes']))
        self.assertTrue(any(row.get('relation') == 'module_target' for row in mapping['nodes']))

    def test_complete_returned_loans_keep_contract_and_definition_origins(self):
        from hepta.hia_core_api import link_module_workspace_with_complete_map
        for version in (8, 9):
            typed, _ = adapt_workspace_interfaces(returned_loan_workspace(version),
                                                   native=self.graph, target=TARGET)
            raw = wire(typed)
            with (self.subTest(version=version), patch.dict(os.environ, {SELECTOR: str(self.manifest)}),
                  patch.object(self.graph, 'run', wraps=self.graph.run) as observed):
                checked, receipt, mapping = link_module_workspace_with_complete_map(
                    raw, native=self.graph, target=TARGET)
            self.assertEqual(observed.call_count, 1)
            index = {row['id']: row for row in mapping['nodes']}
            self.assertTrue(any(row.get('relation') == 'module_returned_loan_origin'
                                for row in mapping['nodes']))
            origins = [row for row in mapping['nodes'] if row.get('relation') == 'module_link']
            resources = [row for row in mapping['nodes'] if row['kind'] == 'resource_transition']
            self.assertTrue(resources)
            for row in mapping['nodes']:
                if row['domain'] == 'core':
                    self.assertTrue(any(edge['from'] == row['id'] for edge in origins), row['id'])
            for row in resources:
                origin = next(edge for edge in origins if edge['from'] == row['id'])
                instruction_origin = next(edge for edge in origins
                                          if edge['from'] == row['instruction_id'])
                self.assertEqual(origin['to'], instruction_origin['to'])
                self.assertEqual(index[origin['to']]['kind'], 'instruction')
                self.assertEqual(origin['transformation'], 'resource_transition_at_original_instruction')
                self.assertIn('token_id', index[origin['to']])
            for row in mapping['nodes']:
                if row['kind'] == 'relation':
                    self.assertIn(row['from'], index)
                    self.assertIn(row['to'], index)
                if row['domain'] == 'source' and row['kind'] == 'returned_loan_origin':
                    token = row['token_id'][len('source-token:'):]
                    self.assertEqual(json.loads(raw[row['span']['byte_start']:row['span']['byte_end']]),
                                     pointer(typed, token))
            self.assertEqual(mapping['core_sha256'], checked.sha256)

    def test_complete_map_rejects_forged_origins_without_reinvoking_graph(self):
        from hepta.hia_core_api import link_module_workspace_with_complete_map
        from hepta.hia_context_source_map import _complete_mapping_for_module_link
        typed, _ = adapt_workspace_interfaces(project(), native=self.graph, target=TARGET)
        raw = wire(typed)
        with patch.dict(os.environ, {SELECTOR: str(self.manifest)}):
            checked, receipt, original = link_module_workspace_with_complete_map(
                raw, native=self.graph, target=TARGET)
        positioned = ReferenceJsonPositions(raw)
        for change in ('function', 'binding', 'interface', 'source'):
            broken = deepcopy(receipt)
            if change == 'function':
                broken['graph']['function_names'][1]['linked_name'] = 'foreign'
            elif change == 'binding':
                broken['imports'][0]['native_function_index'] = True
            elif change == 'interface':
                broken['interfaces'][0]['targets'] = ['aarch64-apple-darwin']
            else:
                broken['workspace_input_sha256'] = '0' * 64
            with (self.subTest(change=change),
                  patch.object(self.graph, 'run', side_effect=AssertionError('graph replay'))):
                with self.assertRaises(ValueError):
                    _complete_mapping_for_module_link(
                        checked, broken, positioned, source_name='<memory>', target=TARGET)
        self.assertEqual(original['core_sha256'], checked.sha256)

    def test_complete_public_validation_relinks_once_and_rejects_changed_node(self):
        from hepta.hia_core_api import (
            link_module_workspace_with_complete_map, validate_module_complete_source_map)
        raw = wire(simple())
        with patch.dict(os.environ, {SELECTOR: str(self.manifest)}):
            checked, receipt, mapping = link_module_workspace_with_complete_map(
                raw, native=self.graph, target=TARGET)
            with patch.object(self.graph, 'run', wraps=self.graph.run) as observed:
                validated, replay, detached = validate_module_complete_source_map(
                    raw, mapping, native=self.graph, target=TARGET)
            self.assertEqual(observed.call_count, 1)
            self.assertEqual(validated.canonical_bytes, checked.canonical_bytes)
            self.assertEqual(replay, receipt)
            self.assertEqual(detached, mapping)
            changed = deepcopy(mapping)
            changed['nodes'][-1]['to'] = 'core:foreign'
            with patch.object(self.graph, 'run', wraps=self.graph.run) as observed:
                with self.assertRaises(ValueError):
                    validate_module_complete_source_map(raw, changed, native=self.graph, target=TARGET)
            self.assertEqual(observed.call_count, 1)


if __name__ == '__main__':
    unittest.main()
