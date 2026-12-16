from pathlib import Path
import hashlib,json,os,subprocess,time,traceback
ROOT=Path(__file__).resolve().parent
PLAN=json.loads((ROOT/'PARTS_PLAN.json').read_bytes())
REPO=Path('/tmp/runtime-private-header-normal1919-result-49834292719/public-parts.git')
HEAD='08f6038fe8eaa8d82a40bf4eba553b0edd02f6b4'
PREFIX='docs/audit/evidence/current-core-native-pipeline-38b4/private-header1919-v1/fresh-same-head-originals-v1/artifact/'
OUT=ROOT/'public-parts-readback';OUT.mkdir(exist_ok=False)
BASE=['git','-c','credential.helper=','-c','http.sslVerify=true','-c','http.sslCAInfo=/opt/codex/browser-runtime/acs-proxy-ca-bundle.pem','--git-dir',str(REPO)]
env=dict(os.environ,GIT_TERMINAL_PROMPT='0')
def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}
result={'schema':'hepta.private-header-fresh1919-original-artifact-public-readback.v1','status':'RUNNING','public_commit':HEAD,'public_tree':'7944afc04cd6cfd40e964fb5169b15ecc7690e72','artifact_id':17022368576,'parts':[],'new_product_execution':False,'project_imports':False,'archive_whole_blob_uploaded':False}
start=time.monotonic_ns()
try:
 actual=subprocess.run(BASE+['rev-parse',HEAD,HEAD+'^{tree}'],env=env,capture_output=True,text=True,check=True,timeout=30).stdout.splitlines()
 assert actual==[HEAD,result['public_tree']]
 full=hashlib.sha256();git=hashlib.sha1(b'blob '+str(PLAN['archive']['bytes']).encode()+b'\0');total=0
 for p in PLAN['parts']:
  out=OUT/p['path']
  with out.open('xb') as stdout,(OUT/(p['path']+'.git-stderr')).open('xb') as stderr:
   run=subprocess.run(BASE+['show',HEAD+':'+PREFIX+p['path']],env=env,stdout=stdout,stderr=stderr,stdin=subprocess.DEVNULL,timeout=60)
  assert run.returncode==0,p['path']
  raw=out.read_bytes()
  assert pin(raw)=={k:p[k] for k in ('bytes','sha256','git_blob')}
  assert raw==(ROOT/'archive-parts'/p['path']).read_bytes()
  assert p['offset']==total
  full.update(raw);git.update(raw);total+=len(raw)
  result['parts'].append({**p,'public_path':PREFIX+p['path'],'full_public_bytes_equal_original':True})
 assert total==PLAN['archive']['bytes'] and full.hexdigest()==PLAN['archive']['sha256'] and git.hexdigest()==PLAN['archive']['git_blob']
 assert pin((ROOT/'original.zip').read_bytes())==PLAN['archive']
 result.update(status='COMPLETE_PUBLIC_ORIGINAL_ZIP_READBACK_PASS',archive=PLAN['archive'],parts_count=len(result['parts']),all_original_bytes_recovered=True,original_members=333,original_member_bytes=47911927,original_full_member_readback='687b88bf0ae68b6f6274ff6ce3cfa8dd03f89112',whole_cold_or_installed_qualification=False)
except BaseException:
 result.update(status='PUBLIC_ORIGINAL_READBACK_FAIL',error=traceback.format_exc())
finally:
 result['wall_ns']=time.monotonic_ns()-start
 (ROOT/'PUBLIC_PARTS_READBACK.json').write_text(json.dumps(result,indent=2,sort_keys=True)+'\n')
 print(json.dumps({k:v for k,v in result.items() if k!='parts'},sort_keys=True))
if result['status']!='COMPLETE_PUBLIC_ORIGINAL_ZIP_READBACK_PASS':raise SystemExit(1)
