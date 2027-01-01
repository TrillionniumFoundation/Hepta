"""New call-result full tuples and same-call protocol controls.

The retained 87 inputs are consumed by the new call image only. This is not a
replay of either incomplete old flow owner or its prior/candidate 177-call plan.
"""
from __future__ import annotations
import hashlib
import ast,base64,json,struct,unittest
from dataclasses import replace
from functools import lru_cache
from hashlib import sha256
from pathlib import Path
from unittest.mock import patch
from hepta import hia_core_call_result as result
from tools.hia_core_call_result_native_cases import diagnostic_tuple
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'examples/hia_bootstrap/core_call_result.hepta'
ROWS=json.loads((ROOT/'tests/fixtures/hia_core_call_result_v1.json').read_bytes())['rows']
CALLS={'candidate':0};OBSERVATIONS=[];PACKETS={};VM_OBSERVER=None
ACTIVE_ROW_INDICES=tuple(range(len(ROWS)))
@lru_cache(maxsize=1)
def checked():
    from hepta.hia_agent_assembly import assemble_program
    return assemble_program(SOURCE.read_bytes())
def vm(raw,state_delta=0,arena_delta=0):
    from hepta.hia_program_runtime import _Machine,_Owner,_View
    machine=_Machine(checked(),3000000,256<<20,None,256)
    sizes=result.scratch_sizes(len(raw))
    state,arena=bytearray(sizes[0]+state_delta),bytearray(sizes[1]+arena_delta)
    challenge=sha256(b'core-call-source-vm-v1\0'+raw).digest()[:16]
    binding=result.InvocationBinding(len(raw),sha256(raw).hexdigest(),0,
      challenge,sha256(SOURCE.read_bytes()).hexdigest(),None,'core-vm')
    if len(state)>=result.TRAILER_BYTES:
        state[-result.TRAILER_BYTES:-result.TRAILER_BYTES+16]=binding.challenge
    source=bytearray(raw);owners=[_Owner(-1,source),_Owner(-2,state),_Owner(-3,arena)]
    views=[_View(owners[0],False),_View(owners[1],True),_View(owners[2],True)]
    returned=None
    try:
        with(patch('json.loads',side_effect=AssertionError('input host parser')),
             patch('hepta.hia_program.verify_program',side_effect=AssertionError('input host verifier')),
             patch('hepta.hia_program._decode',side_effect=AssertionError('input host decoder')),
             patch('hepta.hia_program._verify_function',side_effect=AssertionError('input host body')),
             patch('hepta.hia_program._BlockCheck.finish',side_effect=AssertionError('input host finish')),
             patch('hepta.hia_program._BlockCheck.transfer',side_effect=AssertionError('input host transfer')),
             patch('hepta.hia_program._BlockCheck.value',side_effect=AssertionError('input host value'))):
            CALLS['candidate']+=1
            returned=machine.invoke(machine.functions['f0'],views)[0]
    finally:
        if VM_OBSERVER is not None:
            VM_OBSERVER('candidate',raw,bytes(source),bytes(state),bytes(arena),binding,returned,machine.steps)
    assert source==raw
    return returned,bytes(state),bytes(arena),binding,machine.steps
def tuple_of(error):
    if error is None:return None
    return [type(error).__name__,error.code,str(error),
      None if error.location is None else list(map(list,error.location.items())),list(error.related_values)]
