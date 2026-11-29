from pathlib import Path
import hashlib,json,os,stat,subprocess,time
W=Path('/Users/qianqi/work/hia-sqlite-original-831110-20261129-2ac5')
S=W/'current-source'
HEAD='8f17f91c032dfccbc1180e33ef81d710b9ed246f'
assert subprocess.check_output(['git','-C',str(S),'rev-parse','HEAD'],text=True).strip()==HEAD
assert not subprocess.check_output(['git','-C',str(S),'status','--porcelain=v1']).strip()
D=S/'review-evidence/hia-sqlite-current-thirteen-20261129-2ac5'
D.mkdir(mode=0o700);(D/'blobs').mkdir(mode=0o700)
records=[];names=set()
def sha(b):return hashlib.sha256(b).hexdigest()
def identity(s):return(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,stat.S_IMODE(s.st_mode))
def add(name,path):
 p=Path(path);before=p.lstat()
 assert name not in names and stat.S_ISREG(before.st_mode)and not p.is_symlink(),str(p)
 hs=hashlib.sha256();size=0;chunks=[]
 with p.open('rb')as f:
  while True:
   raw=f.read(48<<20)
   if not raw and chunks:break
   h=sha(raw);dest=D/'blobs'/h
   if dest.exists():assert dest.read_bytes()==raw
   else:
    with dest.open('xb')as out:out.write(raw)
    os.chmod(dest,0o644)
   chunks.append({'bytes':len(raw),'sha256':h});hs.update(raw);size+=len(raw)
   if not raw:break
 assert identity(before)==identity(p.lstat())and size==before.st_size,str(p)
 names.add(name);records.append({'name':name,'physical_source':str(p),'captured_mode':stat.S_IMODE(before.st_mode),'bytes':size,'sha256':hs.hexdigest(),'chunks':chunks})
for label,path in (
 ('mac-readback',W/'current-complete-mac-readback-v1'),
 ('current-source-author-readback',W/'current-author-readback-v1'),
 ('source-interface-preparation',W/'current-interface-preparation-v1'),
 ('source-interface-commit',W/'current-interface-commit-v1'),
 ('registration-preparation-original-failures',W/'current-source-registration-preparation-v1'),
 ('normal-transfer-first-failure',W/'current-normal-rog-transfer-v1'),
 ('normal-transfer-v2',W/'current-normal-rog-transfer-v2'),
 ('normal-transfer-v3',W/'current-normal-rog-transfer-v3'),
 ('controllers-v1',W/'current-controller-v1'),
 ('controllers-v2',W/'current-controller-v2'),
 ('observed-terminal-originals',W/'current-observed-terminals-v1')):
 assert path.is_dir(),str(path)
 for p in sorted(path.rglob('*')):
  if p.is_file():
   if label=='normal-transfer-v2'and p.name=='current-e7a150-normal.bundle':continue
   add(label+'/'+p.relative_to(path).as_posix(),p)
for name in ('capture-current-sqlite-complete-v1.py','read-current-sqlite-complete-v1.py','current-worktree-preparation-inventory.txt'):
 add('supplement/'+name,W/name)
