"""Root data-only readback of normal package outputs and their original streams."""
from pathlib import Path
import base64,hashlib,json,stat,subprocess,zlib
P=Path(__file__).resolve().parent;O=P/'normal-author-001';S=P/'source'
SELF='tools/hia_build_profile_current_package.py'
PROFILE='tests/fixtures/hia_build_profile_current_package_v1.json'
HISTORY='tests/fixtures/hia_build_profile_current_package_history_v1.json.gz'
OUTPUTS={SELF,PROFILE,HISTORY}
def gh(kind,b):return hashlib.sha1(kind.encode()+b' '+str(len(b)).encode()+b'\0'+b).hexdigest()
def pin(b):return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=gh('blob',b))
def decode(b):
 def unique(pairs):
  d={}
  for k,v in pairs:
   assert k not in d;d[k]=v
  return d
 return json.loads(b,object_pairs_hook=unique)
def git(args,stdin=None):return subprocess.run(['git','--no-replace-objects','-C',str(S)]+args,input=stdin,capture_output=True,check=True,timeout=30).stdout
def merkle(rows):
 root={}
 for n,r in rows.items():
  d=root;parts=n.split('/')
  for x in parts[:-1]:d=d.setdefault(x,{})
  assert parts[-1] not in d;d[parts[-1]]=(r['mode'],r['blob'])
 def one(d):
  out=[]
  for n,v in d.items():
   directory=isinstance(v,dict);mode,sha=('40000',one(v)) if directory else v
   out.append((n.encode()+(b'/' if directory else b''),mode.encode()+b' '+n.encode()+b'\0'+bytes.fromhex(sha)))
  return gh('tree',b''.join(v for k,v in sorted(out)))
 return one(root)
files={str(p.relative_to(O)):p.read_bytes() for p in O.rglob('*') if p.is_file()}
assert len(files)==20
r=decode(files['RESULT.json']);assert r['status']=='PASS' and r['source_input']=='5851ea5204d12190c0ca5df701148313b8c89951'
assert r['source_tree']=='d49631cbd321252e44278184564a51c81e5e48e6'
assert r['observer_before']==r['observer_after'] and r['index_before']==r['index_after']
assert r['native_vm_install_or_worker_executed'] is False
for n in ('generate','check','controls'):
 c=decode(files[n+'/RESULT.json']);assert c==r['stages'][n] and c['successful'] and c['returncode']==0
 assert c['timeout_seconds']==180 and c['cleanup_grace_seconds']==[3,3]
 assert not c['timed_out'] and c['exception'] is None and not c['cleanup_errors']
 assert c['root_process_reaped'] and c['process_group_present_after_cleanup'] is False
 assert c['residual_process_group_after_root_wait'] is False and c['historical_descendant_inventory_complete'] is False
 for s in ('stdout','stderr'):assert pin(files[n+'/'+s])==c[s]
assert decode(files['TESTS.json'])==r['tests']==dict(tests_run=8,failures=0,errors=0,skipped=0,successful=True)
maps=[]
for name in ('BEFORE.json','AFTER_GENERATE.json','AFTER_CHECK.json','AFTER_CONTROLS.json'):
 d=decode(files[name]);assert not d['errors'];maps.append(d['files'])
before,after,check,final=maps;assert after==check==final and [len(x) for x in maps]==[11446,11448,11448,11448]
assert {n for n in before.keys()|after.keys() if before.get(n)!=after.get(n)}==OUTPUTS
assert set(after)-set(before)=={PROFILE,HISTORY} and not set(before)-set(after)
idx=decode(files['INPUT_TREE.json'])['entries'];entries={x['path']:dict(mode=x['mode'],kind=x['type'],blob=x['sha']) for x in idx}
assert len(entries)==11446 and set(entries)==set(before) and merkle(entries)==r['source_tree']
for x in idx:
 b=before[x['path']];assert (b['git_blob'],b['bytes'],b['mode'])==(x['sha'],x['size'],int(x['mode'][-3:],8))
