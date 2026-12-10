"""Finite v6 owned-chain controls with separate, exact native owner versions."""
from __future__ import annotations

import argparse
import base64
import copy
import ctypes
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import unittest
from unittest.mock import patch

from hepta import hia_chain_workspace_json_native as pipeline
from hepta import hia_returned_workspace_json_native as old_returned
from hepta import hia_resource_workspace_json_native as old_resource
from hepta import hia_typed_workspace_native as policy
from hepta.hia_nominal_program_native import PIN_SELECTOR, SELECTOR
from hepta.hia_program import HIAProgramRejected
from hepta.hia_program_composite import _Types
from tests import test_hia_typed_workspace_json_native as original_json
from tests.hia_chain_workspace_cases import three_modules, expected_composite

ROOT = Path(__file__).resolve().parents[1]
VECTOR = ROOT / 'tests/fixtures/hia_chain_workspace_vectors_v1.json'
VECTOR_SHA256 = '79eee777356a2e772e28715c20ffb03c6a5c41b8dd77bfa5b844466e1743a895'
COMPONENT = None
OBSERVATIONS = []
CONTROL_OBSERVATIONS = []
CONTROL_COUNT = 9


def _wire(document):
    return json.dumps(document, sort_keys=True, ensure_ascii=False, separators=(',', ':')).encode()


def _json(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2) + '\n').encode()


def _write(path, raw):
    with Path(path).open('xb') as stream:
        stream.write(raw)


def _rows():
    raw = VECTOR.read_bytes()
    if sha256(raw).hexdigest() != VECTOR_SHA256:
        raise ValueError('fixed chain-workspace vectors changed')
    value = json.loads(raw)
    rows = value['cases']
    if value['count'] != 34 or len(rows) != 34 or len({r['name'] for r in rows}) != 34:
        raise ValueError('incomplete chain-workspace vector inventory')
    return rows


def _mechanical_expected_facts(document):
    # Test-only occurrence framing; no identity or origin is resolved here.
    copied = copy.deepcopy(document)
    copied['schema'] = 'hepta.hia.core-workspace.v2'
    for module in copied['modules']:
        module['core']['schema'] = 'hepta.hia.composite.v1'
    types, functions = policy.encode_typed_workspace(copied)
    return b'HIATYP06' + types[8:], functions


def _allocation(wire):
    _, nm, nt, ni, nx, nr, nf, ne, nd, nfield, *_ = struct.unpack_from('<16Q', wire)
    size = 80 + 8 * (nm + nt + ni + nr + ne)
    scratch = size + 8 * (nt + nf + nm + nd)
    return size, scratch


class ChainWorkspaceNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if type(COMPONENT) is not dict or set(COMPONENT) != {
                'framing', 'types', 'functions', 'materializer', 'exports', 'primitive',
                'nominal', 'nominal_sha256', 'observations', 'legacy_types', 'resource_types', 'returned_types', 'returned_framing'}:
            raise ValueError('exact chain component and separately bound prior type owners required')
        cls.owners = {
            'native_facts': pipeline.installed_typed_json_facts(COMPONENT['framing']),
            'native_types': pipeline.installed_chain_types(COMPONENT['types']),
            'native_functions': original_json.installed_module_graph(COMPONENT['functions']),
            'native_materializer': pipeline.installed_typed_json_materializer(COMPONENT['materializer']),
            'native_projector': pipeline.installed_typed_json_projector(COMPONENT['exports']),
            'native_admission': original_json.installed_core_admission(COMPONENT['primitive']),
        }
        cls.output = Path(COMPONENT['observations'])
        cls.output.mkdir(mode=0o700)

    def _link(self, raw):
        return pipeline.link_chain_workspace_json(raw, **self.owners, nominal_timeout_seconds=30)

    def _parts(self, raw):
        typed, functions = self.owners['native_facts'].capture(raw)
        tr = self.owners['native_types'].run(typed)
        gr = self.owners['native_functions'].run(functions)
        composite, selector = self.owners['native_materializer'].materialize(raw, tr, gr)
        return typed, functions, tr, gr, composite, selector

    def _identities(self, typed_reply):
        magic, nm, nt = struct.unpack_from('<8s2Q', typed_reply)
        self.assertEqual(magic, b'HIATYR06')
        self.assertEqual(struct.unpack_from('<' + str(nt) + 'Q', typed_reply, 80 + 8 * nm),
                         tuple(4096 + i for i in range(nt)))

    def _reference_widths(self, definitions, expected):
        self.assertEqual(len(definitions), len(expected))
        # Fresh independent reference state for each root prevents a shorter
        # prior cached path from hiding the complete structural depth.
        actual = [len(_Types(definitions, recursive_chain=True).resolve(d['name']).flat) for d in definitions]
        self.assertEqual(actual, expected)
        return actual

    def _case(self, row):
        from hepta import hia_program_selfhost as nominal_execution
        raw = _wire(row['document'])
        stage = row['expected_stage']
        actual = {'name': row['name'], 'scope': row['scope'], 'expected_stage': stage,
                  'input_sha256': sha256(raw).hexdigest(), 'native_stages': []}
        buffers = {}
        facts = self.owners['native_facts']
        types = self.owners['native_types']
        functions = self.owners['native_functions']
        materializer = self.owners['native_materializer']
        real_capture, real_type = facts.capture, types._entry
        real_function, real_materialize = functions._entry, materializer.materialize
        real_run = nominal_execution._run

        def nominal_run(*args, **kwargs):
            # The exact original executor, bytes, limits and arguments are
            # unchanged. Keep both complete native stdout bodies for evidence.
            body, capture = real_run(*args, **kwargs)
            self.assertEqual(len(body), capture['stdout_bytes'])
            self.assertEqual(sha256(body).hexdigest(), capture['stdout_sha256'])
            name = kwargs.get('argv0')
            self.assertIn(name, ('hia-admit-agent-json', 'hia-verify-core-json'))
            key = ('nominal-admission.stdout' if name == 'hia-admit-agent-json'
                   else 'nominal-diagnostic.stdout')
            self.assertNotIn(key, buffers)
            buffers[key] = body
            return body, capture

        def capture(data):
            actual['native_stages'].append('framing')
            tr, gr = real_capture(data)
            buffers['types.bin'], buffers['functions.bin'] = tr, gr
            return tr, gr

        def type_entry(*args):
            actual['native_stages'].append('types')
            status = int(real_type(*args))
            actual['first_type_returncode'] = status
            output = ctypes.string_at(args[2], args[3])
            actual['first_type_full_output_sha256'] = sha256(output).hexdigest()
            if 0 < status <= len(output):
                buffers['types-result.bin'] = output[:status]
            else:
                actual['type_refusal_output_unchanged'] = output == b'\0' * len(output)
            return status

        def function_entry(*args):
            actual['native_stages'].append('functions')
            status = int(real_function(*args))
            actual['function_returncode'] = status
            if 0 < status <= args[3]:
                buffers['functions-result.bin'] = ctypes.string_at(args[2], status)
            return status

        def materialize(*args):
            actual['native_stages'].append('materializer')
            composite, selector = real_materialize(*args)
            buffers['nominal-input.json'], buffers['entry-selector.bin'] = composite, selector
            return composite, selector

        try:
            with patch.object(facts, 'capture', capture), patch.object(types, '_entry', type_entry), \
                    patch.object(functions, '_entry', function_entry), \
                    patch.object(materializer, 'materialize', materialize), \
                    patch.object(nominal_execution, '_run', nominal_run):
                if stage == 'framing':
                    with self.assertRaises(pipeline.TypedJsonRejected) as caught:
                        self._link(raw)
                    self.assertEqual(caught.exception.stage, 'framing')
                    self.assertEqual(caught.exception.status, row['expected_code'])
                    self.assertNotIn('first_type_returncode', actual)
                    actual['refusal'] = str(caught.exception)
                elif stage == 'types':
                    with self.assertRaises(policy.TypedWorkspaceRejected) as caught:
                        self._link(raw)
                    self.assertEqual(caught.exception.typed_json_capture['failed_stage'], 'types')
                    self.assertEqual(actual['first_type_returncode'], row['expected_code'])
                    self.assertTrue(actual['type_refusal_output_unchanged'])
                    self.assertNotIn('function_returncode', actual)
                    actual['refusal'] = str(caught.exception)
                elif stage == 'nominal':
                    with self.assertRaises(HIAProgramRejected) as caught:
                        self._link(raw)
                    expected = row['expected_diagnostic']
                    self.assertEqual(str(caught.exception), expected['code'] + ': ' + expected['message'])
                    self.assertEqual(caught.exception.typed_json_capture['failed_stage'], 'nominal')
                    self.assertNotEqual(caught.exception.capture['admission']['returncode'], 0)
                    self.assertEqual(caught.exception.capture['diagnostic']['returncode'], 2)
                    actual['refusal'] = str(caught.exception)
                    actual['native_nominal_capture'] = caught.exception.capture
                    actual['native_stages'].append('nominal-refusal')
                else:
                    self.assertIsNone(stage)
                    core, receipt = self._link(raw)
                    self.assertEqual([r['stage'] for r in receipt['stages']],
                                     ['framing', 'types', 'functions', 'materializer', 'nominal', 'exports', 'primitive'])
                    self.assertEqual(json.loads(core)['exports'], ['main'])
                    self.assertEqual(core, base64.b64decode(row['expected_core_base64'], validate=True))
                    self.assertEqual(json.loads(core)['schema'], 'hepta.hia.program.v8')
                    self.assertEqual(receipt['nominal_profile'], 4)
                    self.assertTrue(receipt['parameter_field_origins_checked_by_native_nominal_owner'])
                    self.assertTrue(receipt['chain_ownership_and_head_loans_checked_by_existing_native_owner'])
                    self.assertEqual(json.loads(buffers['nominal-input.json'])['types'],
                                     row['reference_composite']['types'])
                    actual['reference_flat_widths'] = self._reference_widths(
                        json.loads(buffers['nominal-input.json'])['types'], row['expected_flat_widths'])
                    self.assertTrue(receipt['native_type_identity_checked_before_erasure'])
                    self.assertFalse(receipt['host_type_or_function_resolver'])
                    self.assertFalse(receipt['fresh_cold_qualified'])
                    self.assertFalse(receipt['production_activated'])
                    buffers['linked-core.json'], buffers['link-receipt.json'] = core, _json(receipt)
                    actual['status'] = receipt['status']
                    actual['native_stages'].extend(['nominal', 'exports', 'primitive'])
            if 'reference_composite' in row:
                self.assertEqual(json.loads(buffers['nominal-input.json']), row['reference_composite'])
            if stage != 'framing':
                expected_types, expected_functions = _mechanical_expected_facts(row['document'])
                self.assertEqual(expected_types, base64.b64decode(row['expected_type_facts_base64'], validate=True))
                self.assertEqual(expected_functions, base64.b64decode(row['expected_function_facts_base64'], validate=True))
                self.assertEqual(buffers['types.bin'], expected_types)
                self.assertEqual(buffers['functions.bin'], expected_functions)
                actual['independent_mechanical_facts_equal'] = True
                if stage != 'types':
                    self.assertEqual(buffers['types-result.bin'][:8], b'HIATYR06')
                    self._identities(buffers['types-result.bin'])
            actual['completed_expected_boundary'] = True
        finally:
            directory = self.output / row['name']
            directory.mkdir(mode=0o700)
            _write(directory / 'input.json', raw)
            for name, data in buffers.items():
                _write(directory / name, data)
            actual['captured_outputs'] = {name: {'bytes': len(data), 'sha256': sha256(data).hexdigest()}
                                          for name, data in buffers.items()}
            _write(directory / 'observation.json', _json(actual))
            OBSERVATIONS.append(actual)









    def test_materializer_requires_exact_v6_reply(self):
        raw = _wire(three_modules())
        _, _, tr, gr, composite, _ = self._parts(raw)
        self.assertEqual(tr[:8], b'HIATYR06')
        self.assertEqual(json.loads(composite)['schema'], 'hepta.hia.composite.v4')
        for wrong in (b'HIATYR02', b'HIATYR03', b'HIATYR04', b'HIATYR05', b'HIATYR07'):
            with self.subTest(wrong=wrong), self.assertRaises(pipeline.TypedJsonRejected) as caught:
                self.owners['native_materializer'].materialize(raw, wrong + tr[8:], gr)
            self.assertEqual(caught.exception.stage, 'materializer')
        CONTROL_OBSERVATIONS.append({'control':'reply-version','wrong_versions':5,'refused':True})

    def test_materializer_checks_primitive_and_nominal_identity_ranges(self):
        raw = _wire(three_modules())
        _, _, tr, gr, composite, _ = self._parts(raw)
        _, nm, nt, ni, nx, nr = struct.unpack_from('<8s5Q', tr)
        actual_refs = struct.unpack_from('<' + str(nr) + 'Q', tr, 80 + 8 * (nm + nt + ni))
        self.assertIn(16, actual_refs)
        self.assertEqual(json.loads(composite)['types'][0]['fields'][1]['type'], 'chain')
        for bad in (0, 17, 4095):
            changed=bytearray(tr);struct.pack_into('<Q',changed,80+8*(nm+nt+ni),bad)
            with self.subTest(identity=bad), self.assertRaises(pipeline.TypedJsonRejected) as caught:
                self.owners['native_materializer'].materialize(raw,bytes(changed),gr)
            self.assertEqual(caught.exception.stage,'materializer')
        changed=bytearray(tr);struct.pack_into('<Q',changed,80+8*nm,4096+nt)
        with self.assertRaises(pipeline.TypedJsonRejected) as caught:
            self.owners['native_materializer'].materialize(raw,bytes(changed),gr)
        self.assertEqual(caught.exception.stage,'materializer')
        CONTROL_OBSERVATIONS.append({'control':'reply-identities','primitive_refusals':3,
                                     'nominal_refusals':1,'native_chain_identity':16})

    def test_old_owner_sources_cannot_enter_new_bridge(self):
        old_owners = (policy.installed_typed_workspace(COMPONENT['legacy_types']),
                      old_resource.installed_resource_types(COMPONENT['resource_types']),
                      old_returned.installed_returned_types(COMPONENT['returned_types']))
        for old in old_owners:
            with self.subTest(source=old.admitted_source_sha256), \
                    patch.object(self.owners['native_facts'],'capture',side_effect=AssertionError('framing ran before source guard')):
                with self.assertRaises(pipeline.TypedJsonRejected) as caught:
                    pipeline.link_chain_workspace_json(_wire(three_modules()),
                        **{**self.owners,'native_types':old},nominal_timeout_seconds=30)
                self.assertEqual(caught.exception.stage,'owners')
                self.assertIn('types does not admit the current source bytes',str(caught.exception))
        CONTROL_OBSERVATIONS.append({'control':'old-source-misuse','versions':3,'new_native_stages_started':False})

    def test_type_refusals_preserve_complete_output_and_guards(self):
        rows=[row for row in _rows() if row['expected_stage']=='types']
        self.assertEqual(len(rows),5)
        for row in rows:
            with self.subTest(case=row['name']):
                wire,_=self.owners['native_facts'].capture(_wire(row['document']))
                size,scratch=_allocation(wire)
                source=ctypes.create_string_buffer(wire,len(wire))
                output=ctypes.create_string_buffer(b'\xa5'*(size+64),size+64)
                state=ctypes.create_string_buffer(b'\x6b'*(scratch+64),scratch+64)
                code=int(self.owners['native_types']._entry(source,len(wire),output,size,state,scratch))
                self.assertEqual(code,row['expected_code'])
                self.assertEqual(output.raw,b'\xa5'*(size+64))
                self.assertEqual(state.raw[scratch:],b'\x6b'*64)
                self.assertEqual(source.raw,wire)
                CONTROL_OBSERVATIONS.append({'control':'type-refusal-canaries','case':row['name'],
                    'complete_output_unchanged':size+64,'returncode':code})

    def test_nominal_is_mandatory_before_erasure_projection_and_core_admission(self):
        row=next(row for row in _rows() if row['name']=='drop_chain_with_live_read_head')
        with (patch.object(self.owners['native_projector'],'project',side_effect=AssertionError('projection preceded nominal')),
              patch.object(self.owners['native_admission'],'admit',side_effect=AssertionError('primitive preceded nominal'))):
            with self.assertRaises(HIAProgramRejected) as caught:
                self._link(_wire(row['document']))
        expected=row['expected_diagnostic']
        self.assertEqual(str(caught.exception),expected['code']+': '+expected['message'])
        self.assertEqual(caught.exception.typed_json_capture['failed_stage'],'nominal')
        self.assertEqual(caught.exception.capture['diagnostic']['returncode'],2)
        CONTROL_OBSERVATIONS.append({'control':'mandatory-nominal','refusal':str(caught.exception),
                                     'projection_and_core_not_reached':True})

    def test_original_formals_and_field_names_are_not_global_type_names(self):
        row=next(row for row in _rows() if row['name']=='head_mutable_view_reborrow_return_keeps_existing_origin')
        document=copy.deepcopy(row['document'])
        definition=document['modules'][2]['core']['types'][0]
        definition['fields'][0]['name']='f1'
        definition['fields'][1]['name']='chain'
        extra=document['modules'][1]['core']['functions'][-1]
        self.assertEqual(extra['name'],'extra')
        extra['params'][0]['name']='f1'
        extra['blocks'][0]['params'][0]['name']='f1'
        extra['blocks'][0]['term']['values']=['f1']
        extra['return_loans'][0]['param']='f1'
        _,_,tr,_,composite,_=self._parts(_wire(document))
        self._identities(tr)
        actual=json.loads(composite)
        self.assertEqual(actual,expected_composite(document))
        self.assertEqual([f['name'] for f in actual['types'][0]['fields']],['f1','chain'])
        self.assertEqual(actual['types'][0]['fields'][1]['type'],'chain')
        self.assertEqual(actual['functions'][-1]['name'],'f6')
        self.assertEqual(actual['functions'][-1]['params'][0]['name'],'f1')
        self.assertEqual(actual['functions'][-1]['return_loans'],[{'param':'f1','fields':[]}])
        CONTROL_OBSERVATIONS.append({'control':'occurrence-only-rewrite','field_names':['f1','chain'],
                                     'formal_origin':'f1','scope':'NATIVE_MATERIALIZER_ONLY'})

    def test_JSON_decoded_duplicates_in_origin_objects_are_refused(self):
        row=next(row for row in _rows() if row['name']=='head_mutable_view_reborrow_return_keeps_existing_origin')
        document=copy.deepcopy(row['document']);raw=_wire(document)
        expected=self.owners['native_facts'].capture(raw)
        variants=[json.dumps(document,indent=2).encode(),b'\r\n'+raw+b'\t',
                  raw.replace(b'"view"',b'"\\u0076iew"')]
        for variant in variants:
            self.assertEqual(self.owners['native_facts'].capture(variant),expected)
            self.assertEqual(json.loads(self._parts(variant)[4]),row['reference_composite'])
        marker=b'"param":"view"'
        self.assertIn(marker,raw)
        duplicates=[b'{"entry":"app",'+raw[1:],
                    raw.replace(marker,b'"param":"view","param":"view"',1),
                    raw.replace(marker,b'"param":"view","\\u0070aram":"view"',1)]
        for duplicate in duplicates:
            with patch.object(self.owners['native_types'],'run',side_effect=AssertionError('type owner reached duplicate JSON')):
                with self.assertRaises(pipeline.TypedJsonRejected) as caught:
                    self._link(duplicate)
                self.assertEqual(caught.exception.stage,'framing')
        CONTROL_OBSERVATIONS.append({'control':'decoded-duplicates','variants':3,'duplicate_refusals':3})

    def test_v6_magic_is_separate_and_old_v5_refusal_is_preserved(self):
        raw=_wire(three_modules());typed,_=self.owners['native_facts'].capture(raw)
        self.assertEqual(typed[:8],b'HIATYP06')
        for magic in (b'HIATYP02',b'HIATYP03',b'HIATYP04',b'HIATYP05',b'HIATYP07'):
            with self.assertRaisesRegex(policy.TypedWorkspaceRejected,'invalid normalized typed facts'):
                self.owners['native_types'].run(magic+typed[8:])
        old=old_returned.installed_returned_types(COMPONENT['returned_types'])
        with self.assertRaisesRegex(policy.TypedWorkspaceRejected,'invalid normalized typed facts'):
            old.run(typed)
        old_facts=old_returned.installed_typed_json_facts(COMPONENT['returned_framing'])
        with self.assertRaises(old_returned.TypedJsonRejected) as caught:
            old_facts.capture(raw)
        self.assertEqual(caught.exception.stage,'framing')
        old_document=three_modules();old_document['schema']='hepta.hia.core-workspace.v5'
        old_typed,_=old_facts.capture(_wire(old_document))
        self.assertEqual(old_typed[:8],b'HIATYP05')
        with self.assertRaisesRegex(policy.TypedWorkspaceRejected,'unresolved type reference'):
            old.run(old_typed)
        CONTROL_OBSERVATIONS.append({'control':'version-isolation','new_wrong_magic_refusals':5,
                                     'old_v5_type_and_framing_refused_v6':True,
                                     'old_v5_still_refuses_chain':True})

    def test_signature_occurrence_and_recursive_width_limits_are_both_retained(self):
        from tests.hia_typed_workspace_cases import function,parameter,record
        for kind,bound in (('params',16),('returns',6)):
            for width in (bound,bound+1):
                doc=three_modules();types=doc['modules'][2]['core']['types']
                types.append(record('Wide',[(f'v{i}','chain') for i in range(bound)]))
                selected='Wide'
                if width>bound:
                    types.append(record('TooWide',[('nested','Wide'),('extra','chain')]));selected='TooWide'
                helper=function('width_only',[parameter('value',selected)] if kind=='params' else [],
                                [selected] if kind=='returns' else [],[],[])
                doc['modules'][2]['core']['functions'].append(helper)
                wire,_=self.owners['native_facts'].capture(_wire(doc))
                if width==bound:
                    self.assertEqual(self.owners['native_types'].run(wire)[:8],b'HIATYR06')
                else:
                    size,scratch=_allocation(wire)
                    source=ctypes.create_string_buffer(wire,len(wire));output=ctypes.create_string_buffer(b'\xa5'*size,size)
                    state=ctypes.create_string_buffer(scratch)
                    code=int(self.owners['native_types']._entry(source,len(wire),output,size,state,scratch))
                    self.assertEqual(code,0xffffffec);self.assertEqual(output.raw,b'\xa5'*size)
                CONTROL_OBSERVATIONS.append({'control':'signature-width','position':kind,'width':width,
                                             'accepted':width==bound,'scope':'TYPE_POLICY_ONLY'})
        for kind,count in (('params',17),('returns',7)):
            doc=three_modules();helper=function('too_many',[],[],[],[])
            helper[kind]=([parameter('x'+str(i),'chain') for i in range(count)] if kind=='params'
                          else ['chain']*count)
            doc['modules'][2]['core']['functions'].append(helper)
            with self.assertRaises(pipeline.TypedJsonRejected) as caught:
                self.owners['native_facts'].capture(_wire(doc))
            self.assertEqual(caught.exception.stage,'framing')
            CONTROL_OBSERVATIONS.append({'control':'signature-occurrence','position':kind,'count':count,'refused':True})