class CoreCallResultSourceTests(unittest.TestCase):
    def test_01_original_algorithms_and_compiler_caps(self):
        from tools import generate_hia_core_call_result as author
        from hepta.hia_agent_assembly import render_assembly,assemble_program
        # source_program itself strips each added recording statement and
        # requires full equality to the exact original callee/call AST.
        text=author.source_program();self.assertIn('def call_instruction(',text)
        doc=author.document();fs=doc['functions'];bs=[b for f in fs for b in f['blocks']]
        self.assertEqual((len(fs),len(bs),sum(len(b['ops'])+1 for b in bs)),(82,1482,7653))
        self.assertLessEqual(len(fs),128);self.assertLessEqual(len(bs),1536)
        self.assertLessEqual(sum(len(b['ops'])+1 for b in bs),8192)
        self.assertLessEqual(max(len(f['blocks'])for f in fs),256)
        self.assertLessEqual(max(len(f['params'])for f in fs),16)
        self.assertLessEqual(max(len(b['params'])for b in bs),16)
        raw=render_assembly(doc).encode();self.assertEqual(raw,SOURCE.read_bytes())
        self.assertEqual(json.loads(assemble_program(raw).canonical_bytes),doc)
        self.assertEqual(result.source_path(),SOURCE)
    def test_02_frozen_matrix_and_retained_87(self):
        from tools import hia_core_call_result_cases as cases
        fixture=ROOT/'tests/fixtures/hia_core_call_result_v1.json'
        self.assertEqual(sha256(fixture.read_bytes()).hexdigest(),
                         'f7c96086f89ac6792d95302d78c9b6a3f6512364806ff0c45e569b65665d4386')
        old=ROOT/'tests/fixtures/hia_core_flow_result_v1.json'
        self.assertEqual(sha256(old.read_bytes()).hexdigest(),
                         'b9cb346dbc5d6534d92593a06f10a1eb586e7a0ab3152d1c6bee498f7629a960')
        self.assertEqual(ROWS[:87],json.loads(old.read_bytes())['rows'])
        self.assertEqual(len(ROWS),481)
        self.assertEqual(len({r['label']for r in ROWS}),481)
        additions=list(cases.additions());self.assertEqual(len(additions),394)
        for row,item in zip(ROWS[87:],additions):
            self.assertEqual(row['label'],item['label'])
            self.assertEqual(base64.b64decode(row['input_base64'],validate=True),item['wire'])
            for key,value in item.items():
                if key!='wire':self.assertEqual(row[key],value,(row['label'],key))
        self.assertEqual(result.CALL_MESSAGES,cases.CALL_MESSAGES)
        self.assertEqual(set(result.REASONS),set(range(1,16)))
    def test_03_complete_reference_tuples_and_call_precedence(self):
        from hepta.hia_program import verify_program,HIAProgramRejected
        for row in ROWS:
            raw=base64.b64decode(row['input_base64'],validate=True)
            self.assertEqual(len(raw),row['input_bytes'])
            self.assertEqual(sha256(raw).hexdigest(),row['input_sha256'])
            try:verify_program(raw);error=None
            except HIAProgramRejected as caught:error=caught
            self.assertEqual(tuple_of(error),row['reference_tuple'],row['label'])
    def test_04_fixed_input_domain(self):
        from collections import Counter
        counts=Counter(row['category']for row in ROWS[87:])
        self.assertEqual(counts,{'complete-16x16-permission-relation':256,'schema':63,
            'identifier-domain':15,'arity':6,'complete-related-values':4,'owner-identity':4,
            'exclusive-alias':7,'first-error':32,'location':3,'wire-domain':4})
        self.assertEqual(sum(r['expected_reason']==0 for r in ROWS),39)
        self.assertEqual(sum(r['expected_reason'] is None for r in ROWS),34)
        self.assertEqual(sum(r['expected_reason'] not in (None,0) for r in ROWS),408)

