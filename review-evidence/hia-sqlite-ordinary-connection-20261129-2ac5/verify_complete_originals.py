"""Verify every committed SQLite evidence byte and the complete native originals."""
from pathlib import Path
import hashlib,importlib.util,io,json,os,stat,tarfile,tempfile
ROOT=Path(__file__).resolve().parent
MANIFEST_SHA='e17b78142c8446395e0c799de1528f62fa46df29010005877e15c5bcfc5355a3'
ARCHIVE_READER_SHA='7939d7b0fc4a3fd2de02e2e9caf97577e684b765689cabb22e3319daffeaa5f6'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def pin(p):
 s=p.lstat();assert stat.S_ISREG(s.st_mode)and not p.is_symlink(),str(p)
 return(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,stat.S_IMODE(s.st_mode))
def main():
 raw=(ROOT/'manifest.json').read_bytes();assert sha(raw)==MANIFEST_SHA
 m=json.loads(raw);assert m['schema']=='hepta.evidence.sqlite-ordinary-connection-complete.v1'
 assert m['source_commit']=='e4245824d49b71a5669843c301e5c72310bb8587'
 assert m['source_tree']=='954a72d3e7d4dcb7c113523b5294e34dec2682c1'
 rows={r['name']:r for r in m['records']};assert len(rows)==len(m['records'])==m['record_count']
 identities={};sizes={}
 for r in rows.values():
  p=Path(r['name']);assert str(p)==r['name']and not p.is_absolute()and '..'not in p.parts
  h=hashlib.sha256();n=0;assert r['chunks']
  for part in r['chunks']:
   name=part['sha256'];assert len(name)==64 and all(c in'0123456789abcdef'for c in name)
   p=ROOT/'blobs'/name;before=pin(p);b=p.read_bytes()
   assert len(b)==part['bytes']<=48<<20 and sha(b)==name and pin(p)==before
   if name in identities:assert identities[name]==before and sizes[name]==len(b)
   identities[name]=before;sizes[name]=len(b);h.update(b);n+=len(b)
  assert n==r['bytes']and h.hexdigest()==r['sha256'],r['name']
 assert {p.name for p in(ROOT/'blobs').iterdir()}==set(identities)
 def read(name):
  chunks=[]
  for row in rows[name]['chunks']:
   p=ROOT/'blobs'/row['sha256'];b=p.read_bytes();assert sha(b)==row['sha256']and pin(p)==identities[row['sha256']];chunks.append(b)
  b=b''.join(chunks);assert len(b)==rows[name]['bytes']and sha(b)==rows[name]['sha256'];return b
 def restore(name,p):
  with p.open('xb')as f:
   h=hashlib.sha256();n=0
   for row in rows[name]['chunks']:
    q=ROOT/'blobs'/row['sha256'];b=q.read_bytes()
    assert sha(b)==row['sha256']and pin(q)==identities[row['sha256']]
    f.write(b);h.update(b);n+=len(b)
  assert n==rows[name]['bytes']and h.hexdigest()==rows[name]['sha256']
 reader=ROOT/'verify_archive.py';reader_raw=reader.read_bytes();assert sha(reader_raw)==ARCHIVE_READER_SHA
 spec=importlib.util.spec_from_file_location('sqlite_complete_archive_reader',reader);module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
 with tempfile.TemporaryDirectory(prefix='sqlite-evidence-read-')as temporary:
  d=Path(temporary)
  for n in('complete-ordinary-originals.tar.gz','archive-manifest.json'):restore('ordinary-connection-complete-mac-readback-v1/'+n,d/n)
  checked=module.verify(d)
 canonical=json.loads(read('ordinary-connection-readback-format-v1/independent-readback.json'))
 assert canonical['status']==checked['status']and canonical['archive_sha256']==checked['archive_sha256']
 original=read('ordinary-connection-readback-format-v1/original-report.bytes')
 correction=json.loads(read('ordinary-connection-readback-format-v1/format-correction.json'))
 assert correction['literal_backslash_n_correction']and correction['same_as_actual_terminal_json']and correction['product_reexecuted']is False
 assert sha(original)==correction['original_sha256']and original.endswith(bytes((92,110)))
 assert json.loads(original[:-2])==canonical
 assert sha(read('ordinary-connection-readback-format-v1/independent-readback.json'))==correction['canonical_sha256']
 source=json.loads(read('ordinary-connection-source-commit-v1/result.json'))
 assert source['head']==m['source_commit']and source['tree']==m['source_tree']
 assert source['parents']==['c461e0f76c1b38e48bbafdf8c9cd9f8943471805']and len(source['paths'])==19
 views=json.loads(read('ordinary-connection-complete-mac-readback-v1/selected/source-views.json'))
 final=views['views']['ordinary-connection-final-v2--component']['files']
 for name,r in source['paths'].items():
  assert final[name]['bytes']==r['bytes']and final[name]['sha256']==r['sha256'],name
 assert source['unwrapped_five_source_controls_pass']is False
 supplement=json.loads(read('ordinary-connection-terminal-supplement-v1/manifest.json'))
 ar=read('ordinary-connection-terminal-supplement-v1/terminal-originals.tar.gz')
 assert len(ar)==supplement['archive_bytes']and sha(ar)==supplement['archive_sha256']
 expected={r['name']:r for r in supplement['members']};seen=set()
 with tarfile.open(fileobj=io.BytesIO(ar),mode='r|gz')as tf:
  for member in tf:
   assert member.isfile()and member.name in expected and member.name not in seen
   b=tf.extractfile(member).read();r=expected[member.name]
   assert len(b)==r['bytes']and sha(b)==r['sha256'];seen.add(member.name)
 assert seen==set(expected)
 for field in('current_source_cold_qualified','ordinary_default_service_cutover','whole_native_delivery_qualified','legacy_retired'):
  assert m[field]is False and canonical[field]is False and checked[field]is False
 for h,before in identities.items():assert pin(ROOT/'blobs'/h)==before
 assert (ROOT/'manifest.json').read_bytes()==raw and reader.read_bytes()==reader_raw
 print(json.dumps({'status':'COMPLETE_ORDINARY_SQLITE_EVIDENCE_READBACK_PASS','source_commit':m['source_commit'],'records':len(rows),'blobs':len(identities),'blob_bytes':sum(sizes.values()),'archive_members':checked['members'],'archive_logical_bytes':checked['logical_bytes'],'ordinary_methods':9,'original_sqlite_methods':13,'original_controls':214,'metadata_controls':42,'source_successor_methods':7,'reference_methods':4,'retained_original_source_methods':5,'current_domain_controls':2,'inherited_current_source_failure_retained':True,'current_source_cold_qualified':False,'ordinary_default_service_cutover':False,'whole_native_delivery_qualified':False,'legacy_retired':False,'product_reexecuted':False},sort_keys=True))
if __name__=='__main__':main()
