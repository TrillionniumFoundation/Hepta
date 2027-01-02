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


def interface_refusal_cases(typed):
    """Keep each invalid declaration separate from the unchanged provider body."""
    cases = []
    for label, field, value, path, code, calls in (
            ('boolean-loan', 'return_loans', [False], 'return_loans/0',
             'E_HIA_MODULE_INTERFACE', 0),
            ('other-loan', 'return_loans', [1], 'return_loans/0',
             'E_HIA_MODULE_CONTRACT', 1),
            ('effects', 'effects', ['write'], 'effects', 'E_HIA_MODULE_CONTRACT', 1),
            ('parameter', 'params', ['mutbuf', 'readbuf'], 'params/0',
             'E_HIA_MODULE_CONTRACT', 1),
            ('invalid-type', 'params', ['借用', 'readbuf'], 'params/0',
             'E_HIA_MODULE_INTERFACE', 0)):
        document = deepcopy(typed)
        document['modules'][0]['interface']['imports'][0][field] = value
        cases.append((label, document, '/modules/0/interface/imports/0/' + path, code, calls))
    document = deepcopy(typed)
    document['modules'][1]['interface']['targets'] = ['aarch64-unknown-linux-gnu']
    cases.append(('provider-target', document, '/modules/1/interface/targets',
                  'E_HIA_MODULE_TARGET', 0))
    document = deepcopy(typed)
    document['modules'][1]['interface']['exports'][0]['return_loans'] = [1]
    cases.append(('export-loan', document, '/modules/1/interface/exports/0/return_loans/0',
                  'E_HIA_MODULE_CONTRACT', 1))
    document = simple()
    document['modules'][0]['interface']['exports'][0]['results'] = ['u16']
    cases.append(('result', document, '/modules/0/interface/exports/0/results/0',
                  'E_HIA_MODULE_CONTRACT', 1))
    document = simple()
    document['modules'][0]['interface']['namespace'] = 'other'
    cases.append(('namespace', document, '/modules/0/interface/namespace',
                  'E_HIA_MODULE_CONTRACT', 0))
    return cases


def assert_interface_span(test, diagnostic, raw, document, path, code):
    test.assertEqual(diagnostic['code'], code)
    test.assertEqual(diagnostic['source_sha256'], sha256(raw).hexdigest())
    test.assertEqual(diagnostic['source_bytes'], len(raw))
    test.assertEqual(diagnostic['source_mapping']['status'], 'located')
    test.assertFalse(diagnostic['source_mapping']['mapping_grants_admission'])
    test.assertEqual(diagnostic['span']['source_path'], path)
    test.assertIn(path, diagnostic['interface_location']['paths'])
    for span in [diagnostic['span'], *diagnostic['related']]:
        test.assertEqual(json.loads(raw[span['byte_start']:span['byte_end']]),
                         pointer(document, span['source_path']))
        prefix = raw[:span['byte_start']].decode('utf-8')
        test.assertEqual(span['line'], prefix.count('\n') + 1)
        test.assertEqual(span['column'], len(prefix.rsplit('\n', 1)[-1]) + 1)
    test.assertNotIn('core_sha256', diagnostic)
    test.assertNotIn('core_location', diagnostic)



def shape_identifier_cases():
    """Each shape case names an existing container, never a missing token."""
    base = simple()
    imported = deepcopy(base)
    imported['modules'][0]['interface']['imports'] = [{
        'alias': 'callee', 'namespace': 'provider', 'symbol': 'work',
        'params': ['u8'], 'results': ['u8'], 'effects': [], 'return_loans': [None]}]
    cases = []
    for label, original, path, missing in (
            ('workspace', base, '', 'entry'),
            ('module', base, '/modules/0', 'core'),
            ('interface', base, '/modules/0/interface', 'targets'),
            ('import', imported, '/modules/0/interface/imports/0', 'params'),
            ('export', base, '/modules/0/interface/exports/0', 'results')):
        for kind in ('missing', 'extra', 'non-object'):
            document = deepcopy(original)
            row = pointer(document, path)
            if kind == 'missing':
                del row[missing]
            elif kind == 'extra':
                row['额外/~'] = '原始字段'
            elif not path:
                document = [document]
            else:
                parent, field = path.rsplit('/', 1)
                container = pointer(document, parent)
                container[int(field) if type(container) is list else field] = []
            cases.append((label + '-' + kind, document, path,
                          ModuleInterfaceRejected, 'E_HIA_MODULE_INTERFACE'))
    for label, original, path, value in (
            ('namespace', base, '/modules/0/interface/namespace', '非法命名'),
            ('alias', imported, '/modules/0/interface/imports/0/alias', '__hia_reserved'),
            ('import-namespace', imported, '/modules/0/interface/imports/0/namespace', 7),
            ('import-symbol', imported, '/modules/0/interface/imports/0/symbol', 'bad/name'),
            ('export-symbol', base, '/modules/0/interface/exports/0/symbol', False)):
        document = deepcopy(original)
        parent, field = path.rsplit('/', 1)
        pointer(document, parent)[field] = value
        cases.append((label, document, path, HIAProgramRejected, 'E_HIA_NAME'))
    return cases


def shape_identifier_wire(document):
    return ('\r\n' + json.dumps(document, ensure_ascii=False, indent=2).replace('\n', '\r\n')
            + '\r\n').encode().replace(b'"namespace"', b'"\\u006eamespace"')


def assert_shape_identifier_span(test, diagnostic, raw, document, path, code):
    if code != 'E_HIA_NAME':
        return assert_interface_span(test, diagnostic, raw, document, path, code)
    test.assertEqual(diagnostic['code'], code)
    test.assertEqual(diagnostic['source_sha256'], sha256(raw).hexdigest())
    test.assertEqual(diagnostic['source_bytes'], len(raw))
    test.assertEqual(diagnostic['source_mapping']['status'], 'located')
    test.assertFalse(diagnostic['source_mapping']['mapping_grants_admission'])
    test.assertEqual(diagnostic['span']['source_path'], path)
    test.assertEqual(diagnostic['related'], [])
    test.assertIsNone(diagnostic['core_location'])
    test.assertNotIn('core_sha256', diagnostic)
    span = diagnostic['span']
    test.assertEqual(json.loads(raw[span['byte_start']:span['byte_end']]), pointer(document, path))
    prefix = raw[:span['byte_start']].decode('utf-8')
    test.assertEqual(span['line'], prefix.count('\n') + 1)
    test.assertEqual(span['column'], len(prefix.rsplit('\n', 1)[-1]) + 1)


def _module_cli_argv(source, manifest, target, *extra):
    return ['module-source-map', str(source), '--graph-manifest', str(manifest),
            '--target', target, *extra]


def _module_cli_result(argv):
    from contextlib import redirect_stdout
    import io
    from hepta import cli
    output = io.StringIO()
    with redirect_stdout(output):
        code = cli.hia_main(argv)
    return code, json.loads(output.getvalue())



def signature_order_cases():
    """Multiple malformed fields keep one declared diagnostic priority."""
    order = ("params", "results", "effects", "return_loans")
    cases = []
    for kind in ("imports", "exports"):
        for first in range(len(order)):
            document = simple()
            if kind == "imports":
                row = deepcopy(document["modules"][0]["interface"]["exports"][0])
                row.update(alias="callee", namespace="provider")
                document["modules"][0]["interface"]["imports"] = [row]
            else:
                row = document["modules"][0]["interface"]["exports"][0]
            for index in range(first, len(order)):
                row[order[index]] = (False, 1, {}, "not-a-list")[index]
            cases.append((kind + ":" + order[first], document,
                          "/modules/0/interface/" + kind + "/0/" + order[first], order[first]))
    return cases


