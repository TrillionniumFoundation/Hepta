"""Read every original whole-wheel, captured-source SQLite gate, and loader counterexample."""
from pathlib import Path
import argparse,hashlib,json,re,stat,tarfile,time
MANIFEST_SHA='983c5081ad33a89349232ef680186e12c94978ea4e312dee8f550984e71e29e8'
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
 index_raw=record('remote/manifest.json');assert sha(index_raw)=='f5cec1003b1ae10c2dbb116efe9290c14048d8c0ff527a196bf7f0692fa360ba'
 index=json.loads(index_raw)
 expected={**index['files'],'MANIFEST.json':{'kind':'file','mode':0o400,'bytes':len(index_raw),'sha256':sha(index_raw)}}
 source=parts('remote/originals.tar.gz');outer=Counted(source)
 seen=set();files=total=0;retained={};inner=None
 selected={'whole/completed-backend-work/manifest.json','whole/result.json','captured-qa-successor/result.json','MANIFEST.json'}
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
      assert sha(raw)=='3019bf2dad04a76cd1a124d99116f5b1c5f165dceccfb7e82714f05e7d15ab82'
      inner=nested_verify(f,json.loads(raw)['files'])
     drain(f)
     assert f.size==row['bytes']and f.h.hexdigest()==row['sha256'],name
     files+=1;total+=f.size
  drain(outer)
 finally:source.close()
 assert seen==set(expected)and retained['MANIFEST.json']==index_raw
 assert (len(seen),files,total)==(1732,1550,1036079295)
 assert inner=={'members':7063,'regular_files':6849,'regular_bytes':2411772788}
 assert outer.size==853481834 and outer.h.hexdigest()=='06bf4358b516a38a63c5f13b0792c22e4eac9fa82644b87c5b262f0ae79e5653'
 whole=json.loads(retained['whole/result.json'])
 successor=json.loads(retained['captured-qa-successor/result.json'])
 assert sha(retained['whole/result.json'])=='422ebbb9d230abf447895f8ce1103cce08efe1b9b5df622ee8a1514ad33295ce'
 assert whole==index['whole_result'] and successor==index['captured_qa_result']
 assert whole['status']=='PASS' and successor['status']=='PASS'
 assert whole['source_head']==successor['source_head']==m['source_head']=='b7aba0522f926f34d1e1699c136a857c09c2cdbd'
 assert whole['source_tree']==successor['source_tree']=='85de793f6a0f38db4ebb4326657865402e3ee77d'
 assert whole['original_installed_methods']==17 and whole['default_entries']==3 and whole['mutation_controls']==97
 assert whole['native_inputs']==1495 and whole['native_cold_budget_seconds']==180 and whole['native_cleanup_seconds']==3
 assert whole['complete_wheel_members']==950 and whole['installed_record_members']==953
 assert whole['source_files']==10746 and whole['sqlite_default_package_members']==80
 assert whole['wheel']['bytes']==54463762 and whole['wheel']['sha256']=='ea13efe656830aab493cc8e5068f83a0392c82159aee2965426059e70d5b499d'
 assert all(whole[k] is True for k in ('actual_pep517_frontend','actual_current_native_cold','actual_captured_source_entry','source_unchanged','installed_unchanged','wheel_unchanged'))
 assert all(whole[k] is False for k in ('whole_native_delivery_qualified','whole_worker_qualified','public_facade_qualified','legacy_retired'))
 assert all(successor[k] is True for k in ('complete_qa_and_prior_record_inputs_unchanged','source_unchanged','installed_unchanged','wheel_unchanged'))
 assert successor['prior_whole_report']['sha256']==sha(retained['whole/result.json'])
 gate=successor['sqlite_default_installed']
 assert gate['status']=='PASS' and gate['component_original_methods']==5 and gate['ordinary_original_methods']==3
 assert len(gate['refusals'])==8 and gate['no_environment_default'] is True
 assert gate['original_modules_executed_from_captured_whole_bytes'] is True and gate['timestamp_pyc_used_for_original_methods'] is False
 assert gate['actual_public_default_kwargs']=={} and gate['same_native_process_two_roles'] is True
 assert gate['python_sqlite_connect_forbidden_on_actual_default'] is True
 assert gate['component_factory'] and gate['ordinary_default_factory']
 assert gate['whole_worker_qualified'] is False and gate['whole_native_delivery_qualified'] is False
 counter=json.loads(record('qa-loader-counterexample/report.json'))
 assert counter['status']=='PASS' and counter['actual_false_pass_methods']==8
 assert counter['original_method_code_controls']==9 and counter['additional_controls']==3
 assert counter['product_or_full_installed_gate_run'] is False and counter['in_flight_whole_inputs_modified'] is False
 assert counter['original_test_files_unchanged'] is True
 assert sha(record('qa-loader-counterexample/prior-qualify.py'))=='b76ae99b6d9f568427b1bbf81f17cf8d6474803e1d2b4d9e4709ebe3829b1a59'
 assert sha(record('qa-loader-counterexample/qualify-sqlite-installed.py'))=='b5372f5a1f1a8a3a50e768dc4d78e9d671622cd7ebffcfea1597afcad0f038e8'
 assert sha(record('qa-loader-counterexample/counterexample-0/test_hia_sqlite_connection.py'))=='67f086ac797d6296c3d79ff814a01ddd309eadd000586c2366d3871db76c21de'
 assert sha(record('qa-loader-counterexample/counterexample-1/test_hia_sqlite_agent_store_connection.py'))=='01ee07b03529ff4215db8c3ac1a24dd57086472a8177ae622eed35032aaaf6db'
 for key,before in initial.items():
  path=cas/key;assert identity(path.lstat())==before and sha(path.read_bytes())==key
 assert (root/'manifest.json').read_bytes()==mr and Path(__file__).read_bytes()==SELF
 result={'status':'COMPLETE_SQLITE_DEFAULT_WHOLE_ORIGINALS_READBACK_PASS','source_head':m['source_head'],'manifest_sha256':MANIFEST_SHA,'logical_files':len(m['files']),'logical_bytes':sum(v['bytes']for v in m['files'].values()),'cas_objects':len(initial),'cas_bytes':sum(v['bytes']for v in m['cas'].values()),'outer_members':len(seen),'outer_regular_files':files,'outer_raw_bytes':total,'completed_backend':inner,'whole_status':'PASS','captured_source_sqlite_default_status':'PASS','whole_worker_qualified':False,'public_facade_qualified':False,'legacy_retired':False,'seconds':time.monotonic()-start}
 with a.report.open('x')as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n')
 print(json.dumps(result),flush=True);return 0
if __name__=='__main__':raise SystemExit(main())
