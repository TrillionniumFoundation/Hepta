import os,subprocess,json,hashlib,shutil
from pathlib import Path
os.umask(0o022);os.sched_setaffinity(0,{1})
r=Path(os.environ['HIA_SOURCE117_REPOSITORY']);root=r.parent
inputs=Path(os.environ['HIA_SOURCE117_INPUTS']);out=Path(str(Path(os.environ['HIA_SOURCE117_OUTPUT']) / 'source-reconstruction-117-v1'));out.mkdir(exist_ok=False)
base='4674035adabe4377de6556ba0cd76153fc16a6b5'
def git(*args):return subprocess.run(['git',*args],cwd=r,capture_output=True,check=True)
assert git('rev-parse','HEAD').stdout.decode().strip()==base
assert git('rev-parse','MERGE_HEAD').stdout.decode().strip()=='9a26894ff9da20a9da97e616205b28c9f58c65ad'
source_posts={'MANIFEST.in':'386dbda0d','hepta/hia_agent_contract.py':'e3a1eea66','tests/test_hia_agent_installed_resources.py':'7a6a43b89','tools/hia_selfhost_contract.py':'610b01b57'}
for n,h in source_posts.items():
 raw=(r/n).read_bytes();actual=hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
 assert actual.startswith(h),(n,h,actual)
expected={
 '.github/workflows/hia-core.yml':(137162,'0fb032f15e9958d939a721e027c6e12c27f99d9b0748ccca2414af1b8bf91d5c'),
 'tools/refresh_hia_derived.py':(29347,'dda92a3e61c7df073b985a496d403b83be22298a5fe2adc6883d66d3b013428e'),
 'tests/test_hia_derived_refresh.py':(59007,'e22e8aba44f91b076415408928ebe5303a2afd8bc10f3b85f7b0f8a04ccae9d2'),
 'docs/HIA_DERIVED_SOURCE_REFRESH.md':(15651,'e667b2833c88cd08c930c273795ac507f70196db2a60158ac509f829340a116d')}
for n,pin in expected.items():
 raw=(inputs/'main116'/n).read_bytes();assert (len(raw),hashlib.sha256(raw).hexdigest())==pin,n
 old=out/'initial'/n;old.parent.mkdir(parents=True,exist_ok=True);old.write_bytes((r/n).read_bytes())
 (r/n).write_bytes(raw);os.chmod(r/n,0o644)
derived=['docs/HIA_MCP_CURRENT_AUTHOR_SOURCES_V1.json','docs/HIA_SELFHOST_CORE_SUPPORT.json','docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json']
for n in derived:
 raw=git('show',base+':'+n).stdout;json.loads(raw)
 (r/n).write_bytes(raw);os.chmod(r/n,0o644)
union=Path(str(Path(os.environ['HIA_SOURCE117_INPUTS']) / 'main9a-inventory-union-original.patch'))
prefix=Path(os.environ['HIA_SOURCE117_PREFIX_PATCH'])
for path,size,digest in [(union,21000,'102dc2291b694f2ed7cffee37467f3064fa413218b11a4dbd69351e18b980908'),(prefix,3657,'0510c0e97caa191ccdc47a3969075477b8f963a536b74f647afb6fa0f5899eb9')]:
 raw=path.read_bytes();assert len(raw)==size and hashlib.sha256(raw).hexdigest()==digest
 git('apply','--check',str(path));git('apply',str(path))
finaldoc=(inputs/'final/docs/HIA_DERIVED_SOURCE_REFRESH.md').read_bytes()
assert len(finaldoc)==16559 and hashlib.sha256(finaldoc).hexdigest()=='1de735f9970697f4d8df3f738259e949c6a665140d242a02b1ce7fc1f73f3d83'
(r/'docs/HIA_DERIVED_SOURCE_REFRESH.md').write_bytes(finaldoc)
finalpins={
 '.github/workflows/hia-core.yml':(137322,'a89562787dc24eda5da19488a1a82df59c93cf56b5801b21c719c759eaf67a61'),
 'tools/refresh_hia_derived.py':(30749,'92d66f636c0a64decad05ad389af78e7e929d76a481e332bfe9a036d8875f0fd'),
 'tests/test_hia_derived_refresh.py':(70604,'7a204c19e739fc1773994f5b3a4fb963a330b2e6d8905629b1a225faa3df0073'),
 'tests/test_hia_construction_refresh.py':(11406,'0e6c2001b3c0f46c711240090b8368108233833b312f49647dd0fc155e8aa87a'),
 'tests/test_hia_current_native_source_authority.py':(18967,'1396585ed9dac79683707374e8a06a0fead64490ca260eb40b1209aee48483b8'),
 'tools/hia_core_backend_support_cases.py':(19084,'dfaa69a7863e42de00407c951973245dc4ff896788d5e2f4f8692135d56abc6a'),
 'tests/test_hia_core_backend_support_result.py':(25022,'dc5bd184badf74e0bab24b842d7e474661c5e9787e8509f44fa37a7062da189b')}
for n,pin in finalpins.items():
 raw=(r/n).read_bytes();assert (len(raw),hashlib.sha256(raw).hexdigest())==pin,n
 assert (r/n).stat().st_mode&0o777==0o644,n
git('add','--','.github/workflows/hia-core.yml',*derived)
git('diff','--check')
report={'status':'SOURCE_RECONSTRUCTED_DERIVED_REPLAY_PENDING','base':base,'incoming':'9a26894ff9da20a9da97e616205b28c9f58c65ad','original_merge_preserved':True,'automatic_source_postimages_verified':source_posts,'final_source_pins':finalpins,'derived_seed_policy':'Three conflicted generated documents temporarily seeded from base for complete original author replay; seeds are not qualified outputs.','native_qualified':False}
(out/'receipt.json').write_text(json.dumps(report,indent=2)+'\n')
print(json.dumps({'status':report['status'],'final_source_pins':len(finalpins),'receipt':str(out/'receipt.json')}))