class ModuleSourceMapSourceTests(unittest.TestCase):
    def test_signature_field_priority_preserves_plain_errors_locations_and_valid_projection(self):
        from hepta import hia_module_interface as interface
        from hepta.hia_program import verify_program
        for version in range(1, 10):
            document = simple(version)
            original = deepcopy(document)
            raw = wire(document)
            legacy, _, admitted_raw = interface._adapt_typed(raw, TARGET)
            self.assertEqual(admitted_raw, raw)
            self.assertEqual(document, original)
            self.assertEqual(
                verify_program(legacy["modules"][0]["core"]).canonical_bytes,
                verify_program(document["modules"][0]["core"]).canonical_bytes)
        for label, document, path, field in signature_order_cases():
            raw = wire(document).replace(b'"return_loans"', br'"\u0072eturn_loans"')
            with self.subTest(case=label), self.assertRaises(ModuleInterfaceRejected) as plain:
                link_module_workspace(raw, native=None, target=TARGET)
            self.assertEqual(vars(plain.exception), {"code": "E_HIA_MODULE_INTERFACE"})
            self.assertEqual(str(plain.exception),
                             "E_HIA_MODULE_INTERFACE: signature " + field + " must be a list")
            with patch("hepta.hia_module_source_map._link_adapted_workspace",
                       side_effect=AssertionError("invalid signature reached the graph")) as graph:
                with self.assertRaises(ModuleInterfaceRejected) as mapped:
                    link_module_workspace_with_map(raw, native=None, target=TARGET,
                                                   source_name="signature-order.json")
            graph.assert_not_called()
            self.assertEqual((mapped.exception.code, str(mapped.exception)),
                             (plain.exception.code, str(plain.exception)))
            assert_interface_span(self, program_diagnostic(mapped.exception), raw, document, path,
                                  "E_HIA_MODULE_INTERFACE")

    def test_signature_refusal_priority_is_identical_in_independent_hash_seed_processes(self):
        import subprocess
        import sys
        from hepta import hia_module_interface as interface
        cases = signature_order_cases()
        payload = json.dumps([
            {"label": label, "raw": wire(document).decode("utf-8")}
            for label, document, _, _ in cases], ensure_ascii=False)
        # Do not use -E/-I: this control must actually select each new process's
        # hash seed. It adapts/locates rejected declarations, never runs a graph.
        script = r'''
import hashlib
import json
import os
from pathlib import Path
import sys
from hepta import hia_module_interface as interface
from hepta.hia_core_api import link_module_workspace, link_module_workspace_with_map
from hepta.hia_diagnostics import program_diagnostic

results = []
for case in json.load(sys.stdin):
    raw = case["raw"].encode("utf-8")
    try:
        link_module_workspace(raw, native=None, target=interface.TARGET)
    except interface.ModuleInterfaceRejected as error:
        plain = {"code": error.code, "message": str(error), "fields": sorted(vars(error))}
    else:
        raise AssertionError("invalid signature was accepted")
    try:
        link_module_workspace_with_map(raw, native=None, target=interface.TARGET,
                                       source_name="signature-order.json")
    except interface.ModuleInterfaceRejected as error:
        results.append({"label": case["label"], "plain": plain,
                        "diagnostic": program_diagnostic(error)})
    else:
        raise AssertionError("invalid mapped signature was accepted")
print(json.dumps({"seed": os.environ["PYTHONHASHSEED"],
                  "module_sha256": hashlib.sha256(Path(interface.__file__).read_bytes()).hexdigest(),
                  "results": results}, sort_keys=True, ensure_ascii=False))
'''
        expected = None
        source_sha = sha256(Path(interface.__file__).read_bytes()).hexdigest()
        for seed in ("0", "1", "7", "123456"):
            with self.subTest(seed=seed):
                child = subprocess.run([sys.executable, "-B", "-c", script],
                    input=payload, text=True, capture_output=True, check=True, timeout=15,
                    cwd=Path(__file__).resolve().parents[1],
                    env={**os.environ, "PYTHONHASHSEED": seed})
                packet = json.loads(child.stdout)
                self.assertEqual(packet["seed"], seed)
                self.assertEqual(packet["module_sha256"], source_sha)
                self.assertEqual(len(packet["results"]), len(cases))
                for actual, (label, document, path, field) in zip(packet["results"], cases):
                    self.assertEqual(actual["label"], label)
                    self.assertEqual(actual["plain"], {
                        "code": "E_HIA_MODULE_INTERFACE", "fields": ["code"],
                        "message": "E_HIA_MODULE_INTERFACE: signature " + field + " must be a list"})
                    assert_interface_span(self, actual["diagnostic"], wire(document), document, path,
                                          "E_HIA_MODULE_INTERFACE")
                if expected is None:
                    expected = packet["results"]
                self.assertEqual(packet["results"], expected)

    def test_shape_and_identifier_origins_preserve_plain_errors_and_reject_foreign_scopes(self):
        from hepta import hia_module_interface as interface
        from hepta import hia_module_source_map as maps
        foreign = wire(simple())
        for label, document, path, exception, code in shape_identifier_cases():
            raw = shape_identifier_wire(document)
            with self.subTest(case=label), self.assertRaises(exception) as plain:
                interface._adapt_typed(raw, TARGET)
            fields = {'code', 'location', 'related_values'} if exception is HIAProgramRejected else {'code'}
            self.assertEqual(set(vars(plain.exception)), fields)
            with interface._module_interface_source_scope(foreign):
                with self.assertRaises(exception) as wrong_scope:
                    interface._adapt_typed(raw, TARGET)
                self.assertEqual(vars(wrong_scope.exception), vars(plain.exception))
                with interface._module_interface_source_scope(raw), self.assertRaises(exception) as caught:
                    interface._adapt_typed(raw, TARGET)
                self.assertEqual((caught.exception.code, str(caught.exception)), (code, str(plain.exception)))
                if exception is HIAProgramRejected:
                    mapped = maps.module_rejection(caught.exception, raw,
                        positioned=ReferenceJsonPositions(raw), source_artifact={'uri': 'original.json'}, target=TARGET)
                else:
                    mapped = maps.module_interface_rejection(caught.exception, raw,
                        positioned=ReferenceJsonPositions(raw), source_artifact={'uri': 'original.json'})
                assert_shape_identifier_span(self, mapped['diagnostic'], raw, document, path, code)
                with self.assertRaises(exception) as restored:
                    interface._adapt_typed(raw, TARGET)
                self.assertEqual(vars(restored.exception), vars(plain.exception))

    def test_shape_and_identifier_binding_reuses_positions_and_keeps_unavailable_or_foreign_arenas(self):
        from hepta import hia_module_interface as interface
        from hepta import hia_module_source_map as maps
        for label, document, path, exception, code in (shape_identifier_cases()[0], shape_identifier_cases()[-1]):
            raw = shape_identifier_wire(document)
            with interface._module_interface_source_scope(raw), self.assertRaises(exception) as caught:
                interface._adapt_typed(raw, TARGET)
            error = caught.exception
            positions = ReferenceJsonPositions(raw)
            foreign_raw = b'\r\n' + raw
            artifact = {'uri': 'original.json'}
            def bind(arena, wire_bytes=raw):
                if exception is HIAProgramRejected:
                    return maps.module_rejection(error, wire_bytes, positioned=arena,
                        source_artifact=artifact, target=TARGET, unavailable='selected owner unavailable')
                return maps.module_interface_rejection(error, wire_bytes, positioned=arena,
                    source_artifact=artifact, unavailable='selected owner unavailable')
            with self.subTest(case=label), patch.object(maps, '_adapt_typed', side_effect=AssertionError('second adaptation')), \
                    patch.object(maps, '_link_adapted_workspace', side_effect=AssertionError('graph reentry')), \
                    patch.object(maps, 'source_positions', side_effect=AssertionError('position replay')):
                located = bind(positions)
                assert_shape_identifier_span(self, located['diagnostic'], raw, document, path, code)
                absent = bind(None)['diagnostic']
                self.assertEqual(absent['code'], code)
                self.assertEqual(absent['source_mapping']['status'], 'unavailable')
                self.assertIsNone(absent['span'])
                for arena, packet in ((ReferenceJsonPositions(foreign_raw), raw), (positions, foreign_raw)):
                    failed = bind(arena, packet)['diagnostic']
                    self.assertEqual(failed['code'], code)
                    self.assertEqual(failed['message'], str(error))
                    self.assertEqual(failed['source_mapping']['status'], 'failed')
                    self.assertIsNone(failed['span'])
                    self.assertEqual(failed['related'], [])
                assert_shape_identifier_span(self, bind(positions)['diagnostic'], raw, document, path, code)

    def test_shape_identifier_scopes_remain_separate_across_async_suspension(self):
        import asyncio
        from hepta import hia_module_interface as interface
        from hepta import hia_module_source_map as maps
        cases = [shape_identifier_cases()[7], shape_identifier_cases()[-1]]
        async def run():
            entered = [asyncio.Event(), asyncio.Event()]
            async def one(index):
                label, document, path, exception, code = cases[index]
                raw = shape_identifier_wire(document)
                other = shape_identifier_wire(cases[1 - index][1])
                with interface._module_interface_source_scope(raw):
                    entered[index].set()
                    await entered[1 - index].wait()
                    with self.assertRaises(cases[1 - index][3]) as foreign:
                        interface._adapt_typed(other, TARGET)
                    self.assertFalse(hasattr(foreign.exception, 'module_interface_origin'))
                    with interface._module_interface_source_scope(other):
                        await asyncio.sleep(0)
                        with self.assertRaises(cases[1 - index][3]):
                            interface._adapt_typed(other, TARGET)
                    await asyncio.sleep(0)
                    with self.assertRaises(exception) as caught:
                        interface._adapt_typed(raw, TARGET)
                if exception is HIAProgramRejected:
                    result = maps.module_rejection(caught.exception, raw,
                        positioned=ReferenceJsonPositions(raw), source_artifact={'uri': label}, target=TARGET)
                else:
                    result = maps.module_interface_rejection(caught.exception, raw,
                        positioned=ReferenceJsonPositions(raw), source_artifact={'uri': label})
                assert_shape_identifier_span(self, result['diagnostic'], raw, document, path, code)
                with self.assertRaises(exception) as plain:
                    interface._adapt_typed(raw, TARGET)
                self.assertFalse(hasattr(plain.exception, 'module_interface_origin'))
                return result['source_sha256']
            return await asyncio.gather(one(0), one(1))
        hashes = asyncio.run(run())
        self.assertEqual(set(hashes), {sha256(shape_identifier_wire(row[1])).hexdigest() for row in cases})

    def test_interface_locations_are_opt_in_and_keep_the_original_plain_refusal(self):
        from tests.test_hia_returned_loan_interfaces import choose_loan
        document = wrapper(choose_loan(9))
        document['modules'][0]['interface']['exports'][0]['return_loans'] = [False]
        raw = wire(document).replace(b'"return_loans"', b'"\\u0072eturn_loans"')
        with self.assertRaises(ModuleInterfaceRejected) as plain:
            link_module_workspace(raw, native=None, target=TARGET)
        self.assertEqual(set(vars(plain.exception)), {'code'})
        self.assertEqual(program_diagnostic(plain.exception)['code'], 'E_DRIVER')
        with patch('hepta.hia_module_source_map._link_adapted_workspace',
                   side_effect=AssertionError('early interface refusal reached the graph')) as graph:
            with self.assertRaises(ModuleInterfaceRejected) as mapped:
                link_module_workspace_with_map(raw, native=None, target=TARGET,
                                               source_name='原始-é.json')
        graph.assert_not_called()
        self.assertEqual((type(mapped.exception), mapped.exception.code, str(mapped.exception)),
                         (type(plain.exception), plain.exception.code, str(plain.exception)))
        diagnostic = program_diagnostic(mapped.exception)
        assert_interface_span(self, diagnostic, raw, document,
            '/modules/0/interface/exports/0/return_loans/0', plain.exception.code)
        self.assertEqual(diagnostic['source_name'], '原始-é.json')
        self.assertEqual(raw[diagnostic['span']['byte_start']:diagnostic['span']['byte_end']], b'false')
        with self.assertRaises(ModuleInterfaceRejected) as later_plain:
            link_module_workspace(raw, native=None, target=TARGET)
        self.assertEqual(vars(later_plain.exception), vars(plain.exception))

    def test_interface_mapping_failure_keeps_refusal_and_never_reopens_an_owner(self):
        from hepta.hia_module_interface import _adapt_typed, _module_interface_source_scope
        from hepta.hia_module_source_map import bind_module_interface_diagnostic, module_interface_rejection
        from tests.test_hia_returned_loan_interfaces import choose_loan
        document = wrapper(choose_loan(9))
        document['modules'][0]['interface']['exports'][0]['return_loans'] = [False]
        raw = wire(document)
        with _module_interface_source_scope(raw), self.assertRaises(ModuleInterfaceRejected) as caught:
            _adapt_typed(raw, TARGET)
        error = caught.exception
        original = (error.code, str(error))
        artifact = {'id': 'source', 'uri': 'hia://artifacts/source', 'sha256': sha256(raw).hexdigest()}
        with patch('hepta.hia_module_source_map.source_positions',
                   side_effect=AssertionError('position replay')):
            result = module_interface_rejection(error, raw, positioned=None, source_artifact=artifact,
                                                 unavailable='original arena unavailable')
            self.assertEqual(result['diagnostic']['source_mapping']['status'], 'unavailable')
            self.assertEqual(result['diagnostic']['source_mapping']['reason'], 'original arena unavailable')
            self.assertIsNone(result['diagnostic']['span'])
            self.assertFalse(result['accepted'])
            self.assertFalse(result['native_artifact_created'])
            self.assertFalse(result['safety_certificate'])
            self.assertFalse(result['deployment_authority'])
            self.assertEqual(result['source_artifact'], artifact)
            self.assertIs(bind_module_interface_diagnostic(error, raw,
                positioned=ReferenceJsonPositions(raw + b' '), source_name='source.json'), error)
            self.assertEqual(error.module_interface_diagnostic['source_mapping']['status'], 'failed')
            self.assertIsNone(error.module_interface_diagnostic['span'])
            self.assertIsNone(error.module_interface_diagnostic['interface_location'])
            bind_module_interface_diagnostic(error, raw + b' ',
                positioned=ReferenceJsonPositions(raw + b' '), source_name='source.json')
            self.assertEqual(error.module_interface_diagnostic['source_mapping']['status'], 'failed')
        self.assertEqual((error.code, str(error)), original)

    def test_nested_interface_diagnostic_scopes_restore_the_original_source(self):
        from hepta.hia_module_interface import _adapt_typed, _module_interface_source_scope
        document = simple()
        document['target'] = 'aarch64-unknown-linux-gnu'
        raw = wire(document)
        other = raw + b'\r\n'
        with _module_interface_source_scope(raw):
            with self.assertRaises(ModuleInterfaceRejected) as foreign:
                _adapt_typed(other, TARGET)
            self.assertEqual(set(vars(foreign.exception)), {'code'})
            with _module_interface_source_scope(other), self.assertRaises(ModuleInterfaceRejected) as inner:
                _adapt_typed(other, TARGET)
            self.assertEqual(inner.exception.module_interface_origin['source_sha256'], sha256(other).hexdigest())
            with self.assertRaises(ModuleInterfaceRejected) as outer:
                _adapt_typed(raw, TARGET)
            self.assertEqual(outer.exception.module_interface_origin['source_sha256'], sha256(raw).hexdigest())
        with self.assertRaises(ModuleInterfaceRejected) as plain:
            _adapt_typed(raw, TARGET)
        self.assertEqual(set(vars(plain.exception)), {'code'})

    def test_interface_diagnostic_serializer_rejects_a_foreign_exception_attribute(self):
        foreign = ValueError('not a module-interface refusal')
        foreign.module_interface_diagnostic = {'code': 'forged-interface-code'}
        self.assertEqual(program_diagnostic(foreign)['code'], 'E_DRIVER')
        declaration = module_source_map_profile()['complete_map']['interface_refusals']
        self.assertTrue(declaration['sdk_cli_mcp_preserve_module_error_code'])
        self.assertFalse(declaration['unmapped_api_exception_shape_changed'])
        self.assertFalse(declaration['core_admission_claimed'])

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



    def test_module_cli_is_declared_by_the_same_registry_and_sdk_profile(self):
        from hepta import cli
        from hepta.hia_complete_source_map import complete_source_map_profile
        from hepta.hia_context_source_map import context_source_map_profile
        from hepta.hia_language_registry import language_registry
        from hepta.hia_module_interface import MAX_BYTES, MCP_FORMAT, TARGETS
        profile = context_source_map_profile()['module_workspace']
        self.assertEqual(profile, module_source_map_profile()['complete_map'])
        self.assertEqual(profile, complete_source_map_profile()['explicit_context_maps']['module_workspace'])
        self.assertEqual(profile, language_registry()['complete_source_maps']['explicit_context_maps']['module_workspace'])
        self.assertEqual(profile['input_format'], MCP_FORMAT)
        self.assertEqual(profile['targets'], sorted(TARGETS))
        self.assertEqual(profile['max_source_bytes'], MAX_BYTES)
        self.assertIn(profile['cli']['action'], cli.agent_capabilities()['hosted_additional_actions'])
        self.assertNotIn(profile['cli']['action'], cli.HIA_AGENT_ACTIONS)
        self.assertEqual(profile['native_graph_invocations'], 1)
        self.assertTrue(profile['cli']['selected_native_cli_precedence'])
        self.assertFalse(profile['cli']['selected_producer_fallback'])
        profile['targets'].clear()
        profile['cli']['required_options'].clear()
        fresh = context_source_map_profile()['module_workspace']
        self.assertEqual(fresh['targets'], sorted(TARGETS))
        self.assertEqual(fresh['cli']['required_options'], ['--graph-manifest', '--target'])

    def test_module_cli_requires_explicit_manifest_and_supported_target_before_reading(self):
        from contextlib import redirect_stderr
        import io
        from hepta import cli
        cases = [
            ['module-source-map', '/missing-source'],
            ['module-source-map', '/missing-source', '--target', TARGET],
            ['module-source-map', '/missing-source', '--graph-manifest', '/missing-graph'],
            _module_cli_argv('/missing-source', '/missing-graph', 'aarch64-linux-android'),
            _module_cli_argv('/missing-source', '/missing-graph', TARGET, '--format', 'core-json'),
            _module_cli_argv('/missing-source', '/missing-graph', TARGET, '--backend', 'native'),
        ]
        for argv in cases:
            with (self.subTest(argv=argv), redirect_stderr(io.StringIO()),
                  patch('hepta.hia_complete_source_map.require_hosted_source_map',
                        side_effect=AssertionError('owner entered before option validation')),
                  patch('hepta.hia_program_tools.read_bounded', side_effect=AssertionError('source read')),
                  patch('hepta.hia_core_module_graph_native.installed_module_graph',
                        side_effect=AssertionError('graph manifest read'))):
                with self.assertRaises(SystemExit) as refusal:
                    cli.hia_main(argv)
                self.assertEqual(refusal.exception.code, 2)
        with (patch('hepta.hia_program_tools.read_bounded', side_effect=AssertionError('source read')),
              patch('hepta.hia_core_module_graph_native.installed_module_graph',
                    side_effect=AssertionError('graph manifest read'))):
            code, result = _module_cli_result(_module_cli_argv('/missing-source', '', TARGET))
        self.assertEqual(code, 2)
        self.assertIn('nonempty --graph-manifest', result['diagnostics'][0]['message'])

    def test_module_cli_selected_native_cli_keeps_original_precedence(self):
        from hepta import cli
        from unittest.mock import Mock
        selected = Mock()
        selected.run.return_value = 2
        argv = _module_cli_argv('/missing-source', '/missing-graph', TARGET)
        with (patch.dict(os.environ, {'HEPTA_HIA_CLI_MANIFEST': '/selected-native-cli'}),
              patch('hepta.hia_cli_native.installed_cli', return_value=selected),
              patch.object(cli, '_module_source_map_main', side_effect=AssertionError('native CLI fallback'))):
            self.assertEqual(cli.hia_main(argv), 2)
        selected.run.assert_called_once_with(argv, cli)

    def test_module_cli_refuses_all_selected_json_owners_before_source_or_manifest(self):
        selectors = [SELECTOR, 'HEPTA_HIA_JSON_DECODE_MANIFEST',
                     'HEPTA_HIA_JSON_PREFLIGHT_MANIFEST', 'HEPTA_HIA_JSON_WIRE_MANIFEST',
                     'HEPTA_HIA_UNRECOGNIZED_SELECTION']
        for selector in selectors:
            with (self.subTest(selector=selector), patch.dict(os.environ, {selector: ''}),
                  patch('hepta.hia_program_tools.read_bounded', side_effect=AssertionError('source read')),
                  patch('hepta.hia_core_module_graph_native.installed_module_graph',
                        side_effect=AssertionError('graph manifest read'))):
                code, result = _module_cli_result(
                    _module_cli_argv('/missing-source', '/missing-graph', TARGET))
            self.assertEqual(code, 2)
            self.assertIn('unselected hosted reference', result['diagnostics'][0]['message'])



    def test_module_cli_refuses_owned_producer_contexts_without_resetting_them(self):
        from hepta import hia_native_helpers as helpers
        from hepta.hia_macos_scalar_scope import _SELECTED
        from hepta.hia_producer_scope_state import (
            COMPILER_PRODUCER, HOSTED_SCALAR_PRODUCER, MODULE_CORE_JSON_OWNER, MODULE_CORE_JSON_INTAKE)
        for variable in (_SELECTED, COMPILER_PRODUCER, HOSTED_SCALAR_PRODUCER,
                         MODULE_CORE_JSON_OWNER, MODULE_CORE_JSON_INTAKE):
            selected = object()
            token = variable.set(selected)
            try:
                with (self.subTest(variable=variable.name),
                      patch('hepta.hia_program_tools.read_bounded', side_effect=AssertionError('source read')),
                      patch('hepta.hia_core_module_graph_native.installed_module_graph',
                            side_effect=AssertionError('graph manifest read'))):
                    code, result = _module_cli_result(
                        _module_cli_argv('/missing-source', '/missing-graph', TARGET))
                    self.assertEqual(code, 2, result)
                    self.assertIs(variable.get(), selected)
            finally:
                variable.reset(token)
        for name in ('_ACTIVE', '_SCHEDULER_BUILD', '_ARM64_OBJECT_BINDING', '_ARM64_OBJECT_BUILD',
                     '_CORE_ARM64_BINDING', '_CORE_ARM64_BUILD',
                     '_TYPED_WORKSPACE_BINDING', '_TYPED_WORKSPACE_BUILD'):
            selected = object()
            with (self.subTest(binding=name), patch.object(helpers, name, selected),
                  patch('hepta.hia_program_tools.read_bounded', side_effect=AssertionError('source read')),
                  patch('hepta.hia_core_module_graph_native.installed_module_graph',
                        side_effect=AssertionError('graph manifest read'))):
                code, result = _module_cli_result(
                    _module_cli_argv('/missing-source', '/missing-graph', TARGET))
                self.assertEqual(code, 2, result)
                self.assertIs(getattr(helpers, name), selected)

    def test_module_cli_rechecks_selection_after_input_and_graph_loading(self):
        from hepta.hia_program_tools import read_bounded
        with tempfile.TemporaryDirectory(prefix='hia-module-cli-selection-') as directory:
            source = Path(directory) / 'source.json'
            source.write_bytes(wire(simple()))
            def selected_after_read(*args, **kwargs):
                raw = read_bounded(*args, **kwargs)
                os.environ[SELECTOR] = '/selected-during-input'
                return raw
            with (patch.dict(os.environ, {}),
                  patch('hepta.hia_program_tools.read_bounded', side_effect=selected_after_read),
                  patch('hepta.hia_core_module_graph_native.installed_module_graph',
                        side_effect=AssertionError('graph manifest read'))):
                code, result = _module_cli_result(_module_cli_argv(source, '/missing-graph', TARGET))
                self.assertEqual(code, 2, result)
                self.assertEqual(os.environ[SELECTOR], '/selected-during-input')
            def selected_after_graph(_path):
                os.environ[SELECTOR] = '/selected-during-manifest'
                return object()  # Refused before the SDK; never a fake admitted graph.
            with (patch.dict(os.environ, {}),
                  patch('hepta.hia_core_module_graph_native.installed_module_graph',
                        side_effect=selected_after_graph),
                  patch('hepta.hia_core_api.link_module_workspace_with_complete_map',
                        side_effect=AssertionError('SDK entered after selection changed'))):
                code, result = _module_cli_result(_module_cli_argv(source, '/missing-graph', TARGET))
                self.assertEqual(code, 2, result)
                self.assertEqual(os.environ[SELECTOR], '/selected-during-manifest')

    def test_module_cli_preserves_bounded_ordinary_input_refusals(self):
        from hepta.hia_module_interface import MAX_BYTES
        with tempfile.TemporaryDirectory(prefix='hia-module-cli-input-') as directory:
            root = Path(directory)
            oversized = root / 'oversized.json'
            with oversized.open('wb') as stream:
                stream.truncate(MAX_BYTES + 1)
            ordinary = root / 'ordinary.json'
            ordinary.write_bytes(wire(simple()))
            alias = root / 'alias.json'
            alias.symlink_to(ordinary)
            for source in (root / 'missing', root, oversized, alias):
                output = root / 'never-created.json'
                with (self.subTest(source=source),
                      patch('hepta.hia_core_module_graph_native.installed_module_graph',
                            side_effect=AssertionError('graph loaded for inadmissible input'))):
                    code, result = _module_cli_result(
                        _module_cli_argv(source, '/missing-graph', TARGET, '--output', str(output)))
                self.assertEqual(code, 2, result)
                self.assertFalse(output.exists())
            self.assertEqual(ordinary.read_bytes(), wire(simple()))

    def test_existing_source_map_cli_keeps_its_original_sdk_route(self):
        from hepta import cli
        from hepta.hia_core_api import verify_source_with_map
        from contextlib import redirect_stdout
        import io
        with tempfile.TemporaryDirectory(prefix='hia-module-cli-existing-') as directory:
            source = Path(directory) / 'core.json'
            raw = wire(simple()['modules'][0]['core'])
            source.write_bytes(raw)
            _, expected = verify_source_with_map(raw, source_name=str(source))
            output = io.StringIO()
            with (redirect_stdout(output),
                  patch('hepta.hia_core_module_graph_native.installed_module_graph',
                        side_effect=AssertionError('module graph entered for the original source-map command'))):
                code = cli.hia_main(['source-map', str(source), '--format', 'core-json'])
            self.assertEqual(code, 0)
            self.assertEqual(json.loads(output.getvalue()), expected)
            self.assertEqual(source.read_bytes(), raw)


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

    def test_shape_identifier_refusals_match_sdk_cli_and_both_mcp_bridges(self):
        from types import SimpleNamespace
        from hepta import hia_agent_contract as contract
        from hepta import hia_module_selfhost_agent as module_bridge
        from hepta import hia_typed_workspace_agent as typed_bridge
        from hepta.hia_agent_service import HIAAgentService
        from hepta.hia_core_api import link_module_workspace_with_complete_map
        from hepta.hia_module_interface import _link_module_workspace_with_projection, MCP_FORMAT
        from hepta import hia_module_source_map as maps
        with tempfile.TemporaryDirectory(prefix='hia-module-shape-service-') as folder:
            service = HIAAgentService(Path(folder) / 'state')
            self.addCleanup(service.close)
            for label, document, path, exception, expected_code in shape_identifier_cases():
                raw = shape_identifier_wire(document)
                source = self.folder / (self._testMethodName + '-' + label + '.json')
                output = source.with_suffix('.map.json')
                source.write_bytes(raw)
                with self.subTest(case=label, entry='plain'), patch.object(
                        self.graph, 'run', wraps=self.graph.run) as observed:
                    with self.assertRaises(exception) as ordinary:
                        link_module_workspace(raw, native=self.graph, target=TARGET)
                    observed.assert_not_called()
                    fields = {'code', 'location', 'related_values'} if exception is HIAProgramRejected else {'code'}
                    self.assertEqual(set(vars(ordinary.exception)), fields)
                with self.subTest(case=label, entry='sdk'), patch.object(
                        self.graph, 'run', wraps=self.graph.run) as observed, \
                        patch.object(maps, 'source_positions', wraps=maps.source_positions) as positions:
                    with self.assertRaises(exception) as mapped:
                        link_module_workspace_with_complete_map(
                            raw, native=self.graph, target=TARGET, source_name=str(source))
                    observed.assert_not_called()
                    positions.assert_called_once_with(raw)
                self.assertEqual((mapped.exception.code, str(mapped.exception)),
                                 (ordinary.exception.code, str(ordinary.exception)))
                expected = program_diagnostic(mapped.exception)
                assert_shape_identifier_span(self, expected, raw, document, path, expected_code)
                with self.subTest(case=label, entry='cli'):
                    code, result, calls, sdk_calls = self.module_cli_call(source, '--output', str(output))
                    self.assertEqual(code, 2, result)
                    self.assertEqual(result['diagnostics'], [expected])
                    self.assertEqual(calls, [])
                    self.assertEqual(sdk_calls, 1)
                    self.assertFalse(output.exists())
                    self.assertEqual(source.read_bytes(), raw)
                ref = service.store.put(raw, 'input')
                request = {'context': {'id': 'source-control', 'sha256': 'b' * 64},
                           'change': {'kind': 'import', 'format': MCP_FORMAT, 'source': ref}}
                def admit(actual, **options):
                    self.assertEqual(actual, raw)
                    return _link_module_workspace_with_projection(actual, native=self.graph, target=TARGET)
                for bridge in (module_bridge, typed_bridge):
                    context = {'module_selfhost_entry': 'entrypoint', 'typed_workspace_entry': 'entrypoint'}
                    selected = SimpleNamespace(admit_workspace=admit)
                    with self.subTest(case=label, entry=bridge.__name__), patch.object(
                            bridge, '_context', return_value=context), patch.object(
                            bridge, 'check_current', return_value=selected), patch.object(
                            maps, 'typed_module_positions', wraps=maps.typed_module_positions) as positions, \
                            patch.object(self.graph, 'run', wraps=self.graph.run) as observed:
                        if bridge is module_bridge:
                            with patch.object(module_bridge, '_admit', side_effect=lambda s, r, c: admit(r)):
                                with self.assertRaises(exception) as caught:
                                    bridge.create_candidate(service, request)
                        else:
                            with self.assertRaises(exception) as caught:
                                bridge.create_candidate(service, request)
                        observed.assert_not_called()
                        positions.assert_called_once_with(raw)
                        error = caught.exception
                        self.assertEqual((error.code, str(error)),
                                         (ordinary.exception.code, str(ordinary.exception)))
                        response = service._error('shape-' + label, error)
                        contract.validate(response, service.tools['hia_candidate']['outputSchema'])
                        self.assertEqual(response['error']['code'], expected_code)
                        details, _ = service.store.get_json(response['error']['details_artifact'])
                        schema = ('hepta.hia.core-diagnostic.v1' if exception is HIAProgramRejected
                                  else 'hepta.hia.module-interface-diagnostic.v1')
                        self.assertEqual(details['schema'], schema)
                        self.assertEqual(details['source_artifact'], ref)
                        self.assertFalse(details['accepted'])
                        self.assertFalse(details['native_artifact_created'])
                        expected_mcp = deepcopy(expected)
                        expected_mcp['source_name'] = ref['uri']
                        if exception is HIAProgramRejected:
                            expected_mcp['core_related_values'] = []
                        self.assertEqual(details['diagnostic'], expected_mcp)
                        assert_shape_identifier_span(self, details['diagnostic'], raw, document, path, expected_code)
            valid = wire(simple())
            original, receipt = link_module_workspace(valid, native=self.graph, target=TARGET)
            checked, observed, mapping = link_module_workspace_with_complete_map(
                valid, native=self.graph, target=TARGET, source_name='accepted.json')
            self.assertEqual(checked.canonical_bytes, original.canonical_bytes)
            self.assertEqual(observed, receipt)
            self.assertEqual(mapping['core_sha256'], original.sha256)

    def test_concurrent_shape_identifier_bridges_restore_original_source_and_canonical_core(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        from types import SimpleNamespace
        from hepta import hia_agent_contract as contract
        from hepta import hia_module_interface as interface
        from hepta import hia_module_selfhost_agent as module_bridge
        from hepta import hia_typed_workspace_agent as typed_bridge
        from hepta.hia_agent_service import HIAAgentService
        from hepta.hia_core_api import link_module_workspace_with_complete_map
        cases = [shape_identifier_cases()[7], shape_identifier_cases()[15]]
        inputs = [(label, doc, shape_identifier_wire(doc), path, exc, code)
                  for label, doc, path, exc, code in cases]
        valid = wire(simple())
        expected, _ = link_module_workspace(valid, native=self.graph, target=TARGET)
        image = (self.folder / 'graph.image.bin').read_bytes()
        image_hash = sha256(image).hexdigest()
        barrier, state = threading.Barrier(2), threading.local()
        original_keys = interface._keys
        def observed_keys(value, keys, where, **options):
            if getattr(state, 'active', False) and not state.nested and where == 'module interface':
                state.nested = True
                label, document, raw, path, exception, code = inputs[1 - state.index]
                try:
                    with self.assertRaises(exception) as nested:
                        link_module_workspace_with_complete_map(raw, native=state.graph,
                            target=TARGET, source_name='nested-' + label)
                    diagnostic = program_diagnostic(nested.exception)
                    assert_shape_identifier_span(self, diagnostic, raw, document, path, code)
                    state.observations.append({'route': state.route, 'nested': diagnostic})
                    barrier.wait(timeout=5)
                finally:
                    state.nested = False
            return original_keys(value, keys, where, **options)
        def run_one(index):
            label, document, raw, path, exception, code = inputs[index]
            state.index, state.active, state.nested = index, False, False
            state.observations = []
            state.graph = NativeCoreModuleGraph(image, image_hash)
            calls, actual_run = [], state.graph.run
            def observed_graph(packet):
                returned = actual_run(packet)
                stem = 'shape-parallel-' + label + '-' + str(len(calls))
                (self.folder / (stem + '.input')).write_bytes(packet)
                (self.folder / (stem + '.output')).write_bytes(returned)
                calls.append({'input_sha256': sha256(packet).hexdigest(),
                              'output_sha256': sha256(returned).hexdigest(), 'image_sha256': image_hash})
                return returned
            state.graph.run = observed_graph
            service = HIAAgentService(self.folder / ('shape-parallel-service-' + label))
            service._diagnostic_test_graph = state.graph
            try:
                source = service.store.put(raw, 'input')
                args = {'context': {'id': 'source-control', 'sha256': 'b' * 64},
                        'change': {'kind': 'import', 'format': interface.MCP_FORMAT, 'source': source}}
                for route in ('sdk', 'module-mcp', 'typed-mcp'):
                    state.active, state.route = True, route
                    count = len(calls)
                    with self.assertRaises(exception) as caught:
                        if route == 'sdk':
                            link_module_workspace_with_complete_map(raw, native=state.graph,
                                target=TARGET, source_name='outer-' + label)
                        else:
                            (module_bridge if route == 'module-mcp' else typed_bridge).create_candidate(service, args)
                    self.assertEqual(len(calls), count)
                    diagnostic = program_diagnostic(caught.exception)
                    assert_shape_identifier_span(self, diagnostic, raw, document, path, code)
                    self.assertEqual(diagnostic['source_name'], 'outer-' + label if route == 'sdk' else source['uri'])
                    if route != 'sdk':
                        response = service._error(label + '-' + route, caught.exception)
                        contract.validate(response, service.tools['hia_candidate']['outputSchema'])
                        self.assertEqual(response['error']['code'], code)
                        detail, _ = service.store.get_json(response['error']['details_artifact'])
                        self.assertEqual(detail['source_artifact'], source)
                        assert_shape_identifier_span(self, detail['diagnostic'], raw, document, path, code)
                    state.observations.append({'route': route, 'outer': diagnostic})
                    state.active = False
                    original, receipt = link_module_workspace(valid, native=state.graph, target=TARGET)
                    checked, repeated, mapping = link_module_workspace_with_complete_map(
                        valid, native=state.graph, target=TARGET, source_name='accepted-' + label)
                    self.assertEqual(checked.canonical_bytes, expected.canonical_bytes)
                    self.assertEqual(checked.canonical_bytes, original.canonical_bytes)
                    self.assertEqual(repeated, receipt)
                    self.assertEqual(mapping['core_sha256'], expected.sha256)
                    with self.assertRaises(exception) as plain:
                        link_module_workspace(raw, native=state.graph, target=TARGET)
                    self.assertEqual((plain.exception.code, str(plain.exception)), (code, str(caught.exception)))
                    fields = {'code', 'location', 'related_values'} if exception is HIAProgramRejected else {'code'}
                    self.assertEqual(set(vars(plain.exception)), fields)
                self.assertEqual(len(state.observations), 6)
                return {'thread': threading.get_ident(), 'source_sha256': sha256(raw).hexdigest(),
                        'canonical_sha256': expected.sha256, 'observations': state.observations, 'graph_calls': calls}
            finally:
                state.active = False
                service.close()
                del state.graph.run
        def selected(service, context):
            return SimpleNamespace(admit_workspace=lambda raw, **options:
                interface._link_module_workspace_with_projection(raw, native=service._diagnostic_test_graph, target=TARGET))
        with patch.object(interface, '_keys', side_effect=observed_keys), \
                patch.object(module_bridge, '_context', return_value={'module_selfhost_entry': 'entrypoint'}), \
                patch.object(typed_bridge, '_context', return_value={'typed_workspace_entry': 'entrypoint'}), \
                patch.object(module_bridge, 'check_current', side_effect=selected), \
                patch.object(typed_bridge, 'check_current', side_effect=selected), \
                patch.object(module_bridge, '_admit', side_effect=lambda service, raw, context:
                    selected(service, context).admit_workspace(raw)), ThreadPoolExecutor(max_workers=2) as pool:
            futures = [pool.submit(run_one, index) for index in range(2)]
            observations = [future.result(timeout=20) for future in futures]
        self.assertEqual(len({row['thread'] for row in observations}), 2)
        self.assertEqual({row['source_sha256'] for row in observations}, {sha256(row[2]).hexdigest() for row in inputs})
        self.assertEqual({row['canonical_sha256'] for row in observations}, {expected.sha256})
        (self.folder / 'CONCURRENT_SHAPE_IDENTIFIER_OBSERVATIONS.json').write_text(json.dumps({
            'schema': 'hepta.hia.module-shape-identifier-concurrent-source-controls.v1',
            'observations': observations, 'external_mcp_transport_qualified': False,
            'installed_product_qualified': False}, ensure_ascii=False, sort_keys=True, indent=2) + '\n')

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



    def module_cli_manifest(self):
        from hepta.hia_core_module_graph_native import SCHEMA as GRAPH_SCHEMA
        image = Path(self.receipts['graph']['produced_image'])
        self.assertEqual(sha256(image.read_bytes()).hexdigest(), self.graph.image_sha256)
        value = {'schema': GRAPH_SCHEMA, 'source_sha256': sha256(GRAPH_SOURCE.read_bytes()).hexdigest(),
                 'image_path': image.name, 'image_sha256': self.graph.image_sha256,
                 'compiler_sha256': self.receipts['graph']['artifact_sha256']}
        manifest = self.folder / ('cli-' + self._testMethodName + '.manifest.json')
        payload = (json.dumps(value, sort_keys=True) + '\n').encode()
        if manifest.exists():
            self.assertEqual(manifest.read_bytes(), payload)
        else:
            manifest.write_bytes(payload)
        return manifest

    def module_cli_source(self, document, name='source.json'):
        source = self.folder / (self._testMethodName + '-' + name)
        raw = wire(document)
        source.write_bytes(raw)
        return source, raw

    def module_cli_call(self, source, *extra, target=TARGET, manifest=None):
        from hepta import hia_core_api as api
        actual_run = NativeCoreModuleGraph.run
        calls = []
        def observed(owner, raw):
            row = {'role': 'cli-graph', 'input_sha256': sha256(raw).hexdigest(),
                   'input_bytes': len(raw), 'image_sha256': owner.image_sha256}
            calls.append(row)
            returned = b''
            try:
                returned = actual_run(owner, raw)
                row['status'] = 'returned'
                return returned
            except BaseException as error:
                row['status'] = 'rejected'
                row['exception'] = type(error).__name__ + ': ' + str(error)
                raise
            finally:
                ordinal = len(self.calls)
                stem = f'{ordinal:03d}-cli-graph'
                (self.folder / (stem + '.input')).write_bytes(raw)
                (self.folder / (stem + '.output')).write_bytes(returned)
                row.update(ordinal=ordinal, output_bytes=len(returned),
                           output_sha256=sha256(returned).hexdigest())
                self.calls.append(dict(row))
        selected = self.module_cli_manifest() if manifest is None else manifest
        with (patch.object(NativeCoreModuleGraph, 'run', observed),
              patch.object(api, 'link_module_workspace_with_complete_map',
                           wraps=api.link_module_workspace_with_complete_map) as sdk,
              patch('subprocess.Popen', side_effect=AssertionError('target process from a metadata CLI')),
              patch('hepta.hia_program_runtime.execute_program',
                    side_effect=AssertionError('mapped program execution'))):
            code, result = _module_cli_result(_module_cli_argv(source, selected, target, *extra))
        return code, result, calls, sdk.call_count

    def assert_module_cli_map(self, source, raw, checked, expected, result, calls, sdk_calls):
        self.assertEqual(result, expected)
        self.assertEqual(sdk_calls, 1)
        self.assertEqual(len(calls), 1)
        self.assertEqual(calls[0]['status'], 'returned')
        self.assertEqual(calls[0]['image_sha256'], self.graph.image_sha256)
        self.assertEqual(result['source_sha256'], sha256(raw).hexdigest())
        self.assertEqual(result['core_sha256'], checked.sha256)
        self.assertEqual(result['source_name'], str(source))
        self.assertTrue(result['complete'])
        self.assertTrue(result['whole_core_admission_checked'])
        self.assertFalse(result['canonical_core_changed'])
        self.assertFalse(result['mapping_grants_execution'])
        self.assertFalse(result['mapping_grants_admission'])
        self.assertFalse(result['machine_locations'])
        self.assertEqual(source.read_bytes(), raw)

    def test_module_cli_all_primitive_versions_match_sdk_and_canonical_core(self):
        from hepta.hia_core_api import link_module_workspace_with_complete_map
        for version in range(1, 10):
            with self.subTest(version=version):
                source, raw = self.module_cli_source(simple(version), 'v' + str(version) + '.json')
                checked, receipt, expected = link_module_workspace_with_complete_map(
                    raw, native=self.graph, target=TARGET, source_name=str(source))
                ordinary, original = link_module_workspace(raw, native=self.graph, target=TARGET)
                self.assertEqual(checked.canonical_bytes, ordinary.canonical_bytes)
                self.assertEqual(receipt, original)
                code, result, calls, sdk_calls = self.module_cli_call(source)
                self.assertEqual(code, 0, result)
                self.assert_module_cli_map(source, raw, checked, expected, result, calls, sdk_calls)

    def test_module_cli_keeps_namespaces_escaped_tokens_crlf_and_source_filename(self):
        from hepta.hia_core_api import link_module_workspace_with_complete_map
        typed, _ = adapt_workspace_interfaces(project(), native=self.graph, target=TARGET)
        source, raw = self.module_cli_source(typed, '原始-é.json')
        raw = raw.replace(b'"module"', b'"\\u006dodule"').replace(b'"work"', b'"\\u0077ork"')
        source.write_bytes(raw)
        checked, _, expected = link_module_workspace_with_complete_map(
            raw, native=self.graph, target=TARGET, source_name=str(source))
        code, result, calls, sdk_calls = self.module_cli_call(source)
        self.assertEqual(code, 0, result)
        self.assert_module_cli_map(source, raw, checked, expected, result, calls, sdk_calls)
        index = {row['id']: row for row in result['nodes']}
        for fi, prefix in enumerate(('/modules/0/core/functions/0', '/modules/1/core/functions/0')):
            self.assertIn('core:/functions/' + str(fi), index)
            self.assertIn('source:' + prefix + '/blocks/0', index)
            span = index['source:' + prefix]['span']
            self.assertEqual(raw[span['byte_start']:span['byte_end']], b'"\\u0077ork"')
            prefix_text = raw[:span['byte_start']].decode('utf-8')
            self.assertEqual(span['line'], prefix_text.count('\n') + 1)
            self.assertEqual(span['column'], len(prefix_text.rsplit('\n', 1)[-1]) + 1)
        self.assertTrue(any(row.get('relation') == 'module_interface_binding' for row in result['nodes']))
        self.assertTrue(any(row.get('relation') == 'definition_use' for row in result['nodes']))
        self.assertTrue(any(row.get('relation') == 'module_target' for row in result['nodes']))

    def test_module_cli_v8_v9_borrow_origins_and_interfaces_match_the_sdk(self):
        from hepta.hia_core_api import link_module_workspace_with_complete_map
        for version in (8, 9):
            with self.subTest(version=version):
                typed, _ = adapt_workspace_interfaces(returned_loan_workspace(version),
                                                       native=self.graph, target=TARGET)
                source, raw = self.module_cli_source(typed, 'loans-v' + str(version) + '.json')
                checked, _, expected = link_module_workspace_with_complete_map(
                    raw, native=self.graph, target=TARGET, source_name=str(source))
                code, result, calls, sdk_calls = self.module_cli_call(source)
                self.assertEqual(code, 0, result)
                self.assert_module_cli_map(source, raw, checked, expected, result, calls, sdk_calls)
                index = {row['id']: row for row in result['nodes']}
                self.assertTrue(any(row.get('relation') == 'module_returned_loan_origin'
                                    for row in result['nodes']))
                self.assertTrue(any(row['kind'] == 'resource_transition' for row in result['nodes']))
                for row in result['nodes']:
                    if row['kind'] == 'relation':
                        self.assertIn(row['from'], index)
                        self.assertIn(row['to'], index)
                    if row['domain'] == 'source' and row['kind'] == 'returned_loan_origin':
                        token = row['token_id'][len('source-token:'):]
                        self.assertEqual(json.loads(raw[row['span']['byte_start']:row['span']['byte_end']]),
                                         pointer(typed, token))



    def test_module_cli_target_is_explicit_and_checks_all_original_interfaces(self):
        from hepta.hia_core_api import link_module_workspace_with_complete_map
        from hepta.hia_module_interface import TARGETS
        for target in sorted(TARGETS):
            with self.subTest(target=target):
                document = simple()
                document['target'] = target
                for module in document['modules']:
                    module['interface']['targets'] = sorted(TARGETS)
                source, raw = self.module_cli_source(document, target + '.json')
                checked, _, expected = link_module_workspace_with_complete_map(
                    raw, native=self.graph, target=target, source_name=str(source))
                code, result, calls, sdk_calls = self.module_cli_call(source, target=target)
                self.assertEqual(code, 0, result)
                self.assert_module_cli_map(source, raw, checked, expected, result, calls, sdk_calls)
                self.assertEqual(result['metadata_owner']['target'], target)
        source, _ = self.module_cli_source(simple(), 'target-mismatch.json')
        other = next(value for value in TARGETS if value != TARGET)
        code, result, calls, sdk_calls = self.module_cli_call(source, target=other)
        self.assertEqual(code, 2, result)
        self.assertIn('E_HIA_MODULE_TARGET', result['diagnostics'][0]['message'])
        self.assertEqual(sdk_calls, 1)
        self.assertEqual(calls, [])

    def test_module_cli_preserves_original_contract_and_input_refusals(self):
        from hepta.hia_core_api import link_module_workspace_with_complete_map
        typed, _ = adapt_workspace_interfaces(returned_loan_workspace(), native=self.graph, target=TARGET)
        changed = []
        for field, value in (('params', []), ('results', []), ('effects', ['write']),
                             ('return_loans', [False]), ('namespace', 'missing'), ('symbol', 'missing')):
            document = deepcopy(typed)
            document['modules'][0]['interface']['imports'][0][field] = value
            changed.append((field, wire(document)))
        document = deepcopy(typed)
        document['modules'][1]['interface']['exports'][0]['params'] = []
        changed.append(('export', wire(document)))
        document = deepcopy(typed)
        document['modules'][1]['interface']['targets'] = ['aarch64-unknown-linux-gnu']
        changed.append(('target', wire(document)))
        document = simple()
        document['modules'][0]['core']['schema'] = 'hepta.hia.program.v10'
        changed.extend([('future-core', wire(document)), ('not-json', b'{"schema":'),
                        ('duplicate-json-key', b'{"schema":1,"schema":2}'),
                        ('invalid-utf8', b'\xff')])
        for label, raw in changed:
            source = self.folder / (self._testMethodName + '-' + label + '.json')
            output = self.folder / (self._testMethodName + '-' + label + '.map.json')
            source.write_bytes(raw)
            with self.subTest(label=label), patch.object(self.graph, 'run', wraps=self.graph.run) as observed:
                with self.assertRaises((ValueError, UnicodeError)) as refusal:
                    link_module_workspace_with_complete_map(
                        raw, native=self.graph, target=TARGET, source_name=str(source))
                expected_count = observed.call_count
            code, result, calls, sdk_calls = self.module_cli_call(source, '--output', str(output))
            self.assertEqual(code, 2, result)
            self.assertEqual(result['diagnostics'], [program_diagnostic(refusal.exception, source_name=str(source))])
            self.assertEqual(len(calls), expected_count)
            self.assertEqual(sdk_calls, 1)
            self.assertFalse(output.exists())
            self.assertNotIn('core_sha256', result)
            self.assertEqual(source.read_bytes(), raw)

    def test_interface_refusal_sdk_cli_and_both_mcp_bridges_bind_the_same_original_fields(self):
        from types import SimpleNamespace
        from hepta import hia_agent_contract as contract
        from hepta import hia_module_selfhost_agent as module_bridge
        from hepta import hia_typed_workspace_agent as typed_bridge
        from hepta.hia_agent_service import HIAAgentService
        from hepta.hia_core_api import link_module_workspace_with_complete_map
        from hepta.hia_module_interface import _link_module_workspace_with_projection, MCP_FORMAT
        from hepta import hia_module_source_map as maps
        typed, _ = adapt_workspace_interfaces(returned_loan_workspace(9), native=self.graph, target=TARGET)
        # The service-domain boundary uses the real graph/interface checker.
        # The installed object/ELF producers and external MCP transport are not
        # qualified by this source-map regression and are never invoked here.
        with tempfile.TemporaryDirectory(prefix='hia-module-interface-service-') as folder:
            service = HIAAgentService(Path(folder) / 'state')
            self.addCleanup(service.close)
            for label, document, path, expected_code, expected_calls in interface_refusal_cases(typed):
                raw = ('\r\n' + json.dumps(document, ensure_ascii=False, indent=2).replace('\n', '\r\n')
                       + '\r\n').encode('utf-8').replace(b'"return_loans"', b'"\\u0072eturn_loans"')
                source = self.folder / (self._testMethodName + '-' + label + '.json')
                output = source.with_suffix('.map.json')
                source.write_bytes(raw)
                with self.subTest(case=label, entry='plain'), patch.object(
                        self.graph, 'run', wraps=self.graph.run) as observed:
                    with self.assertRaises(ModuleInterfaceRejected) as ordinary:
                        link_module_workspace(raw, native=self.graph, target=TARGET)
                    self.assertEqual(observed.call_count, expected_calls)
                    self.assertEqual(set(vars(ordinary.exception)), {'code'})
                with self.subTest(case=label, entry='sdk'), patch.object(
                        self.graph, 'run', wraps=self.graph.run) as observed:
                    with self.assertRaises(ModuleInterfaceRejected) as mapped:
                        link_module_workspace_with_complete_map(
                            raw, native=self.graph, target=TARGET, source_name=str(source))
                    self.assertEqual(observed.call_count, expected_calls)
                self.assertEqual((mapped.exception.code, str(mapped.exception)),
                                 (ordinary.exception.code, str(ordinary.exception)))
                expected = program_diagnostic(mapped.exception)
                assert_interface_span(self, expected, raw, document, path, expected_code)
                if label in ('other-loan', 'export-loan'):
                    related = {row['source_path'] for row in expected['related']}
                    self.assertIn('/modules/1/core/functions/0/return_loans/0', related)
                    self.assertIn('/modules/1/core/functions/0/params/0/name', related)
                    self.assertIn('/modules/1/core/functions/0/params/1/name', related)
                with self.subTest(case=label, entry='cli'):
                    code, result, calls, sdk_calls = self.module_cli_call(source, '--output', str(output))
                    self.assertEqual(code, 2, result)
                    self.assertEqual(result['diagnostics'], [expected])
                    self.assertEqual(len(calls), expected_calls)
                    self.assertEqual(sdk_calls, 1)
                    self.assertFalse(output.exists())
                    self.assertEqual(source.read_bytes(), raw)

                ref = service.store.put(raw, 'input')
                request = {'context': {'id': 'source-control', 'sha256': 'b' * 64},
                           'change': {'kind': 'import', 'format': MCP_FORMAT, 'source': ref}}

                def admit(actual, **options):
                    self.assertEqual(actual, raw)
                    return _link_module_workspace_with_projection(actual, native=self.graph, target=TARGET)

                for bridge in (module_bridge, typed_bridge):
                    context = {'module_selfhost_entry': 'entrypoint', 'typed_workspace_entry': 'entrypoint'}
                    selected = SimpleNamespace(admit_workspace=admit)
                    with self.subTest(case=label, entry=bridge.__name__), patch.object(
                            bridge, '_context', return_value=context), patch.object(
                            bridge, 'check_current', return_value=selected), patch.object(
                            maps, 'typed_module_positions', wraps=maps.typed_module_positions) as positions, \
                            patch.object(self.graph, 'run', wraps=self.graph.run) as observed:
                        # The module bridge's budget lookup belongs to its
                        # producer fixture; the real common admission above
                        # supplies the actual refusal in this control.
                        if bridge is module_bridge:
                            with patch.object(module_bridge, '_admit', side_effect=lambda s, r, c: admit(r)):
                                with self.assertRaises(ModuleInterfaceRejected) as caught:
                                    bridge.create_candidate(service, request)
                        else:
                            with self.assertRaises(ModuleInterfaceRejected) as caught:
                                bridge.create_candidate(service, request)
                        self.assertEqual(observed.call_count, expected_calls)
                        positions.assert_called_once_with(raw)
                        error = caught.exception
                        self.assertEqual((error.code, str(error)),
                                         (ordinary.exception.code, str(ordinary.exception)))
                        response = service._error('interface-' + label, error)
                        contract.validate(response, service.tools['hia_candidate']['outputSchema'])
                        self.assertEqual(response['error']['code'], expected_code)
                        details, _ = service.store.get_json(response['error']['details_artifact'])
                        self.assertEqual(details['schema'], 'hepta.hia.module-interface-diagnostic.v1')
                        self.assertEqual(details['source_artifact'], ref)
                        self.assertFalse(details['accepted'])
                        self.assertFalse(details['native_artifact_created'])
                        expected_mcp = deepcopy(expected)
                        expected_mcp['source_name'] = ref['uri']
                        self.assertEqual(details['diagnostic'], expected_mcp)
                        assert_interface_span(self, details['diagnostic'], raw, document, path, expected_code)

    def test_concurrent_sdk_and_mcp_refusals_restore_each_original_source_after_nested_errors(self):
        from concurrent.futures import ThreadPoolExecutor
        import threading
        from types import SimpleNamespace
        from hepta import hia_agent_contract as contract
        from hepta import hia_module_selfhost_agent as module_bridge
        from hepta import hia_typed_workspace_agent as typed_bridge
        from hepta.hia_agent_service import HIAAgentService
        from hepta.hia_core_api import link_module_workspace_with_complete_map
        from hepta.hia_module_interface import _link_module_workspace_with_projection, MCP_FORMAT

        typed, _ = adapt_workspace_interfaces(returned_loan_workspace(9), native=self.graph, target=TARGET)
        expected_core, _ = link_module_workspace(wire(typed), native=self.graph, target=TARGET)
        invalid_a, invalid_b = deepcopy(typed), deepcopy(typed)
        invalid_a['modules'][0]['interface']['imports'][0]['return_loans'] = [1]
        invalid_b['modules'][1]['interface']['exports'][0]['return_loans'] = [1]
        raw_a = wire(invalid_a)
        raw_b = (b'\r\n\r\n' + json.dumps(invalid_b, indent=4).replace('\n', '\r\n').encode()
                 + b'\r\n').replace(b'"return_loans"', b'"\\u0072eturn_loans"')
        inputs = [('a', invalid_a, raw_a, '/modules/0/interface/imports/0/return_loans/0'),
                  ('b', invalid_b, raw_b, '/modules/1/interface/exports/0/return_loans/0')]
        image = (self.folder / 'graph.image.bin').read_bytes()
        image_hash = sha256(image).hexdigest()
        rendezvous = threading.Barrier(2)

        def run_one(index):
            label, document, raw, path = inputs[index]
            other_label, other_document, other_raw, other_path = inputs[1 - index]
            calls, nested, diagnostics = [], [], []
            graph = NativeCoreModuleGraph(image, image_hash)
            mode = {'refusal': False, 'route': None}

            def retain(role, packet, returned):
                stem = 'concurrent-' + label + '-' + str(len(calls)) + '-' + role
                (self.folder / (stem + '.input')).write_bytes(packet)
                (self.folder / (stem + '.output')).write_bytes(returned)
                calls.append({'role': role, 'route': mode['route'],
                    'input_sha256': sha256(packet).hexdigest(), 'input_bytes': len(packet),
                    'output_sha256': sha256(returned).hexdigest(), 'output_bytes': len(returned),
                    'image_sha256': image_hash})

            actual_run = graph.run

            def observed(packet):
                returned = actual_run(packet)
                retain('outer', packet, returned)
                if mode['refusal']:
                    # Both the outer graph result and this different nested
                    # refusal come from real graph invocations and positions.
                    inner_graph = NativeCoreModuleGraph(image, image_hash)
                    inner_run = inner_graph.run

                    def observed_inner(inner_packet):
                        value = inner_run(inner_packet)
                        retain('nested', inner_packet, value)
                        return value

                    inner_graph.run = observed_inner
                    try:
                        with self.assertRaises(ModuleInterfaceRejected) as caught:
                            link_module_workspace_with_complete_map(
                                other_raw, native=inner_graph, target=TARGET, source_name='nested-' + other_label)
                    finally:
                        del inner_graph.run
                    diagnostic = program_diagnostic(caught.exception)
                    assert_interface_span(self, diagnostic, other_raw, other_document, other_path,
                                          'E_HIA_MODULE_CONTRACT')
                    nested.append(diagnostic)
                    # Keep both outer scopes live until the independent
                    # nested failures returned; a sleep is not the evidence.
                    rendezvous.wait(timeout=5)
                return returned

            graph.run = observed
            state = self.folder / ('concurrent-service-' + label)
            service = HIAAgentService(state)
            service._diagnostic_test_graph = graph
            try:
                source = service.store.put(raw, 'input')
                args = {'context': {'id': 'source-control', 'sha256': 'b' * 64},
                        'change': {'kind': 'import', 'format': MCP_FORMAT, 'source': source}}
                for route in ('sdk', 'module-mcp', 'typed-mcp'):
                    mode.update(refusal=True, route=route)
                    with self.assertRaises(ModuleInterfaceRejected) as caught:
                        if route == 'sdk':
                            link_module_workspace_with_complete_map(
                                raw, native=graph, target=TARGET, source_name='outer-' + label)
                        else:
                            bridge = module_bridge if route == 'module-mcp' else typed_bridge
                            bridge.create_candidate(service, args)
                    error = caught.exception
                    diagnostic = program_diagnostic(error)
                    assert_interface_span(self, diagnostic, raw, document, path, 'E_HIA_MODULE_CONTRACT')
                    self.assertEqual(diagnostic['source_name'], 'outer-' + label if route == 'sdk'
                                     else source['uri'])
                    expected_related = {'/modules/1/core/functions/0/return_loans/0',
                                        '/modules/1/core/functions/0/params/0/name',
                                        '/modules/1/core/functions/0/params/1/name'}
                    self.assertLessEqual(expected_related, {r['source_path'] for r in diagnostic['related']})
                    if route != 'sdk':
                        response = service._error('parallel-' + route + '-' + label, error)
                        contract.validate(response, service.tools['hia_candidate']['outputSchema'])
                        self.assertEqual(response['error']['code'], 'E_HIA_MODULE_CONTRACT')
                        details, _ = service.store.get_json(response['error']['details_artifact'])
                        self.assertEqual(details['source_artifact'], source)
                        self.assertEqual(details['diagnostic'], diagnostic)
                    diagnostics.append({'route': route, 'diagnostic': diagnostic})

                    mode['refusal'] = False
                    valid_raw = wire(typed) + (b'\r\n' if label == 'b' else b'')
                    checked, receipt, mapping = link_module_workspace_with_complete_map(
                        valid_raw, native=graph, target=TARGET, source_name='accepted-' + label)
                    ordinary, original = link_module_workspace(valid_raw, native=graph, target=TARGET)
                    self.assertEqual(checked.canonical_bytes, expected_core.canonical_bytes)
                    self.assertEqual(checked.canonical_bytes, ordinary.canonical_bytes)
                    self.assertEqual(receipt, original)
                    self.assertEqual(mapping['source_sha256'], sha256(valid_raw).hexdigest())
                    self.assertEqual(mapping['core_sha256'], expected_core.sha256)
                    # An unmapped call must retain its original exception
                    # after the nested and concurrent mapped scopes unwind.
                    with self.assertRaises(ModuleInterfaceRejected) as plain:
                        link_module_workspace(raw, native=graph, target=TARGET)
                    self.assertEqual(set(vars(plain.exception)), {'code'})
                    self.assertEqual((plain.exception.code, str(plain.exception)), (error.code, str(error)))
                self.assertEqual(len(nested), 3)
                return {'label': label, 'thread_id': threading.get_ident(),
                        'source_sha256': sha256(raw).hexdigest(), 'source_path': path,
                        'canonical_sha256': expected_core.sha256, 'diagnostics': diagnostics,
                        'nested_diagnostics': nested, 'graph_calls': calls}
            finally:
                service.close()
                del graph.run

        def selected(service, context):
            return SimpleNamespace(admit_workspace=lambda raw, **options:
                _link_module_workspace_with_projection(raw, native=service._diagnostic_test_graph, target=TARGET))

        # Installation/context selection is the source fixture. Checks, JSON
        # arenas, graphs, publication and accepted canonical Core are real.
        with patch.object(module_bridge, '_context', return_value={'module_selfhost_entry': 'entrypoint'}), \
                patch.object(typed_bridge, '_context', return_value={'typed_workspace_entry': 'entrypoint'}), \
                patch.object(module_bridge, 'check_current', side_effect=selected), \
                patch.object(typed_bridge, 'check_current', side_effect=selected), \
                patch.object(module_bridge, '_admit', side_effect=lambda service, raw, context:
                    selected(service, context).admit_workspace(raw)), \
                ThreadPoolExecutor(max_workers=2) as pool:
            pending = [pool.submit(run_one, index) for index in range(2)]
            result = [future.result(timeout=20) for future in pending]
        self.assertEqual(len({row['thread_id'] for row in result}), 2)
        self.assertEqual({row['source_sha256'] for row in result}, {sha256(raw_a).hexdigest(), sha256(raw_b).hexdigest()})
        self.assertEqual({row['canonical_sha256'] for row in result}, {expected_core.sha256})
        (self.folder / 'CONCURRENT_INTERFACE_OBSERVATIONS.json').write_text(json.dumps({
            'schema': 'hepta.hia.module-interface-concurrent-source-controls.v1',
            'observations': result, 'actual_graphs': True,
            'external_mcp_transport_qualified': False, 'installed_product_qualified': False,
        }, ensure_ascii=False, sort_keys=True, indent=2) + '\n')


    def test_module_cli_original_core_diagnostics_retain_function_value_and_loan_origins(self):
        from hepta.hia_core_api import link_module_workspace_with_complete_map
        for label, invalid in core_refusal_documents():
            if label == 'function':
                continue  # The graph's earlier duplicate-name refusal remains covered separately.
            value = simple()
            value['modules'].append(wrapper(invalid, namespace='lib', exports=[])['modules'][0])
            source, raw = self.module_cli_source(value, label + '.json')
            with self.subTest(label=label), self.assertRaises(HIAProgramRejected) as refusal:
                link_module_workspace_with_complete_map(
                    raw, native=self.graph, target=TARGET, source_name=str(source))
            code, result, calls, sdk_calls = self.module_cli_call(source)
            self.assertEqual(code, 2, result)
            self.assertEqual(result['diagnostics'], [program_diagnostic(refusal.exception, source_name=str(source))])
            self.assertEqual(sdk_calls, 1)
            self.assertEqual(len(calls), 1)
            diagnostic = result['diagnostics'][0]
            self.assertEqual(diagnostic['source_mapping']['status'], 'located')
            self.assertEqual(diagnostic['source_sha256'], sha256(raw).hexdigest())
            self.assertTrue(diagnostic['span']['source_path'].startswith('/modules/1/core/functions/0/'))
            self.assertTrue(diagnostic['span']['path'].startswith('/functions/1/'))
            if label == 'loan':
                self.assertEqual({row['value'] for row in diagnostic['related']}, {'owner', 'reader'})
            self.assertNotIn('core_sha256', result)

    def test_module_cli_uses_existing_manifest_checks_and_never_substitutes_a_graph(self):
        source, raw = self.module_cli_source(simple())
        manifest = self.module_cli_manifest()
        original = json.loads(manifest.read_bytes())
        cases = [('schema', 'foreign'), ('source_sha256', '0' * 64),
                 ('image_sha256', '0' * 64), ('compiler_sha256', 'invalid'),
                 ('unrecognized_field', True)]
        for field, value in cases:
            bad = self.folder / (self._testMethodName + '-' + field + '.manifest.json')
            changed = dict(original)
            changed[field] = value
            bad.write_text(json.dumps(changed))
            with self.subTest(field=field):
                code, result, calls, sdk_calls = self.module_cli_call(source, manifest=bad)
            self.assertEqual(code, 2, result)
            self.assertEqual(sdk_calls, 0)
            self.assertEqual(calls, [])
            self.assertEqual(source.read_bytes(), raw)
        code, result, calls, sdk_calls = self.module_cli_call(
            source, manifest=self.folder / 'nonexistent-graph-manifest.json')
        self.assertEqual(code, 2, result)
        self.assertEqual((calls, sdk_calls), ([], 0))
        self.assertEqual(json.loads(manifest.read_bytes()), original)

    def test_module_cli_output_is_the_sdk_map_and_cannot_replace_a_file_or_follow_a_parent(self):
        from hepta.hia_core_api import link_module_workspace_with_complete_map
        source, raw = self.module_cli_source(simple())
        checked, _, expected = link_module_workspace_with_complete_map(
            raw, native=self.graph, target=TARGET, source_name=str(source))
        output = self.folder / (self._testMethodName + '.map.json')
        code, receipt, calls, sdk_calls = self.module_cli_call(source, '--output', str(output))
        self.assertEqual(code, 0, receipt)
        payload = output.read_bytes()
        self.assertEqual(json.loads(payload), expected)
        self.assertEqual(receipt['view_schema'], expected['schema'])
        self.assertEqual(receipt['schema'], 'hepta.hia.json-view-output.v1')
        self.assert_module_cli_map(source, raw, checked, expected, json.loads(payload), calls, sdk_calls)
        code, error, _, _ = self.module_cli_call(source, '--output', str(output))
        self.assertEqual(code, 2, error)
        self.assertEqual(output.read_bytes(), payload)
        alias = self.folder / (self._testMethodName + '-parent')
        alias.symlink_to(self.folder, target_is_directory=True)
        destination = alias / (self._testMethodName + '-forbidden.json')
        code, error, _, _ = self.module_cli_call(source, '--output', str(destination))
        self.assertEqual(code, 2, error)
        self.assertFalse(destination.exists())
        self.assertEqual(source.read_bytes(), raw)

    def test_module_cli_refuses_selection_changed_after_actual_sdk_before_publication(self):
        from hepta import hia_core_api as api
        actual_sdk = api.link_module_workspace_with_complete_map
        source, raw = self.module_cli_source(simple())
        output = self.folder / (self._testMethodName + '.map.json')
        returned = []
        def select_after_sdk(*args, **kwargs):
            result = actual_sdk(*args, **kwargs)
            returned.append(result)
            os.environ[SELECTOR] = '/selected-after-actual-module-link'
            return result
        with (patch.dict(os.environ, {}),
              patch.object(api, 'link_module_workspace_with_complete_map', side_effect=select_after_sdk)):
            code, result, calls, sdk_calls = self.module_cli_call(source, '--output', str(output))
            self.assertEqual(os.environ[SELECTOR], '/selected-after-actual-module-link')
        self.assertEqual(code, 2, result)
        self.assertEqual((len(returned), len(calls), sdk_calls), (1, 1, 1))
        self.assertEqual(returned[0][2]['source_sha256'], sha256(raw).hexdigest())
        self.assertIn('unselected hosted reference', result['diagnostics'][0]['message'])
        self.assertFalse(output.exists())


if __name__ == '__main__':
    unittest.main()
