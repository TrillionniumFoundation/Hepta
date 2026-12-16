"""Root's independent read of preserved data; subprocesses only read Git objects."""
from pathlib import Path
import gzip,hashlib,io,json,subprocess,zipfile
P=Path(__file__).resolve().parent
GIT='/tmp/hia-current-core-pipeline-package-normal-001/source/.git'
COMMITS=['fe62f0480cb718afe8a41a6400768f5be3fb4a87','5851ea5204d12190c0ca5df701148313b8c89951']
TREES=['4525c16bb627bfea843a6d1e444ca7d2c5d17585','d49631cbd321252e44278184564a51c81e5e48e6']
def pin(b):
 return dict(bytes=len(b),sha256=hashlib.sha256(b).hexdigest(),git_blob=hashlib.sha1(b'blob '+str(len(b)).encode()+b'\0'+b).hexdigest())
def decode(b):
 def unique(pairs):
  d={}
  for k,v in pairs:
   assert k not in d;d[k]=v
  return d
 return json.loads(b,object_pairs_hook=unique)
def merkle(rows):
 root={}
 for r in rows:
  parts=r['path'].split('/');d=root
  for n in parts[:-1]:d=d.setdefault(n,{})
  assert parts[-1] not in d;d[parts[-1]]=(r['mode'],r['git_blob'])
 def tree(d):
  out=[]
  for n,v in d.items():
   isdir=isinstance(v,dict);m,h=('40000',tree(v)) if isdir else v
   out.append((n.encode()+(b'/' if isdir else b''),m.encode()+b' '+n.encode()+b'\0'+bytes.fromhex(h)))
  b=b''.join(v for k,v in sorted(out));return hashlib.sha1(b'tree '+str(len(b)).encode()+b'\0'+b).hexdigest()
 return tree(root)
raw=(P/'original.zip').read_bytes()
assert len(raw)==29608930 and pin(raw)['sha256']=='8fa0ad780ad7ecd90383a01e3133384a75bcf43292475664d1de6df95747912d'
z=zipfile.ZipFile(io.BytesIO(raw));data={};members={}
for i in z.infolist():
 assert not i.is_dir() and i.filename not in data
 b=z.read(i);data[i.filename]=b;members[i.filename]=dict(pin(b),crc32=i.CRC,zip_mode=i.external_attr>>16)
assert len(data)==107 and sum(len(b) for b in data.values())==34335000
peer=decode((P/'READBACK.json').read_bytes())
assert peer['status']=='DATA_READBACK_PASS_ORIGINAL_OBSERVER_FAILED'
assert set(peer['members'])==set(members)
assert all(all(peer['members'][n][k]==v for k,v in r.items()) for n,r in members.items())
r=decode(data['RESULT.json']);prep=decode(data['preparation/report.json'])
assert r['status']=='FAIL' and r['postflight_errors']==[{'phase':'complete-source-after','error':'AssertionError()'}]
assert r['inner_preparation_passed'] and prep['passed'] and len(prep['calls'])==11
assert 'prepared_tree' not in r and 'prepared.index' not in data
assert r['captured_inputs_before']==r['captured_inputs_after'] and len(r['captured_inputs_before'])==369
assert r['runner_before']==r['runner_after']==decode(data['RUNNER_BEFORE.json'])==decode(data['RUNNER_AFTER.json'])
assert r['state_before']['head']==r['state_after']['head']==COMMITS[0]
assert r['state_before']['index']==r['state_after']['index']
assert r['limits']['outer_preparation_seconds']==600 and r['limits']['term_wait_seconds']==r['limits']['kill_wait_seconds']==3
calls=[]
for c in prep['calls']:
 prefix='preparation/'+c['label'];ob=data[prefix+'.owner.json'];qb=data[prefix+'.owner.json.request.json']
 o,q=decode(ob),decode(qb);limit=30 if c['label']=='native-contract-producer' else 120
 assert all(c['process_ownership'][k]==v for k,v in o.items())
 assert c['process_ownership']['receipt_sha256']==pin(ob)['sha256'] and o['request_sha256']==pin(qb)['sha256']
 assert c['returncode']==o['returncode']==0 and not o['timed_out']
 assert o['qualification_seconds']==q['qualification_seconds']==limit
 assert q['deadline_ns']-q['started_ns']==limit*1000000000
 assert o['implementation_sha256']==q['implementation_sha256']=='36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2'
 clean=o['cleanup'];assert all(clean[k] for k in ('attempted','complete','leader_reaped','observed_echild'))
 assert not clean['errors'] and not clean['deadline_exceeded'] and not clean['remaining_direct_children']
 assert o['cleanup_seconds']==q['cleanup_seconds']==3 and clean['elapsed_ns']<=3000000000
 for s in ('stdout','stderr'):assert c[s]=={k:pin(data[prefix+'.'+s])[k] for k in ('bytes','sha256')}
 calls.append(dict(label=c['label'],returncode=0,limit_seconds=limit,wall_elapsed_ns=c['wall_elapsed_ns'],cleanup_ns=clean['elapsed_ns'],owner=pin(ob),request=pin(qb)))
