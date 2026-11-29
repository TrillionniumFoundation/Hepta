"""Read every archived original; distinguish whole-wheel PASS from Machine112 FAIL."""
from pathlib import Path
import argparse,hashlib,json,re,stat,tarfile,time
MANIFEST_SHA='3f35b7b87a164f1a5fc47eba22f029835682203ca30a8f9c483a68a22fe4e357'
SELF=Path(__file__).read_bytes()
def sha(raw):return hashlib.sha256(raw).hexdigest()
def identity(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
class Counted:
 def __init__(self,source):self.source=source;self.h=hashlib.sha256();self.size=0
 def read(self,n=-1):
  raw=self.source.read(n);self.h.update(raw);self.size+=len(raw);return raw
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
def drain(f):
 while f.read(1<<20):pass
def nested_verify(source,expected):
 seen=set();files=total=0
 with tarfile.open(fileobj=source,mode='r|gz')as tf:
  for v in tf:
   name=v.name.rstrip('/')if v.isdir()else v.name
   assert name in expected and name not in seen,name
   seen.add(name);r=expected[name];assert v.mode==r['mode'],name
   if r['kind']=='directory':assert v.isdir()
   elif r['kind']=='symlink':assert v.issym()and v.linkname==r['target']
   else:
    assert v.isfile()and v.size==r['bytes']
    f=Counted(tf.extractfile(v));drain(f)
    assert f.size==r['bytes']and f.h.hexdigest()==r['sha256'],name
    files+=1;total+=f.size
 assert seen==set(expected)
 return {'members':len(seen),'regular_files':files,'regular_bytes':total}
def main():
 p=argparse.ArgumentParser();p.add_argument('--packet',type=Path,default=Path(__file__).resolve().parent);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
 root=a.packet.resolve(strict=True);start=time.monotonic();mr=(root/'manifest.json').read_bytes()
 assert sha(mr)==MANIFEST_SHA;m=json.loads(mr);cas=root/'cas'
 assert set(p.name for p in cas.iterdir())==set(m['cas'])
 initial={}
 for key,row in m['cas'].items():
  assert re.fullmatch('[0-9a-f]{64}',key)and key==row['sha256']
  path=cas/key;s=path.lstat();assert stat.S_ISREG(s.st_mode)and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o644
  raw=path.read_bytes();assert len(raw)==row['bytes']and sha(raw)==key
  assert identity(path.lstat())==identity(s);initial[key]=identity(s)
 used=set()
 def parts(name):
  row=m['files'][name]
  for part in row['parts']:
   assert part['bytes']==m['cas'][part['sha256']]['bytes'];used.add(part['sha256'])
  return Parts(cas,row['parts'])
 def record(name):
  q=parts(name)
  try:raw=q.read()
  finally:q.close()
  row=m['files'][name];assert len(raw)==row['bytes']and sha(raw)==row['sha256'];return raw
 for name,row in m['files'].items():
  assert name and not name.startswith('/')and all(part not in('','..','.')for part in name.split('/'))
  source=parts(name);q=Counted(source)
  try:drain(q)
  finally:source.close()
  assert q.size==row['bytes']and q.h.hexdigest()==row['sha256'],name
 assert used==set(m['cas'])
 index_raw=record('remote/manifest.json');assert sha(index_raw)=='03b486f060228893447ba02a944ed12c7c78825c30b727ebc88e8c5aaf684629'
 index=json.loads(index_raw)
 expected={**index['files'],'MANIFEST.json':{'kind':'file','mode':0o400,'bytes':len(index_raw),'sha256':sha(index_raw)}}
 source=parts('remote/originals.tar.gz');outer=Counted(source)
 seen=set();files=total=0;retained={};inner=None
 selected={'whole/completed-backend-work/manifest.json','whole/result.json','machine-failure/result.json','MANIFEST.json','diagnostics/a13b-machine112-pin-originals-analysis-v2.json'}
 try:
  with tarfile.open(fileobj=outer,mode='r|gz')as tf:
   for v in tf:
    name=v.name.rstrip('/')if v.isdir()else v.name
    assert name in expected and name not in seen,name
    seen.add(name);row=expected[name];assert v.mode==row['mode'],name
    if row['kind']=='directory':assert v.isdir()
    elif row['kind']=='symlink':assert v.issym()and v.linkname==row['target']
    else:
     assert v.isfile()and v.size==row['bytes']
     f=Counted(tf.extractfile(v))
     if name in selected:retained[name]=f.read()
     elif name=='whole/completed-backend-work/original.tar.gz':
      raw=retained['whole/completed-backend-work/manifest.json']
      assert sha(raw)=='6715c581617294744ca488f7771417cf52156fafe30949a9eefaed22e36f2060'
      inner=nested_verify(f,json.loads(raw)['files'])
     drain(f)
     assert f.size==row['bytes']and f.h.hexdigest()==row['sha256'],name
     files+=1;total+=f.size
  drain(outer)
 finally:source.close()
 assert seen==set(expected)and retained['MANIFEST.json']==index_raw
 assert (len(seen),files,total)==(2477,2329,1122090271)
 assert inner=={'members':6883,'regular_files':6673,'regular_bytes':2378310301}
 assert outer.size==846977256 and outer.h.hexdigest()=='b848dd6dd99a858698f63376a6cd3f0e2bde52d1566f3bbc58964e4915f4eda7'
 whole=json.loads(retained['whole/result.json']);machine=json.loads(retained['machine-failure/result.json'])
 assert sha(retained['whole/result.json'])=='0d9ebd98ebfffa91d2c29ec2ef06652ce6c8bfd0d47405845c0eb18409c2462d'
 assert whole==index['whole_result']and machine==index['machine_result']
 assert whole['status']=='PASS'and machine['status']=='FAIL'and machine['complete_three_groups_executed']is False
 assert whole['source_head']==m['source_head']=='a13bca2eff30da736937c710f2ddd4af27b54bc7'
 assert whole['original_installed_methods']==17 and whole['default_entries']==3 and whole['mutation_controls']==97
 assert whole['native_inputs']==1488 and whole['native_cold_budget_seconds']==180 and whole['native_cleanup_seconds']==3
 assert whole['complete_wheel_members']==875 and whole['installed_record_members']==878
 assert all(whole[k]is True for k in('actual_pep517_frontend','actual_current_native_cold','actual_captured_source_entry','source_unchanged','installed_unchanged','wheel_unchanged'))
 assert all(whole[k]is False for k in('whole_native_delivery_qualified','whole_worker_qualified','public_facade_qualified','legacy_retired'))
 assert machine['component_denominator']==11 and machine['original_machine_denominator']==51 and machine['original_core_denominator']==50
 assert machine['owner']['timed_out']is False and machine['owner']['status']=='QUALIFICATION_FAILED'
 assert machine['owner']['cleanup']['complete']is True and machine['owner']['cleanup']['observed_echild']is True
 pin=json.loads(retained['diagnostics/a13b-machine112-pin-originals-analysis-v2.json'])
 assert pin['first_18_exact']is True and pin['complete_expected_exact']is True and pin['actual_fields']==20 and pin['original_fixture_fields']==18
 for key,before in initial.items():
  path=cas/key;assert identity(path.lstat())==before and sha(path.read_bytes())==key
 assert (root/'manifest.json').read_bytes()==mr and Path(__file__).read_bytes()==SELF
 result={'status':'COMPLETE_WHOLE_PASS_AND_MACHINE_FAILURE_READBACK_PASS','source_head':m['source_head'],'manifest_sha256':MANIFEST_SHA,'logical_files':len(m['files']),'logical_bytes':sum(v['bytes']for v in m['files'].values()),'cas_objects':len(initial),'cas_bytes':sum(v['bytes']for v in m['cas'].values()),'outer_members':len(seen),'outer_regular_files':files,'outer_raw_bytes':total,'completed_backend':inner,'whole_status':'PASS','machine112_status':'FAIL','whole_worker_qualified':False,'public_facade_qualified':False,'legacy_retired':False,'seconds':time.monotonic()-start}
 with a.report.open('x')as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n')
 print(json.dumps(result),flush=True);return 0
if __name__=='__main__':raise SystemExit(main())
