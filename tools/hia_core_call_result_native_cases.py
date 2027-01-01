"""Prepare the fixed call-result native experiment from complete source/VM records.

DRAFT: the observed source/VM fixture hash remains unset until all new groups are
terminal and reconciled. This entry must refuse before native build until then.
No missing status is derived from a host diagnostic or an incomplete old run.
"""
from pathlib import Path
from hashlib import sha256
import base64,gzip,json,struct,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
if __package__ in {None,''}:sys.path.insert(0,str(ROOT))
FROZEN_CASES_SHA256='f7c96086f89ac6792d95302d78c9b6a3f6512364806ff0c45e569b65665d4386'
OBSERVED_CASES_SHA256='0110b1337f26a2f7777caacc9165b43a5dd4e34415798c6ebb2098995143b4da'
HIA_SHA256='ec837bcb0d0c697638e0bd537228d7a6803cd810d2919e8609ded90901b2d177'
MUTATIONS=('nonce','echo','scope','version','input','reserved','wrong-reason-status',
 'unknown-reason','unprojected-with-fields','false-accepted','location','terminator-with-args',
 'operation','overlap-state','overlap-trailer','related-count','related-bytes','fn-span',
 'fn-length','short-state-buffer','short-arena-buffer','related-span','arena-magic','arena-identifier-bytes')
CALL_MUTATIONS=('empty-name-span','empty-name-length','empty-terminator','empty-related-count',
 'empty-related-size','empty-related-base','related-table-offset','related-table-size',
 'related-count-limit','related-span','related-length','related-empty','related-ascii',
 'old-value-empty-related','flow-instruction-kind','flow-related-size')