class CurrentCoreCallLayoutSourceTests(unittest.TestCase):
    def test_current_retained_diagnostic_constants_expand_before_host_authoring(self):
        from hepta import hia_core_diagnostic_protocol as protocol
        from tools import generate_hia_core_call_result as author
        from tools import generate_hia_core_admission as core
        from tools import generate_hia_core_value_result as value
        self.assertEqual((protocol.TABLE_CAPACITY, protocol.TRAILER_BYTES), (8192, 160))
        # Raw policy composition does not add a second document instrumentation pass.
        with patch.object(core, 'document', side_effect=AssertionError('unexpected document instrumentation')):
            text = author.source_program()
        tree = ast.parse(text)
        names = {node.id for node in ast.walk(tree) if isinstance(node, ast.Name)}
        self.assertTrue({'RETAINED_TABLE_BYTES', 'RETAINED_TRAILER_BYTES'}.isdisjoint(names))
        functions = {node.name: node for node in tree.body}
        self.assertFalse(any(name.startswith('diagnostic_') for name in functions))
        wrapper = functions['core_call_result']
        assignments = {node.targets[0].id: node.value for node in wrapper.body
                       if isinstance(node, ast.Assign) and len(node.targets) == 1
                       and isinstance(node.targets[0], ast.Name)}
        expected = ast.parse('8192 + bound * 8 + 160', mode='eval').body
        self.assertEqual(ast.dump(assignments['diagnostic_state']), ast.dump(expected))
        expected = ast.parse('128 + slots * 24 + 4096 * 40 + diagnostic_state + bound * 136 + 320', mode='eval').body
        self.assertEqual(ast.dump(assignments['required_state']), ast.dump(expected))
        self.assertIn('RETAINED_TABLE_BYTES + bound * 8 + RETAINED_TRAILER_BYTES', value.WRAPPER)

    def test_consumer_allocation_tracks_current_owner_and_keeps_none_guard(self):
        from hepta import hia_core_admission_native as original
        from tools import hia_core_call_result_native_cases as cases
        from tools import generate_hia_core_flow_result as flow
        self.assertEqual(cases.OBSERVED_CASES_SHA256,
                         '0110b1337f26a2f7777caacc9165b43a5dd4e34415798c6ebb2098995143b4da')
        observed_raw = (ROOT / 'tests/fixtures/hia_core_call_result_native_v1.json').read_bytes()
        self.assertEqual(hashlib.sha256(observed_raw).hexdigest(), cases.OBSERVED_CASES_SHA256)
        observed = json.loads(observed_raw)
        self.assertEqual(observed['status'], 'COMPLETE_NEW_CALL_SOURCE_VM_RECONCILED')
        self.assertEqual(observed['source_fixture_sha256'], cases.FROZEN_CASES_SHA256)
        self.assertEqual(observed['hia_sha256'], cases.HIA_SHA256)
        self.assertEqual(observed['observed_source_commit'],
                         'd909240bcae8c48cf9a120fa4421d87324841913')
        self.assertEqual(observed['totals'], {
            'matrix_inputs': 481, 'retained_inputs': 87, 'new_inputs': 394,
            'source_tests': 12, 'groups': 17, 'private_vm_calls': 489,
            'observations': 540, 'native_executions': 0})
        self.assertEqual(len(observed['rows']), 481)
        self.assertEqual(result.TRAILER_BYTES, 320)
        for size in (0, 1, 128, 4096):
            with self.subTest(input_bytes=size):
                state, arena = original.scratch_sizes(size)
                bound = min(result.MAX_NODES, (size + 1) // 2 + 1)
                self.assertEqual(result.scratch_sizes(size), (state + bound * 16 + 320, arena))
        # These authors recheck refusal inventories while constructing source only.
        self.assertIn('def finish_return(', flow.source_program())


class CoreCallResultSourceVMTests(unittest.TestCase):
    def test_10_all_original_statuses_and_full_tuples(self):
        from hepta.hia_program import HIAProgramRejected
        for index in ACTIVE_ROW_INDICES:
            row=ROWS[index]
            with self.subTest(label=row['label']):
                raw=base64.b64decode(row['input_base64'],validate=True)
                self.assertEqual(sha256(raw).hexdigest(),row['input_sha256'])
                actual,state,arena,binding,steps=vm(raw)
                diagnostic=result.decode_result(state,arena,actual,binding)
                OBSERVATIONS.append({'label':row['label'],'input_sha256':row['input_sha256'],
                 'status':actual,'reason':diagnostic.reason,
                 'disposition':diagnostic.disposition,'steps':steps,
                 'complete_diagnostic':diagnostic_tuple(diagnostic)})
                if 'original_hia_status'in row:self.assertEqual(actual,row['original_hia_status'])
                want=row['expected_reason']
                if want==0:
                    self.assertTrue(diagnostic.core_status_accepted);self.assertIsNone(diagnostic.exception())
                elif want is None:
                    self.assertFalse(diagnostic.core_status_accepted)
                    self.assertEqual(diagnostic.disposition,'UNPROJECTED_CORE_REFUSAL')
                    self.assertIsInstance(diagnostic.exception(),result.UnprojectedCoreRefusal)
                    self.assertNotIsInstance(diagnostic.exception(),HIAProgramRejected)
                    self.assertEqual((diagnostic.code,diagnostic.message,diagnostic.location,diagnostic.related_values),(None,None,None,()))
                else:
                    self.assertEqual(diagnostic.reason,result.REASONS[want])
                    self.assertEqual(tuple_of(diagnostic.exception()),row['reference_tuple'])
                    if 4<=want<=9:
                        self.assertEqual(diagnostic.disposition,'TERMINATOR_DIAGNOSTIC')
                        self.assertEqual(diagnostic.related_values,());self.assertEqual(diagnostic.message_parameters,())
                    if want>=10:
                        self.assertEqual(diagnostic.disposition,'CALL_DIAGNOSTIC')
                        self.assertEqual(diagnostic.message_parameters,())
            if len(OBSERVATIONS)%10==0:print('completed new call observations',len(OBSERVATIONS),flush=True)

    def test_20_actual_producer_frames_reject_protocol_changes(self):
        labels=('v9-invalid-callee','arity-ordered-related','duplicate-owner-buffer',
                'branch-nonbool-u32','instruction-ordered-duplicate-related','accepted-identity')
        packets={}
        for label in labels:
            row=next(row for row in ROWS if row['label']==label)
            raw=base64.b64decode(row['input_base64'],validate=True)
            status,state,arena,binding,steps=vm(raw)
            diagnostic=result.decode_result(state,arena,status,binding)
            self.assertEqual(tuple_of(diagnostic.exception()),row['reference_tuple'])
            packets[label]=(raw,status,state,arena,binding)
            OBSERVATIONS.append({'label':'protocol-baseline-'+label,'status':status,'steps':steps,
              'complete_diagnostic':diagnostic_tuple(diagnostic)})
        raw,status,state,arena,binding=packets[labels[0]]
        frame=len(state)-result.TRAILER_BYTES;words=struct.unpack_from('<32Q',state,frame)
        self.assertEqual(words[20],0)
        def changed(s,index,value):
            out=bytearray(s);struct.pack_into('<Q',out,len(s)-result.TRAILER_BYTES+8*index,value)
            return bytes(out)
        def word(i,value):return changed(state,i,value)
        variants=[
          ('nonce',word(0,words[0]^1),arena,status,binding),
          ('echo',word(9,words[9]^1),arena,status,binding),
          ('magic',word(2,0),arena,status,binding),
          ('version',word(3,2),arena,status,binding),
          ('old-flow-scope',word(4,6),arena,status,binding),
          ('input',word(7,len(raw)+1),arena,status,binding),
          ('reserved',word(22,1),arena,status,binding),
          ('unknown-reason',word(6,999),arena,status,binding),
          ('wrong-reason-status',word(6,13),arena,status,binding),
          ('unprojected-fields',word(8,2),arena,status,binding),
          ('invent-terminator',word(11,2),arena,status,binding),
          ('invent-name-span',word(16,words[12]),arena,status,binding),
          ('invent-name-length',word(17,1),arena,status,binding),
          ('invent-operation',word(18,result.NONE),arena,status,binding),
          ('invent-related-base',word(19,0),arena,status,binding),
          ('invent-related-count',word(20,1),arena,status,binding),
          ('invent-related-size',word(21,16),arena,status,binding),
          ('fn-span',word(12,0),arena,status,binding),
          ('fn-length',word(13,129),arena,status,binding),
          ('fn-empty',word(13,0),arena,status,binding),
          ('block-span',word(14,len(arena)),arena,status,binding),
          ('block-length',word(15,129),arena,status,binding),
          ('short-state',state[:-1],arena,status,binding),
          ('short-arena',state,arena[:-1],status,binding),
          ('wrong-return',state,arena,0,binding),
          ('ABI-return',state,arena,result.ABI,binding),
          ('binding-flags',state,arena,status,replace(binding,flags=1)),
          ('binding-input',state,arena,status,replace(binding,input_bytes=len(raw)+1)),
          ('binding-challenge',state,arena,status,replace(binding,challenge=b'0'*16))]
        bad=bytearray(arena);struct.pack_into('<Q',bad,0,0)
        variants.append(('arena-magic',state,bytes(bad),status,binding))
        bad=bytearray(arena);bad[words[12]]=255
        variants.append(('arena-identifier',state,bytes(bad),status,binding))
        raw2,status2,s2,a2,b2=packets[labels[1]]
        w2=struct.unpack_from('<32Q',s2,len(s2)-result.TRAILER_BYTES)
        self.assertEqual(w2[20],5)
        variants.extend([
          ('related-table-offset',changed(s2,19,w2[19]+16),a2,status2,b2),
          ('related-table-size',changed(s2,21,w2[21]-16),a2,status2,b2),
          ('related-count-limit',changed(s2,20,result.MAX_NODES+1),a2,status2,b2)])
        for label,off,value in [('related-span',0,0),('related-length',8,129),('related-empty',8,0)]:
            bad=bytearray(s2);struct.pack_into('<Q',bad,w2[19]+off,value)
            variants.append((label,bytes(bad),a2,status2,b2))
        span=struct.unpack_from('<QQ',s2,w2[19])
        bad=bytearray(a2);bad[span[0]]=255
        variants.append(('related-ascii',s2,bytes(bad),status2,b2))
        for label,index,value in [
            ('arena-base',2,struct.unpack_from('<Q',a2,16)[0]+1),
            ('arena-used',3,struct.unpack_from('<Q',a2,24)[0]+1),
            ('arena-end',4,len(a2)+1),('arena-input',5,len(raw2)+1),
            ('arena-version',6,2),('arena-reserved',7,1),('arena-nodes',1,0)]:
            bad=bytearray(a2);struct.pack_into('<Q',bad,index*8,value)
            variants.append((label,s2,bytes(bad),status2,b2))
        _,sv,v,a,b=packets[labels[4]]
        v=changed(changed(v,20,0),21,0)
        variants.append(('old-value-empty-related',v,a,sv,b))
        _,sv,v,a,b=packets[labels[3]]
        variants.append(('flow-instruction-kind',changed(v,11,1),a,sv,b))
        variants.append(('flow-related-size',changed(v,21,16),a,sv,b))
        _,sv,v,a,b=packets[labels[5]]
        variants.append(('accepted-invent-reason',changed(v,6,10),a,sv,b))
        _,sv,v,a,b=packets[labels[2]]
        w=struct.unpack_from('<32Q',v,len(v)-result.TRAILER_BYTES)
        variants.append(('owner-invent-message',changed(v,16,w[12]),a,sv,b))
        variants.append(('owner-old-value-reason',changed(v,6,3),a,sv,b))
        self.assertEqual(len(variants),51)
        self.assertEqual(len({v[0]for v in variants}),51)
        for label,s,a,returned,b in variants:
            with self.subTest(mutation=label):
                with self.assertRaises(result.ResultProtocolError)as caught:
                    result.decode_result(s,a,returned,b)
                OBSERVATIONS.append({'label':'protocol-refusal-'+label,'rejected':True,
                  'error_type':type(caught.exception).__name__,'error':str(caught.exception)})
        for raw,returned,s,a,b in packets.values():
            result.decode_result(s,a,returned,b)
    def test_30_original_short_scratch_refusals(self):
        raw=base64.b64decode(ROWS[0]['input_base64'],validate=True)
        for state_delta,arena_delta in [(-1,0),(0,-1)]:
            returned,*_=vm(raw,state_delta=state_delta,arena_delta=arena_delta)
            self.assertEqual(returned,result.ABI)
            OBSERVATIONS.append({'label':'short-scratch','state_delta':state_delta,
                                 'arena_delta':arena_delta,'status':returned})