add('terminal-originals/mac-independent-readback.log',Path('/Users/qianqi/.local/state/hepta-runtime-mac-worker/terminals/dpty-1f4abe66e01583ac4f837cbc451d1c424f1ffc37a93115ab2684c09815b9a446/output.log'))
rb=json.loads((W/'current-complete-mac-readback-v1/independent-readback.json').read_bytes())
assert rb['status']=='INDEPENDENT_COMPLETE_CURRENT_READBACK_PASS'
manifest={
 'schema':'hepta.evidence.sqlite-current-thirteen-complete.v1','status':'CURRENT_COMPONENT_ORIGINAL_THIRTEEN_AND_REFERENCE_CONTROLS_PASS',
 'source_head':HEAD,'source_tree':'e45545aff2a1aeaf7a98f64627fcf4532413a88d',
 'first_current_source_head':'e7a150268bfc72e45223a876e9ff06a83ac2d5c1',
 'retained_original_source_head':'831110b8659a48bf9636997212ca67d5360530f9',
 'compiler_source_head':'a13bca2eff30da736937c710f2ddd4af27b54bc7',
 'compiler_bytes':641344,'compiler_sha256':'acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9',
 'original_methods':13,'original_subtests':214,'metadata_subtests':42,'reference_controls':4,'reference_preflight_calls':32,
 'qualification_seconds':1800,'cleanup_seconds':3,'actual_owned_seconds':rb['actual_owned_seconds'],
 'current_source_cold_qualified':False,'ordinary_default_service_cutover':False,'whole_native_delivery_qualified':False,'legacy_retired':False,
 'first_current_failure_retained':True,'source_physical_files':10365,'actual_current_build_source_files':3695,'compiler_native_source_files':1488,
 'record_count':len(records),'records':records,
}
raw=(json.dumps(manifest,sort_keys=True,indent=2)+'\n').encode()
(D/'manifest.json').write_bytes(raw)
VERIFIER="\"\"\"Verify complete current SQLite evidence without executing a product.\"\"\"\nfrom pathlib import Path,PurePosixPath\nimport hashlib,io,json,os,stat,tarfile\nROOT=Path(__file__).resolve().parent\nMANIFEST_SHA256='@MANIFEST@'\ndef sha(raw):return hashlib.sha256(raw).hexdigest()\ndef pin(path):\n s=path.lstat()\n assert stat.S_ISREG(s.st_mode) and not path.is_symlink(),str(path)\n return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,stat.S_IMODE(s.st_mode))\ndef safe(name):\n p=PurePosixPath(name)\n return type(name)is str and str(p)==name and not p.is_absolute() and '..'not in p.parts and name not in ('','.','..')\nclass Parts(io.RawIOBase):\n def __init__(self,parts):\n  super().__init__();self.parts=iter(parts);self.stream=None\n def readable(self):return True\n def readinto(self,buf):\n  while True:\n   if self.stream is None:\n    try:self.stream=(ROOT/'blobs'/next(self.parts)['sha256']).open('rb')\n    except StopIteration:return 0\n   n=self.stream.readinto(buf)\n   if n:return n\n   self.stream.close();self.stream=None\n def close(self):\n  if self.stream is not None:self.stream.close();self.stream=None\n  super().close()\ndef main():\n raw=(ROOT/'manifest.json').read_bytes()\n assert sha(raw)==MANIFEST_SHA256,'manifest differs from this committed reader'\n m=json.loads(raw)\n assert m['schema']=='hepta.evidence.sqlite-current-thirteen-complete.v1'\n assert m['source_head']=='8f17f91c032dfccbc1180e33ef81d710b9ed246f'\n assert len(m['records'])==m['record_count']\n records={r['name']:r for r in m['records']}\n assert len(records)==len(m['records']) and all(safe(x)for x in records)\n identities={};sizes={}\n for r in m['records']:\n  hs=hashlib.sha256();size=0\n  assert r['chunks']\n  for part in r['chunks']:\n   h=part['sha256'];assert len(h)==64 and all(c in '0123456789abcdef'for c in h)\n   p=ROOT/'blobs'/h;before=pin(p)\n   b=p.read_bytes();assert len(b)==part['bytes']<=48<<20 and sha(b)==h\n   assert pin(p)==before\n   if h in identities:assert before==identities[h] and len(b)==sizes[h]\n   identities[h]=before;sizes[h]=len(b);hs.update(b);size+=len(b)\n  assert size==r['bytes']and hs.hexdigest()==r['sha256'],r['name']\n assert {p.name for p in(ROOT/'blobs').iterdir()}==set(identities)\n def read(name):\n  return b''.join((ROOT/'blobs'/p['sha256']).read_bytes()for p in records[name]['chunks'])\n ar=records['mac-readback/complete-current-originals.tar.gz']\n assert ar['bytes']==587394777 and ar['sha256']=='edef26683f63d46dd2c1c12083f685ae84ad1d14f6b4e7dcc8cd9468e25f7f03'\n amraw=read('mac-readback/archive-manifest.json')\n assert len(amraw)==5129621 and sha(amraw)=='089d5f53b24da4d2871518050736d718b8b189e6f8f1a15aa1445591c2017e08'\n am=json.loads(amraw);expected={x['path']:x for x in am['files']}\n assert len(expected)==len(am['files'])==11500 and all(safe(x)for x in expected)\n assert sum(x['bytes']for x in expected.values())==2601574587\n selected=set()\n for case in ('current-native-and-semantic-v1','current-native-and-semantic-v2'):\n  selected.update(case+'/'+name for name in ('result.json','suite/qualification.json','suite.result.json','suite.tree-terminal.json','source-before.json','source-terminal.json','suite/native-build/build.json'))\n selected.update(('current-native-and-semantic-v2/source-after.json','current-native-and-semantic-v2/suite/reference-controls.json','current-native-and-semantic-v2/suite/original-metadata-reference/reference.json','current-incoming-v3/source-manifest.json'))\n seen=set();retained={}\n with io.BufferedReader(Parts(ar['chunks']))as stream:\n  with tarfile.open(fileobj=stream,mode='r|gz')as tf:\n   for member in tf:\n    assert member.name in expected and member.name not in seen,member.name\n    row=expected[member.name];assert member.mode==row['mode'],member.name\n    if row['kind']=='symlink':\n     assert member.issym();b=os.fsencode(member.linkname);n=len(b);digest=sha(b)\n    else:\n     assert row['kind']=='file' and member.isfile()and member.size==row['bytes'],member.name\n     f=tf.extractfile(member);hs=hashlib.sha256();n=0;parts=[]if member.name in selected else None\n     for b in iter(lambda:f.read(1<<20),b''):\n      hs.update(b);n+=len(b)\n      if parts is not None:parts.append(b)\n     digest=hs.hexdigest()\n     if parts is not None:retained[member.name]=b''.join(parts)\n    assert n==row['bytes']and digest==row['sha256'],member.name\n    seen.add(member.name)\n assert seen==set(expected)and set(retained)==selected\n def data(name):return json.loads(retained[name])\n v1=data('current-native-and-semantic-v1/suite/qualification.json')\n v2=data('current-native-and-semantic-v2/suite/qualification.json')\n outer=data('current-native-and-semantic-v2/result.json')\n owner=data('current-native-and-semantic-v2/suite.result.json')\n tree=data('current-native-and-semantic-v2/suite.tree-terminal.json')\n controls=data('current-native-and-semantic-v2/suite/reference-controls.json')\n reference=data('current-native-and-semantic-v2/suite/original-metadata-reference/reference.json')\n assert v1['status']=='FAIL'and v1['tests_run']==13 and len(v1['subtests'])==256\n assert len(v1['failures'])==33 and not v1['errors']and not v1['skipped']\n assert sum(x['status']=='FAIL'for x in v1['method_results'])==2\n assert v2['status']=='PASS'and v2['tests_run']==13 and len(v2['subtests'])==256\n assert all(x['status']=='PASS'for x in v2['method_results']+v2['subtests'])\n assert v2['errors']==v2['failures']==v2['skipped']==v2['expected_failures']==v2['unexpected_successes']==[]\n assert sum('artifact_metadata'in x['parameters']for x in v2['subtests'])==42\n assert controls['status']=='PASS'and controls['tests_run']==4 and not controls['errors']and not controls['failures']and not controls['skipped']\n assert reference['method_calls']==1 and len(reference['preflight_calls'])==32 and reference['source_unchanged']and reference['dispatch_restored']\n for row in reference['preflight_calls']:\n  item=expected['current-native-and-semantic-v2/suite/original-metadata-reference/'+row['wire']]\n  assert item['bytes']==row['bytes']and item['sha256']==row['sha256']\n  assert row['selector_present']and row['selector']==''\n assert outer['status']=='PASS'and outer['source_unchanged']and outer['source_and_dependencies_unchanged']\n assert owner['returncode']==0 and owner['timeout']is False and owner['reaped']is True\n assert owner['timeout_seconds']==1800 and owner['cleanup_seconds']==3 and owner['elapsed_seconds']<1800\n assert tree['all_captured_reaped']and tree['unattributed_children']==[]\n for case in ('current-native-and-semantic-v1','current-native-and-semantic-v2'):\n  assert retained[case+'/source-before.json']==retained[case+'/source-terminal.json']\n assert retained['current-native-and-semantic-v2/source-after.json']==retained['current-native-and-semantic-v2/source-before.json']\n assert len(data('current-incoming-v3/source-manifest.json'))==10365\n for number,label in (('1','source-e7a150'),('2','source-8f17f9')):\n  meta=data('current-native-and-semantic-v'+number+'/suite/native-build/build.json')\n  for table in ('source_manifest','current_source_manifest'):\n   for name,h in meta[table].items():assert expected[label+'/'+name]['sha256']==h\n  for name,h in meta['compiler_source_manifest'].items():assert expected['compiler-source-a13b/'+name]['sha256']==h\n  assert len(meta['images'])==9 and meta['runtime_python_sql_decisions']is False\n  for field in ('current_source_cold_qualified','ordinary_default_service_cutover','whole_native_delivery_qualified'):assert meta[field]is False\n rb=json.loads(read('mac-readback/independent-readback.json'))\n assert rb['status']=='INDEPENDENT_COMPLETE_CURRENT_READBACK_PASS'\n assert rb['source_head']==m['source_head']and rb['members']==11500 and rb['reference_controls']==4 and rb['original_methods']==13 and rb['original_subtests']==214 and rb['metadata_subtests']==42\n for field in ('current_source_cold_qualified','ordinary_default_service_cutover','whole_native_delivery_qualified','legacy_retired'):\n  assert m[field]is False and rb[field]is False\n for h,before in identities.items():assert pin(ROOT/'blobs'/h)==before\n assert (ROOT/'manifest.json').read_bytes()==raw\n print(json.dumps({'status':'COMPLETE_CURRENT_ORIGINALS_READBACK_PASS','records':len(records),'cas_blobs':len(identities),'archive_members':len(seen),'archive_logical_bytes':2601574587,'original_methods':13,'original_subtests':214,'metadata_subtests':42,'reference_controls':4,'first_current_failure_retained':True,'current_source_cold_qualified':False,'ordinary_default_service_cutover':False,'whole_native_delivery_qualified':False,'legacy_retired':False,'product_reexecuted':False},sort_keys=True))\nif __name__=='__main__':main()\n"
(D/'verify_complete_originals.py').write_text(VERIFIER.replace('@MANIFEST@',sha(raw)))
readme="""# Current SQLite component: original thirteen methods and complete originals

The current component at 8f17f91c032dfccbc1180e33ef81d710b9ed246f passed the unchanged thirteen original test methods and all 256 subtests: 214 original controls plus 42 artifact-metadata controls. Four separate controls qualify the explicit original-reference adapter. A fresh native build produced all nine HIA images in 3.953978 seconds. The actual owned child completed in 57.464849220 seconds under the original 1800-second budget and 3-second cleanup policy. It exited 0, every captured child was reaped, and no unattributed child remained.

The current source tree was fully materialized as 10,365 tracked files with complete byte and mode checks. All source and declared dependency bytes remained unchanged through the original tests and terminal checks. The compiler is the actual 641,344-byte acb6478d... B3 and complete a13b compiler-source/cold generation. It is an explicit separate compiler dependency. This development component result does not qualify the current source through matching-source cold, does not select SQLite in ordinary AgentStore, and does not establish whole native delivery or retire a legacy path.

## The first current failure is retained

The first current run, e7a150268bfc72e45223a876e9ff06a83ac2d5c1, executed all thirteen methods and all 256 subtests and failed two methods with 33 assertions. Thirty-two failures came from the historical reference helper's explicit empty selectors meeting the current public JSON scanner's strict rejection. One failure was the source-author reproduction assertion: the original checked-in HIA had not been regenerated with the current shared author.

The successor runs the unchanged SQLite author against the current shared authoring library and binds its three real HIA outputs. For the reference difference, a named QA helper executes the complete pinned original 9,696-byte preflight module only within the original metadata reference helper. It records all 32 actual reference wire inputs, budgets and outcomes. The current public scanner remains unchanged and rejects empty selectors before, during and after the scope. The original test files, all thirteen bodies, metadata helper body, inputs, native effects and assertions remain unchanged. The native phase still forbids host SQLite, Store, file-policy and JSON implementations.

This is a current-component qualification against an explicitly retained reference domain. It is not an unchanged-environment rerun of the old historical test package. The earlier complete historical result remains in its own evidence directory.

## Complete source and execution originals

The full archive contains 11,500 members / 2,601,574,587 logical bytes. Its exact compressed size is 587,394,777 bytes and SHA256 is edef26683f63d46dd2c1c12083f685ae84ad1d14f6b4e7dcc8cd9468e25f7f03. The complete archive manifest is 5,129,621 bytes / 089d5f53b24da4d2871518050736d718b8b189e6f8f1a15aa1445591c2017e08.

Both failed and successful runs are included in full, with actual request and response files, build images, platform traces, exact controllers, terminal logs and all source maps. All actual build source files are included: 3,691 for the first current run, 3,695 for the successor, and all 1,488 compiler-native source files. Exact compiler/cold files, owned runner, compiler tools, SQLite and loaded system libraries are retained. Both normal source transfers and complete object/source inventories are included. Historical evidence already in the complete normal Git lineage is not misrepresented as newly executed source.

The whole archive was read sequentially and compared by full bytes and recorded mode on ROG, then independently on Mac. Every CAS record in this directory is fixed by the manifest; large records use ordered chunks of at most 48 MiB. The original 381,291,971-byte e7 normal Git bundle is preserved as an archive member rather than duplicated outside it. Captured original modes are distinct from the ordinary 0644 Git mode used for CAS storage.

Run python3 -I -B verify_complete_originals.py in this directory for complete portable verification. This reads every CAS record and every archive member, checks the first failure and successor's original method/subtest results, reference controls, complete build source maps, unchanged physical source, original owner budget and complete reap evidence. It does not execute a product.

## Ordinary SQLite integration remains open

The restored NativeSqliteStore component exposes attach, release-slot and close, plus its original private qualification operations. AgentStore's existing native_store argument selects a different NativeStoreConnection implementation. It does not select this SQLite component. Native ordinary database creation, complete Store operations, shared execution-budget and lease ownership, and default service installation remain separate implementation work. Their flags remain false in the build, execution and evidence manifests.
"""
(D/'README.md').write_text(readme)
(D/'prepare_evidence.py').write_bytes(Path(__file__).read_bytes())
for p in D.iterdir():
 if p.is_file():os.chmod(p,0o644)
T=time.monotonic()
p=subprocess.run(['/usr/bin/python3','-I','-B',str(D/'verify_complete_originals.py')],capture_output=True,timeout=180)
(W/'current-proof-verifier.stdout').write_bytes(p.stdout);(W/'current-proof-verifier.stderr').write_bytes(p.stderr)
result={'returncode':p.returncode,'seconds':time.monotonic()-T,'directory':str(D),'manifest_sha256':sha(raw),'records':len(records),'blobs':len(list((D/'blobs').iterdir())),'blob_bytes':sum(p.stat().st_size for p in(D/'blobs').iterdir())}
(W/'current-proof-verifier-result.json').write_text(json.dumps(result,sort_keys=True,indent=2)+'\n')
print(p.stdout.decode(),end='');print(p.stderr.decode(),end='')
print(json.dumps(result,sort_keys=True),flush=True)
assert p.returncode==0
