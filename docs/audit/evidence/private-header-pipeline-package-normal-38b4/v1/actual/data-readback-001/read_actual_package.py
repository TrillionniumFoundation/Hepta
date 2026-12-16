"""Read original completed package data author; never import or run its code."""
import ast, base64, hashlib, json, re, stat, subprocess, time, traceback, zlib
from pathlib import Path
B=Path('/tmp/hia-private-header-pipeline-package-normal-001')
O=B/'normal-author-001'; S=B/'source'; HERE=Path(__file__).resolve().parent
HEAD='33ef0d377ebc55139013836de906d718ae2c94f9'; TREE='2f6bc4dfebfdb50f9b3bc49fe64f85a000786f9a'
OLD='d869ec9e0b24d858e50cf1d133604bcb1210e50b'; OLD_TREE='5cfd3f02d3c156686bb3c5ccee9283a1eaa1cefc'
SELF='tools/hia_build_profile_current_package.py'
PROFILE='tests/fixtures/hia_build_profile_current_package_v1.json'
HISTORY='tests/fixtures/hia_build_profile_current_package_history_v1.json.gz'
OUTPUTS={SELF,PROFILE,HISTORY}; CAP=64<<20; inputs={}
def gh(kind,raw): return hashlib.sha1(kind.encode()+b' '+str(len(raw)).encode()+b'\0'+raw).hexdigest()
def pin(raw): return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':gh('blob',raw)}
def pair(raw): return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest()}
def physical(s): return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_uid,s.st_gid,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def read(path):
 a=path.lstat(); assert stat.S_ISREG(a.st_mode) and a.st_nlink==1,str(path)
 raw=path.read_bytes(); b=path.lstat(); assert physical(a)==physical(b) and len(raw)==a.st_size,str(path)
 row={**pin(raw),'physical':physical(a)}
 assert str(path) not in inputs or inputs[str(path)]==row,str(path)
 inputs[str(path)]=row; return raw
def jr(path): return json.loads(read(path))
def canonical(v): return (json.dumps(v,indent=2,sort_keys=True)+'\n').encode()
def git(*args): return subprocess.check_output(['git','--no-replace-objects','-C',str(S),*args],timeout=15)
def merkle(rows):
 root={}
 for name,row in rows.items():
  node=root
  for part in name.split('/')[:-1]: node=node.setdefault(part,{})
  node[name.split('/')[-1]]=(row['mode'],row['blob'])
 def visit(node):
  out=[]
  for name,v in node.items():
   directory=type(v) is dict; mode,sha=('40000',visit(v)) if directory else v
   out.append(((name+('/' if directory else '')).encode(),mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(sha)))
  return gh('tree',b''.join(raw for _,raw in sorted(out)))
 return visit(root)
