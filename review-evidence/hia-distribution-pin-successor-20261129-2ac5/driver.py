from pathlib import Path
import hashlib,json,os,subprocess,time,traceback
W=Path('/Users/qianqi/work/hia-ndu-release-member-names-20261128-2ac5');N=W/'native-package-source';C=W/'machine112-pin-successor-candidate-v1';O=W/'machine112-pin-successor-source-controls-v1'
O.mkdir(mode=0o700);start=time.monotonic()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def enc(v):return(json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def git(*args):return subprocess.check_output(['git','-C',str(N),*args],env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'})
result={'status':'STARTED','source_parent':'d0e14a6ffa728d327ff21b8199cc438d98860c48','product_cold_source':'a13bca2eff30da736937c710f2ddd4af27b54bc7','qualification_scope':'QA_PIN_RECONSTRUCTION_ONLY','native_execution':False}
try:
 assert git('rev-parse','HEAD').decode().strip()==result['source_parent']and not git('status','--porcelain=v1','--untracked-files=no').strip()
 protected={
 'tools/qualify_hia_machine_object_callers.py':'8c345d59cb08b126efc53a2f79cea238447081c249a05cb551a23b0f313aa131',
 'tests/test_hia_machine_object_native.py':'ccd7731d438185b7889c788912c9b0514ca3e07fb6238736cbe49f2172be1b8b',
 'tests/test_hia_program_native_review.py':'5c00ddfddc09f820bbb84c065bb724003ab13eeec24eaf0ed4f41510f2979c65',
 'tests/test_hia_native_byte_abi.py':'eb9782f07e3735cb51142883b1bce2f5fb84c6ef1a7ed6c401f8d1a7b3ab0bda',
 'hepta/hia_program_runtime.py':'76f184195ffc37dab2e327a2170e0999aa51349b9e1f62475084719d675686f4',
 'hepta/hia_default_native.py':'3305a18158537ed63f7c475020aa728acd7d5a97d8b5d17d6da3c2ace51f24c3',
 'setup.py':'c665df306dc9c673b566dd12ed639cb3c9fd37d12ecb6ffdb411d08ee58e05ca'}
 for name,pin in protected.items():assert sha((N/name).read_bytes())==pin,name
 before={}
 for name in('tests/hia_distribution_fixture.py','tools/hia_selfhost_contract.py','MANIFEST.in'):
  raw=(N/name).read_bytes();assert raw==git('show','HEAD:'+name)
  before[name]=raw;target=O/'originals'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(raw)
 inserted="    # These images extend the existing package pin after assembly ingress.\n    # Reconstruct their full identities; the existing exact pin comparison\n    # below continues to reject omitted, reordered or changed values.\n    from hepta.hia_default_native import ASSEMBLY_CANONICAL_RESOURCE, ASSEMBLY_CORE_JSON_RESOURCE\n    canonical = 'hepta/' + ASSEMBLY_CANONICAL_RESOURCE\n    core_json = 'hepta/' + ASSEMBLY_CORE_JSON_RESOURCE\n    if canonical in archive.namelist():\n        if not all(resource in archive.namelist() for resource in (syntax, diagnostic)):\n            raise ValueError('the installed assembly canonicalizer requires both ingress owners')\n        values += (digest(canonical),)\n    if core_json in archive.namelist():\n        if canonical not in archive.namelist():\n            raise ValueError('the installed assembly Core JSON owner has no canonical predecessor')\n        values += (digest(core_json),)\n".encode()
 candidate=(C/'tests/hia_distribution_fixture.py').read_bytes()
 assert candidate.count(inserted)==1 and candidate.replace(inserted,b'',1)==before['tests/hia_distribution_fixture.py']
 assert sha(before['tests/hia_distribution_fixture.py'])=='107daaaccbf865687b89ca5615c828e0401ea26be382c799a5b4cc02588b7f3f'
 changes={}
 for name in('tests/hia_distribution_fixture.py','tests/test_hia_distribution_pin_successor.py','tests/fixtures/hia_distribution_fixture_a13b.py.txt'):
  raw=(C/name).read_bytes();target=N/name
  if name=='tests/hia_distribution_fixture.py':target.write_bytes(raw)
  else:
   with target.open('xb')as f:f.write(raw)
  target.chmod(0o644);changes[name]={'bytes':len(raw),'sha256':sha(raw)}
 contract=before['tools/hia_selfhost_contract.py']
 marker=b"    'tests/test_hia_ndu_package_sources.py',\n)\n\n\ndef file_digests"
 addition=b"    'tests/test_hia_distribution_pin_successor.py',\n    'tests/fixtures/hia_distribution_fixture_a13b.py.txt',\n"
 assert contract.count(marker)==1
 new_contract=contract.replace(marker,b"    'tests/test_hia_ndu_package_sources.py',\n"+addition+b")\n\n\ndef file_digests",1)
 (N/'tools/hia_selfhost_contract.py').write_bytes(new_contract)
 changes['tools/hia_selfhost_contract.py']={'bytes':len(new_contract),'sha256':sha(new_contract)}
 manifest=before['MANIFEST.in'];assert manifest.endswith(b'\n')
 extra=b"include tests/test_hia_distribution_pin_successor.py\ninclude tests/fixtures/hia_distribution_fixture_a13b.py.txt\n"
 assert all(line not in manifest.splitlines()for line in extra.splitlines())
 (N/'MANIFEST.in').write_bytes(manifest+extra)
 changes['MANIFEST.in']={'bytes':len(manifest+extra),'sha256':sha(manifest+extra)}
 for name in changes:
  target=O/'candidate'/name;target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes((N/name).read_bytes())
 (O/'source-changes.diff').write_bytes(git('diff','--','tests/hia_distribution_fixture.py','tools/hia_selfhost_contract.py','MANIFEST.in'))
 child="import sys,unittest,json;sys.path.insert(0,"+repr(str(N))+");s=unittest.defaultTestLoader.loadTestsFromName('tests.test_hia_distribution_pin_successor');r=unittest.TextTestRunner(verbosity=2).run(s);print(json.dumps({'tests':r.testsRun,'failures':len(r.failures),'errors':len(r.errors),'skipped':len(r.skipped)}));raise SystemExit(0 if r.wasSuccessful()and r.testsRun==11 and not r.skipped else 1)"
 argv=['/opt/homebrew/bin/python3.14','-I','-B','-c',child]
 (O/'argv.json').write_bytes(enc(argv));at=time.monotonic()
 r=subprocess.run(argv,cwd=N,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=180)
 (O/'original.stdout').write_bytes(r.stdout);(O/'original.stderr').write_bytes(r.stderr)
 result.update(argv=argv,returncode=r.returncode,seconds_actual=time.monotonic()-at,source_changes=changes,original_method_and_product_pins=protected)
 for name,pin in protected.items():assert sha((N/name).read_bytes())==pin,name
 for name,row in changes.items():assert sha((N/name).read_bytes())==row['sha256'],name
 assert git('rev-parse','HEAD').decode().strip()==result['source_parent']
 result['source_unchanged_during_controls']=True
 result['status']='PASS'if r.returncode==0 else'FAIL'
except BaseException:result.update(status='FAIL',exception=traceback.format_exc())
finally:
 result['seconds']=time.monotonic()-start;(O/'result.json').write_bytes(enc(result));print(json.dumps(result),flush=True)
 if (O/'original.stderr').exists():print((O/'original.stderr').read_text(),flush=True)
raise SystemExit(0 if result['status']=='PASS'else 1)
