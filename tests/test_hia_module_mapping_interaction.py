"""Original JSON spans and observed object bytes share one Core materialization."""
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import unittest
from unittest.mock import Mock, patch

from hepta import hia_module_source_map as mapping
from hepta import hia_program_native as backend
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_core_api import link_module_workspace_with_map
from hepta.hia_json_source_positions import SELECTOR
from hepta.hia_module_interface import (
    ModuleInterfaceRejected, TARGET, _adapt_typed, _link_adapted_workspace,
    adapt_workspace_interfaces, module_interface_profile,
)
from hepta.hia_program import HIAProgramRejected
from hepta.hia_source_map import MachineSourceMapRejected
from tests.test_hia_core_module_graph_native import project
from tests.test_hia_module_interface import returned_loan_workspace
from tests import test_hia_module_source_map as source_tests
from tests.test_hia_module_source_map import _NATIVE, pointer, wire


class ModuleMappingInteractionSourceTests(unittest.TestCase):
    def test_discovery_keeps_three_distinct_location_domains_and_existing_mcp(self):
        profile = module_interface_profile()
        json_map = profile['source_maps']
        structural = profile['structural_origin']
        objects = profile['object_source_map']
        self.assertEqual(json_map['schema'], 'hepta.hia.module-source-map.v1')
        self.assertEqual(structural['schema'], 'hepta.hia.core-workspace-origin.v1')
        self.assertEqual(objects['schema'], 'hepta.hia.module-object-source-map.v1')
        self.assertTrue(profile['MCP_available'])
        self.assertEqual(profile['MCP_producer']['core_schemas'], ['hepta.hia.program.v8'])
        self.assertTrue(json_map['mcp_typed_producer_map_enabled'])
        self.assertFalse(json_map['mcp_additional_native_owner'])
        self.assertFalse(json_map['closed_core_intake_supported'])
        self.assertFalse(structural['source_byte_spans'])
        self.assertFalse(structural['machine_locations'])
        self.assertFalse(objects['source_byte_spans'])
        self.assertTrue(objects['machine_locations'])
        self.assertFalse(objects['loaded_addresses'])
        self.assertFalse(objects['MCP_available'])
        json_map['node_kinds'].clear()
        objects['targets'].clear()
        again = module_interface_profile()
        self.assertIn('call_target', again['source_maps']['node_kinds'])
        self.assertEqual(again['object_source_map']['targets'], [TARGET])

    def test_public_rejection_types_do_not_shadow_each_other(self):
        native = Mock()
        native.run.side_effect = AssertionError('refused selection reached graph')
        with patch.object(mapping, 'source_positions', side_effect=AssertionError('position owner')):
            with self.assertRaises(ModuleInterfaceRejected) as json_error:
                link_module_workspace_with_map(b'{}', native=native, target='wrong')
            self.assertEqual(json_error.exception.code, 'E_HIA_MODULE_TARGET')
            with self.assertRaises(MachineSourceMapRejected):
                mapping.emit_module_workspace_machine_with_map({}, native=native, target='wrong')
        native.run.assert_not_called()

    def test_object_mapping_refuses_closed_intake_before_parsing_or_graph(self):
        from hepta import hia_native_helpers as helpers
        native = Mock()
        with (patch('hepta.hia_module_interface._adapt_typed',
                    side_effect=AssertionError('closed intake reached workspace parsing')),
              patch.object(mapping, 'source_positions',
                           side_effect=AssertionError('closed intake acquired an extra owner'))):
            for selected, intake in ((True, None), (False, object())):
                with (self.subTest(selected=selected),
                      patch.object(helpers, 'core_json_arm64_composition_selected', return_value=selected),
                      patch.object(helpers, 'current_core_json_intake', return_value=intake)):
                    with self.assertRaisesRegex(MachineSourceMapRejected, 'closed six-owner'):
                        mapping.emit_module_workspace_machine_with_map(b'{}', native=native, target=TARGET)
        native.run.assert_not_called()


