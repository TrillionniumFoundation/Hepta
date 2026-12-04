"""Pure-data readback of the completed original five commands and native owners."""
import ast
import base64
import hashlib
import importlib.util
import json
from pathlib import Path
import time

ROOT = Path(__file__).resolve().parent
LIVE = ROOT / 'live'
ACTUAL = LIVE / 'five-terminal-files'
ACTUAL.mkdir(exist_ok=True)
HEAD = '3e09c2e943706e049a8bfdc65a85aaa705ce9e6b'
TREE = 'a1e9a0546f6a5a4c5932a4d1535f991f50087266'
JOB = '1a241764f8c-e37d-9f05'
REMOTE = '/home/qian-qi/HeptaRuntimeTasks/hia-f26-core-package-a0c846c577cc-v1/original-five-steps-v1'

def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def response(path):
    value = json.loads(path.read_bytes())
    assert not value.get('isError') and len(value['content']) == 1
    return json.loads(value['content'][0]['text'])

def materialize_small(path):
    data = response(path)
    assert data['truncated'] is False and data['atomic_snapshot'] is False
    result = {}
    for row in data['files']:
        raw = row['text'].encode()
        assert row['eof'] is True and len(raw)==row['size'] and pin(raw)['sha256']==row['sha256']
        name = Path(row['path']).name
        assert row['path']==REMOTE+'/'+name and name not in result
        target=ACTUAL/name
        if target.exists(): assert target.read_bytes()==raw
        else: target.write_bytes(raw)
        result[name] = {'raw': raw, 'version': row['version'], **pin(raw)}
    return result

started=time.monotonic_ns()
files=materialize_small(LIVE/'five-terminal-small-files.json')
scripts=materialize_small(LIVE/'five-terminal-scripts.json')
assert len(files)==12 and len(scripts)==5
driver=(ROOT/'run_original_five.py').read_bytes()
assert pin(driver)['git_blob']=='3970fa203bac4059d36332f4923355300cd7c254'
tree=ast.parse(driver)
spec=next(ast.literal_eval(node.value) for node in tree.body if isinstance(node,ast.Assign)
          and any(isinstance(target,ast.Name) and target.id=='SPEC' for target in node.targets))
for row in spec['rows']:
    data=scripts[f"step-{row['ci_step']}.sh"]
    assert data['raw']==row['script'].encode() and data['sha256']==row['script_sha256']
report=json.loads(files['result.json']['raw'])
request=json.loads(files['request.json']['raw'])
assert report['source_head']==request['source_head']==HEAD and report['source_tree']==request['source_tree']==TREE
assert report['complete'] is True and report['all_five_frozen_commands_passed'] is False
assert report['all_8602_source_files_unchanged'] is True and report['source_head_unchanged'] is True
assert report['source_git_clean'] is True and report['cold_and_index_unchanged'] is True
assert request['original_cold_qualification_seconds']==180 and request['original_cold_cleanup_seconds']==3
assert request['diagnostic_outer_seconds']==3600
assert [row['ci_step'] for row in report['steps']]==[7,8,9,10,11]
assert [row['returncode'] for row in report['steps']]==[0,0,0,0,1]
for row in report['steps']:
    assert row['source_head_unchanged'] is True and row['source_git_clean'] is True
    for stream in ('stdout','stderr'):
        name=f"step-{row['ci_step']}.{stream}"
        expected=row[stream]
        assert expected['path']==REMOTE+'/'+name
        assert expected['bytes']==files[name]['bytes'] and expected['sha256']==files[name]['sha256']
status=response(LIVE/'original-five-status-5.json')
assert status['job_id']==JOB and status['exit_code']==1 and status['state']=='failed'
assert status['timed_out'] is False and status['output_complete'] is True and status['output_durable'] is True
for stream in ('stdout','stderr'):
    output=b''
    for number in (1,2,4):
        d=response(LIVE/f'original-five-read-{number}.json')
        assert d['job_id']==JOB
        item=d[stream];raw=bytes.fromhex(item['bytes_hex'])
        assert item['offset']==len(output) and item['next_offset']==len(output)+len(raw)
        assert raw==item['text'].encode() and item['eof'] is True
        output+=raw
    expected_size=3664 if stream=='stdout' else 0
    assert len(output)==expected_size and status['log_bytes'][stream]=={'seen':expected_size,'stored':expected_size}
    assert status['log_synced'][stream] is True and status['log_truncated'][stream] is False
    (ACTUAL/f'launcher.{stream}').write_bytes(output)
assert b"ModuleNotFoundError: No module named 'jsonschema'" in files['step-11.stderr']['raw']
for expected in (b'56 installed native Core edit and impact comparisons passed',
                 b'19 installed native object build comparisons passed',
                 b'10 installed native input refusal comparisons passed'):
    assert expected in files['step-11.stdout']['raw']
