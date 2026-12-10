"""Agent routing/custody controls, without executing a native image.

Native policy, discovery execution and full Worker/MCP qualification require
separate exact-source component/operator results. Stubbed callbacks below are
adversarial protocol controls, never a hosted semantic resolver or product.
"""
from __future__ import annotations

from contextlib import ExitStack, contextmanager
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import threading
from types import SimpleNamespace
import unittest
from unittest.mock import Mock, patch

from jsonschema import Draft202012Validator, ValidationError

from hepta import hia_agent_typed_workspace as typed
from hepta import hia_native_helpers as helpers
from hepta.hia_agent_candidate_native import NativeAgentCandidateImport
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, wire
from hepta.hia_nominal_program_native import LEGACY_SELECTORS, SELECTOR, PIN_SELECTOR
from hepta.hia_service_discovery_native import ServiceDiscoveryFrame
from hepta.hia_service_inspection_native import ServiceInspectionFrame

ROOT = Path(__file__).resolve().parents[1]


def importer():
    value = object.__new__(NativeAgentCandidateImport)
    value._nominal = b'unit-test-nominal-image-not-executable'
    value._diagnostics = '/unit-test/diagnostics'
    return value


@contextmanager
def selected(*, missing=(), foreign_owner=False):
    """Only model scope metadata; no executable mapping is created."""
    events = []
    selections = {name: '/unit-test/' + name for name in typed.HELPER_SELECTORS
                  if name not in missing}
    value = importer()
    selections['HEPTA_HIA_AGENT_INSPECTION_MANIFEST'] = value._diagnostics
    from hepta.hia_typed_workspace_worker_bundle import NativeTypedWorkspaceWorkerBinding
    active = object.__new__(NativeTypedWorkspaceWorkerBinding)
    active.selections = selections
    active.check = lambda: events.append('bundle')
    active.native_candidate_import = value
    owner = (os.getpid() + int(foreign_owner), threading.get_ident())
    with patch.dict(os.environ, {}, clear=True), patch.object(helpers, '_ACTIVE', active), \
            patch.object(helpers, '_SCOPE_OWNER', owner):
        yield active, events