products={n:files['outputs/'+n] for n in OUTPUTS}
for n,b in products.items():assert pin(b)==r['generated_outputs'][n] and all(pin(b)[k]==final[n][k] for k in ('bytes','sha256','git_blob'))
profile=decode(products[PROFILE]);assert profile['source_input']==dict(head=r['source_input'],tree=r['source_tree'])
assert profile['source_base']==dict(head='d869ec9e0b24d858e50cf1d133604bcb1210e50b',tree='5cfd3f02d3c156686bb3c5ccee9283a1eaa1cefc')
assert all(v is False for v in profile['qualification'].values())
template=git(['cat-file','blob',entries[SELF]['blob']]);marker=b'PROFILE_PIN = None\n'
assert template.count(marker)==1 and {k:pin(template)[k] for k in ('bytes','sha256')}==profile['reader_template']
assert template.replace(marker,b'PROFILE_PIN = '+repr({k:pin(products[PROFILE])[k] for k in ('bytes','sha256')}).encode()+b'\n',1)==products[SELF]
cap=64<<20;d=zlib.decompressobj(31);payload=d.decompress(products[HISTORY],cap+1)
assert len(payload)==59549950 and len(payload)<cap and d.eof and not d.unused_data and not d.unconsumed_tail
assert {k:pin(payload)[k] for k in ('bytes','sha256')}==profile['history']['raw']
assert {k:pin(products[HISTORY])[k] for k in ('bytes','sha256')}==profile['history']['compressed']
history=decode(payload);current=history['current_git']
assert set(history)=={'schema','current_git','prior_buffers'} and current['entries']==entries
commit=base64.b64decode(current['commit_base64'],validate=True)
assert gh('commit',commit)==r['source_input'] and commit==git(['cat-file','commit',r['source_input']])
old={}
for item in git(['ls-tree','-lrz','--full-tree',profile['source_base']['head']]).split(b'\0'):
 if not item:continue
 fields,path=item.split(b'\t',1);mode,kind,sha,size=fields.decode().split()
 old[path.decode()]=dict(mode=mode,kind=kind,blob=sha,bytes=int(size))
assert len(old)==10492 and merkle(old)==profile['source_base']['tree']
delta={n for n in old.keys()&entries.keys() if {k:old[n][k] for k in ('mode','kind','blob')}!=entries[n]}
assert len(delta)==379 and not set(old)-set(entries) and set(history['prior_buffers'])==delta
names=sorted(delta);request=('\n'.join(old[n]['blob'] for n in names)+'\n').encode()
batch=git(['cat-file','--batch'],request);cursor=0;total=0;endpoint_pins={}
for n in names:
 end=batch.index(b'\n',cursor);sha,kind,size=batch[cursor:end].decode().split();cursor=end+1;size=int(size)
 b=batch[cursor:cursor+size];cursor+=size;assert batch[cursor:cursor+1]==b'\n';cursor+=1
 assert kind=='blob' and sha==old[n]['blob'] and size==old[n]['bytes']
 row=history['prior_buffers'][n];original=base64.b64decode(row['base64'],validate=True)
 assert b==original and pin(b)=={k:row[k] for k in ('bytes','sha256','git_blob')}
 endpoint_pins[n]=pin(b);total+=len(b)
assert cursor==len(batch) and total==43024824
for n,expected in final.items():
 p=S/n;a=p.lstat();b=p.read_bytes();c=p.lstat()
 fields=('st_dev','st_ino','st_mode','st_nlink','st_size','st_mtime_ns','st_ctime_ns')
 assert stat.S_ISREG(a.st_mode) and a.st_nlink==1 and all(getattr(a,k)==getattr(c,k) for k in fields)
 got=dict(pin(b),device=a.st_dev,inode=a.st_ino,mode=stat.S_IMODE(a.st_mode),nlink=a.st_nlink,mtime_ns=a.st_mtime_ns,ctime_ns=a.st_ctime_ns)
 assert got==expected,n
for n,b in files.items():assert (O/n).read_bytes()==b
after_tree=merkle({n:dict(mode='100755' if row['mode']==0o755 else '100644',blob=row['git_blob']) for n,row in final.items()})
report=dict(schema='hepta.root.normal1918-package-original-peer.v1',status='ROOT_COMPLETE_DATA_READBACK_PASS',source_input=profile['source_input'],actual_after_tree=after_tree,actual_after_files=11448,actual_after_bytes=sum(x['bytes'] for x in final.values()),original_status=r['status'],original_wall_ns=r['wall_ns'],test_counts=r['tests'],original_files={n:pin(b) for n,b in files.items()},products={n:pin(b) for n,b in products.items()},stage_seconds={n:r['stages'][n]['wall_ns']/1e9 for n in ('generate','check','controls')},original_limits_seconds=[180,180,180],cleanup_grace_seconds=[3,3],root_reaped_and_group_absent=True,echild_not_claimed=True,all_four_maps_checked=True,all11448_current_source_bytes_and_physical_records_read=True,prior_endpoints=379,prior_bytes=total,prior_endpoint_pins=endpoint_pins,all_prior_buffers_compared_to_actual_git_objects=True,raw_history=pin(payload),raw_history_limit=cap,only_three_actual_outputs_changed=True,original_normal_prepare_outer_failure_retained=True,product_or_control_reexecuted=False,whole_cold_qualified=False,executed_python_code_attested=False,reader=pin(Path(__file__).read_bytes()))
(P/'ROOT_PACKAGE_ORIGINAL_READBACK.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
print(json.dumps({k:v for k,v in report.items() if k not in ('original_files','prior_endpoint_pins')}))