cold_raw=(LIVE/'hia-cold.json').read_bytes()
assert pin(cold_raw)['sha256']=='7092436df09e489c4d5b88d81c6db4a5bb5c49b571c3c2dcf9d1bb8627542ce5'
cold=json.loads(cold_raw)
contract_raw=(ROOT/'frozen-native-contract.json').read_bytes()
assert pin(contract_raw)=={'bytes':371448,'sha256':'2cbec1387f96e1db9a2abd24445c48498426c9cbba35714a43cb9ae8a49ac940','git_blob':'28a90515d3208c31697be71b426c9fb04d2935e6'}
contract=json.loads(contract_raw)
expected_sources={**contract['source_identity']['files'],'docs/HIA_SELFHOST_CORE_SUPPORT.json':pin(contract_raw)['sha256']}
assert cold['source_manifest']==expected_sources and len(expected_sources)==1897
catalog={row['id']:row for row in contract['native_cold_qualification']['phase_plan_catalog']}
assert len(catalog)==len(cold['phases'])==60 and len({row['id'] for row in cold['phases']})==60
for row in cold['phases']:
    assert all(row[k]==v for k,v in catalog[row['id']].items())
    assert row['returncode']==0 and row['sealed'] is True and row['cleanup_complete'] is True
    assert row['nodes_retained']==row['node_count']
assert sum(row['node_count'] for row in cold['phases'])==479882
assert set(cold['checks'])==set(contract['native_cold_qualification']['checks']) and all(v is True for v in cold['checks'].values())
assert (cold['qualification_wall_limit_seconds'],cold['cleanup_wall_limit_seconds'])==(180,3)
official=(ROOT/'official-owner-source.py').read_bytes()
assert pin(official)['git_blob']=='37283df71cac4ed842bd8545f56c7ee159452094'
assert pin(official)['sha256']=='15cc60850ab6514f7123c0e3fda7fe762ca46415a0da3f026d0b8f1b00152954'
current_api=json.loads((ROOT/'official-owner-current-api.json').read_bytes())
assert current_api['structuredContent']['content'].encode()==official
reader_spec=importlib.util.spec_from_file_location('owner_data_reader',ROOT/'read_original_owner_versioned.py')
owner_reader=importlib.util.module_from_spec(reader_spec)
reader_spec.loader.exec_module(owner_reader)
owners=[]
for domain in ('toolchain','cold'):
    r=response(LIVE/f'owner-{domain}-read.json')
    raw=base64.b64decode(r['data_base64'],validate=True)
    assert r['offset']==0 and r['next_offset']==r['size']==len(raw)==464 and r['eof'] is True
    assert pin(raw)['sha256']==r['chunk_sha256']
    target=ACTUAL/f'{domain}.process-owner.receipt';target.write_bytes(raw)
    record=owner_reader.decode(target,{**pin(raw),'complete_version_read_verified':True,'version':r['version']})
    assert record['original_request_success'] is True and record['leader_returncode_signed']==0
    owners.append({'domain':domain,**record})
assert owners[1]['request_wall_ns']==cold['nested_wall_elapsed_ns']
assert owners[1]['cleanup_wall_ns']==cold['cleanup_wall_elapsed_ns']
result={'schema':'hepta.f26-original-five-independent-terminal-readback.v1','head':HEAD,'tree':TREE,'job':JOB,
        'terminal_status':status,'original_result':report,'original_request':request,
        'files':{name:{k:v for k,v in row.items() if k!='raw'} for name,row in {**files,**scripts}.items()},
        'all_five_original_scripts_exact':True,'all_ten_original_streams_complete':True,
        'cold_report':pin(cold_raw),'cold_source_manifest_exact':True,'phases':60,'nodes':479882,
        'all_14_original_cold_checks_true':True,'native_owner_receipts':owners,
        'first_failure':'Original hosted Agent query observer cannot import explicitly required jsonschema from the fresh private venv.',
        'product_failure_inferred_from_missing_dependency':False,'all_five_passed':False,
        'remaining_commands_after_failed_Core_edit_observer_reached':False,
        'all_original_CI_passed':False,'all_default_runtime_installation_qualified':False,
        'elapsed_ns':time.monotonic_ns()-started}
(LIVE/'five-independent-terminal-readback.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps({'result':pin((LIVE/'five-independent-terminal-readback.json').read_bytes()),'elapsed_ns':result['elapsed_ns'],
                  'steps':[{'step':r['ci_step'],'returncode':r['returncode'],'elapsed_ns':r['elapsed_ns']} for r in report['steps']],
                  'owners':[{'domain':r['domain'],'request_ns':r['request_wall_ns'],'cleanup_ns':r['cleanup_wall_ns']} for r in owners]}))
