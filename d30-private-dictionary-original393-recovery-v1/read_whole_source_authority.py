import hashlib,json,stat
from pathlib import Path
B=Path('/home/alex/HeptaRuntimeTasks/hia-d30-cold-private-dictionary-source-a0c846c577cc-v1')
E=B/'source-authoring-v2/evidence'
def pin(b):return {'bytes':len(b),'sha256':hashlib.sha256(b).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest()}
def read(name,expected):
 p=E/name;a=p.lstat();assert stat.S_ISREG(a.st_mode) and a.st_nlink==1
 b=p.read_bytes();z=p.lstat();assert (a.st_dev,a.st_ino,a.st_mode,a.st_size,a.st_mtime_ns,a.st_ctime_ns)==(z.st_dev,z.st_ino,z.st_mode,z.st_size,z.st_mtime_ns,z.st_ctime_ns)
 assert pin(b)['git_blob']==expected
 return b
c=read('preparation/native-contract-producer.stdout','4c1dc2dafb2e81a04de7c80ce6d2031ff0c8f49c')
m=read('preparation/source-manifest.json','b71320c4dbf7a147380c92aa24659e9038f04c0f')
a=read('source-after.json','8efe52776fd6a9dbac27cad4ebf61450fa7b4bd0')
contract=json.loads(c)['source_identity']['files'];manifest=json.loads(m);rows=json.loads(a);by={r['path']:r for r in rows}
assert len(rows)==len(by)==8603 and len(contract)==1896 and len(manifest)==1897
self_path='docs/HIA_SELFHOST_CORE_SUPPORT.json'
assert set(manifest)==set(contract)|{self_path} and self_path not in contract
assert all(type(v)is str and len(v)==64 for v in manifest.values())
assert all(manifest[name]==by[name]['sha256'] for name in manifest)
assert all(contract[name]==manifest[name] for name in contract)
assert manifest[self_path]==pin(c)['sha256']
known=[
'hepta/hia_program_runtime_dispatch.py','tests/hia_independent_vm.py','tests/test_hia_reference_dispatch.py',
'tools/hia_source8_dispatch_binding_history.py','tools/hia_current_source_generation.py',
'native/bootstrap/linux-x86_64/manifest.json','native/frontend/linux-x86_64/manifest.json']
assert not set(known)&set(manifest)
result={'schema':'hepta.d30.private-dictionary.native-domain-whole-binding.v1','passed':True,'data_only':True,
 'native_or_tests_executed':False,'contract':pin(c),'native_manifest':pin(m),'source_after':pin(a),
 'physical_source_tree':'d9faa0a6f85b7676c697c96198196c9701f5688b','source_head_base':'cebadcf62caa95c50ba989751963c5edc82b42de',
 'source_files':8603,'contract_source_identity_count':1896,'native_manifest_count':1897,
 'manifest_set_exactly_contract_keys_plus_contract_path':True,'all1897_manifest_values_equal_actual_after_source_sha256':True,
 'all1896_contract_values_equal_manifest':True,'contract_self_hash_in_manifest_matches_actual_whole_contract':True,
 'known_combined_vm_and_delivery_paths_disjoint':known,'test_prefix_paths_in_manifest':[p for p in manifest if p.startswith('tests/')],
 'current_native_driver':by['examples/hia_bootstrap/cold_qualification_driver.hepta'],
 'scope':'Conditional input-set proof for these exact proposed paths only; final combined source and original393 remain independent obligations.',
 'combined_original393_qualified':False}
raw=(json.dumps(result,sort_keys=True,indent=2)+'\n').encode()
p=B/'combination-authority-review-v1/full-domain-readback.json'
with p.open('xb')as f:assert f.write(raw)==len(raw)
assert p.read_bytes()==raw
print(json.dumps({'passed':True,'report':pin(raw),'path':str(p),'native_or_tests_executed':False},sort_keys=True))
