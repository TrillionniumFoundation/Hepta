"""Verify every committed CAS record and every original tar member without execution."""
from pathlib import Path
import hashlib,io,json,sys,tarfile
ROOT=Path(__file__).resolve().parent
MANIFEST_SHA256='c9d4712007eeffb9a0dd7050d217b3929217e62536e2c4deafedde1e18c06d58'
def sha(b):return hashlib.sha256(b).hexdigest()
def main():
 raw=(ROOT/'manifest.json').read_bytes()
 assert sha(raw)==MANIFEST_SHA256,'manifest differs from this committed reader'
 m=json.loads(raw)
 assert m['schema']=='hepta.evidence.sqlite-original-thirteen-complete.v1'
 assert len(m['records'])==m['record_count'] and len({r['name']for r in m['records']})==len(m['records'])
 blobs={};logical={}
 for r in m['records']:
  assert r['blob'] not in ('','.','..') and '/'not in r['blob'] and r['blob']==r['sha256']
  if r['blob']not in blobs:
   p=ROOT/'blobs'/r['blob'];assert p.is_file()and not p.is_symlink()
   b=p.read_bytes();assert len(b)==r['bytes']and sha(b)==r['sha256'],r['name'];blobs[r['blob']]=b
  else:assert len(blobs[r['blob']])==r['bytes'],r['name']
  logical[r['name']]=blobs[r['blob']]
 assert {p.name for p in (ROOT/'blobs').iterdir()}==set(blobs),'unexpected or absent CAS object'
 archive=logical['mac-readback/complete-originals.tar.gz']
 assert len(archive)==42495032 and sha(archive)=='bbe477cf3724aabb3f8b32142473f8e2a0568a6ec6bbbc5d1fe262c1a086503a'
 amap=json.loads(logical['mac-readback/archive-manifest.json'])
 assert sha(logical['mac-readback/archive-manifest.json'])=='58cc1f742b81462e99fde3f7c39c7ef00fd13a9e70948bb4c4f92d296cc156d4'
 expected={r['path']:r for r in amap['files']}
 assert len(expected)==len(amap['files'])==3668
 assert sum(r['bytes']for r in expected.values())==805241531
 seen=set();retained={}
 selected={'original-native-and-semantic-v2/suite/qualification.json','original-native-and-semantic-v2/suite.result.json','original-native-and-semantic-v2/suite.tree-terminal.json','original-native-and-semantic-v2-readback-v1/readback.json','original-native-and-semantic-v1/result.json'}
 with tarfile.open(fileobj=io.BytesIO(archive),mode='r|gz')as tf:
  for member in tf:
   assert member.name in expected and member.name not in seen,member.name
   row=expected[member.name]
   assert member.mode==row['mode'],member.name
   if row['kind']=='symlink':
    assert member.issym();b=member.linkname.encode();n=len(b);h=sha(b)
   else:
    assert member.isfile()and member.size==row['bytes']
    f=tf.extractfile(member);hs=hashlib.sha256();n=0;parts=[]if member.name in selected else None
    for b in iter(lambda:f.read(1<<20),b''):
     hs.update(b);n+=len(b)
     if parts is not None:parts.append(b)
    h=hs.hexdigest()
    if parts is not None:retained[member.name]=b''.join(parts)
   assert n==row['bytes']and h==row['sha256'],member.name
   seen.add(member.name)
 assert seen==set(expected) and set(retained)==selected
 q=json.loads(retained['original-native-and-semantic-v2/suite/qualification.json'])
 owner=json.loads(retained['original-native-and-semantic-v2/suite.result.json'])
 tree=json.loads(retained['original-native-and-semantic-v2/suite.tree-terminal.json'])
 rb=json.loads(retained['original-native-and-semantic-v2-readback-v1/readback.json'])
 v1=json.loads(retained['original-native-and-semantic-v1/result.json'])
 assert v1['status']=='FAIL'
 assert q['status']=='PASS'and q['tests_run']==13 and len(q['subtests'])==256
 assert all(r['status']=='PASS'for r in q['method_results']+q['subtests'])
 assert q['errors']==q['failures']==q['skipped']==q['expected_failures']==q['unexpected_successes']==[]
 assert owner['returncode']==0 and owner['timeout']is False and owner['reaped']is True
 assert owner['timeout_seconds']==1800 and owner['cleanup_seconds']==3 and owner['elapsed_seconds']<1800
 assert tree['all_captured_reaped']is True and tree['unattributed_children']==[]
 assert rb['status']=='ORIGINAL_EXECUTION_AND_READBACK_PASS'and rb['controller_process_exit_code']==1
 assert rb['original_subtests']==214 and rb['original_metadata_subtests']==42
 assert rb['current_source_cold_qualified']is False and rb['ordinary_default_service_cutover']is False and rb['whole_native_delivery_qualified']is False
 print(json.dumps({'status':'COMPLETE_ORIGINALS_READBACK_PASS','records':len(m['records']),'cas_blobs':len(blobs),'archive_members':len(seen),'archive_logical_bytes':sum(r['bytes']for r in expected.values()),'original_methods':13,'original_subtests':214,'metadata_subtests':42,'post_result_observer_failure_preserved':True,'product_reexecuted':False},sort_keys=True))
if __name__=='__main__':main()
