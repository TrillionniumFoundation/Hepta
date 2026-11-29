"""Read all retained original112 evidence and the complete preceding failure."""
from pathlib import Path
import argparse,hashlib,json,re,stat,tarfile,time
MANIFEST_SHA='5433dec2f861635d6af6b7629426e4b76bb408c62bf481ee67309b7a12729214'
SELF=Path(__file__).read_bytes()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def ident(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
class Parts:
 def __init__(self,root,parts):self.root=root;self.parts=iter(parts);self.file=None
 def read(self,n=-1):
  if n<0:
   pieces=[]
   while raw:=self.read(1<<20):pieces.append(raw)
   return b''.join(pieces)
  pieces=[]
  while n:
   if self.file is None:
    try:part=next(self.parts)
    except StopIteration:break
    self.file=(self.root/part['sha256']).open('rb')
   raw=self.file.read(n)
   if not raw:self.file.close();self.file=None;continue
   pieces.append(raw);n-=len(raw)
  return b''.join(pieces)
 def close(self):
  if self.file is not None:self.file.close();self.file=None
class Counted:
 def __init__(self,f):self.f=f;self.h=hashlib.sha256();self.n=0
 def read(self,n=-1):
  b=self.f.read(n);self.h.update(b);self.n+=len(b);return b
def verify(source,expected,selected,inner=None):
 seen=set();files=total=0;retained={};inner_result=None
 with tarfile.open(fileobj=source,mode='r|gz')as tf:
  for ti in tf:
   name=ti.name.rstrip('/')if ti.isdir()else ti.name
   assert name in expected and name not in seen,name
   seen.add(name);row=expected[name];assert ti.mode==row['mode'],name
   if row['kind']=='directory':assert ti.isdir()
   elif row['kind']=='symlink':assert ti.issym()and ti.linkname==row['target']
   else:
    assert ti.isfile()and ti.size==row['bytes'];q=Counted(tf.extractfile(ti))
    if inner is not None and name==inner[0]:
     inner_result,retained_inner=verify(q,inner[1],{'gate/result.json'})
     retained['previous-gate/result.json']=retained_inner['gate/result.json']
    elif name in selected:retained[name]=q.read()
    while q.read(1<<20):pass
    assert(q.n,q.h.hexdigest())==(row['bytes'],row['sha256']),name
    files+=1;total+=q.n
 assert seen==set(expected)
 return({'members':len(seen),'regular_files':files,'regular_bytes':total,'inner':inner_result},retained)

def main():
 parser=argparse.ArgumentParser();parser.add_argument('--packet',type=Path,default=Path(__file__).resolve().parent);parser.add_argument('--report',type=Path,required=True);args=parser.parse_args()
 at=time.monotonic();root=args.packet.resolve(strict=True);mr=(root/'manifest.json').read_bytes()
 assert sha(mr)==MANIFEST_SHA;m=json.loads(mr);cas=root/'cas'
 assert m['qa_source_head']=='9be15c3c3bc59d8a91195503d6e1127cfead0a1b'and m['qa_source_tree']=='3802887236f08d85dd916bb7c49bfba6dd6ef7f2'
 assert m['product_cold_source_head']=='a13bca2eff30da736937c710f2ddd4af27b54bc7'
 assert set(p.name for p in cas.iterdir())==set(m['cas']);initial={}
 for key,row in m['cas'].items():
  assert re.fullmatch('[0-9a-f]{64}',key)and key==row['sha256']
  p=cas/key;s=p.lstat();assert stat.S_ISREG(s.st_mode)and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o644
  raw=p.read_bytes();assert len(raw)==row['bytes']and sha(raw)==key
  assert ident(p.lstat())==ident(s);initial[key]=ident(s)
 used=set()
 def parts(name):
  r=m['files'][name]
  for p in r['parts']:
   assert p['bytes']==m['cas'][p['sha256']]['bytes'];used.add(p['sha256'])
  return Parts(cas,r['parts'])
 def record(name):
  f=parts(name)
  try:raw=f.read()
  finally:f.close()
  r=m['files'][name];assert len(raw)==r['bytes']and sha(raw)==r['sha256'];return raw
 for name,row in m['files'].items():
  assert name and not name.startswith('/')and all(x not in('','.','..')for x in name.split('/'))
  f=parts(name);q=Counted(f)
  try:
   while q.read(1<<20):pass
  finally:f.close()
  assert(q.n,q.h.hexdigest())==(row['bytes'],row['sha256']),name
 assert used==set(m['cas'])
 index_raw=record('remote/manifest.json');assert sha(index_raw)=='e37535c39d1ebdb0a91cca803b5500ac7b90abfe323db5e337ef6563b3dc15f2';index=json.loads(index_raw)
 old_raw=record('prior-local/manifest.json');assert sha(old_raw)=='d6448fe9fa757903a4f3b632ff729803049824e2bf402a7e21063aee192cff65';old=json.loads(old_raw)
 expected={**index['files'],'MANIFEST.json':{'kind':'file','mode':0o400,'bytes':len(index_raw),'sha256':sha(index_raw)}}
 old_expected={**old['files'],'MANIFEST.json':{'kind':'file','mode':0o400,'bytes':len(old_raw),'sha256':sha(old_raw)}}
 selected={'gate/result.json','gate/owner.json','gate/qualification/report.json','gate/qualification/abort-children.jsonl','gate/qualification/abort-observer.json','gate/source-before.json','gate/source-after.json','observer-controls/control-result.json','previous-complete-failure/manifest.json','same-whole-wheel-result.json','executed-source/tools/hia_machine_abort_observer.py','executed-source/tests/test_hia_program_native.py','executed-source/tools/qualify_hia_machine_object_callers.py'}
 stream=parts('remote/originals.tar.gz')
 try:counts,retained=verify(stream,expected,selected,('previous-complete-failure/originals.tar.gz',old_expected))
 finally:stream.close()
 assert counts['members']==2899 and counts['regular_files']==2741 and counts['regular_bytes']==617821091
 assert counts['inner']=={'members':2761,'regular_files':2628,'regular_bytes':463109835,'inner':None}
 assert retained['previous-complete-failure/manifest.json']==old_raw
 gate=json.loads(retained['gate/result.json']);qual=json.loads(retained['gate/qualification/report.json']);owner=json.loads(retained['gate/owner.json'])
 assert gate==index['original_result']and gate['status']=='PASS'and gate['complete_three_groups_executed']and qual['status']=='PASS'
 assert gate['qualification_seconds']==180 and gate['cleanup_seconds']==3
 assert owner['status']=='OWNED_PROCESS_COMPLETED'and not owner['timed_out']and owner['cleanup']['observed_echild']and owner['cleanup']['elapsed_ns']<3_000_000_000
 starts=[r['monotonic_ns']for r in owner['events']if r['kind']=='qualification_started'];ends=[r['monotonic_ns']for r in owner['events']if r['kind']=='qualification_exit_observed']
 assert len(starts)==len(ends)==1 and 0<=ends[0]-starts[0]<=180_000_000_000
 assert[part['tests_run']for part in qual['groups']]==[11,51,50]
 for part in qual['groups']:
  assert part['strict_pass']and part['loaded_ids']==part['executed_ids']and len(set(part['executed_ids']))==part['tests_run']==part['expected_methods']
  assert not any(part[k]for k in('errors','failures','skipped','expectedFailures','unexpectedSuccesses','loader_errors'))
 rows=[json.loads(r)for r in retained['gate/qualification/abort-children.jsonl'].splitlines()]
 assert len(rows)==66
 for i,r in enumerate(rows):
  assert r['sequence']==i and r['returncode']==-6 and r['timeout_seconds']==10 and r['image_unchanged']and r['stdout']==r['stderr']==''
  assert r['original_argv'][:2]==r['actual_argv'][:2]and r['original_argv'][3:]==r['actual_argv'][3:]and r['actual_argv'][2].endswith(r['original_argv'][2])
 assert sum(r['elapsed_ns']for r in rows)==1_205_174_215
 obs=json.loads(retained['gate/qualification/abort-observer.json'])
 assert obs['status']=='PASS'and not obs['qualification_timeout_changed']and not obs['test_bodies_changed']and obs['original_qualifier_unchanged']
 assert obs['observer']['all_original_sigabrt_observed']and not obs['observer']['signals_simulated']and not obs['observer']['system_configuration_changed']
 before=json.loads(retained['gate/source-before.json']);after=json.loads(retained['gate/source-after.json'])
 assert before==after and len(before)==10263
 controls=json.loads(retained['observer-controls/control-result.json']);assert controls['status']=='PASS'and controls['tests']==12 and not controls['skipped']
 previous=json.loads(retained['previous-gate/result.json']);assert previous['status']=='FAIL'and previous['owner']['status']=='QUALIFICATION_TIMEOUT'and previous['qualification_seconds']==180
 assert sha(retained['same-whole-wheel-result.json'])=='0d9ebd98ebfffa91d2c29ec2ef06652ce6c8bfd0d47405845c0eb18409c2462d'
 for name,pin in{'executed-source/tools/hia_machine_abort_observer.py':'950a6dda249d1e66ecfd54773b2d0b2828e30c76c550629a4391791bc7f833d4','executed-source/tests/test_hia_program_native.py':'a2ad0811fa1c248326a8b217ae0f4520e5444bb19cd19d2be7e66256b926667b','executed-source/tools/qualify_hia_machine_object_callers.py':'8c345d59cb08b126efc53a2f79cea238447081c249a05cb551a23b0f313aa131'}.items():assert sha(retained[name])==pin
 for key,row in m['cas'].items():
  p=cas/key;assert ident(p.lstat())==initial[key];raw=p.read_bytes();assert len(raw)==row['bytes']and sha(raw)==key
 assert(root/'manifest.json').read_bytes()==mr and Path(__file__).read_bytes()==SELF
 result={'status':'COMPLETE_ORIGINAL112_PACKET_READBACK_PASS','qa_source_head':m['qa_source_head'],'product_cold_source_head':m['product_cold_source_head'],'methods':[11,51,50],'abort_children':66,'owned_seconds':(ends[0]-starts[0])/1e9,'original_qualification_seconds':180,'cleanup_seconds':owner['cleanup']['elapsed_ns']/1e9,'source_files':10263,'machine112_status':'PASS','previous_machine112_status':'FAIL_TIMEOUT','counts':counts,'logical_records':len(m['files']),'cas_objects':len(m['cas']),'manifest_sha256':sha(mr),'whole_native_delivery_qualified':False,'whole_worker_qualified':False,'public_facade_qualified':False,'legacy_retired':False,'seconds':time.monotonic()-at}
 with args.report.open('x')as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n')
 print(json.dumps(result),flush=True)
if __name__=='__main__':main()