def tuple_bytes(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()
def diagnostic_tuple(diag):
    error=diag.exception()
    if error is None:exception=None
    elif diag.disposition in ('VALUE_DIAGNOSTIC','TERMINATOR_DIAGNOSTIC','CALL_DIAGNOSTIC'):
        exception={'type':type(error).__module__+'.'+type(error).__qualname__,
          'code':error.code,'message':str(error),'location':[list(x)for x in error.location.items()],
          'related_values':list(error.related_values)}
    else:
        from hepta.hia_core_call_result import UnprojectedCoreRefusal
        assert type(error)is UnprojectedCoreRefusal
        exception={'type':type(error).__module__+'.'+type(error).__qualname__,
                   'status':error.status,'message':str(error)}
    return {'status_u32':diag.status,'disposition':diag.disposition,'reason':diag.reason,
            'exception':exception,'message_parameters':[list(x)for x in diag.message_parameters]}
def frozen_matrix():
    raw=(ROOT/'tests/fixtures/hia_core_call_result_v1.json').read_bytes()
    assert sha256(raw).hexdigest()==FROZEN_CASES_SHA256
    value=json.loads(raw)
    assert value['schema']=='hepta.hia.core-call-result-fixtures.v1'
    assert value['source_base_commit']=='9a26894ff9da20a9da97e616205b28c9f58c65ad'
    assert len(value['rows'])==481 and value['original_87_rows_unchanged']is True
    return value
def fixture_group(label):
    rows=frozen_matrix()['rows']
    found=[i for i,row in enumerate(rows)if row['label']==label]
    assert len(found)==1
    return 'fixed-'+str(found[0]//32+1)
def protocol_plan():
    baselines=[(name,fixture_group(label),label)for name,label in (
      ('instruction','instruction-ordered-duplicate-related'),
      ('terminator','return-consumed'),('accepted','accepted-identity'),
      ('unprojected','unprojected-earlier-opcode-before-later-value'),
      ('call-empty','v9-invalid-callee'),('call-related','arity-ordered-related'),
      ('flow','branch-nonbool-u32'))]
    labels=['native-packet-'+name for name,_,_ in baselines]
    labels+=['original-mutation-'+name for name in MUTATIONS]
    labels+=['call-mutation-'+name for name in CALL_MUTATIONS]
    labels+=['accepted-with-reason','unprojected-with-reason','terminator-with-operation','terminator-with-related']
    labels+=['binding-'+name for name in ('tag','flags','length')]
    labels+=['short-state','short-arena','public-over-byte-direct','public-over-byte-selection',
             'raw-ABI-HIA-BYTE_LIMIT','wrong-manifest-hash']
    for name in ('source','image','manifest'):
        labels+=['real-during-call-drift-'+name,'custody-'+name+'-mapped-original-bytes']
    labels+=['ffi-'+name for name in ('entry-object','entry-address','restype','argtypes')]
    native=['native-packet-'+name for name,_,_ in baselines]
    native+=['short-state','short-arena','raw-ABI-HIA-BYTE_LIMIT']
    native+=['real-during-call-drift-'+name for name in ('source','image','manifest')]
    assert len(labels)==len(set(labels))==70 and len(native)==13
    return {'baselines':[list(x)for x in baselines],'observation_labels':labels,
      'native_entry_labels':native,'original_mutation_names':list(MUTATIONS),
      'call_mutation_names':list(CALL_MUTATIONS)}
def protocol_mutations(state,arena,status):
    from hepta import hia_core_call_result as result
    frame=len(state)-result.TRAILER_BYTES
    words=struct.unpack_from('<32Q',state,frame)
    def word(index,value):
        out=bytearray(state);struct.pack_into('<Q',out,frame+index*8,value);return bytes(out)
    values=[('nonce',word(0,words[0]^1),arena,status),('echo',word(9,words[9]^1),arena,status),
      ('scope',word(4,3),arena,status),('version',word(3,2),arena,status),
      ('input',word(7,words[7]+1),arena,status),('reserved',word(22,1),arena,status),
      ('wrong-reason-status',word(6,3),arena,status),('unknown-reason',word(6,99),arena,status),
      ('unprojected-with-fields',word(8,2),arena,status),('false-accepted',word(5,0),arena,0),
      ('location',word(11,0),arena,status),('terminator-with-args',word(11,2),arena,status),
      ('operation',word(18,result.MAX_NODES),arena,status),('overlap-state',word(19,0),arena,status),
      ('overlap-trailer',word(19,frame),arena,status),('related-count',word(20,result.MAX_NODES+1),arena,status),
      ('related-bytes',word(21,words[21]+8),arena,status),('fn-span',word(12,0),arena,status),
      ('fn-length',word(13,129),arena,status),('short-state-buffer',state[:-1],arena,status),
      ('short-arena-buffer',state,arena[:-1],status)]
    bad=bytearray(state);struct.pack_into('<Q',bad,words[19],0)
    values.append(('related-span',bytes(bad),arena,status))
    bad=bytearray(arena);struct.pack_into('<Q',bad,0,0)
    values.append(('arena-magic',state,bytes(bad),status))
    bad=bytearray(arena);bad[words[12]]=255
    values.append(('arena-identifier-bytes',state,bytes(bad),status))
    assert tuple(row[0] for row in values)==MUTATIONS
    return values

def call_protocol_mutations(observations):
    from hepta import hia_core_call_result as result
    def word(state,index,value):
        out=bytearray(state)
        struct.pack_into('<Q',out,len(state)-result.TRAILER_BYTES+index*8,value)
        return bytes(out)
    r,s,a,b=observations['call-empty']
    w=struct.unpack_from('<32Q',s,len(s)-result.TRAILER_BYTES)
    assert w[6]==10 and w[20]==0
    values=[
      ('empty-name-span',word(s,16,w[12]),a,r,b),
      ('empty-name-length',word(s,17,1),a,r,b),
      ('empty-terminator',word(s,11,2),a,r,b),
      ('empty-related-count',word(s,20,1),a,r,b),
      ('empty-related-size',word(s,21,16),a,r,b),
      ('empty-related-base',word(s,19,0),a,r,b)]
    r,s,a,b=observations['call-related']
    w=struct.unpack_from('<32Q',s,len(s)-result.TRAILER_BYTES)
    assert w[6]==12 and w[20]==5
    values.extend([
      ('related-table-offset',word(s,19,w[19]+16),a,r,b),
      ('related-table-size',word(s,21,w[21]-16),a,r,b),
      ('related-count-limit',word(s,20,result.MAX_NODES+1),a,r,b)])
    for name,offset,value in [('related-span',0,0),('related-length',8,129),('related-empty',8,0)]:
        bad=bytearray(s);struct.pack_into('<Q',bad,w[19]+offset,value)
        values.append((name,bytes(bad),a,r,b))
    start,_=struct.unpack_from('<QQ',s,w[19])
    bad=bytearray(a);bad[start]=255
    values.append(('related-ascii',s,bytes(bad),r,b))
    r,s,a,b=observations['instruction']
    values.append(('old-value-empty-related',word(word(s,20,0),21,0),a,r,b))
    r,s,a,b=observations['flow']
    values.extend([('flow-instruction-kind',word(s,11,1),a,r,b),
                   ('flow-related-size',word(s,21,16),a,r,b)])
    assert tuple(v[0]for v in values)==CALL_MUTATIONS
    return values

def build_groups():
    if OBSERVED_CASES_SHA256 is None:
        raise ValueError('complete new call source/VM observed fixture has not been frozen')
    frozen=frozen_matrix()
    raw=(ROOT/'tests/fixtures/hia_core_call_result_native_v1.json').read_bytes()
    assert sha256(raw).hexdigest()==OBSERVED_CASES_SHA256
    observed=json.loads(raw)
    assert observed['schema']=='hepta.hia.core-call-result-native-reference.v1'
    assert observed['status']=='COMPLETE_NEW_CALL_SOURCE_VM_RECONCILED'
    assert observed['source_fixture_sha256']==FROZEN_CASES_SHA256
    assert observed['hia_sha256']==HIA_SHA256
    assert observed['source_base_commit']=='9a26894ff9da20a9da97e616205b28c9f58c65ad'
    assert observed['totals']=={'matrix_inputs':481,'retained_inputs':87,'new_inputs':394,
       'source_tests':12,'groups':17,'private_vm_calls':489,'observations':540,'native_executions':0}
    assert len(observed['rows'])==481
    from hepta import hia_core_call_result as component
    from hepta.hia_core_admission_native import ERROR_CODES
    from hepta.hia_program import verify_program,HIAProgramRejected
    groups={}
    for index,(row,actual_vm)in enumerate(zip(frozen['rows'],observed['rows'],strict=True)):
        payload=base64.b64decode(row['input_base64'],validate=True)
        assert len(payload)==row['input_bytes'] and sha256(payload).hexdigest()==row['input_sha256']
        assert(actual_vm['label'],actual_vm['input_sha256'])==(row['label'],row['input_sha256'])
        try:verify_program(payload);ref=None
        except HIAProgramRejected as e:
            ref=[type(e).__name__,e.code,str(e),
                 None if e.location is None else[list(x)for x in e.location.items()],list(e.related_values)]
        assert ref==row['reference_tuple']
        expected=actual_vm['expected']
        status=expected['status_u32'];reason=row['expected_reason'];params=[]
        assert type(status)is int and(status==0 or status in ERROR_CODES)
        if reason==0:
            assert ref is None and expected=={'status_u32':0,'disposition':'CORE_STATUS_ACCEPTED',
                         'reason':None,'exception':None,'message_parameters':[]}
        elif reason is None:
            assert ref is not None and status!=0
            assert expected=={'status_u32':status,'disposition':'UNPROJECTED_CORE_REFUSAL','reason':None,
              'exception':{'type':'hepta.hia_core_call_result.UnprojectedCoreRefusal','status':status,
              'message':'Core refusal is outside the selected diagnostic scope: '+hex(status)},
              'message_parameters':[]}
        else:
            assert ref is not None and status==component.REASON_STATUS[reason]
            if reason in(1,2):
                loc=dict(ref[3])
                prefix=ref[1]+': '+loc['function']+'/'+loc['block']+': undefined/nonlocal value '
                assert ref[2].startswith(prefix)
                params=[['function',loc['function']],['block',loc['block']],['name',ref[2][len(prefix):]]]
            elif reason==3:
                prefix=ref[1]+': use of consumed resource '
                assert ref[2].startswith(prefix);params=[['name',ref[2][len(prefix):]]]
            disposition='VALUE_DIAGNOSTIC'if reason<=3 else('TERMINATOR_DIAGNOSTIC'if reason<=9 else'CALL_DIAGNOSTIC')
            assert expected=={'status_u32':status,'disposition':disposition,
              'reason':component.REASONS[reason],'exception':{'type':'hepta.hia_program.'+ref[0],
                'code':ref[1],'message':ref[2],'location':ref[3],'related_values':ref[4]},
              'message_parameters':params}
        expected_raw=tuple_bytes(expected)
        group='fixed-'+str(index//32+1)
        groups.setdefault(group,[]).append({'label':row['label'],'input_bytes':len(payload),
          'input_sha256':row['input_sha256'],'input_base64':row['input_base64'],
          'expected':expected,'expected_bytes':len(expected_raw),'expected_sha256':sha256(expected_raw).hexdigest()})
    assert list(groups)==['fixed-'+str(i)for i in range(1,17)]
    assert[len(rows)for rows in groups.values()]==[32]*15+[1]
    return groups

def main():
    from tools.qualify_hia_core_call_result import (
        fixture_context, digest, save_record, source_snapshot,
        EXPECTED_FIXTURES, EXPECTED_GROUPS, PROTOCOL_OBSERVATIONS, PROTOCOL_NATIVE_CALLS)
    context = fixture_context()
    base = context['base']
    before = source_snapshot(context['expected_commit'])
    groups = build_groups()
    assert len(groups) == EXPECTED_GROUPS - 1
    assert sum(len(rows) for rows in groups.values()) == EXPECTED_FIXTURES
    inventory = []
    for group, rows in groups.items():
        target = base / 'fixtures' / ('group-' + group + '.jsonl.gz')
        target.parent.mkdir(parents=True, exist_ok=True)
        with target.open('xb') as raw_out:
            with gzip.GzipFile(filename='', mode='wb', fileobj=raw_out, mtime=0) as stream:
                for row in rows:
                    stream.write(json.dumps(row, sort_keys=True, separators=(',', ':'),
                                            ensure_ascii=False).encode('utf-8') + b'\n')
        raw = target.read_bytes()
        inventory.append({
            'group': group, 'path': str(target.relative_to(base)),
            'cases': len(rows), 'bytes': len(raw), 'sha256': digest(raw),
            'members': [{k: row[k] for k in ('label', 'input_bytes', 'input_sha256',
                                           'expected_bytes', 'expected_sha256')} for row in rows]})
    after = source_snapshot(context['expected_commit'])
    assert before == after
    save_record(context, 'fixture-preparation.json', {
        'status': 'FIXTURES_ONLY_NO_NATIVE', 'source_before': before, 'source_after': after,
        'groups': inventory})
    plan = {
        'status': 'FIXED_BEFORE_NATIVE_EXECUTION', 'base_commit': before['base_commit'],
        'native_build_route': ['original build_seed', 'original compile_stage B1 seed-shared',
                              'original compile_stage B2 flat', 'B1 equals B2 bytes',
                              'original compile_stage core-call-result'],
        'compiler_limits': {
            'wall_seconds': 20, 'cpu_seconds': 10, 'address_bytes': 256 << 20,
            'stack_bytes': 8 << 20, 'file_bytes': 16 << 20, 'descriptors': 32,
            'input_output_workspace_bytes_each': 1 << 20},
        'seed_linker_limits': {'identity_wall_seconds': 10, 'link_wall_seconds': 60,
                               'existing_cleanup_seconds': 3},
        'diagnostic_groups': [{k: row[k] for k in ('group', 'path', 'cases', 'bytes', 'sha256')}
                              for row in inventory],
        'diagnostic_calls_per_fixture': 2, 'additional_group': 'protocol-and-custody',
        'protocol_observations': PROTOCOL_OBSERVATIONS,
        'protocol_native_calls': PROTOCOL_NATIVE_CALLS,
        'protocol_plan': protocol_plan(),
        'diagnostic_supervision': {
            'wall_seconds_per_group': 20, 'existing_run_bounded_cleanup_seconds': 3,
            'cpu_seconds': 10, 'address_bytes': 256 << 20, 'stack_bytes': 8 << 20,
            'file_bytes': 16 << 20, 'descriptors': 32,
            'stdout_stderr_bytes_each': 1 << 20,
            'distinction': 'Finite group guards reuse original run_bounded. No independent per-call FFI or MCP owner is claimed.'},
        'tuple_retention': {
            'encoding': 'complete canonical UTF-8 JSON, location as ordered key/value pairs',
            'one_complete_actual_tuple_per_file': True,
            'expected_tuple_complete_in_frozen_fixture': True,
            'parent_independently_compares_full_tuple_with_frozen_fixture': True,
            'single_file_limit_increased': False, 'diagnostic_truncation': False},
        'policy': {
            'no_timeout_retries': True, 'no_budget_increase': True,
            'no_default_selector_changes': True, 'no_execute_or_adopt': True,
            'nonce_is_same_call_tag_not_transferable_proof': True,
            'native_times_are_not_performance_comparisons': True},
        'scope': {
            'component': 'three value, six flow and six call-interface refusals within retained Core flow',
            'full_decode_and_Core_input_equivalence': False, 'all_Core_diagnostics': False, 'unprojected_refusals_are_not_language_diagnostics': True,
            'host_large_integer_materialization': 'Separate _decode boundary; retained raw Core decoder remains integer-only.',
            'wheel_qualification_inherited': False,
            'public_over_byte_guard': 'ValueError before entry; raw-ABI BYTE_LIMIT is separate'},
        'total_fixtures': sum(len(rows) for rows in groups.values()),
        'total_native_calls': 2 * EXPECTED_FIXTURES + PROTOCOL_NATIVE_CALLS,
    }
    save_record(context, 'plan.json', plan)
    print(json.dumps(plan, sort_keys=True))

if __name__ == '__main__':
    main()
