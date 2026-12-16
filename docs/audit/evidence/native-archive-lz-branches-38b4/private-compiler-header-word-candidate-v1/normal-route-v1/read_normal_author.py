"""Complete stdlib readback of the ordinary private-header author."""
from pathlib import Path
import hashlib,json,stat,time
P=Path(__file__).resolve().parent;A=P/'normal-author-attempt001'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def snap(path):
 s=path.lstat();assert stat.S_ISREG(s.st_mode) and not path.is_symlink()
 return {'pin':pin(path.read_bytes()),'physical':{k:getattr(s,k) for k in ('st_dev','st_ino','st_nlink','st_size','st_mode','st_mtime_ns','st_ctime_ns')}}
start=time.monotonic_ns();r=json.loads((A/'RESULT.json').read_bytes())
assert r['passed'] is True and r['before']==r['after'] and len(r['before'])==88
assert not r['forbidden_events'] and not r['unexpected_project_files']
assert r['native_product_calls']==r['vm_calls']==r['external_assembler_calls']==0
for path,row in r['after'].items():assert snap(Path(path))==row
manifest=json.loads((P/'NORMAL_AUTHOR_INPUTS.json').read_bytes());assert len(manifest['inputs'])==86
for row in manifest['inputs']:assert row['pin']==r['before'][row['path']]['pin']
assert [c['name'] for c in r['calls']]==['generate','check']
for call in r['calls']:
 assert call['returncode']==0 and call['elapsed_ns']>0
 stdout=(A/(call['name']+'.stdout')).read_bytes();stderr=(A/(call['name']+'.stderr')).read_bytes()
 assert pin(stdout)==call['stdout'] and pin(stderr)==call['stderr'] and stderr==b''
 reply=json.loads(stdout);assert reply['pin']==r['output']['pin']
 assert (reply['functions'],reply['blocks'],reply['operations'])==(128,1527,8187)
for path,row in r['products'].items():assert pin((A/path).read_bytes())==row
target=Path(manifest['new_output']);assert snap(target)==r['output']
assert (A/'generated.hepta').read_bytes()==target.read_bytes()
assert pin(target.read_bytes())['git_blob']=='4bba48ea35f011df44377232ba46595290298138'
assert pin((A/'generated.canonical.core.json').read_bytes())['git_blob']=='4411ae7de7fb94ac192cdb5e07f388fd7016caa5'
old=Path(manifest['source_root'])/'examples/hia_bootstrap/selfhost.hepta'
assert pin(old.read_bytes())['git_blob']=='939ff2b759465793faab3d48725ef51a84fb9028'
statics=json.loads((P/'normal-integration-v1/review/STATIC_REVIEW.json').read_bytes())
assert statics['old_files_modified']==[] and statics['actual_native_128_objects_or_manifest'] is False
for path,row in statics['files'].items():assert pin((P/'normal-integration-v1'/path).read_bytes())==row
result={'schema':'hepta.audit.private-header-normal-author-readback.v1','status':'NORMAL_AUTHOR_FULL_READBACK_PASS',
 'result':pin((A/'RESULT.json').read_bytes()),'static_route':pin((P/'normal-integration-v1/review/STATIC_REVIEW.json').read_bytes()),
 'normal_generate_and_check':2,'full_streams':4,'frozen_input_count':88,'all_input_bytes_and_physical_unchanged':True,
 'candidate_hia_and_core_exact':True,'retained_127_hia_exact':True,
 'native_calls':0,'project_imports':0,'normal_128_factory_executed':False,'elapsed_ns':time.monotonic_ns()-start}
(P/'NORMAL_AUTHOR_READBACK.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(json.dumps(result,sort_keys=True))
