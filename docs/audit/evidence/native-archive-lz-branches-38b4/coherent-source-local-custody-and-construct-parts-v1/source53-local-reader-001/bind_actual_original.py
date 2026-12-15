"""Bind actual original source53 files to local data reader; execute no reader/product."""
import ast
import hashlib
import json
from pathlib import Path
import zipfile
HERE=Path(__file__).resolve().parent
BASE=HERE.parent
DATA=BASE/'after-prepare-source53-original-001'
def pin(b):
    return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),
            'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
metadata=json.loads((DATA/'METADATA_RAW_TEXTS.json').read_bytes())
for key,raw in metadata.items():
    suffix='.txt' if key=='ORIGINAL_JOB_LOG' else '.json'
    target=DATA/(key+suffix)
    assert not target.exists()
    target.write_bytes(raw.encode())
run=json.loads(metadata['RUN_API']); jobs=json.loads(metadata['JOBS_API']); arts=json.loads(metadata['ARTIFACTS_API'])
assert run['id']==49661615011 and run['status']=='completed' and run['conclusion']=='success'
job=[j for j in jobs['jobs'] if j['id']==152961452148]
assert len(job)==1 and job[0]['run_id']==run['id'] and job[0]['status']=='completed' and job[0]['conclusion']=='success'
assert len(arts['artifacts'])==1
artifact=arts['artifacts'][0]
archive=(DATA/'ORIGINAL_ARTIFACT.zip').read_bytes(); ap=pin(archive)
assert artifact['id']==16937184202 and artifact['size_in_bytes']==ap['bytes']==2075460
assert artifact['digest']=='sha256:'+ap['sha256'] and ap['git_blob']=='5c87d76dad13dcae3e3779b3914c0160ce96eb8d'
with zipfile.ZipFile(DATA/'ORIGINAL_ARTIFACT.zip') as z:
    result_raw=z.read('RESULT.json'); stderr=z.read('stderr.bin')
result=json.loads(result_raw)
assert result==json.loads(metadata['ORIGINAL_LOG_RECORD'])
old=json.loads((BASE/'source53-original-data-unbound-001/INPUTS_UNBOUND.json').read_bytes())
inputs=dict(old)
inputs['original']={'run_id':49661615011,'run_attempt':1,'job_id':152961452148,
 'runner_head':'00ea87114e836b159855179b23bbec88c25e6f24','runner_tree':'efb5d31d03b96510bbad45f60dbfcafb3fb11e29',
 'runner_branch':'audit/hia-after-prepare-source53-actions-38b4-v1','conclusion':'success','job_conclusion':'success'}
inputs['artifact']={'id':artifact['id'],'name':artifact['name'],**ap}
inputs['source']={'head':'27cf72205df9af0c740f13c1f54acc078ee2b0df',
 'tree':'21d6514982d9a055a45e321b7de81a98d41835b2','files':11344,'bytes':722051693}
runner=BASE/'after-prepare-source53-bind-001/bound'
inputs['runner_files']={'.github/workflows/hia-current1913-source.yml':pin((runner/'hia-current1913-source.yml').read_bytes()),
 'observe_current1913.py':pin((runner/'observe_current1913.py').read_bytes())}
contract=(BASE.parent/'normal61-original-review-001/original/generated/docs/HIA_SELFHOST_CORE_SUPPORT.json').read_bytes()
inputs['contract']=pin(contract)
inputs['pending']=[]
inputs['stderr']={k:pin(stderr)[k] for k in ('bytes','sha256')}
inputs['original_terminal']={'passed':result['passed'],**{k:result['test'][k] for k in
 ('returncode','timeout','group_terminal','echild','waitpid','tests','skipped')}}
inputs['metadata']={k:pin((DATA/(v+'_API.json')).read_bytes()) for k,v in
 (('run','RUN'),('jobs','JOBS'),('artifacts','ARTIFACTS'))}
inputs['baseline']=dict(inputs['baseline'],source53_binding_review_git_blob='abe5e45154e6e4da4ea19e09e1bd05bea1dd578f',
 fixed_source53_data_functions_git_blob='ee723b80bf097a067942f1c242a394e113a8cbf9',
 local_data_reader_unbound_git_blob='3258d88bdc2c5daada953b54c8aa1d5194a14ae2')
for k in ('schema','repository','protocol','authority','owner','bounds'):
    assert inputs[k]==old[k]
ir=(json.dumps(inputs,indent=2,sort_keys=True)+'\n').encode()
unbound=(HERE/'read_source53_local_unbound.py').read_bytes()
assert pin(unbound)['git_blob']=='3258d88bdc2c5daada953b54c8aa1d5194a14ae2'
before=unbound.decode(); needle='INPUTS_PIN = None'; replacement='INPUTS_PIN = '+repr(pin(ir))
assert before.count(needle)==1
after=before.replace(needle,replacement)
assert after.replace(replacement,needle)==before
fn=lambda s:[(n.name,ast.get_source_segment(s,n)) for n in ast.parse(s).body if isinstance(n,ast.FunctionDef)]
assert fn(before)==fn(after) and len(fn(before))==17
out=HERE/'bound'; assert not out.exists(); out.mkdir(mode=0o700)
(out/'INPUTS.json').write_bytes(ir)
(out/'read_source53_local.py').write_text(after)
report={'schema':'hepta.source53-local-actual-original-binding.v1','status':'BOUND_NOT_EXECUTED',
 'original':inputs['original'],'source':inputs['source'],'actual_artifact':inputs['artifact'],
 'actual_terminal':inputs['original_terminal'],'inputs_pin':pin(ir),'local_reader_pin':pin(after.encode()),
 'only_inputs_pin_assignment_changed':True,'all_17_function_bytes_unchanged':True,
 'original_16_data_functions_retained':True,'original_result_file_and_compact_log_json_content_equal':True,
 'original_result_raw_pin':pin(result_raw),'original_compact_log_pin':pin(metadata['ORIGINAL_LOG_RECORD'].encode()),
 'raw_file_and_log_bytes_equal':result_raw==metadata['ORIGINAL_LOG_RECORD'].encode(),
 'source_gate_reexecuted':False,'reader_executed':False,'native_qualification_granted':False}
(out/'BINDING_REVIEW.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps({'inputs':pin(ir),'reader':pin(after.encode()),'review':pin((out/'BINDING_REVIEW.json').read_bytes()),
 'actual_original_terminal':inputs['original_terminal']},sort_keys=True))
