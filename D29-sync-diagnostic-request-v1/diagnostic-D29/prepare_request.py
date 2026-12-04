"""Build the exact review request and bounded Git pack; data only, no native."""
from pathlib import Path
import ast,base64,datetime,gzip,hashlib,json,struct,time,zlib

BASE=Path('/tmp/hia-cold-tail-diagnostic-a0c846c577cc-v1')
OUT=BASE/'diagnostic-D29'
REFERENCE=Path('/workspace/scratch/a0c846c577cc/f27-paired-cold-request-v1')
D29ROOT=Path('/workspace/scratch/a0c846c577cc/d29-independent-delivery-review-v1/source')
REMOTE='/home/qian-qi/HeptaRuntimeTasks/hia-d29-cold-sync-diagnostic-a0c846c577cc-v1'
HEAD='52116449269c3d86307ba71d661dce05d5cc5f14'
TREE='d583d3c28e8a1bc0ce5115f4e9ec757cf459f0dc'
D29='e8a5be5ee8da35f89abd7205ca7da2af1e03c105'
D29TREE='b013f5220880fd9b579a657f894378d23d454f06'

def pin(raw):
 return {'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'git_blob':hashlib.sha1(b'blob '+str(len(raw)).encode()+b'\0'+raw).hexdigest()}

def oid(kind,raw):return hashlib.sha1(kind.encode()+b' '+str(len(raw)).encode()+b'\0'+raw).hexdigest()

def write(name,raw):
 p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True)
 with p.open('xb') as f:f.write(raw)
 assert p.read_bytes()==raw
 return pin(raw)

def save(name,value):return write(name,(json.dumps(value,sort_keys=True,indent=2)+'\n').encode())

def trees(rows):
 top={}
 for row in rows:
  parts=row['path'].split('/');node=top
  assert all(p not in ('','.','..') for p in parts) and row['mode'] in ('100644','100755')
  for part in parts[:-1]:node=node.setdefault(part,{})
  assert parts[-1] not in node;node[parts[-1]]=(row['mode'],row['git_blob'])
 objects={}
 def encode(node):
  entries=[]
  for name,value in node.items():
   mode,digest=('40000',encode(value)) if isinstance(value,dict) else value
   entries.append((name.encode()+(b'/' if mode=='40000' else b''),mode.encode()+b' '+name.encode()+b'\0'+bytes.fromhex(digest)))
  raw=b''.join(v for k,v in sorted(entries));digest=oid('tree',raw);objects[digest]=raw;return digest
 return encode(top),objects

def canonical_commit(document):
 candidates=[]
 for zone in ('-0500','+0000'):
  lines=['tree '+document['tree']['sha'],*('parent '+p['sha'] for p in document['parents'])]
  for role in ('author','committer'):
   r=document[role];epoch=int(datetime.datetime.fromisoformat(r['date'].replace('Z','+00:00')).timestamp())
   lines.append(f"{role} {r['name']} <{r['email']}> {epoch} {zone}")
  for tail in ('','\n'):
   raw=('\n'.join(lines)+'\n\n'+document['message']+tail).encode()
   if oid('commit',raw)==document['sha']:candidates.append(raw)
 assert len(set(candidates))==1,document['sha']
 return candidates[0]

def packed_object(kind,raw):
 n=len(raw);header=bytearray([(kind<<4)|(n&15)]);n>>=4
 if n:header[0]|=128
 while n:
  value=n&127;n>>=7;header.append(value|(128 if n else 0))
 return bytes(header)+zlib.compress(raw,9)

def verify_pack(pack,expected):
 assert pack[:4]==b'PACK' and struct.unpack_from('>2I',pack,4)==(2,len(expected))
 assert hashlib.sha1(pack[:-20]).digest()==pack[-20:]
 at=12;read={}
 for _ in expected:
  first=pack[at];at+=1;kind=(first>>4)&7;n=first&15;shift=4
  while first&128:
   first=pack[at];at+=1;n|=(first&127)<<shift;shift+=7
  assert kind in (1,2,3)
  inflater=zlib.decompressobj();raw=inflater.decompress(pack[at:-20]);assert inflater.eof and not inflater.unconsumed_tail
  at+=len(pack[at:-20])-len(inflater.unused_data);assert len(raw)==n
  typename={1:'commit',2:'tree',3:'blob'}[kind];digest=oid(typename,raw)
  assert digest not in read;read[digest]=(typename,raw)
 assert at==len(pack)-20 and read==expected
 return [{'oid':k,'kind':v[0],**pin(v[1])} for k,v in sorted(read.items())]

