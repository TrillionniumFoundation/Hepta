"""Independently review the exact source-author request and original successor protocol as data."""
from pathlib import Path
import ast,base64,copy,gzip,hashlib,json,time
import yaml

HERE=Path(__file__).resolve().parent
SOURCE=HERE.parent/'native-authoring-v1'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
    'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def read(n):return json.loads((SOURCE/n).read_bytes())
def tree_hash(rows):
    records=[]
    for row in rows:
        assert '/' not in row['path'] and row['type'] in ['blob','tree']
        name=row['path'].encode()
        mode='40000' if row['type']=='tree' else row['mode']
        assert mode in ['40000','100644','100755']
        records.append((name+(b'/' if row['type']=='tree' else b''),
             mode.encode()+b' '+name+b'\0'+bytes.fromhex(row['sha'])))
    b=b''.join(x[1] for x in sorted(records))
    return hashlib.sha1(b'tree '+str(len(b)).encode()+b'\0'+b).hexdigest()

def main():
    start=time.monotonic_ns();request=read('REQUEST.json')
    author=(SOURCE/'native_source_author.py').read_bytes()
    baseline=(SOURCE.parent/'baseline-native-author.py').read_bytes()
    assert pin(author)['git_blob']=='6188c68d56242fb6968346fa7b68e5ef9afb0fea'
    assert pin(baseline)['git_blob']=='d22b48e90a080203f30fc8c5f4d93c5d8dbbb6e4'
    edits=read('inverse-edits.json');assert len(edits)==33
    value=baseline.decode()
    for e in edits:
        assert value.count(e['before'])==e['count'];value=value.replace(e['before'],e['after'])
    assert value.encode()==author
    for e in reversed(edits):
        assert value.count(e['after'])==e['count'];value=value.replace(e['after'],e['before'])
    assert value.encode()==baseline
    old_ast=ast.parse(baseline);new_ast=ast.parse(author)
    old_functions={x.name:ast.get_source_segment(baseline.decode(),x) for x in old_ast.body if isinstance(x,ast.FunctionDef)}
    new_functions={x.name:ast.get_source_segment(author.decode(),x) for x in new_ast.body if isinstance(x,ast.FunctionDef)}
    assert old_functions.keys()==new_functions.keys()
    unchanged=[k for k in old_functions if old_functions[k]==new_functions[k]]
    assert set(unchanged)=={'pin','save','physical','unique_object','reject_constant','data_json','write_exact','leaves','complete_tree','comparison_bytes'}
    constants={}
    for n in new_ast.body:
        if isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name):
            try:constants[n.targets[0].id]=ast.literal_eval(n.value)
            except (ValueError,TypeError):pass
    carrier_raw=(SOURCE/'payload-carrier.json').read_bytes();carrier=json.loads(carrier_raw)
    compressed=base64.b64decode(carrier['base64'],validate=True)
    raw=gzip.decompress(compressed);payload=json.loads(raw)
    assert pin(carrier_raw)==constants['CARRIER_PIN']
    assert pin(compressed)==constants['COMPRESSED_PIN']==carrier['compressed']
    assert pin(raw)==constants['PAYLOAD_PIN']==carrier['payload']
    assert (SOURCE/'payload.json').read_bytes()==raw
    assert payload['base_commit']==constants['HEAD']==request['baseline']['head']
    assert payload['base_tree']==constants['TREE']==request['baseline']['tree']
    rows=payload['overlays']+[payload['expected_policy_comparison_only'],payload['expected_contract_comparison_only']]
    assert len(rows)==6
    assert {r['path'] for r in rows}==constants['OVERLAY_PATHS']|{constants['POLICY'],constants['CONTRACT']}
    assert len(payload['overlays'])==4
    for row in rows:
        assert pin(row['content'].encode())==row['candidate']
        if row['path'] in constants['OVERLAY_PATHS']:
            assert (SOURCE.parent/'candidate'/row['path']).read_bytes()==row['content'].encode()
            ast.parse(row['content'])
        else:assert row['write_to_source_permitted'] is False
    assert {r['path'] for r in rows if r['before'] is None}==constants['NEW_PATHS']
    assert set(payload['preserved_f26_paths']).isdisjoint(r['path'] for r in rows)
    assert payload['after_bytes']==payload['before_bytes']+sum(r['candidate']['bytes']-(r['before']['bytes'] if r['before'] else 0) for r in rows)==563933929
    assert payload['before_files']==8602 and payload['after_files']==8603
    trees=read('reference-trees.json')
    assert len(trees)==6
    for name,record in trees.items():
        assert not record['truncated'] and tree_hash(record['tree'])==record['sha']
    assert trees['root']['sha']==payload['base_tree']
    changed=copy.deepcopy(trees)
    for row in rows:
        parent,name=row['path'].rsplit('/',1)
        current=changed[parent]['tree'];match=[r for r in current if r['path']==name]
        assert bool(match)==(row['before'] is not None) and len(match)<=1
        if match:
            assert match[0]['sha']==row['before']['git_blob'] and match[0]['size']==row['before']['bytes']
            assert match[0]['mode']=='100644' and match[0]['type']=='blob'
            match[0].update(sha=row['candidate']['git_blob'],size=row['candidate']['bytes'])
        else:current.append({'path':name,'mode':'100644','type':'blob','sha':row['candidate']['git_blob'],'size':row['candidate']['bytes']})
    recomputed={}
    for name in ['docs','tools','tests','examples/hia_bootstrap','examples','root']:
        if name=='examples':
            row=next(x for x in changed[name]['tree'] if x['path']=='hia_bootstrap');assert row['sha']==trees['examples/hia_bootstrap']['sha'];row['sha']=recomputed['examples/hia_bootstrap']
        if name=='root':
            for child in ['docs','tools','tests','examples']:
                row=next(x for x in changed[name]['tree'] if x['path']==child);assert row['sha']==trees[child]['sha'];row['sha']=recomputed[child]
        recomputed[name]=tree_hash(changed[name]['tree'])
    assert recomputed['root']==payload['after_tree']==request['expected_author_output']['source_tree']=='93cca34fa8a0d309a9c3866f1e7e03968eedfdcf'
    calls=[n for n in ast.walk(new_ast) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='module']
    assert [(ast.literal_eval(n.args[0]),ast.literal_eval(n.args[3]) if len(n.args)==4 else 60) for n in calls]==[
      ('cold-fixed-write-source-controls',60),('native-preseed',180),('native-source-prepare',180)]
    owners=[n for n in ast.walk(new_ast) if isinstance(n,ast.Call) and isinstance(n.func,ast.Name) and n.func.id=='run_owned']
    assert len(owners)==1
    assert {k.arg:ast.unparse(k.value) for k in owners[0].keywords}['cleanup_seconds']=='3'
    assert request['author_process_start']==read('author-process-start.json')
    assert request['directory_process_start']==read('directories-process-start.json')
    remote=request['owned_task_root'];launch=request['author_process_start']
    assert remote=='/home/qian-qi/HeptaRuntimeTasks/hia-f26-cold-fixed-writes-a0c846c577cc-v1'
    assert launch['host']=='rog' and launch['cwd']==remote and launch['timeout_seconds']==1200
    assert launch['executable']=='/usr/bin/python3' and launch['args']==['-I','-B',remote+'/request/native_source_author.py','--source',remote+'/source','--output',remote+'/source-authoring-v1/evidence','--payload-carrier',remote+'/request/payload-carrier.json']
    assert len(request['create_only_transfers'])==2
    for transfer in request['create_only_transfers']:
        assert transfer['expected_version']=='absent' and transfer['remote_path']==remote+'/request/'+transfer['local_file']
        assert pin((SOURCE/transfer['local_file']).read_bytes())=={k:transfer[k] for k in ['bytes','sha256','git_blob']}
    workflow=(SOURCE/'reference-inputs/.github/workflows/hia-native-source-derivation.yml').read_bytes()
    protocol=request['later_qualification'];assert pin(workflow)==protocol['original_derivation_workflow']
    job=yaml.safe_load(workflow)['jobs']['derive-components']
    assert job['timeout-minutes']==20
    ordinal=[i for i,row in enumerate(job['steps']) if 'run' in row]
    assert [x['ordinal'] for x in protocol['all_original_steps']]==ordinal and len(ordinal)==14
    for row in protocol['all_original_steps']:
        old=job['steps'][row['ordinal']];b=(SOURCE/row['file']).read_bytes()
        assert b==old['run'].encode() and pin(b)==row['complete_original_script']
        assert row['original_env']==old.get('env',{}) and row['original_if']==old.get('if')
    assert protocol['bootstrap_input_count']==9 and protocol['frontend_input_count']==4 and protocol['delivery_input_count']==13
    assert protocol['each_full_cold']=={'phase_workers':2,'archive_workers':1,'phases':60,'nodes':479882,'work_seconds':180,'cleanup_seconds':3,'observer_seconds':756}
    assert protocol['paired_order']==['A-baseline-1','B-candidate-1','B-candidate-2','A-baseline-2']
    assert pin((SOURCE/'original-cold-step7.sh').read_bytes())==protocol['original_public_cold_step']
    assert protocol['original_public_cold_step']['sha256']=='7088d078d3f7c5e8f59dd16a343b89b2fc46e8135fdef60545d544eb844f7dce'
    assert protocol['native_delivery_and_pair_process_requests_require_actual_intermediate_pins']
    assert not protocol['drop_os_caches'] and not protocol['reuse_case_execution_results']
    report={'schema':'hepta.fixed-write.exact-author-root-review.v1','status':'SOURCE_AUTHOR_REQUEST_REVIEW_PASS',
      'request':pin((SOURCE/'REQUEST.json').read_bytes()),'author':pin(author),'baseline_author':pin(baseline),
      'complete_forward_and_inverse_edits':33,'unchanged_trust_data_functions':unchanged,
      'payload':pin(raw),'carrier':pin(carrier_raw),'six_original_trees_recomputed':True,'candidate_trees':recomputed,
      'source_changes':[{k:v for k,v in row.items() if k!='content'} for row in rows],
      'complete_original_workflow_scripts':14,'source_author_execution_granted_after_original_five_window_release':True,
      'later_delivery_and_paired_launch_pins_pending_actual_native_outputs':True,
      'native_or_original_tests_executed_by_reader':False,'candidate_adopted':False,
      'review_findings':[
       'Only one new helper and six exact product paths; the F26 static-Core digest repair and original semantic roots stay unchanged.',
       'Grouping reads only the fixed view length, preserves per-write value evaluation order and retains all original put calls on insufficient extents.',
       'Three codec controls have explicit historical-source wiring; five frame controls remain unchanged. No unchanged-eight-test claim is made.',
       'The contract remains comparison-only until the original native contract producer emits it. The changed current driver is derived and compared as a complete native image.',
       'Actual native encoding, projection, codegen and packer sizes must pass original limits; 2612 bytes of source headroom do not establish native image admission.',
       'Author TMPDIR is explicit development-only; full cold pairing retains the original default temp environment and complete 180+3/756 envelopes.',
       'Existing denied Worker43 or dynamic-write-alias experiments are outside this original source-authoring and cold qualification request.'
      ],'elapsed_ns':time.monotonic_ns()-start}
    (HERE/'root-review.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    print(json.dumps({'status':report['status'],'elapsed_ns':report['elapsed_ns'],'original_scripts':14,'source_paths':6}))

if __name__=='__main__':main()
