"""Verify complete current SQLite evidence without executing a product."""
from pathlib import Path,PurePosixPath
import hashlib,io,json,os,stat,tarfile
ROOT=Path(__file__).resolve().parent
MANIFEST_SHA256='0307ce1d5cb8f2d3e7cb7bcbec9839f41ded011860e452b666f8edb2b4dcf9bf'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pin(path):
 s=path.lstat()
 assert stat.S_ISREG(s.st_mode) and not path.is_symlink(),str(path)
 return (s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,stat.S_IMODE(s.st_mode))
def safe(name):
 p=PurePosixPath(name)
 return type(name)is str and str(p)==name and not p.is_absolute() and '..'not in p.parts and name not in ('','.','..')
class Parts(io.RawIOBase):
 def __init__(self,parts):
  super().__init__();self.parts=iter(parts);self.stream=None
 def readable(self):return True
 def readinto(self,buf):
  while True:
   if self.stream is None:
    try:self.stream=(ROOT/'blobs'/next(self.parts)['sha256']).open('rb')
    except StopIteration:return 0
   n=self.stream.readinto(buf)
   if n:return n
   self.stream.close();self.stream=None
 def close(self):
  if self.stream is not None:self.stream.close();self.stream=None
  super().close()
def main():
 raw=(ROOT/'manifest.json').read_bytes()
 assert sha(raw)==MANIFEST_SHA256,'manifest differs from this committed reader'
 m=json.loads(raw)
 assert m['schema']=='hepta.evidence.sqlite-current-thirteen-complete.v1'
 assert m['source_head']=='8f17f91c032dfccbc1180e33ef81d710b9ed246f'
 assert len(m['records'])==m['record_count']
 records={r['name']:r for r in m['records']}
 assert len(records)==len(m['records']) and all(safe(x)for x in records)
 identities={};sizes={}
 for r in m['records']:
  hs=hashlib.sha256();size=0
  assert r['chunks']
  for part in r['chunks']:
   h=part['sha256'];assert len(h)==64 and all(c in '0123456789abcdef'for c in h)
   p=ROOT/'blobs'/h;before=pin(p)
   b=p.read_bytes();assert len(b)==part['bytes']<=48<<20 and sha(b)==h
   assert pin(p)==before
   if h in identities:assert before==identities[h] and len(b)==sizes[h]
   identities[h]=before;sizes[h]=len(b);hs.update(b);size+=len(b)
  assert size==r['bytes']and hs.hexdigest()==r['sha256'],r['name']
 assert {p.name for p in(ROOT/'blobs').iterdir()}==set(identities)
 def read(name):
  return b''.join((ROOT/'blobs'/p['sha256']).read_bytes()for p in records[name]['chunks'])
 ar=records['mac-readback/complete-current-originals.tar.gz']
 assert ar['bytes']==587394777 and ar['sha256']=='edef26683f63d46dd2c1c12083f685ae84ad1d14f6b4e7dcc8cd9468e25f7f03'
 amraw=read('mac-readback/archive-manifest.json')
 assert len(amraw)==5129621 and sha(amraw)=='089d5f53b24da4d2871518050736d718b8b189e6f8f1a15aa1445591c2017e08'
 am=json.loads(amraw);expected={x['path']:x for x in am['files']}
 assert len(expected)==len(am['files'])==11500 and all(safe(x)for x in expected)
 assert sum(x['bytes']for x in expected.values())==2601574587
 selected=set()
 for case in ('current-native-and-semantic-v1','current-native-and-semantic-v2'):
  selected.update(case+'/'+name for name in ('result.json','suite/qualification.json','suite.result.json','suite.tree-terminal.json','source-before.json','source-terminal.json','suite/native-build/build.json'))
 selected.update(('current-native-and-semantic-v2/source-after.json','current-native-and-semantic-v2/suite/reference-controls.json','current-native-and-semantic-v2/suite/original-metadata-reference/reference.json','current-incoming-v3/source-manifest.json'))
 seen=set();retained={}
 with io.BufferedReader(Parts(ar['chunks']))as stream:
  with tarfile.open(fileobj=stream,mode='r|gz')as tf:
   for member in tf:
    assert member.name in expected and member.name not in seen,member.name
    row=expected[member.name];assert member.mode==row['mode'],member.name
    if row['kind']=='symlink':
     assert member.issym();b=os.fsencode(member.linkname);n=len(b);digest=sha(b)
    else:
     assert row['kind']=='file' and member.isfile()and member.size==row['bytes'],member.name
     f=tf.extractfile(member);hs=hashlib.sha256();n=0;parts=[]if member.name in selected else None
     for b in iter(lambda:f.read(1<<20),b''):
      hs.update(b);n+=len(b)
      if parts is not None:parts.append(b)
     digest=hs.hexdigest()
     if parts is not None:retained[member.name]=b''.join(parts)
    assert n==row['bytes']and digest==row['sha256'],member.name
    seen.add(member.name)
 assert seen==set(expected)and set(retained)==selected
 def data(name):return json.loads(retained[name])
 v1=data('current-native-and-semantic-v1/suite/qualification.json')
 v2=data('current-native-and-semantic-v2/suite/qualification.json')
 outer=data('current-native-and-semantic-v2/result.json')
 owner=data('current-native-and-semantic-v2/suite.result.json')
 tree=data('current-native-and-semantic-v2/suite.tree-terminal.json')
 controls=data('current-native-and-semantic-v2/suite/reference-controls.json')
 reference=data('current-native-and-semantic-v2/suite/original-metadata-reference/reference.json')
 assert v1['status']=='FAIL'and v1['tests_run']==13 and len(v1['subtests'])==256
 assert len(v1['failures'])==33 and not v1['errors']and not v1['skipped']
 assert sum(x['status']=='FAIL'for x in v1['method_results'])==2
 assert v2['status']=='PASS'and v2['tests_run']==13 and len(v2['subtests'])==256
 assert all(x['status']=='PASS'for x in v2['method_results']+v2['subtests'])
 assert v2['errors']==v2['failures']==v2['skipped']==v2['expected_failures']==v2['unexpected_successes']==[]
 assert sum('artifact_metadata'in x['parameters']for x in v2['subtests'])==42
 assert controls['status']=='PASS'and controls['tests_run']==4 and not controls['errors']and not controls['failures']and not controls['skipped']
 assert reference['method_calls']==1 and len(reference['preflight_calls'])==32 and reference['source_unchanged']and reference['dispatch_restored']
 for row in reference['preflight_calls']:
  item=expected['current-native-and-semantic-v2/suite/original-metadata-reference/'+row['wire']]
  assert item['bytes']==row['bytes']and item['sha256']==row['sha256']
  assert row['selector_present']and row['selector']==''
 assert outer['status']=='PASS'and outer['source_unchanged']and outer['source_and_dependencies_unchanged']
 assert owner['returncode']==0 and owner['timeout']is False and owner['reaped']is True
 assert owner['timeout_seconds']==1800 and owner['cleanup_seconds']==3 and owner['elapsed_seconds']<1800
 assert tree['all_captured_reaped']and tree['unattributed_children']==[]
 for case in ('current-native-and-semantic-v1','current-native-and-semantic-v2'):
  assert retained[case+'/source-before.json']==retained[case+'/source-terminal.json']
 assert retained['current-native-and-semantic-v2/source-after.json']==retained['current-native-and-semantic-v2/source-before.json']
 assert len(data('current-incoming-v3/source-manifest.json'))==10365
 for number,label in (('1','source-e7a150'),('2','source-8f17f9')):
  meta=data('current-native-and-semantic-v'+number+'/suite/native-build/build.json')
  for table in ('source_manifest','current_source_manifest'):
   for name,h in meta[table].items():assert expected[label+'/'+name]['sha256']==h
  for name,h in meta['compiler_source_manifest'].items():assert expected['compiler-source-a13b/'+name]['sha256']==h
  assert len(meta['images'])==9 and meta['runtime_python_sql_decisions']is False
  for field in ('current_source_cold_qualified','ordinary_default_service_cutover','whole_native_delivery_qualified'):assert meta[field]is False
 rb=json.loads(read('mac-readback/independent-readback.json'))
 assert rb['status']=='INDEPENDENT_COMPLETE_CURRENT_READBACK_PASS'
 assert rb['source_head']==m['source_head']and rb['members']==11500 and rb['reference_controls']==4 and rb['original_methods']==13 and rb['original_subtests']==214 and rb['metadata_subtests']==42
 for field in ('current_source_cold_qualified','ordinary_default_service_cutover','whole_native_delivery_qualified','legacy_retired'):
  assert m[field]is False and rb[field]is False
 for h,before in identities.items():assert pin(ROOT/'blobs'/h)==before
 assert (ROOT/'manifest.json').read_bytes()==raw
 print(json.dumps({'status':'COMPLETE_CURRENT_ORIGINALS_READBACK_PASS','records':len(records),'cas_blobs':len(identities),'archive_members':len(seen),'archive_logical_bytes':2601574587,'original_methods':13,'original_subtests':214,'metadata_subtests':42,'reference_controls':4,'first_current_failure_retained':True,'current_source_cold_qualified':False,'ordinary_default_service_cutover':False,'whole_native_delivery_qualified':False,'legacy_retired':False,'product_reexecuted':False},sort_keys=True))
if __name__=='__main__':main()
