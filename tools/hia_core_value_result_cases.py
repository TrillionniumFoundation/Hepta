"""Freeze the original 32 source/VM inputs before any native build.

Only preparation calls the independent Python oracle. Native children consume
frozen control JSON and never parse or classify submitted program JSON.
"""
from pathlib import Path
from hashlib import sha256
import base64,gzip,json,struct,sys
sys.dont_write_bytecode=True
ROOT=Path(__file__).resolve().parents[1]
if __package__ in {None,''}:sys.path.insert(0,str(ROOT))
FROZEN_CASES_SHA256='dec06e960ac1ab960569d84686eb026e988c7131cf62b5c391a4e5fba024a1ef'
MUTATIONS=('nonce','echo','scope','version','input','reserved','wrong-reason-status',
 'unknown-reason','unprojected-with-fields','false-accepted','location','terminator-with-args',
 'operation','overlap-state','overlap-trailer','related-count','related-bytes','fn-span',
 'fn-length','short-state-buffer','short-arena-buffer','related-span','arena-magic','arena-identifier-bytes')

def tuple_bytes(value):
    return json.dumps(value,sort_keys=True,separators=(',',':'),ensure_ascii=False).encode()

def diagnostic_tuple(diag):
    error=diag.exception()
    if error is None:exception=None
    elif diag.disposition=='VALUE_DIAGNOSTIC':
        exception={'type':type(error).__module__+'.'+type(error).__qualname__,
          'code':error.code,'message':str(error),'location':[list(x) for x in error.location.items()],
          'related_values':list(error.related_values)}
    else:
        from hepta.hia_core_value_result import UnprojectedCoreRefusal
        assert type(error) is UnprojectedCoreRefusal
        exception={'type':type(error).__module__+'.'+type(error).__qualname__,
                   'status':error.status,'message':str(error)}
    return {'status_u32':diag.status,'disposition':diag.disposition,'reason':diag.reason,
            'exception':exception,'message_parameters':[list(x) for x in diag.message_parameters]}

def protocol_plan():
    baselines=(('instruction','fixed-1','instruction-ordered-duplicate-related'),
      ('terminator','fixed-1','return-consumed'),('accepted','fixed-1','accepted-identity'),
      ('unprojected','fixed-2','unprojected-earlier-opcode-before-later-value'))
    labels=['native-packet-'+name for name,_,_ in baselines]
    labels+=['original-mutation-'+name for name in MUTATIONS]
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
    assert len(labels)==len(set(labels))==51 and len(native)==10
    return {'baselines':[list(x) for x in baselines],'observation_labels':labels,
            'native_entry_labels':native,'original_mutation_names':list(MUTATIONS)}

def protocol_mutations(state,arena,status):
    from hepta import hia_core_value_result as result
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

def build_groups():
    from tests.test_hia_core_value_result import reference
    path=ROOT/'tests/fixtures/hia_core_value_result_v1.json'
    raw=path.read_bytes()
    assert sha256(raw).hexdigest()==FROZEN_CASES_SHA256
    frozen=json.loads(raw)
    assert frozen['schema']=='hepta.hia.core-value-result-frozen-source-vm-cases.v1'
    assert frozen['source_base_commit']=='7fb3fdd15bf2be1ec02fd1c1851a3bbfeb505894'
    assert len(frozen['rows'])==32
    groups={}
    for index,row in enumerate(frozen['rows']):
        payload=base64.b64decode(row['input_base64'],validate=True)
        assert sha256(payload).hexdigest()==row['input_sha256']
        ref=row['reference_tuple']
        assert json.loads(tuple_bytes(reference(payload)))==ref
        status=row['original_hia_status'];reason=row['expected_reason'];params=[]
        if reason==0:
            assert ref is None and status==0
            disposition='CORE_STATUS_ACCEPTED';reason_name=None;exception=None
        elif reason is None:
            assert ref is not None and status!=0
            disposition='UNPROJECTED_CORE_REFUSAL';reason_name=None
            exception={'type':'hepta.hia_core_value_result.UnprojectedCoreRefusal',
              'status':status,'message':'Core refusal has no value-resolution diagnostic: '+hex(status)}
        else:
            assert ref is not None
            disposition='VALUE_DIAGNOSTIC'
            reason_name={1:'VALUE_UNDEFINED',2:'VALUE_NONLOCAL',3:'VALUE_CONSUMED'}[reason]
            exception={'type':'hepta.hia_program.'+ref[0],'code':ref[1],'message':ref[2],
                       'location':ref[3],'related_values':ref[4]}
            if reason in (1,2):
                location=dict(ref[3])
                prefix=ref[1]+': '+location['function']+'/'+location['block']+': undefined/nonlocal value '
                assert ref[2].startswith(prefix)
                name=ref[2][len(prefix):]
                params=[['function',location['function']],['block',location['block']],['name',name]]
                assert status==0xfffffff5
            else:
                prefix=ref[1]+': use of consumed resource '
                assert ref[2].startswith(prefix) and status==0xffffffef
                params=[['name',ref[2][len(prefix):]]]
        expected={'status_u32':status,'disposition':disposition,'reason':reason_name,
                  'exception':exception,'message_parameters':params}
        expected_raw=tuple_bytes(expected)
        group='fixed-'+str(index//16+1)
        groups.setdefault(group,[]).append({'label':row['label'],'input_bytes':len(payload),
          'input_sha256':row['input_sha256'],'input_base64':row['input_base64'],
          'expected':expected,'expected_bytes':len(expected_raw),'expected_sha256':sha256(expected_raw).hexdigest()})
    assert list(groups)==['fixed-1','fixed-2'] and all(len(rows)==16 for rows in groups.values())
    return groups


def main():
    from tools.qualify_hia_core_value_result import (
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
                              'original compile_stage core-value-result'],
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
            'component': 'three value-resolution refusal branches within retained whole Core flow',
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
