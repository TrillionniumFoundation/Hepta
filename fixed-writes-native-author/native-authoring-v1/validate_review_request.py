"""Validate complete request data and original scripts without executing products."""
import ast
import base64
import gzip
import hashlib
import json
from pathlib import Path
import time
import yaml

ROOT=Path(__file__).resolve().parent


def pin(raw):
    return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}


def main():
    start=time.monotonic_ns()
    request=json.loads((ROOT/'REQUEST.json').read_bytes())
    assert request['status']=='PREPARED_NOT_LAUNCHED'
    assert request['native_executed_by_this_request_yet'] is False
    assert request['frozen_source_head_or_root_branch_moved'] is False
    remote=request['owned_task_root']
    original=(ROOT.parent/'baseline-native-author.py').read_text()
    author=(ROOT/'native_source_author.py').read_text()
    assert pin(author.encode())['git_blob']=='6188c68d56242fb6968346fa7b68e5ef9afb0fea'
    edits=json.loads((ROOT/'inverse-edits.json').read_bytes())
    inverse=author
    assert len(edits)==33
    for row in reversed(edits):
        assert inverse.count(row['after'])==row['count']
        inverse=inverse.replace(row['after'],row['before'])
    assert inverse==original
    parsed=ast.parse(author)
    constants={}
    for node in parsed.body:
        if isinstance(node,ast.Assign) and len(node.targets)==1 and isinstance(node.targets[0],ast.Name):
            try: constants[node.targets[0].id]=ast.literal_eval(node.value)
            except (ValueError,TypeError): pass
    data=(ROOT/'payload-carrier.json').read_bytes()
    assert pin(data)==constants['CARRIER_PIN']
    carrier=json.loads(data)
    compressed=base64.b64decode(carrier['base64'],validate=True)
    assert pin(compressed)==constants['COMPRESSED_PIN']==carrier['compressed']
    payload_raw=gzip.decompress(compressed)
    assert pin(payload_raw)==constants['PAYLOAD_PIN']==carrier['payload']
    payload=json.loads(payload_raw)
    assert payload['base_commit']==request['baseline']['head']==constants['HEAD']
    assert payload['base_tree']==request['baseline']['tree']==constants['TREE']
    assert len(payload['overlays'])==4
    assert {r['path'] for r in payload['overlays']}==constants['OVERLAY_PATHS']
    assert {r['path'] for r in payload['overlays'] if r['before'] is None}==constants['NEW_PATHS']
    for row in payload['overlays']:
        assert pin(row['content'].encode())==row['candidate']
        assert (ROOT.parent/'candidate'/row['path']).read_bytes()==row['content'].encode()
        ast.parse(row['content'])
    for key in ('expected_contract_comparison_only','expected_policy_comparison_only'):
        row=payload[key]
        assert row['write_to_source_permitted'] is False
        assert row['path'] not in constants['OVERLAY_PATHS']
        assert pin(row['content'].encode())==row['candidate']
    assert payload['expected_contract_comparison_only']['candidate']==constants['EXPECTED_CONTRACT_PIN']
    assert payload['after_tree']==request['expected_author_output']['source_tree']
    assert payload['after_files']==8603 and payload['after_bytes']==563933929
    calls=[]
    for node in ast.walk(parsed):
        if isinstance(node,ast.Call) and isinstance(node.func,ast.Name) and node.func.id=='module':
            label=ast.literal_eval(node.args[0])
            seconds=ast.literal_eval(node.args[3]) if len(node.args)==4 else 60
            calls.append((label,seconds))
    assert calls==[('cold-fixed-write-source-controls',60),('native-preseed',180),('native-source-prepare',180)]
    owners=[n for n in ast.walk(parsed) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='run_owned']
    assert len(owners)==1
    kw={n.arg:ast.unparse(n.value) for n in owners[0].keywords}
    assert kw['qualification_seconds']=='seconds' and kw['cleanup_seconds']=='3'
    for name,key in [('directories-process-start.json','directory_process_start'),('author-process-start.json','author_process_start')]:
        assert json.loads((ROOT/name).read_bytes())==request[key]
        launch=request[key]
        assert launch['host']=='rog' and launch['executable']=='/usr/bin/python3'
        assert launch['args'][:2]==['-I','-B']
        assert not {'cpu_quota_percent','memory_max_bytes','nice','env'} & launch.keys()
    launch=request['author_process_start']
    assert launch['timeout_seconds']==1200 and launch['cwd']==remote
    assert launch['args']==['-I','-B',remote+'/request/native_source_author.py',
                            '--source',remote+'/source','--output',remote+'/source-authoring-v1/evidence',
                            '--payload-carrier',remote+'/request/payload-carrier.json']
    for row in request['create_only_transfers']:
        assert row['expected_version']=='absent'
        assert pin((ROOT/row['local_file']).read_bytes())=={k:row[k] for k in ('bytes','sha256','git_blob')}
        assert row['remote_path']==remote+'/request/'+row['local_file']
    workflow=(ROOT/'reference-inputs/.github/workflows/hia-native-source-derivation.yml').read_bytes()
    protocol=request['later_qualification']
    assert pin(workflow)==protocol['original_derivation_workflow']
    job=yaml.safe_load(workflow)['jobs']['derive-components']
    assert job['timeout-minutes']==protocol['original_job_minutes']==20
    for row in protocol['all_original_steps']:
        actual=job['steps'][row['ordinal']]
        raw=(ROOT/row['file']).read_bytes()
        assert raw==actual['run'].encode()
        assert pin(raw)==row['complete_original_script']
        assert row['original_env']==actual.get('env',{})
        assert row['original_if']==actual.get('if')
    assert protocol['delivery_input_count']==13
    assert protocol['bootstrap_input_count']==9 and protocol['frontend_input_count']==4
    assert protocol['original_seven_stage_budget']=={'work_seconds':180,'cleanup_seconds':3,'observer_seconds':360}
    assert protocol['each_full_cold']=={'phases':60,'nodes':479882,'phase_workers':2,'archive_workers':1,
                                      'work_seconds':180,'cleanup_seconds':3,'observer_seconds':756}
    assert protocol['paired_order']==['A-baseline-1','B-candidate-1','B-candidate-2','A-baseline-2']
    assert pin((ROOT/'original-cold-step7.sh').read_bytes())==protocol['original_public_cold_step']
    assert protocol['original_public_cold_step']['sha256']=='7088d078d3f7c5e8f59dd16a343b89b2fc46e8135fdef60545d544eb844f7dce'
    assert protocol['reuse_case_execution_results'] is False
    assert protocol['native_delivery_and_pair_process_requests_require_actual_intermediate_pins'] is True
    report={'schema':'hepta.fixed-write.native-request-pure-data-preflight.v1','passed':True,
            'elapsed_ns':time.monotonic_ns()-start,'request':pin((ROOT/'REQUEST.json').read_bytes()),
            'reader':pin(Path(__file__).read_bytes()),'author':pin(author.encode()),
            'payload':pin(payload_raw),'carrier':pin(data),'full_inverse_edits':33,
            'source_overlay_count':4,'original_derivation_scripts':len(protocol['all_original_steps']),
            'source_author_native_execution':False,'native_delivery_executed':False,
            'paired_cold_executed':False,'no_remote_tool_called':True,
            'later_exact_launch_requests_wait_for_actual_intermediate_source_and_delivery_pins':True}
    raw=(json.dumps(report,indent=2,sort_keys=True)+'\n').encode()
    (ROOT/'request-preflight.json').write_bytes(raw)
    print(json.dumps({'passed':True,'elapsed_ns':report['elapsed_ns'],'report':pin(raw)},sort_keys=True))


if __name__=='__main__':
    main()
