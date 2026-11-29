"""Sequential, complete data-only verification of ordinary SQLite originals."""
from pathlib import Path
import ast,hashlib,json,os,stat,tarfile,time
ARCHIVE_BYTES=144396032
ARCHIVE_SHA='990e2cd755c7b566e48be057514614b3c1e22badddda9309f97fbd0178a78ebd'
MANIFEST_BYTES=3829680
MANIFEST_SHA='958912a1995e3f8141d278022d006e684ecd722b79cd6b3dabbeef3d2b2e868e'
VIEWS_SHA='e9496408c3544eebea41522ed28b9f3be8469fbc428641c689862b643a52073b'
SOURCE='e4245824d49b71a5669843c301e5c72310bb8587'
BASE='8f17f91c032dfccbc1180e33ef81d710b9ed246f'
VIEWS={
 'ordinary-connection-native-v2--suite':3707,
 'ordinary-connection-regression-v1--suite':3697,
 'ordinary-connection-final-v1--component':3710,
 'ordinary-connection-final-v1--regression':3710,
 'ordinary-connection-final-v2--component':3710,
 'ordinary-connection-final-v2--regression':3710,
 'current-execution-all-python':3724,'final-regression-actual-loaded':157,
 'original-baseline-actual-loaded':19,'retained-source-controls-actual-current-loaded':74,
 'compiler-a13b-native-and-execution':3935}
def sha(raw):return hashlib.sha256(raw).hexdigest()
def filepin(p):
 s=p.lstat();assert stat.S_ISREG(s.st_mode)and not p.is_symlink()
 return(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,stat.S_IMODE(s.st_mode))
