import ast
import copy
import hashlib
import json
from pathlib import Path
ROOT=Path('/tmp/hia-root-recovered-a79e-r23')
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def read(name):return json.loads((ROOT/name).read_bytes())
p=read('ai-system-tool-candidate.json'); controls=read('ai-system-tool-controls.json'); observations=read('ai-system-tool-observations.json');trees=read('ai611-base-trees.json')
assert p['base_carrier']=='611eb765c70c7e6c24535d8e421766d4cde78d86'
assert pin((ROOT/'ai-system-tool-candidate.json').read_bytes())['git_blob']=='4f2badefa9bb8770e5263848ced2e8590e401a49'
assert pin((ROOT/'ai-system-tool-controls.json').read_bytes())['git_blob']=='72997106d7c5bd61cdc03c098501e96f1ab6a9f8'
assert pin((ROOT/'ai-system-tool-observations.json').read_bytes())['git_blob']=='de8adf75920cc32bba1b040b6bfc69b73d6f650f'
changes={x['path']:x for x in p['changes']}; current={name:x['before']['utf8'].encode() for name,x in changes.items()}; originals=current.copy()
for name,x in changes.items():
 for role in ('before','after'):assert pin(x[role]['utf8'].encode())=={k:x[role][k] for k in ('bytes','sha256','git_blob')}
for span in p['spans']:
 name=span['path'];raw=current[name];assert hashlib.sha256(raw).hexdigest()==span['before_sha256']
 off=span['offset'];old=span['old_utf8'].encode();new=span['new_utf8'].encode();assert raw[off:off+len(old)]==old
 raw=raw[:off]+new+raw[off+len(old):];assert hashlib.sha256(raw).hexdigest()==span['after_sha256'];current[name]=raw
assert all(current[name]==x['after']['utf8'].encode() for name,x in changes.items())
inverse=current.copy()
for span in reversed(p['spans']):
 name=span['path'];raw=inverse[name];off=span['offset'];old=span['old_utf8'].encode();new=span['new_utf8'].encode();assert raw[off:off+len(new)]==new;inverse[name]=raw[:off]+old+raw[off+len(new):]
assert inverse==originals and len(p['spans'])==41
def functions(raw):
 result={}
 for node in ast.parse(raw).body:
  if isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)):result[node.name]=ast.dump(node,include_attributes=False)
  elif isinstance(node,ast.ClassDef):
   for member in node.body:
    if isinstance(member,(ast.FunctionDef,ast.AsyncFunctionDef)):result[node.name+'.'+member.name]=ast.dump(member,include_attributes=False)
 return result
relations=[]
for expected in controls['function_relations']:
 name=expected['path'];a,b=functions(originals[name]),functions(current[name]);compile(current[name],name,'exec')
 actual={'path':name,'unchanged':[k for k in a if k in b and a[k]==b[k]],'changed':[k for k in a if k in b and a[k]!=b[k]],'added':[k for k in b if k not in a],'removed':[k for k in a if k not in b]}
 assert actual==expected;relations.append({k:(len(v) if k=='unchanged' else v) for k,v in actual.items()})
assert set(p['fixed_system_files'])=={'/usr/bin/git','/usr/lib/x86_64-linux-gnu/libcrypto.so.3'}
actual_files={}
for row in observations['records']:
 assert row['arguments']['host']=='ai395' and row['complete_response']['isError'] is False
 blocks=row['complete_response']['content'];assert len(blocks)==1 and blocks[0]['type']=='text';v=json.loads(blocks[0]['text'])
 path=row['arguments']['path'];assert v['path']==path
 meta=v['metadata'];actual={'bytes':v['size'],'sha256':v['sha256'],'mode':v['mode'],'uid':meta['uid'],'gid':meta['gid'],'nlink':meta['link_count']}
 assert actual==p['fixed_system_files'][path] and meta['mode']==v['mode']
 assert meta['uid']==meta['gid']==0 and meta['link_count']==2 and v['mode'] in (420,493)
 assert len(v['version'].split(':'))==5;actual_files[path]={**actual,'observed_version':v['version']}
assert set(actual_files)==set(p['fixed_system_files'])
record_bytes={}
for row in controls['records']:
 b=row['utf8'].encode();assert pin(b)=={k:row[k] for k in ('bytes','sha256','git_blob')};record_bytes[row['path']]=b