outer=r['calls'][0];assert len(r['calls'])==1 and outer['returncode']==0 and not outer['timed_out']
assert all(outer[k] for k in ('leader_reaped','process_group_absent','echild'))
for s in ('stdout','stderr'):assert outer[s]=={k:pin(data[s])[k] for k in ('bytes','sha256')}
maps=[];physical=[]
for label,commit,tree in zip(('before','after'),COMMITS,TREES):
 b=gzip.decompress(data['SOURCE_'+label.upper()+'.json.gz']);rows=decode(b);declared=r['source_'+label]
 assert all(pin(b)[k]==declared[k] for k in ('bytes','sha256'))
 assert len(rows)==11446 and merkle(rows)==tree
 actual={x['path']:x for x in rows}
 # Both trees above were independently fetched and reconstructed by root via
 # the public Git API. The shallow checkout contains only the after commit.
 if label=='after':
  public=subprocess.run(['git','--git-dir',GIT,'ls-tree','-rzl',commit],check=True,capture_output=True,timeout=30).stdout
  expected={}
  for item in public.split(b'\0'):
   if not item:continue
   meta,path=item.split(b'\t',1);mode,kind,sha,size=meta.split();assert kind==b'blob'
   n=path.decode();expected[n]=dict(path=n,mode=mode.decode(),git_blob=sha.decode(),bytes=int(size))
  assert set(actual)==set(expected)
  assert all(all(actual[n][k]==v for k,v in x.items()) for n,x in expected.items()) and merkle(expected.values())==tree
 maps.append(actual);pd=declared['physical_source'];compressed=data[pd['path']]
 assert pd['compressed']=={k:pin(compressed)[k] for k in ('bytes','sha256')}
 pb=gzip.decompress(compressed);assert all(pin(pb)[k]==pd[k] for k in ('bytes','sha256'))
 pm=decode(pb);assert set(pm)==set(actual)
 assert all(len(row)==7 and all(type(v) is int for v in row) and row[2]==actual[n]['bytes'] for n,row in pm.items())
 physical.append(pm)
before,after=maps;changed=sorted(n for n in before if before[n]!=after[n])
assert len(changed)==14 and changed==[x['path'] for x in r['changed_sources']]
assert set(n[10:] for n in data if n.startswith('generated/'))==set(changed)
for n in changed:assert all(pin(data['generated/'+n])[k]==after[n][k] for k in ('bytes','sha256','git_blob'))
pc=r['source_after']['physical_source']['changes'];assert [x['path'] for x in pc]==sorted(n for n in before if physical[0][n]!=physical[1][n])
outside=[x for x in pc if not x['declared_output_domain']]
assert [x['path'] for x in outside]==['docs/HIA_ARTIFACT_PAGE_MANIFEST_RECORDS.json','examples/hia_bootstrap/cold_plans/base.json','examples/hia_bootstrap/cold_plans/reference-names.json']
for x in outside:
 n=x['path'];assert before[n]==after[n] and x['before']==physical[0][n] and x['after']==physical[1][n]
 assert [i for i in range(7) if x['before'][i]!=x['after'][i]]==[3,4]
old=data['originals/ORIGINAL.zip'];assert pin(old)['git_blob']=='35e98653186e8b064545f461d1e73041ef0ce402'
assert old==b''.join(data['originals/ORIGINAL.zip.part'+str(i).zfill(2)] for i in range(5))
oz=zipfile.ZipFile(io.BytesIO(old));om={x['path']:x for x in decode(data['originals/ARTIFACT_MANIFEST.json'])['members']}
assert len(oz.infolist())==len(om)==343
for i in oz.infolist():
 b=oz.read(i);assert all(pin(b)[k]==om[i.filename][k] for k in ('bytes','sha256','git_blob'))
 assert i.CRC==om[i.filename]['crc32'] and i.external_attr>>16==om[i.filename]['mode']
assert pin((P/'original.zip').read_bytes())==pin(raw)
out=dict(schema='hepta.root.normal1918-original-data-peer.v1',status='ROOT_DATA_READBACK_PASS_ORIGINAL_OBSERVER_FAIL_PRESERVED',archive=pin(raw),run=49810302076,job=153465277146,artifact=17005997785,members=members,calls=calls,member_count=107,member_bytes=34335000,retained_members_checked=343,source_commits=COMMITS,source_trees=TREES,complete_source_files_each=11446,content_changed_paths=changed,physical_only_outside_changes=outside,both_complete_physical_maps_checked_losslessly=True,source_native_catalog_count=prep['source_count'],source_native_catalog_bytes=prep['source_bytes'],inner_seconds=outer['wall_seconds'],observer_seconds=r['wall_seconds'],original_inner_pass=True,original_outer_status='FAIL',prepared_index_present=False,prepared_index_created=False,project_imports=0,new_product_calls=0,whole_cold_qualified=False,old_qualification_transferred=False,reviewed_original_reader=pin((P/'read_failed_original.py').read_bytes()),reviewed_original_readback=pin((P/'READBACK.json').read_bytes()),root_reader=pin(Path(__file__).read_bytes()))
(P/'ROOT_ORIGINAL_READBACK.json').write_text(json.dumps(out,indent=2,sort_keys=True)+'\n')
print(json.dumps({k:v for k,v in out.items() if k not in ('members','calls')}))