def main():
 r={'schema':'hepta.normal-package-author.independent-original-readback.v1','status':'RUNNING','source_input':HEAD,'source_tree':TREE,'product_or_control_reexecuted':False}
 start=time.monotonic_ns()
 try:
  original_inventory={str(p.relative_to(O)):pin(read(p)) for p in sorted(O.rglob('*')) if p.is_file()}
  expected={'BEFORE.json','AFTER_GENERATE.json','AFTER_CHECK.json','AFTER_CONTROLS.json','INPUT_TREE.json','RESULT.json','TESTS.json','observer.py'}
  expected|={stage+'/'+name for stage in ('generate','check','controls') for name in ('RESULT.json','stdout','stderr')}
  expected|={'outputs/'+name for name in OUTPUTS}
  assert len(expected)==20 and set(original_inventory)==expected
  outer=jr(O/'RESULT.json')
  assert read(O/'INPUT_TREE.json')==read(B/'input-recovery-001'/'INPUT_TREE.json')
  assert read(O/'observer.py')==read(B/'observer-v2'/'observe_normal.py')
  assert pin(read(O/'observer.py'))=={k:outer['observer_before'][k] for k in ('bytes','sha256','git_blob')}
  assert outer['observer_before']==outer['observer_after'] and outer['index_before']==outer['index_after']
  assert outer['status']=='PASS' and outer['source_input']==HEAD and outer['source_tree']==TREE
  assert outer['native_vm_install_or_worker_executed'] is False
  maps=[]
  for name in ['BEFORE.json','AFTER_GENERATE.json','AFTER_CHECK.json','AFTER_CONTROLS.json']:
   v=jr(O/name); assert v['errors']=={}; maps.append(v['files'])
  before,generated,checked,final=maps
  assert [len(x) for x in maps]==[11463,11465,11465,11465]
  idx=jr(B/'input-recovery-001'/'INPUT_TREE.json'); index={x['path']:x for x in idx['entries']}
  assert len(index)==len(idx['entries']) and set(index)==set(before)
  for name,x in index.items():
   p=before[name]; assert (p['git_blob'],p['bytes'],p['mode'],p['nlink'])==(x['sha'],x['size'],int(x['mode'][-3:],8),1),name
  changed={n for n in before.keys()|generated.keys() if before.get(n)!=generated.get(n)}
  assert changed==OUTPUTS and set(generated)-set(before)=={PROFILE,HISTORY} and not set(before)-set(generated)
  assert generated==checked==final and outer['changed_after_generation']==sorted(OUTPUTS)
  assert outer['check_changes']==outer['control_changes']==[]
  stages={}
  for name in ['generate','check','controls']:
   row=jr(O/name/'RESULT.json'); assert row==outer['stages'][name]
   assert row['successful'] is True and row['returncode']==0 and row['root_process_reaped'] is True
   assert row['exception'] is None and row['timed_out'] is False and row['cleanup']==row['cleanup_errors']==[]
   assert row['residual_process_group_after_root_wait'] is False and row['process_group_present_after_cleanup'] is False
   assert row['timeout_seconds']==180 and row['cleanup_grace_seconds']==[3,3]
   assert row['historical_descendant_inventory_complete'] is False
   for stream in ['stdout','stderr']: assert pin(read(O/name/stream))==row[stream]
   stages[name]={k:row[k] for k in ['wall_ns','returncode','root_process_reaped','timeout_seconds','cleanup_grace_seconds','process_group_present_after_cleanup']}
  assert jr(O/'TESTS.json')==outer['tests']=={'tests_run':8,'failures':0,'errors':0,'skipped':0,'successful':True}
  cls=next(n for n in ast.parse(read(S/'tests/test_hia_build_profile_current_package.py')).body if isinstance(n,ast.ClassDef) and n.name=='CurrentPackageSourceTests')
  wanted=sorted(n.name for n in cls.body if isinstance(n,ast.FunctionDef) and n.name.startswith('test_'))
  selected=next(n for n in ast.parse(read(S/'tests/test_hia_private_header_core_pipeline_package_domain.py')).body if isinstance(n,ast.ClassDef) and n.name=='PrivateHeaderCorePipelinePackageSourceTests')
  assert len(selected.bases)==1 and ast.unparse(selected.bases[0])=='original.CurrentPackageSourceTests'
  overrides=[n.name for n in selected.body if isinstance(n,ast.FunctionDef)]
  assert overrides==['test_native_membership_is_independent_of_python_package_support']
  assert outer['method_selector']=='tests.test_hia_private_header_core_pipeline_package_domain.PrivateHeaderCorePipelinePackageSourceTests'
  found=re.findall(r'^([a-z_]+) \(tests\.test_hia_private_header_core_pipeline_package_domain\.PrivateHeaderCorePipelinePackageSourceTests\.\1\) \.\.\. ok$',read(O/'controls/stderr').decode(),re.M)
  assert len(wanted)==len(found)==8 and sorted(found)==wanted
  products={}
  for name in sorted(OUTPUTS):
   raw=read(O/'outputs'/name); assert raw==read(S/name) and pin(raw)==outer['generated_outputs'][name]
   assert all(final[name][k]==v for k,v in pin(raw).items()) and final[name]['mode']==0o644 and final[name]['nlink']==1
   products[name]=raw
  profile=json.loads(products[PROFILE]); assert canonical(profile)==products[PROFILE]
  assert profile['schema']=='hepta.hia.build-profile-current-package.v1'
  assert profile['source_input']=={'head':HEAD,'tree':TREE} and profile['source_base']=={'head':OLD,'tree':OLD_TREE}
  assert profile['qualification'] and all(v is False for v in profile['qualification'].values())
  template=git('cat-file','blob',index[SELF]['sha']); assert gh('blob',template)==index[SELF]['sha'] and pair(template)==profile['reader_template']
  marker=b'PROFILE_PIN = None\n'; assert template.count(marker)==1
  assert template.replace(marker,b'PROFILE_PIN = '+repr(pair(products[PROFILE])).encode()+b'\n',1)==products[SELF]
  assert pair(products[HISTORY])==profile['history']['compressed']
  decoder=zlib.decompressobj(31); payload=decoder.decompress(products[HISTORY],CAP+1)
  assert len(payload)<=CAP and decoder.eof and not decoder.unused_data and not decoder.unconsumed_tail
  assert len(payload)==59552521 and pair(payload)==profile['history']['raw']
  history=json.loads(payload); assert canonical(history)==payload
  assert set(history)=={'schema','current_git','prior_buffers'} and history['schema']=='hepta.hia.build-profile-current-package.v1.history'
  current=history['current_git']; entries={n:{'mode':x['mode'],'kind':x['type'],'blob':x['sha']} for n,x in index.items()}
  assert current['head']==HEAD and current['tree']==TREE and current['entries']==entries and merkle(entries)==TREE
  commit=base64.b64decode(current['commit_base64'],validate=True)
  assert len(commit)==327 and gh('commit',commit)==HEAD and commit==git('cat-file','commit',HEAD)
  assert commit.splitlines()[0]==('tree '+TREE).encode()
  old={}
  for item in git('ls-tree','-lrz','--full-tree',OLD).split(b'\0'):
   if not item: continue
   fields,name=item.split(b'\t',1); mode,kind,blob,size=fields.decode().split()
   old[name.decode()]={'mode':mode,'kind':kind,'blob':blob,'bytes':int(size)}
  assert len(old)==10492 and merkle(old)==OLD_TREE
  delta={n for n in old.keys()&entries.keys() if {k:old[n][k] for k in ['mode','kind','blob']}!=entries[n]}
  removed=set(old)-set(entries); added=set(entries)-set(old)
  assert len(delta)==379 and not removed and len(added)==971 and set(history['prior_buffers'])==delta|removed
  total=0
  for name,row in history['prior_buffers'].items():
   raw=base64.b64decode(row['base64'],validate=True); actual=pin(raw)
   assert {k:row[k] for k in actual}==actual and actual['git_blob']==old[name]['blob'] and len(raw)==old[name]['bytes']<=CAP
   assert raw==git('cat-file','blob',old[name]['blob']),name
   total+=len(raw)
  assert total==43024824
  for name,p in (profile['support']|profile['registration']).items(): assert pair(read(S/name))==p
  authority={}
  for field in ['native_authority','cold_source_files']:
   matches=[n for n,p in final.items() if {k:p[k] for k in ['bytes','sha256']}==profile[field]]
   assert len(matches)==1 and pair(read(S/matches[0]))==profile[field]; authority[field]=matches[0]
  for name,row in final.items():
   raw=read(S/name); observed=pin(raw); actual=(S/name).stat(); observed.update(device=actual.st_dev,inode=actual.st_ino,mode=stat.S_IMODE(actual.st_mode),nlink=actual.st_nlink,mtime_ns=actual.st_mtime_ns,ctime_ns=actual.st_ctime_ns)
   assert all(row[k]==v for k,v in observed.items()),name
  for name,row in inputs.items(): assert physical(Path(name).lstat())==row['physical'],name
  r.update(original_files=original_inventory,all_actual_source_bytes_and_physical_records_read=True,old_buffers_equal_actual_git_objects=True,retained_reader={'bytes':9507,'git_blob':'e07929632c66df5b175864ed13a6ed3b19b90e70'})
  r.update(status='ORIGINAL_DATA_READBACK_PASS',original_status=outer['status'],original_wall_ns=outer['wall_ns'],stages=stages,test_ids=wanted,source_graph_counts=[len(x) for x in maps],all_four_source_maps_complete=True,unchanged_after_check_and_controls=True,exact_changed_paths=sorted(changed),products={n:pin(raw) for n,raw in products.items()},raw_history=pin(payload),original_payload_limit=CAP,complete_prior_endpoints=len(delta),complete_prior_bytes=total,added_paths=len(added),removed_paths=len(removed),authority_inputs=authority,qualification=profile['qualification'],scope='Independent complete original-stream/source-map/product data readback only. No control, author, native, VM, installation or Worker was reexecuted. No whole-delivery or general Python code attestation follows.')
 except BaseException: r.update(status='READBACK_FAIL',exception=traceback.format_exc())
 finally:
  r['readback_wall_ns']=time.monotonic_ns()-start; r['inputs_read']=inputs; r['reader']=pin(Path(__file__).read_bytes())
  (HERE/'RESULT.json').write_bytes(canonical(r)); print(json.dumps({k:v for k,v in r.items() if k!='inputs_read'}))
 return 0 if r['status']=='ORIGINAL_DATA_READBACK_PASS' else 1
if __name__=='__main__': raise SystemExit(main())
