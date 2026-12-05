import hashlib,json,os,stat,time
from pathlib import Path
B=Path('/home/alex/HeptaRuntimeTasks/hia-d30-cold-private-dictionary-source-a0c846c577cc-v1')
E=B/'source-authoring-v2/evidence'
O=B/'combination-authority-review-v1'
O.mkdir(mode=0o700,exist_ok=False)
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def rd(p,n,g):
 a=p.lstat();assert stat.S_ISREG(a.st_mode) and a.st_nlink==1 and not p.is_symlink()
 b=p.read_bytes();z=p.lstat();assert (a.st_dev,a.st_ino,a.st_mode,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_mode,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 assert len(b)==n and pin(b)['git_blob']==g,(str(p),pin(b))
 return b
c=rd(E/'preparation/native-contract-producer.stdout',371448,'4c1dc2dafb2e81a04de7c80ce6d2031ff0c8f49c')
m=rd(E/'preparation/source-manifest.json',239159,'b71320c4dbf7a147380c92aa24659e9038f04c0f')
a=rd(E/'source-after.json',2209425,'8efe52776fd6a9dbac27cad4ebf61450fa7b4bd0')
p=rd(B/'source/docs/HIA_SELFHOST_CORE_SUPPORT.json',371448,'4c1dc2dafb2e81a04de7c80ce6d2031ff0c8f49c')
assert c==p
contract=json.loads(c);manifest=json.loads(m);after=json.loads(a)
files=contract['source_identity']['files'];assert isinstance(files,dict) and len(files)==1896
paths=[
'hepta/hia_program_runtime_dispatch.py','tests/hia_independent_vm.py',
'tests/test_hia_reference_dispatch.py','tools/hia_source8_dispatch_binding_history.py',
'tools/hia_current_source_generation.py',
'native/bootstrap/linux-x86_64/manifest.json','native/frontend/linux-x86_64/manifest.json',
'tools/hia_cold_codec_loops.py','tools/generate_hia_cold_qualification_driver.py',
'tests/test_hia_cold_codec_loops.py','examples/hia_bootstrap/cold_qualification_driver.hepta',
'docs/HIA_SELFHOST_CORE_SUPPORT.json']
hits={name:[] for name in paths}
def walk(v,where=()):
 if isinstance(v,dict):
  for k,x in v.items():
   if k in hits:hits[k].append({'path':list(where)+( [k]),'kind':'dict_key','value':x})
   walk(x,where+(k,))
 elif isinstance(v,list):
  for i,x in enumerate(v):walk(x,where+(i,))
 elif isinstance(v,str) and v in hits:hits[v].append({'path':list(where),'kind':'string_value'})
walk(manifest)
by={r['path']:r for r in after}
result={'schema':'hepta.d30.private-dictionary.combination-native-authority-read.v1','data_only':True,'native_or_tests_executed':False,
 'contract':pin(c),'actual_physical_contract_same':True,'source_manifest':pin(m),'source_manifest_top_keys':sorted(manifest),
 'manifest_list_fields':{k:len(v) for k,v in manifest.items() if isinstance(v,(list,dict))},
 'source_after':pin(a),'source_after_count':len(after),'contract_source_identity_count':len(files),
 'paths':[{ 'path':name,'in_contract_1896':name in files,'contract_digest':files.get(name),
 'manifest_exact_hits':hits[name],'after_source_row':by.get(name)} for name in paths],
 'native_contract_not_a_whole_hosted_source_qualification':True,
 'combined393_not_yet_executed':True}
raw=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
with (O/'report.json').open('xb') as f:assert f.write(raw)==len(raw)
assert (O/'report.json').read_bytes()==raw
print(json.dumps({'report':pin(raw),'path':str(O/'report.json'),'contract_count':len(files),'manifest_keys':sorted(manifest),'fields':result['manifest_list_fields'],'paths':[{'path':r['path'],'in_contract':r['in_contract_1896'],'manifest_hits':len(r['manifest_exact_hits'])} for r in result['paths']]},sort_keys=True))