def _method(row):
    def run(self):
        self._case(row)
    run.__name__='test_case_'+row['name']
    return run


for _row in _rows():
    setattr(ChainWorkspaceNativeTests,'test_case_'+_row['name'],_method(_row))


def main():
    global COMPONENT
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--component',type=Path,required=True);parser.add_argument('--result',type=Path,required=True)
    args=parser.parse_args()
    inherited=[k for k in os.environ if k.startswith(('HEPTA_HIA_','HIA_SAFE_CORE_ARTIFACT_'))]
    if inherited:raise ValueError('inherited HIA selections forbidden: '+','.join(sorted(inherited)))
    COMPONENT=json.loads(args.component.read_bytes())
    if sha256(Path(COMPONENT['nominal']).read_bytes()).hexdigest()!=COMPONENT['nominal_sha256']:
        raise ValueError('explicit complete nominal selection pin changed')
    suite=unittest.defaultTestLoader.loadTestsFromTestCase(ChainWorkspaceNativeTests)
    expected=34+CONTROL_COUNT
    if suite.countTestCases()!=expected:raise ValueError('incomplete chain-workspace inventory')
    with patch.dict(os.environ,{SELECTOR:COMPONENT['nominal'],PIN_SELECTOR:COMPONENT['nominal_sha256']}):
        result=unittest.TextTestRunner(verbosity=2).run(suite)
    control_counts={'reply-version':1,'reply-identities':1,'old-source-misuse':1,
                    'type-refusal-canaries':5,'mandatory-nominal':1,'occurrence-only-rewrite':1,
                    'decoded-duplicates':1,'version-isolation':1,'signature-width':4,'signature-occurrence':2}
    passed=(result.wasSuccessful() and result.testsRun==expected and not result.skipped
            and not result.expectedFailures and not result.unexpectedSuccesses
            and len(OBSERVATIONS)==34 and len({r['name'] for r in OBSERVATIONS})==34
            and all(r.get('completed_expected_boundary') is True for r in OBSERVATIONS)
            and sum('first_type_returncode' in r for r in OBSERVATIONS)==30
            and sum('function_returncode' in r for r in OBSERVATIONS)==25
            and sum(r.get('status')=='NATIVE_ADMITTED_UNPUBLISHED' for r in OBSERVATIONS)==7
            and len(CONTROL_OBSERVATIONS)==sum(control_counts.values())
            and {name:sum(r['control']==name for r in CONTROL_OBSERVATIONS) for name in control_counts}==control_counts)
    report={'schema':'hepta.hia.chain-workspace-native-development-tests.v1','passed':passed,
            'scope':'FINITE_DEVELOPMENT_COMPONENT_ONLY','expected_methods':expected,'tests_run':result.testsRun,
            'skipped':result.skipped,'failures':[(str(t),text) for t,text in result.failures],
            'errors':[(str(t),text) for t,text in result.errors],'expected_failures':result.expectedFailures,
            'unexpected_successes':[str(t) for t in result.unexpectedSuccesses],
            'cases':OBSERVATIONS,'controls':CONTROL_OBSERVATIONS,'vectors_sha256':VECTOR_SHA256,
            'native_json_case_count':34,'complete_chain_acceptances_expected':7,
            'nominal_exact_diagnostic_cases_expected':18,'old_319_are_tests_of_chain_owners':False,
            'fresh_cold_qualified':False,'single_native_executable_qualified':False,
            'production_activated':False,'whole_language_qualified':False}
    _write(args.result,_json(report))
    return 0 if passed else 1


if __name__=='__main__':
    raise SystemExit(main())