class TypedAgentContractControls(unittest.TestCase):
    def test_01_original_ten_inputs_and_eleven_outputs_remain_exact(self):
        baseline = json.loads((ROOT / 'tests/fixtures/hia_agent_typed_workspace_original_contract_v1.json').read_bytes())
        current = json.loads((ROOT / 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes())
        self.assertEqual(baseline['source_commit'], '18fe607db5f0c0b0b1ff950c7115e5d15e282095')
        self.assertEqual(baseline['catalog_sha256'], 'faa057a2318d88a0b4cd296f3eaf315c3a1dbbfd98909dc63c8bfa78a8398e74')
        self.assertEqual([t['name'] for t in current['tools']], baseline['tool_names'])
        self.assertEqual(len(current['tools']), 11)
        for tool in current['tools']:
            for field in ('inputSchema', 'outputSchema'):
                if tool['name'] == 'hia_candidate' and field == 'inputSchema':
                    continue
                with self.subTest(tool=tool['name'], field=field):
                    self.assertEqual(sha256(wire(tool[field])).hexdigest(), baseline['schemas'][tool['name']][field])

    def test_02_only_explicit_v3_and_v6_candidate_formats_are_added(self):
        catalog = json.loads((ROOT / 'docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json').read_bytes())
        schema = next(t['inputSchema'] for t in catalog['tools'] if t['name'] == 'hia_candidate')
        operation = schema['properties']['change']['oneOf'][0]
        self.assertEqual(set(operation['properties']), {'kind', 'format', 'source'})
        self.assertEqual(operation['properties']['format']['enum'], ['hia-asm.v1', 'core-json', typed.FORMAT, 'typed-workspace-json.v6'])
        ref = {'id': 'test-artifact', 'sha256': 'a' * 64, 'uri': 'hia://artifacts/test-artifact'}
        args = {'catalog_sha256': 'b' * 64, 'context': {'id': 'test-context', 'sha256': 'c' * 64},
                'request_key': 'test-key', 'change': {'kind': 'import', 'format': typed.FORMAT, 'source': ref}}
        check = Draft202012Validator(schema)
        check.validate(args)
        for format_name in ('typed-workspace-json.v2', 'typed-workspace-json.v4', 'auto', ''):
            with self.subTest(format=format_name), self.assertRaises(ValidationError):
                check.validate({**args, 'change': {**args['change'], 'format': format_name}})
        with self.assertRaises(ValidationError):
            check.validate({**args, 'change': {**args['change'], 'helper_path': '/tmp/untrusted'}})

    def test_03_guide_and_example_bind_exact_frozen_workspace_bytes(self):
        value = json.loads((ROOT / 'docs/HIA_AGENT_TYPED_WORKSPACE_V3_EXAMPLES.json').read_bytes())
        self.assertEqual(value['language_schema'], typed.WORKSPACE_SCHEMA)
        self.assertFalse(value['agent_route_qualified'])
        self.assertFalse(value['production_activated'])
        example, = value['examples']
        raw = example['workspace_utf8'].encode()
        self.assertEqual(raw, wire(example['workspace']))
        self.assertEqual(len(raw), 2487)
        self.assertEqual(sha256(raw).hexdigest(), 'bc0bda50371794e7dfcf1fddad529d5099e28162c0a2d256c14eac368785d568')
        self.assertEqual(example['workspace_sha256'], sha256(raw).hexdigest())
        self.assertEqual(example['public_entry'], 'main')
        self.assertFalse(typed.language_catalog()['machine_refinement_proved'])

    def test_04_all_closed_adapters_and_actual_execution_sources_are_bound(self):
        from hepta import hia_typed_workspace_json_native as json_owner
        from hepta import hia_typed_json_facts_adapter as facts
        from hepta import hia_typed_json_materializer_adapter as materializer
        from hepta import hia_typed_json_projector_adapter as projector
        from hepta.hia_loaded_source import loaded_source_identity
        for adapter, source, factory in (
            (facts, json_owner.FACTS_SOURCE, json_owner.NativeTypedJsonFacts),
            (materializer, json_owner.MATERIAL_SOURCE, json_owner.NativeTypedJsonMaterializer),
            (projector, json_owner.PROJECT_SOURCE, json_owner.NativeTypedJsonProjector),
        ):
            self.assertEqual(adapter.SOURCE, source)
            self.assertIs(getattr(adapter, factory.__name__), factory)
        identity = loaded_source_identity(typed.__name__, typed.PYTHON_OWNERS)
        self.assertEqual(set(identity), set(typed.PYTHON_OWNERS) | {'hia_loaded_source.py'})
        for name, pin in identity.items():
            self.assertEqual(pin, sha256((ROOT / 'hepta' / name).read_bytes()).hexdigest())

    def test_05_default_discovery_table_is_unchanged_and_roundtrips(self):
        from tools import generate_hia_agent_discovery as g
        catalogs = [g.opcode_catalog(s) for s in g.PRIMITIVE_PROFILES]
        recipes = [*(g.canonical_parts(v) for v in [*catalogs, g.schema_registry()]),
                   *list(g.profile_templates()),
                   *(g.canonical_parts(v) for v in g.HIAAgentService._reference_resource_documents().values())]
        table = g.pack_catalog_recipes(recipes)
        packed = g.pack_seed(table, history=32)
        self.assertEqual(g.WORKSPACE_BYTES, 72 * 1024)
        self.assertLessEqual(len(table) + len(packed), g.WORKSPACE_BYTES)
        actual, at = bytearray(), 0
        while at < len(packed):
            tag = packed[at]
            at += 1
            if tag < 128:
                extent = tag + 1
                self.assertLessEqual(at + extent, len(packed))
                actual.extend(packed[at:at + extent])
                at += extent
            else:
                self.assertLessEqual(at + 2, len(packed))
                distance = int.from_bytes(packed[at:at + 2], 'little')
                at += 2
                self.assertTrue(0 < distance <= len(actual))
                for _ in range((tag & 127) + 3):
                    actual.append(actual[-distance])
        self.assertEqual(bytes(actual), table)
        self.assertEqual(g.ROUTES['language'], (1, 2, 3, 4))
        self.assertFalse(hasattr(g, 'TYPED_ROUTES'))
        self.assertEqual(typed.language_catalog()['required_resources'],
                         ['typed_workspace_guide', 'typed_workspace_examples', 'typed_workspace_capability'])

    def test_06_original_opcode_inventory_and_unknown_schema_error_stay_unchanged(self):
        from hepta import hia_agent_discovery_native as discovery
        from hepta.hia_schema import PRIMITIVE_PROFILES
        self.assertEqual(discovery.VERSIONS, tuple(PRIMITIVE_PROFILES))
        self.assertNotIn(typed.WORKSPACE_SCHEMA, discovery.VERSIONS)
        self.assertEqual(len(discovery.RESOURCE_ROLES), 24)
        self.assertEqual(discovery.REFUSALS[4294967290], ('E_HIA_OPCODE', 'catalog requires an exact primitive schema'))


class TypedAgentSelectionControls(unittest.TestCase):
    def test_01_absent_scope_refuses_before_any_image(self):
        with patch.object(helpers, '_ACTIVE', None), patch.object(helpers, '_SCOPE_OWNER', None):
            with self.assertRaisesRegex(AgentRejected, 'explicit pinned native Worker'):
                typed.admit_workspace(importer(), b'{}')

    def test_02_wrong_importer_class_refuses(self):
        with selected(), self.assertRaisesRegex(AgentRejected, 'explicit pinned native Worker'):
            typed._scope(SimpleNamespace())

    def test_03_each_missing_native_and_nominal_member_refuses(self):
        for name in typed.HELPER_SELECTORS:
            with self.subTest(member=name), selected(missing=(name,)), self.assertRaisesRegex(AgentRejected, 'six native roles'):
                typed._scope(importer())

    def test_04_empty_or_nonempty_ambient_nominal_override_refuses(self):
        for key in (SELECTOR, PIN_SELECTOR):
            for value in ('', '/untrusted/override'):
                with self.subTest(key=key, value=value), selected(), patch.dict(os.environ, {key: value}):
                    self.assertEqual(typed.capability(importer())['selection'], 'unavailable_in_this_selection')
                    with self.assertRaisesRegex(AgentRejected, 'cannot override'):
                        typed._scope(importer())

    def test_05_foreign_scope_owner_refuses(self):
        with selected(foreign_owner=True), self.assertRaisesRegex(ValueError, 'original process and thread'):
            typed._scope(importer())

    def test_06_partial_bundle_refuses_before_import_or_mapping(self):
        for selector in typed.HELPER_SELECTORS[:2] + typed.HELPER_SELECTORS[3:5]:
            with self.subTest(selector=selector), tempfile.TemporaryDirectory() as temporary:
                path = Path(temporary) / 'bundle.json'
                raw = wire({'schema': helpers.SCHEMA, 'target': helpers.TARGET, 'abi': helpers.ABI,
                            'helpers': [{'selector': selector, 'manifest_path': 'absent.json', 'manifest_sha256': 'a' * 64}]})
                path.write_bytes(raw)
                with patch.object(helpers.importlib, 'import_module', side_effect=AssertionError('must not map')), \
                        self.assertRaisesRegex(ValueError, 'complete six-role'):
                    helpers.NativeHelpersBinding(str(path), sha256(raw).hexdigest())

    def test_07_mutable_empty_or_oversized_input_refuses_before_selection(self):
        for raw in (bytearray(b'{}'), '{}', b'', b' ' * (typed.MAX_BYTES + 1)):
            with self.subTest(kind=type(raw).__name__, size=len(raw)), \
                    patch.object(typed, '_scope', side_effect=AssertionError('must not select')), \
                    self.assertRaisesRegex(AgentRejected, 'immutable bytes within 8 MiB'):
                typed.admit_workspace(importer(), raw)

    def test_08_capability_is_selection_only_and_never_qualification(self):
        with selected() as (active, _):
            capability = typed.capability(active.native_candidate_import)
        self.assertEqual(capability['selection'], 'explicit_complete_bundle')
        self.assertTrue(capability['entry_admission_required'])
        for key in ('user_selected_code_or_paths', 'host_semantic_fallback', 'machine_refinement_proved',
                    'whole_language_qualified', 'production_activated', 'proof_transfer_after_core_patch'):
            self.assertIs(capability[key], False)


class TypedAgentRouteControls(unittest.TestCase):
    def test_01_reference_import_never_decodes_a_typed_workspace(self):
        with patch('hepta.hia_agent_service.decode_json', side_effect=AssertionError('host decode forbidden')), \
                self.assertRaisesRegex(AgentRejected, 'explicit pinned native Worker'):
            HIAAgentService._reference_import(b'{}', typed.FORMAT)

    def test_02_selected_importer_dispatches_exact_immutable_bytes(self):
        raw = b'{"opaque":"test input"}'
        with patch.object(typed, 'admit_workspace', return_value=(b'core', b'diagnostic')) as call:
            value = importer()
            self.assertEqual(value.admit(raw, typed.FORMAT), (b'core', b'diagnostic'))
            call.assert_called_once_with(value, raw)

    def test_03_full_native_service_port_uses_native_pair_without_host_decode(self):
        value = importer()
        frame = object.__new__(ServiceInspectionFrame)
        frame.data = {'self': SimpleNamespace(_native_candidate_import=value),
                      'change': {'format': typed.FORMAT}, 'data': b'raw'}
        with patch.object(NativeAgentCandidateImport, 'admit', return_value=(b'core', b'diagnostic')) as call, \
                patch.object(ServiceInspectionFrame, '_global', side_effect=AssertionError('host policy forbidden')):
            self.assertEqual(frame._port_candidate_verify(), 0)
        call.assert_called_once_with(b'raw', typed.FORMAT)
        self.assertEqual(frame.data['native_payloads'], (b'core', b'diagnostic'))
        self.assertEqual(frame.data['program'].canonical_bytes, b'core')

    def test_04_full_native_service_port_never_falls_back_on_missing_or_refused_owner(self):
        for value in (None, importer()):
            frame = object.__new__(ServiceInspectionFrame)
            frame.data = {'self': SimpleNamespace(_native_candidate_import=value),
                          'change': {'format': typed.FORMAT}, 'data': b'raw'}
            with self.subTest(importer=value is not None), \
                    patch.object(NativeAgentCandidateImport, 'admit', side_effect=ValueError('native refusal')), \
                    patch.object(ServiceInspectionFrame, '_global', side_effect=AssertionError('host policy forbidden')), \
                    self.assertRaises(ValueError):
                frame._port_candidate_verify()

    def test_05_full_discovery_port_recognizes_explicit_v3_only(self):
        frame = object.__new__(ServiceDiscoveryFrame)
        old = Mock(return_value={'old': True})
        frame.data = {'language_schema': typed.WORKSPACE_SCHEMA, 'opcode_catalog': old,
                      'self': SimpleNamespace(resources={name: name for name in
                                typed.language_catalog()['required_resources']})}
        self.assertEqual(frame._port_describe_language(), 0)
        self.assertEqual(frame.data['language'], typed.language_catalog())
        old.assert_not_called()
        frame.data['language_schema'] = 'hepta.hia.program.v8'
        frame._port_describe_language()
        old.assert_called_once_with('hepta.hia.program.v8')
        self.assertEqual(frame.data['language'], {'old': True})

    def test_06_full_discovery_resources_preserve_old_route_and_add_complete_v3_refs(self):
        from hepta.hia_agent_discovery_native import RESOURCE_ROLES
        resources = {name: name for owner, name in RESOURCE_ROLES if owner == 'resources'}
        resources.update((name, name) for name in typed.language_catalog()['required_resources'])
        service = SimpleNamespace(resources=resources, manifest='manifest',
                                  profile_artifacts={k: k for k in ('backend', 'lowering', 'target', 'validation', 'plan')})
        frame = object.__new__(ServiceDiscoveryFrame)
        frame.data = {'self': service, 'language_schema': 'hepta.hia.program.v8',
                      'section': 'language', 'language_ref': 'language-ref'}
        frame._port_describe_resources()
        old = ['schema_registry', 'assembly_grammar', 'core_language', 'language-ref']
        self.assertEqual(frame.data['resources'], old)
        frame.data['language_schema'] = typed.WORKSPACE_SCHEMA
        frame._port_describe_resources()
        self.assertEqual(frame.data['resources'], old + ['typed_workspace_guide', 'typed_workspace_examples', 'typed_workspace_capability'])


@contextmanager
def linked_callbacks(*, diagnostic_callback=None, receipt_change=None, link_error=None,
                     nominal_different=False, late_scope=False, late_source=False):
    """Adversarial host-protocol callbacks; nothing here is native admission."""
    value = importer()
    raw, core = b'workspace-test-bytes', b'core-test-bytes'
    nominal = SimpleNamespace(executable=value._nominal, sha256='a' * 64,
                              value={'source_sha256': {'unit.hepta': 'b' * 64}})
    identity = {'selection_sha256': nominal.sha256, 'executable_sha256': sha256(nominal.executable).hexdigest(),
                'source_sha256': nominal.value['source_sha256']}
    if nominal_different:
        nominal.executable = b'different-owner'
    receipt = {'schema': 'hepta.hia.typed-json-link-development.v1', 'status': 'NATIVE_ADMITTED_UNPUBLISHED',
               'workspace_sha256': sha256(raw).hexdigest(), 'workspace_bytes': len(raw),
               'linked_core_sha256': sha256(core).hexdigest(), 'linked_core_bytes': len(core),
               'workspace_version': 3, 'nominal_owner': identity, 'stages': [{'stage': 'original'}]}
    if receipt_change:
        receipt_change(receipt)
    with selected() as (active, events), ExitStack() as stack:
        active.native_candidate_import = value
        nominal.check = lambda: events.append('nominal')
        original_check = active.check
        def bundle_check():
            original_check()
            if events.count('bundle') == 2 and late_scope:
                helpers._ACTIVE = SimpleNamespace()
        active.check = bundle_check
        def source_check(*args):
            events.append('sources')
            return {'owner.py': 'changed' if late_source and events.count('sources') == 2 else 'c' * 64}
        stack.enter_context(patch('hepta.hia_loaded_source.loaded_source_identity', side_effect=source_check))
        active.nominal_program = lambda: nominal
        stack.enter_context(patch('hepta.hia_nominal_program_native._Selection.legacy',
                                  side_effect=AssertionError('ambient legacy selection is forbidden')))
        factories = (
            'hepta.hia_typed_workspace_json_native.installed_typed_json_facts',
            'hepta.hia_typed_workspace_native.installed_typed_workspace',
            'hepta.hia_core_module_graph_native.installed_module_graph',
            'hepta.hia_typed_workspace_json_native.installed_typed_json_materializer',
            'hepta.hia_typed_workspace_json_native.installed_typed_json_projector',
            'hepta.hia_core_admission_native.installed_core_admission',
        )
        for path in factories:
            stack.enter_context(patch(path, return_value=object()))
        link = stack.enter_context(patch('hepta.hia_typed_workspace_json_native.link_typed_json',
                                        return_value=(core, receipt), side_effect=link_error))
        def diagnostics(*args):
            events.append('diagnostics')
            if diagnostic_callback:
                diagnostic_callback(value, nominal, receipt)
            return wire({'schema': 'hepta.hia.agent.candidate-diagnostics.v1', 'core_sha256': sha256(core).hexdigest()})
        stack.enter_context(patch('hepta.hia_agent_inspection_native.installed_agent_inspection',
                                  return_value=SimpleNamespace(import_diagnostics=diagnostics)))
        yield value, raw, core, receipt, nominal, events, link


class TypedAgentReceiptControls(unittest.TestCase):
    def test_01_exact_source_core_pair_scope_and_final_checks(self):
        with linked_callbacks() as (value, raw, core, receipt, nominal, events, call):
            actual, diagnostic = typed.admit_workspace(value, raw)
            self.assertEqual(actual, core)
            result = json.loads(diagnostic)
            self.assertEqual(result['input_sha256'], sha256(raw).hexdigest())
            self.assertEqual(result['core_sha256'], sha256(core).hexdigest())
            bound = result['typed_workspace_import']
            self.assertFalse(bound['machine_refinement_proved'])
            self.assertFalse(bound['proof_transfer_after_core_patch'])
            self.assertEqual(bound['native_lowering'], receipt)
            self.assertEqual(call.call_args.kwargs['expected_workspace_version'], 3)
            self.assertEqual(call.call_args.kwargs['nominal_timeout_seconds'], 30)
            self.assertIs(call.call_args.kwargs['native_nominal'], nominal)
            self.assertEqual(events[-3:], ['bundle', 'nominal', 'sources'])

    def test_02_every_source_core_version_receipt_mismatch_refuses(self):
        mutations = {
            'schema': 'unknown', 'status': 'PASSED', 'workspace_sha256': '0' * 64,
            'workspace_bytes': 1, 'linked_core_sha256': '0' * 64, 'linked_core_bytes': 1, 'workspace_version': 2,
        }
        for key, changed in mutations.items():
            with self.subTest(key=key), linked_callbacks(receipt_change=lambda r: r.__setitem__(key, changed)) as item:
                with self.assertRaisesRegex(ValueError, 'receipt differs'):
                    typed.admit_workspace(item[0], item[1])
                self.assertEqual(item[5][-3:], ['bundle', 'nominal', 'sources'])

    def test_03_nominal_owner_mismatch_refuses_before_link(self):
        with linked_callbacks(nominal_different=True) as item:
            with self.assertRaisesRegex(AgentRejected, 'nominal program differs'):
                typed.admit_workspace(item[0], item[1])
            item[6].assert_not_called()

    def test_04_different_nominal_receipt_refuses(self):
        with linked_callbacks(receipt_change=lambda r: r['nominal_owner'].__setitem__('selection_sha256', '0' * 64)) as item:
            with self.assertRaisesRegex(ValueError, 'different complete nominal authority'):
                typed.admit_workspace(item[0], item[1])

    def test_05_late_nominal_metadata_change_refuses(self):
        change = lambda value, nominal, receipt: nominal.value['source_sha256'].__setitem__('unit.hepta', '0' * 64)
        with linked_callbacks(diagnostic_callback=change) as item:
            with self.assertRaisesRegex(ValueError, 'authority metadata changed'):
                typed.admit_workspace(item[0], item[1])

    def test_06_late_importer_rebinding_refuses(self):
        change = lambda value, nominal, receipt: setattr(value, '_diagnostics', '/changed')
        with linked_callbacks(diagnostic_callback=change) as item:
            with self.assertRaisesRegex(ValueError, 'importer changed'):
                typed.admit_workspace(item[0], item[1])

    def test_07_receipt_is_detached_before_later_diagnostic_callback(self):
        change = lambda value, nominal, receipt: receipt['stages'][0].__setitem__('stage', 'rewritten')
        with linked_callbacks(diagnostic_callback=change) as item:
            _, raw = typed.admit_workspace(item[0], item[1])
            self.assertEqual(json.loads(raw)['typed_workspace_import']['native_lowering']['stages'], [{'stage': 'original'}])
            self.assertEqual(item[3]['stages'], [{'stage': 'rewritten'}])

    def test_08_last_bundle_callback_cannot_replace_scope(self):
        with linked_callbacks(late_scope=True) as item:
            with self.assertRaisesRegex(ValueError, 'lost its original Worker scope'):
                typed.admit_workspace(item[0], item[1])

    def test_09_last_bundle_callback_is_before_final_source_check(self):
        with linked_callbacks(late_source=True) as item:
            with self.assertRaisesRegex(ValueError, 'executing adapter source changed'):
                typed.admit_workspace(item[0], item[1])
            self.assertEqual(item[5][-3:], ['bundle', 'nominal', 'sources'])

    def test_10_native_refusal_remains_refusal_with_terminal_checks(self):
        from hepta.hia_typed_workspace_json_native import TypedJsonRejected
        failure = TypedJsonRejected('framing', 'unit refusal', 0xffffffff)
        with linked_callbacks(link_error=failure) as item:
            with self.assertRaises(TypedJsonRejected) as raised:
                typed.admit_workspace(item[0], item[1])
            self.assertIs(raised.exception, failure)
            self.assertEqual(item[5][-3:], ['bundle', 'nominal', 'sources'])

    def test_11_numerically_equal_float_receipt_is_not_an_exact_integer_identity(self):
        for name in ('workspace_bytes', 'linked_core_bytes', 'workspace_version'):
            with self.subTest(field=name), linked_callbacks(receipt_change=lambda r: r.__setitem__(name, float(r[name]))) as item:
                with self.assertRaisesRegex(ValueError, 'receipt differs'):
                    typed.admit_workspace(item[0], item[1])


class TypedAgentVersionBoundaryControls(unittest.TestCase):
    @contextmanager
    def facts_owner(self, magic):
        # Exact classes and the real bridge, but no __init__, image mapping or
        # HIA invocation. This models only the explicit version boundary.
        from hepta import hia_typed_workspace_json_native as bridge
        from hepta.hia_typed_workspace_native import NativeTypedWorkspace
        from hepta.hia_core_module_graph_native import NativeCoreModuleGraph
        from hepta.hia_core_admission_native import NativeCoreAdmission
        classes = (bridge.NativeTypedJsonFacts, NativeTypedWorkspace, NativeCoreModuleGraph,
                   bridge.NativeTypedJsonMaterializer, bridge.NativeTypedJsonProjector, NativeCoreAdmission)
        owners = [object.__new__(kind) for kind in classes]
        for index, owner in enumerate(owners):
            owner.admitted_source_sha256 = sha256(b'unit-test-source').hexdigest()
            owner.image_sha256 = sha256(str(index).encode()).hexdigest()
        owners[0].capture = lambda raw: (magic + b'fact-test-only', b'function-fact-test-only')
        stop = bridge.TypedJsonRejected('types', 'explicit unit-test policy stop')
        owners[1].run = Mock(side_effect=stop)
        observed = []
        def read(path, limit):
            observed.append(str(path))
            return SimpleNamespace(path=path, raw=b'unit-test-source', identity=('unit-test',))
        with patch('hepta.hia_program_selfhost._read', side_effect=read):
            yield bridge, owners, stop, observed

    def test_01_explicit_v3_rejects_v2_native_facts_before_type_policy(self):
        with self.facts_owner(b'HIATYP02') as (bridge, owners, stop, reads):
            with self.assertRaisesRegex(bridge.TypedJsonRejected, 'explicitly requested workspace version'):
                bridge.link_typed_json(b'opaque', native_facts=owners[0], native_types=owners[1],
                    native_functions=owners[2], native_materializer=owners[3], native_projector=owners[4],
                    native_admission=owners[5], expected_workspace_version=3)
            owners[1].run.assert_not_called()
            self.assertEqual(len(reads), 12)

    def test_02_matching_v3_reaches_type_owner_without_host_json(self):
        with self.facts_owner(b'HIATYP03') as (bridge, owners, stop, reads):
            with self.assertRaises(bridge.TypedJsonRejected) as raised:
                bridge.link_typed_json(b'opaque', native_facts=owners[0], native_types=owners[1],
                    native_functions=owners[2], native_materializer=owners[3], native_projector=owners[4],
                    native_admission=owners[5], expected_workspace_version=3)
            self.assertIs(raised.exception, stop)
            owners[1].run.assert_called_once_with(b'HIATYP03fact-test-only')
            self.assertEqual(len(reads), 12)

    def test_03_existing_unspecified_version_still_leaves_v2_policy_to_native_owner(self):
        with self.facts_owner(b'HIATYP02') as (bridge, owners, stop, reads):
            with self.assertRaises(bridge.TypedJsonRejected) as raised:
                bridge.link_typed_json(b'opaque', native_facts=owners[0], native_types=owners[1],
                    native_functions=owners[2], native_materializer=owners[3], native_projector=owners[4],
                    native_admission=owners[5])
            self.assertIs(raised.exception, stop)
            owners[1].run.assert_called_once_with(b'HIATYP02fact-test-only')
            self.assertEqual(len(reads), 12)


if __name__ == '__main__':
    unittest.main()