report=json.loads(record_bytes['actual-metadata-r1/REPORT.json'])
assert report['status']=='PASS_METADATA_ONLY' and report['returncode']==0 and report['closure']==[] and not report['timed_out']
assert report['ECHILD'] and report['process_group_absent'] and report['owner_seconds']==180 and report['cleanup_seconds']==3 and report['whole_seconds']==240
assert report['project_executions']==0 and report['actual_root_system_admission'] is False and report['synthetic_system_identity_fixtures'] is True
stderr=record_bytes['actual-metadata-r1/stderr'].decode();assert 'Ran 12 tests in ' in stderr and stderr.endswith('\nOK\n') and 'skipped=' not in stderr
assert stderr.count(' ... ok\n')==12
before_manifest=json.loads(changes['ci/hia_current_installation_public/MANIFEST.json']['before']['utf8']);after_manifest=json.loads(current['ci/hia_current_installation_public/MANIFEST.json'])
for key in ('core','runtime','transport_branch','core_plan_sha256','ssh_plan_sha256','runtime_api_profile'):assert before_manifest[key]==after_manifest[key]
assert after_manifest['transport_parent']==p['base_carrier']
assert after_manifest['core']['head']=='0605017aae16820ec4dbb1a948b3d87914a5bd5f' and after_manifest['runtime']['head']=='121c17d79028c9194c6bb5a70f96c3ce2d3f5ccd'
before_files={x['path']:x for x in before_manifest['source_files']};after_files={x['path']:x for x in after_manifest['source_files']};assert before_files.keys()==after_files.keys()
for name,row in after_files.items():
 if name in changes:assert row=={'path':name,'bytes':changes[name]['after']['bytes'],'sha256':changes[name]['after']['sha256'],'blob':changes[name]['after']['git_blob']}
 else:assert row==before_files[name]
def tree_sha(rows):
 parts=[x['mode'].lstrip('0').encode()+b' '+x['path'].encode()+b'\0'+bytes.fromhex(x['sha']) for x in sorted(rows,key=lambda x:(x['path']+('/' if x['type']=='tree' else '')).encode())]
 payload=b''.join(parts);return hashlib.sha1(b'tree '+str(len(payload)).encode()+b'\0'+payload).hexdigest()
for name,value in trees.items():assert not value['truncated'] and tree_sha(value['tree'])==value['sha']
sub=copy.deepcopy(trees['sub']['tree']);elements=[]
for name,x in changes.items():
 if name.startswith('external/'):continue
 leaf=Path(name).name;rows=[e for e in sub if e['path']==leaf];assert len(rows)==1 and rows[0]['sha']==x['before']['git_blob'] and rows[0]['size']==x['before']['bytes'] and rows[0]['mode']=='100644'
 rows[0]['sha']=x['after']['git_blob'];elements.append({'path':name,'mode':'100644','type':'blob','sha':x['after']['git_blob']})
assert len(elements)==6
sub_sha=tree_sha(sub);ci=copy.deepcopy(trees['ci']['tree']);assert len(ci)==1 and ci[0]['path']=='hia_current_installation_public';ci[0]['sha']=sub_sha;ci_sha=tree_sha(ci)
root=copy.deepcopy(trees['root']['tree'])
for row in root:
 if row['path']=='ci':row['sha']=ci_sha
review={'schema':'hepta.audit.ai395-system-tool-profile-root-review.v1','status':'PASS_SOURCE_AND_METADATA_CONTROLS',
 'base':p['base_carrier'],'base_tree':trees['root']['sha'],'tree':tree_sha(root),'tree_elements':elements,'reversible_spans':41,
 'actual_system_file_observations':actual_files,'old_empty_observation_arrays_preserved':True,'structured_observation_supplement':'de8adf75920cc32bba1b040b6bfc69b73d6f650f',
 'function_relations':relations,'metadata_controls':12,'controls_originals':'72997106d7c5bd61cdc03c098501e96f1ab6a9f8','actual_root_system_admission_executed':False,
 'system_or_security_policy_mutations':0,'source_proposal':'4f2badefa9bb8770e5263848ced2e8590e401a49','product_tuple_unchanged':{'core':after_manifest['core'],'runtime':after_manifest['runtime']},
 'original_business_owner_function_bodies_unchanged':True,'new_product_or_native_qualification':False}
(ROOT/'ai-system-tool-root-review.json').write_text(json.dumps(review,indent=2)+'\n')
print(json.dumps(review,indent=2))