@unittest.skipUnless(_NATIVE, 'actual graph and position images require Linux x86-64 and ld')
class ModuleMappingInteractionNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        keep = os.environ.get('HIA_MODULE_SOURCE_MAP_EVIDENCE_DIR')
        if keep:
            with patch.dict(os.environ, {'HIA_MODULE_SOURCE_MAP_EVIDENCE_DIR': str(Path(keep) / 'interaction')}):
                source_tests.ModuleSourceMapNativeTests.setUpClass.__func__(cls)
        else:
            source_tests.ModuleSourceMapNativeTests.setUpClass.__func__(cls)

    tearDownClass = classmethod(source_tests.ModuleSourceMapNativeTests.tearDownClass.__func__)

    def test_same_native_observation_feeds_json_structural_and_object_locations(self):
        for original in (project(7), returned_loan_workspace(8), returned_loan_workspace(9)):
            with self.subTest(schema=original['modules'][0]['core']['schema']):
                typed, _ = adapt_workspace_interfaces(original, native=self.graph, target=TARGET)
                raw = wire(typed).replace(b'"module"', b'"\\u006dodule"')
                with patch.dict(os.environ, {SELECTOR: str(self.manifest)}):
                    positioned = mapping.source_positions(raw)
                legacy, required, frozen = _adapt_typed(raw, TARGET)
                with patch.object(self.graph, 'run', wraps=self.graph.run) as native:
                    checked, receipt = _link_adapted_workspace(
                        legacy, required, frozen, native=self.graph, target=TARGET,
                        include_provenance=True)
                    json_map = mapping._mapping_for_module_link(
                        checked, receipt, positioned, source_name='original.json', target=TARGET)
                    assembly = render_assembly(checked)
                    image, observed = backend.emit_assembly_machine_with_map(
                        assembly, source_name='<linked-module-core>', target=TARGET)
                    object_map = mapping._join_object_map(
                        checked, receipt['structural_origin'], assembly, image, observed,
                        sha256(Path(mapping.__file__).read_bytes()).hexdigest())
                self.assertEqual(native.call_count, 1)
                self.assertEqual(json_map['core_sha256'], object_map['linked_core_sha256'])
                self.assertEqual(json_map['source_sha256'], object_map['workspace_input_sha256'])
                self.assertEqual(json_map['native_graph_input_sha256'],
                                 object_map['native_graph_input_sha256'])
                self.assertEqual(json_map['native_graph_result_sha256'],
                                 object_map['native_graph_result_sha256'])
                self.assertEqual(image.object_bytes, backend.emit_program_machine(checked).object_bytes)
                self.assertEqual(object_map['generated_assembly']['sha256'],
                                 sha256(assembly.encode()).hexdigest())
                self.assertNotEqual(object_map['workspace_input_sha256'],
                                    object_map['generated_assembly']['sha256'])
                for row in json_map['nodes']:
                    self.assertEqual(json.loads(raw[row['byte_start']:row['byte_end']]),
                                     pointer(typed, row['source_path']))
                json_instructions = {row['path']: row for row in json_map['nodes']
                                     if row['kind'] == 'instruction'}
                for row in object_map['nodes']:
                    self.assertEqual(row['source_path'], json_instructions[row['linked_path']]['source_path'])
                self.assertFalse(object_map['source_byte_spans'])
                self.assertFalse(object_map['mapping_grants_admission'])

    def test_object_mapping_does_not_acquire_an_original_json_position_owner(self):
        typed, _ = adapt_workspace_interfaces(project(), native=self.graph, target=TARGET)
        raw = wire(typed)
        before = len(self.calls)
        with (patch.dict(os.environ, {SELECTOR: '/missing-unselected-position-image'}),
              patch.object(mapping, 'source_positions', side_effect=AssertionError('extra position owner')),
              patch.object(self.graph, 'run', wraps=self.graph.run) as graph):
            image, result = mapping.emit_module_workspace_machine_with_map(
                raw, native=self.graph, target=TARGET)
        self.assertEqual(graph.call_count, 1)
        self.assertEqual([call['role'] for call in self.calls[before:]], ['graph'])
        self.assertEqual(result['object_sha256'], image.sha256)
        self.assertFalse(result['source_byte_spans'])
        with patch.dict(os.environ, {SELECTOR: str(self.manifest)}):
            _, _, json_map = link_module_workspace_with_map(raw, native=self.graph, target=TARGET)
        self.assertEqual(json_map['core_sha256'], result['linked_core_sha256'])

    def test_provenance_selection_keeps_original_exception_and_json_refusal_origins(self):
        from hepta import hia_core_module_graph_native as graph_module
        typed, _ = adapt_workspace_interfaces(project(), native=self.graph, target=TARGET)
        typed['modules'][1]['core']['functions'][0]['blocks'][0]['term']['values'] = ['missing']
        raw = wire(typed)
        original = graph_module.verify_program
        caught = []

        def observe_core(candidate):
            try:
                return original(candidate)
            except HIAProgramRejected as error:
                caught.append(error)
                raise

        with (patch.object(graph_module, 'verify_program', side_effect=observe_core),
              patch.object(self.graph, 'run', wraps=self.graph.run) as graph,
              patch.object(backend, 'emit_assembly_machine_with_map',
                           side_effect=AssertionError('refused Core emitted bytes'))):
            with self.assertRaises(HIAProgramRejected) as object_error:
                mapping.emit_module_workspace_machine_with_map(raw, native=self.graph, target=TARGET)
        self.assertEqual(graph.call_count, 1)
        self.assertIs(object_error.exception, caught[0])
        origin = deepcopy(object_error.exception.workspace_source_origins)
        with (patch.dict(os.environ, {SELECTOR: str(self.manifest)}),
              patch.object(self.graph, 'run', wraps=self.graph.run) as graph):
            with self.assertRaises(HIAProgramRejected) as json_error:
                link_module_workspace_with_map(raw, native=self.graph, target=TARGET)
        self.assertEqual(graph.call_count, 1)
        self.assertEqual(json_error.exception.workspace_source_origins, origin)
        self.assertEqual((json_error.exception.code, str(json_error.exception), json_error.exception.location),
                         (object_error.exception.code, str(object_error.exception), object_error.exception.location))
        self.assertEqual(json_error.exception.source_mapping['status'], 'located')
        self.assertTrue(json_error.exception.source_span['source_path'].startswith('/modules/1/'))
        self.assertFalse(hasattr(object_error.exception, 'core_sha256'))


if __name__ == '__main__':
    unittest.main()