def hash_file(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  for b in iter(lambda:f.read(8<<20),b''):h.update(b)
 return h.hexdigest()
def verify(directory,*,save_selected=False):
 start=time.monotonic();d=Path(directory);a=d/'complete-ordinary-originals.tar.gz';mp=d/'archive-manifest.json'
 before={p.name:filepin(p)for p in(a,mp)}
 assert a.stat().st_size==ARCHIVE_BYTES and hash_file(a)==ARCHIVE_SHA
 raw=mp.read_bytes();assert len(raw)==MANIFEST_BYTES and sha(raw)==MANIFEST_SHA
 m=json.loads(raw);assert m['schema']=='hepta.evidence.sqlite-ordinary-complete-archive.v1'
 assert m['source_commit']==SOURCE and m['executed_physical_base_head']==BASE
 expected={r['path']:r for r in m['files']}
 assert len(expected)==len(m['files'])==m['count']==8496
 assert sum(r['bytes']for r in expected.values())==m['logical_bytes']==1377249892
 for n in expected:
  p=Path(n);assert n==p.as_posix()and not p.is_absolute()and '..'not in p.parts
 selected={'source-views.json'}
 for prefix in ('ordinary-connection-final-v1','ordinary-connection-final-v2'):
  selected.update('outputs/'+prefix+'/'+n for n in('result.json','source-before.json','source-terminal.json','component/report.json','component.result.json','component.tree-terminal.json','regression/qualification.json','regression.result.json','regression.tree-terminal.json','component/native-build/build.json','regression/native-build/build.json'))
 for prefix in('ordinary-connection-native-v2','ordinary-connection-regression-v1'):
  selected.add('outputs/'+prefix+'/suite/native-build/build.json')
 for prefix in('ordinary-connection-retained-budget-sources-v1','ordinary-connection-retained-budget-sources-v2'):
  selected.update('outputs/'+prefix+'/'+n for n in('result.json','source-before.json','source-terminal.json','suite/report.json','suite.result.json','suite.tree-terminal.json'))
 selected.update('outputs/ordinary-connection-final-v2/regression/'+n for n in('current-source-successor-controls.json','reference-controls.json','original-interface-source-controls.json','original-metadata-reference/reference.json'))
 selected.add('outputs/ordinary-connection-budget-baseline-diagnostic-v1/result.json')
 assert selected<=set(expected),selected-set(expected)
 retained={};seen=set()
 with tarfile.open(a,'r|gz')as tf:
  for member in tf:
   assert member.name in expected and member.name not in seen,member.name
   r=expected[member.name];assert member.mode==r['mode']
   if r['kind']=='symlink':
    assert member.issym();b=os.fsencode(member.linkname);n=len(b);h=sha(b)
   else:
    assert r['kind']=='file'and member.isfile()and member.size==r['bytes']
    f=tf.extractfile(member);hs=hashlib.sha256();n=0;parts=[]if member.name in selected else None
    for b in iter(lambda:f.read(1<<20),b''):
     hs.update(b);n+=len(b)
     if parts is not None:parts.append(b)
    h=hs.hexdigest()
    if parts is not None:retained[member.name]=b''.join(parts)
   assert n==r['bytes']and h==r['sha256'],member.name
   seen.add(member.name)
 assert seen==set(expected)and set(retained)==selected
 def data(n):return json.loads(retained[n])
 vraw=retained['source-views.json'];assert len(vraw)==15859151 and sha(vraw)==VIEWS_SHA
 v=json.loads(vraw);assert v['source_commit']==SOURCE and v['executed_physical_base_head']==BASE
 assert v['same_source_commit_execution_claimed']is False
 assert {n:r['count']for n,r in v['views'].items()}==VIEWS
 assert v['complete_physical_source_files']==10380 and v['compiler_native_source_files']==1488 and v['compiler_execution_files']==2447
 for view in v['views'].values():
  assert len(view['files'])==view['count']
  for n,r in view['files'].items():
   item=expected[r['archive_member']]
   assert item['kind']=='file'and item['bytes']==r['bytes']and item['sha256']==r['sha256'],n
   assert r['archive_member']=='source-bytes/'+r['sha256']
 for path,r in v['fixed_dependencies'].items():
  item=expected[r['archive_member']];assert item['sha256']==r['sha256']and item['bytes']==r['bytes']
 for row in v['builds']:
  meta=data(row['build_member'])
  assert sha(retained[row['build_member']])==row['build_sha256']
  view=v['views'][row['view']]['files']
  for key in('current_source_manifest','source_manifest'):
   for name,h in meta[key].items():assert view[name]['sha256']==h,(row['output'],name)
  for name,h in meta['compiler_source_manifest'].items():assert v['views']['compiler-a13b-native-and-execution']['files'][name]['sha256']==h,name
  assert len(meta['compiler_source_manifest'])==1488 and len(meta['images'])==9
  assert meta['compiler_sha256']=='acb6478d1a466d17210611c5fcbbd5aeec3109b0813e917f0bb5c8419f3c33a9'
  assert meta['cold_report_sha256']=='8653c3d24fb17c59548542470a680bd6aa273f0c5304bf5ee03827cac80eb305'
  for field in('current_source_cold_qualified','ordinary_default_service_cutover','whole_native_delivery_qualified','runtime_python_sql_decisions'):assert meta[field]is False
  prefix='outputs/'+row['output']+'/native-build/'
  for role,img in meta['images'].items():
   item=expected[prefix+img['path']]
   assert item['sha256']==img['sha256']and item['bytes']==img['bytes'],role
  binary=Path(meta['executable_path']).name;item=expected[prefix+binary]
  assert item['sha256']==meta['executable_sha256']and item['bytes']==meta['executable_bytes']
 for version in(1,2):
  prefix='outputs/ordinary-connection-final-v'+str(version)+'/'
  outer=data(prefix+'result.json');assert outer['status']=='FAIL'
  assert outer['source_unchanged']and outer['compiler_source_unchanged']and outer['compiler_inputs_unchanged']
  assert retained[prefix+'source-before.json']==retained[prefix+'source-terminal.json']
  assert len(data(prefix+'source-before.json'))==10380
  c=data(prefix+'component/report.json');assert c['status']=='PASS'and c['tests_run']==9
  assert not c['errors']and not c['failures']and not c['skipped']
  assert len(c['complete_v6_images_equal_prior_component'])==9 and c['original_lifecycle_budget_images_equal_prior_component']is True
  for name,limit,rc in(('component',180,0),('regression',1800,1)):
   owner=data(prefix+name+'.result.json');tree=data(prefix+name+'.tree-terminal.json')
   assert owner['returncode']==rc and not owner['timeout']and owner['reaped']
   assert owner['timeout_seconds']==limit and owner['cleanup_seconds']==3 and owner['elapsed_seconds']<limit
   assert owner['cleanup_error']is None and owner['supervisor_error']is None
   assert tree['all_captured_reaped']and tree['unattributed_children']==[]
   report=data(prefix+('component/report.json'if name=='component'else'regression/qualification.json'))
   assert report['pid']==report['pgid']==owner['pid']==owner['pgid']
 prefix='outputs/ordinary-connection-final-v2/regression/'
 q=data(prefix+'qualification.json');assert q['status']=='FAIL'
 assert q['tests_run']==13 and len(q['method_results'])==13 and len(q['subtests'])==256
 assert len(q['original_test_ids'])==len(set(q['original_test_ids']))==13
 assert all(r['status']=='PASS'for r in q['method_results']+q['subtests'])
 assert sum('artifact_metadata'in r['parameters']for r in q['subtests'])==42
 assert q['errors']==q['failures']==q['skipped']==q['expected_failures']==q['unexpected_successes']==[]
 assert q['test_bodies_changed']is False and q['test_method_filters']is False
 for file,count in(('current-source-successor-controls.json',7),('reference-controls.json',4)):
  controls=data(prefix+file);assert controls['status']=='PASS'and controls['tests_run']==count
  assert not controls['errors']and not controls['failures']and not controls['skipped']
  assert all(r['status']=='PASS'for r in controls['methods']+controls['subtests'])
 inherited=data(prefix+'original-interface-source-controls.json')
 assert inherited['status']=='FAIL'and inherited['tests_run']==5 and len(inherited['failures'])==1 and not inherited['errors']and not inherited['skipped']
 assert sum(r['status']=='PASS'for r in inherited['methods'])==4
 failure='tests.test_hia_execution_budget_native.ExecutionBudgetSourceTests.test_fixture_cold_admission_precedes_evidence_seed_and_compilation'
 assert inherited['failures'][0][0]==failure
 assert 'unrecognized cold source domain'in inherited['failures'][0][1]and'cold report lacks a compiler'in inherited['failures'][0][1]
 baseline=data('outputs/ordinary-connection-budget-baseline-diagnostic-v1/result.json')
 assert baseline['status']=='FAIL'and baseline['tests_run']==1 and baseline['same_failure_as_current']and baseline['baseline_source_exact']
 assert baseline['failures'][0][0]==failure and baseline['is_qualification']is False
 ref=data(prefix+'original-metadata-reference/reference.json')
 assert ref['method_calls']==1 and len(ref['preflight_calls'])==32 and ref['source_unchanged']and ref['dispatch_restored']
 for row in ref['preflight_calls']:
  item=expected[prefix+'original-metadata-reference/'+row['wire']]
  assert item['bytes']==row['bytes']and item['sha256']==row['sha256']and row['selector_present']and row['selector']==''
 for version in(1,2):
  prefix='outputs/ordinary-connection-retained-budget-sources-v'+str(version)+'/'
  outer=data(prefix+'result.json');report=data(prefix+'suite/report.json');owner=data(prefix+'suite.result.json');tree=data(prefix+'suite.tree-terminal.json')
  assert outer['status']==('FAIL'if version==1 else'PASS')and outer['source_unchanged']
  assert report['status']=='PASS'and report['retained_source_methods']=={'tests_run':5,'errors':[],'failures':[],'skipped':[],'status':'PASS'}
  assert len(report['current_domain_controls'])==2 and all(r['status']=='PASS'and r['error']=='unrecognized cold source domain'for r in report['current_domain_controls'])
  assert report['unwrapped_current_five_passed']is False and report['original_methods_changed']is False and report['whole_native_delivery_qualified']is False
  assert owner['returncode']==0 and not owner['timeout']and owner['reaped']and owner['timeout_seconds']==1800 and owner['cleanup_seconds']==3
  assert tree['all_captured_reaped']and tree['unattributed_children']==[]
  assert retained[prefix+'source-before.json']==retained[prefix+'source-terminal.json']
  if version==1:
   assert 'inner bootstrap report is not bound to the actual owned child'in outer['exception']
   assert'pid'not in report and'pgid'not in report
  else:assert report['pid']==report['pgid']==owner['pid']==owner['pgid']
  assert report['history']['terminal_reread_identical']
 for field in('whole_native_delivery_qualified','ordinary_default_service_cutover','current_source_cold_qualified','legacy_retired'):
  assert m[field]is False and v[field]is False and q[field]is False
 assert {p.name:filepin(p)for p in(a,mp)}==before
 assert mp.read_bytes()==raw
 if save_selected:
  for name,b in retained.items():
   p=d/'selected'/name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
   with p.open('xb')as f:f.write(b)
 result={'status':'INDEPENDENT_COMPLETE_ORDINARY_SQLITE_READBACK_PASS','source_commit':SOURCE,'executed_physical_base_head':BASE,
 'members':len(seen),'logical_bytes':m['logical_bytes'],'archive_bytes':ARCHIVE_BYTES,'archive_sha256':ARCHIVE_SHA,'manifest_sha256':MANIFEST_SHA,
 'ordinary_methods':9,'original_sqlite_methods':13,'original_controls':214,'metadata_controls':42,'source_successor_methods':7,'old_reference_methods':4,
 'retained_original_source_methods':5,'current_domain_controls':2,'inherited_unwrapped_current_source_failure_retained':True,
 'source_views':VIEWS,'current_source_cold_qualified':False,'ordinary_default_service_cutover':False,'whole_native_delivery_qualified':False,'legacy_retired':False,
 'product_reexecuted':False,'seconds':time.monotonic()-start}
 return result
if __name__=='__main__':
 import sys
 print(json.dumps(verify(Path(sys.argv[1])),sort_keys=True))