def main():
 started=time.monotonic_ns()
 baseline=json.loads((BASE/'source-D26.json').read_bytes())
 d29=json.loads((OUT/'base-source.json').read_bytes())
 candidate_raw=(OUT/'candidate-source.json').read_bytes();candidate=json.loads(candidate_raw)
 a,oldtrees=trees(baseline);b,newtrees=trees(d29);c,diagtrees=trees(candidate)
 assert (a,b,c)==('58c0fd66fe006cba4925273971bec23b716a371f',D29TREE,TREE)
 oldmap={r['path']:r for r in baseline};dmap={r['path']:r for r in d29};cmap={r['path']:r for r in candidate}
 assert len(d29)==len(candidate)==8603 and set(dmap)==set(cmap)
 changed=[p for p in dmap if p not in oldmap or oldmap[p]!=dmap[p]]
 assert len(changed)==20 and not (set(oldmap)-set(dmap))
 assert [p for p in dmap if dmap[p]!=cmap[p]]==['tools/build_hia_native_distribution.py']
 objects={}
 for p in changed:
  raw=(BASE/'D29-source'/p).read_bytes();row=dmap[p]
  assert pin(raw)=={k:row[k] for k in ('bytes','sha256','git_blob')}
  objects[row['git_blob']]=('blob',raw)
 raw=(OUT/'after.py').read_bytes();assert oid('blob',raw)==cmap['tools/build_hia_native_distribution.py']['git_blob']
 objects[oid('blob',raw)]=('blob',raw)
 for digest,raw in {**newtrees,**diagtrees}.items():
  if digest not in oldtrees:objects[digest]=('tree',raw)
 commits=[]
 for p in [D29ROOT/'derived-commit-api.json',OUT/'commit-api.json']:
  doc=json.loads(p.read_bytes());raw=canonical_commit(doc)
  assert len(doc['parents'])==1
  objects[doc['sha']]=('commit',raw)
  commits.append({'head':doc['sha'],'tree':doc['tree']['sha'],'parent':doc['parents'][0]['sha'],'raw':pin(raw)})
  write('commit-raw/'+doc['sha']+'.txt',raw)
 assert [r['head'] for r in commits]==[D29,HEAD]
 pack=b'PACK'+struct.pack('>2I',2,len(objects))
 for digest,(kind,raw) in sorted(objects.items()):
  assert oid(kind,raw)==digest;pack+=packed_object({'commit':1,'tree':2,'blob':3}[kind],raw)
 pack+=hashlib.sha1(pack).digest();objects_read=verify_pack(pack,objects)
 pack_pin=write('diagnostic-source.pack',pack)
 parts=[];inputs=[]
 for i,at in enumerate(range(0,len(pack),524288)):
  name=f'source-pack-{i:04d}.bin';row={'name':name,**write('inputs/'+name,pack[at:at+524288])};parts.append(row);inputs.append(row)
 for name,raw in [('candidate-source.json.gz',gzip.compress(candidate_raw,mtime=0)),
  ('expected-source.manifest.hiasxm',(BASE/'F29-source.manifest.hiasxm').read_bytes()),
  ('expected-toolchain.manifest.hiasxm',(BASE/'F29-toolchain.manifest.hiasxm').read_bytes()),
  ('original-A1-tools-before.json',(BASE/'A1-original-tools-before.json').read_bytes()),
  ('original-cold.sh',(REFERENCE/'reference/original-cold.sh').read_bytes()),
  ('expected-phases.json',(REFERENCE/'expected-phases.json').read_bytes())]:
  assert len(raw)<=1048576;inputs.append({'name':name,**write('inputs/'+name,raw)})
 assert next(r for r in inputs if r['name']=='original-cold.sh')['git_blob']=='b4d4161839e3024a1a49bf140fcd0a735516cef5'
 phases=json.loads((REFERENCE/'expected-phases.json').read_bytes());assert len(phases)==60 and sum(r['node_count'] for r in phases)==479882
 spec={'schema':'hepta.D29.original-cold-sync-diagnostic-spec.v1','head':HEAD,'tree':TREE,'base_head':D29,
  'base_tree':D29TREE,'base_F29':'ab64d469e4ea90e8196cc8e2c95c499dd3e90dd9',
  'native_execution_before_root_GO':False,'original_cold_budget':[180,3],'original_observer_budget_seconds':756,
  'original_coordinator_stage_budget_seconds':[360,360],'original_coordinator_stage_cleanup_seconds':3,
  'original_phase_count':60,'original_plan_records':479882,'phase_workers':2,'archive_workers':1,
  'native_source_count':1897,'delivered_input_count':13,'new_private_materialization_files':8603,
  'new_private_materialization_logical_bytes':sum(r['bytes'] for r in candidate),'candidate_inventory':pin(candidate_raw),
  'inputs':inputs,'pack':pack_pin,'pack_parts':parts,'commits':commits,
  'only_product_delta':'30 additional bytes in existing strace argv: -ttt/-T plus fsync/fdatasync; all original trace admission remains.',
  'preparation_and_execute_are_separate_explicit_requests':True,'execution_count':1,
  'no_continuation_no_retry_no_cached_cold':True,'no_fabricated_GitHub_run_identifiers':True,
  'qualification_granted':False,'performance_gain_claimed':False,
  'expected_reference_tools':pin((BASE/'A1-original-tools-before.json').read_bytes()),
  'existing_reference_bare_read_only':'/home/qian-qi/HeptaRuntimeTasks/hia-f27-paired-cold-a0c846c577cc-v1/source-objects.git',
  'private_shallow_boundaries':['3e09c2e943706e049a8bfdc65a85aaa705ce9e6b',D29],
  'resource_premises':['Explicit ROG CPU window coordinated with root; no parallel authorized native workload.',
   'Record complete current boot ID, CPU model/affinity, host and cgroup PSI, meminfo, load, cgroup CPU/memory limits and available output bytes/inodes before materialization, after materialization, immediately before gate and after gate.',
   'Preparation writes one new 563976755-byte logical clean checkout; its measured elapsed time/write cost is retained, never hidden as native performance.',
   'No pressure threshold alters the original test outcome; root reviews preparation observations before a separate native execute request.',
   'Original 180+3 owner and 756 bridge remain authoritative; outer process limit is only transport containment.',
   'Instrumentation can perturb timing; do not grant original qualification or infer fsync causality from untimed original traces.']}
 specpin=save('inputs/spec.json',spec)
 driver=(OUT/'run_diagnostic.py').read_bytes();ast.parse(driver);compile(driver,str(OUT/'run_diagnostic.py'),'exec')
 driverpin=write('inputs/run_diagnostic.py',driver)
 requests={}
 for mode,limit in [('prepare',300),('execute',900)]:
  requests[mode]={'host':'rog','executable':'/usr/bin/python3','args':['-I','-B',REMOTE+'/inputs/run_diagnostic.py',mode,str(specpin['bytes']),specpin['sha256']],
   'cwd':REMOTE,'env':{'PYTHONDONTWRITEBYTECODE':'1','PATH':'/usr/bin:/bin','LANG':'C.UTF-8','LC_ALL':'C.UTF-8','TZ':'UTC'},
   'idempotency_key':'hia-d29-cold-sync-diagnostic-a0c846c577cc-v1-'+mode,'timeout_seconds':limit}
  save('process-start-'+mode+'.json',requests[mode])
 review={'schema':'hepta.D29.original-cold-sync-diagnostic-request-review.v1','passed_data_only':True,
  'native_executed':False,'remote_preparation_executed':False,'remote_files_written':False,
  'product_ref_published':False,'diagnostic_commit':HEAD,'diagnostic_tree':TREE,'sole_parent':D29,
  'D29_original_delivery_custody':'8781e6d3ba93936d9cf20c45ceebead28efeda93',
  'F29_original_verified_cold_failure_custody':'e17c5fd3118288180adb06e38ba9d0f5e18d9e34',
  'no_original_failure_reclassified':True,'only_observer_patch_bytes_added':30,
  'complete_source_byte_and_Git_mode_rows':len(candidate),'minimal_pack_objects':objects_read,
  'pack_full_decode_and_each_object_SHA1_verified':True,'pack':pack_pin,'spec':specpin,'driver':driverpin,
  'original_cold_script':next(r for r in inputs if r['name']=='original-cold.sh'),
  'original_cold_budget_seconds':[180,3],'observer_budget_seconds':756,'native_launches':0,
  'process_requests':requests,'complete_input_logical_bytes':sum(r['bytes'] for r in inputs)+specpin['bytes']+driverpin['bytes'],
  'elapsed_ns':time.monotonic_ns()-started,
  'old_D26_diagnostic':'9cb8e4bdc65bd8283e57e4e29eda2b564f6d8651 remains unreferenced/unexecuted and superseded by this current-D29 request.'}
 save('request-review.json',review)
 print(json.dumps({k:review[k] for k in ['passed_data_only','native_executed','diagnostic_commit','pack','spec','driver','complete_input_logical_bytes','elapsed_ns']},sort_keys=True))

if __name__=='__main__':main()
