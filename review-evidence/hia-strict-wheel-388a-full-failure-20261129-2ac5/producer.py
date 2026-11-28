from pathlib import Path
import json
W=Path("/Users/qianqi/work/hia-ndu-release-member-names-20261128-2ac5")
D=W/"strict388a-complete-failure-readback-v1"
(D/"mac-readback-observer.py").write_text(json.loads("\"from pathlib import Path\\nimport hashlib,io,json,os,stat,subprocess,tarfile,time\\nW=Path(\\\"/Users/qianqi/work/hia-ndu-release-member-names-20261128-2ac5\\\")\\nO=W/\\\"strict388a-complete-failure-readback-v1\\\";O.mkdir(mode=0o700)\\nR=\\\"/home/qian-qi/hia-strict-native-wheel-343c-rog-20261128-2ac5/strict388a-complete-failure-archive-v1/\\\"\\ndef sha(raw):return hashlib.sha256(raw).hexdigest()\\ndef ident(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)\\nstart=time.monotonic()\\nfor name in (\\\"manifest.json\\\",\\\"readback.json\\\",\\\"capture.py\\\",\\\"originals.tar.gz\\\"):\\n argv=[\\\"/usr/bin/scp\\\",\\\"-q\\\",\\\"rog:\\\"+R+name,str(O/name)]\\n with (O/(name+\\\".scp.stdout\\\")).open(\\\"wb\\\")as out,(O/(name+\\\".scp.stderr\\\")).open(\\\"wb\\\")as err:\\n  result=subprocess.run(argv,stdout=out,stderr=err,timeout=1200)\\n (O/(name+\\\".scp.json\\\")).write_text(json.dumps({\\\"argv\\\":argv,\\\"returncode\\\":result.returncode})+\\\"\\\\n\\\")\\n result.check_returncode()\\n print(\\\"COPIED\\\",name,(O/name).stat().st_size,flush=True)\\nmanifest_raw=(O/\\\"manifest.json\\\").read_bytes()\\nassert sha(manifest_raw)==\\\"f1c4c1be89758e8dc299839f12d2ad6885eb965bd8b09d303bf852847826d657\\\"\\nm=json.loads(manifest_raw);rows=m[\\\"files\\\"];assert len(rows)==89\\nassert m[\\\"source_head\\\"]==\\\"388ab2a578e7ed3be00bd3849ca22705edc9bfab\\\"\\nobserver=(O/\\\"capture.py\\\").read_bytes()\\nassert sha(observer)==\\\"6de23ae2305a5c8aaff50e97df36b2f85e7bdc90e48c269405250231e9ced84b\\\"\\nA=O/\\\"originals.tar.gz\\\";as0=A.lstat();assert stat.S_ISREG(as0.st_mode)and as0.st_nlink==1\\nh=hashlib.sha256()\\nwith A.open(\\\"rb\\\")as f:\\n while b:=f.read(1<<20):h.update(b)\\nassert as0.st_size==2375914381 and h.hexdigest()==\\\"d32b4bf3af4dbd34c4a0eaa125e4a5197bcc43a894924b287cb18d38c02c021a\\\"\\nexpected={\\\"originals/\\\"+name:row for name,row in rows.items()}\\nexpected[\\\"MANIFEST.json\\\"]={\\\"kind\\\":\\\"file\\\",\\\"mode\\\":0o400,\\\"bytes\\\":len(manifest_raw),\\\"sha256\\\":sha(manifest_raw)}\\nexpected[\\\"ARCHIVE_OBSERVER.py\\\"]={\\\"kind\\\":\\\"file\\\",\\\"mode\\\":0o400,\\\"bytes\\\":len(observer),\\\"sha256\\\":sha(observer)}\\nseen=set();files=0;raw_bytes=0;nested={}\\nnested_manifest_key=\\\"originals/strict-whole-wheel-pep517-388a-v1/completed-backend-work/manifest.json\\\"\\nnested_key=\\\"originals/strict-whole-wheel-pep517-388a-v1/completed-backend-work/original.tar.gz\\\"\\nnested_index=None\\nwith tarfile.open(A,\\\"r|gz\\\")as tf:\\n for member in tf:\\n  name=member.name.rstrip(\\\"/\\\")if member.isdir()else member.name\\n  assert name in expected and name not in seen,name\\n  seen.add(name);row=expected[name];assert member.mode==row[\\\"mode\\\"],name\\n  if row[\\\"kind\\\"]==\\\"directory\\\":assert member.isdir();continue\\n  if row[\\\"kind\\\"]==\\\"symlink\\\":assert member.issym()and member.linkname==row[\\\"target\\\"];continue\\n  assert member.isfile()and member.size==row[\\\"bytes\\\"]\\n  stream=tf.extractfile(member);h=hashlib.sha256();size=0\\n  if name==nested_key:\\n   assert nested_index is not None\\n   class Hashed:\\n    def read(self,n=-1):\\n     nonlocal_placeholder=0\\n     b=stream.read(n);h.update(b);sizes[0]+=len(b);return b\\n   sizes=[0];rdr=Hashed();nseen=set();nbytes=0;nfiles=0\\n   with tarfile.open(fileobj=rdr,mode=\\\"r|gz\\\")as nt:\\n    for q in nt:\\n     qname=q.name.rstrip(\\\"/\\\")if q.isdir()else q.name\\n     assert qname in nested_index and qname not in nseen,qname\\n     nseen.add(qname);qr=nested_index[qname];assert q.mode==qr[\\\"mode\\\"]\\n     if qr[\\\"kind\\\"]==\\\"directory\\\":assert q.isdir()\\n     elif qr[\\\"kind\\\"]==\\\"symlink\\\":assert q.issym()and q.linkname==qr[\\\"target\\\"]\\n     else:\\n      assert q.isfile()and q.size==qr[\\\"bytes\\\"]\\n      qf=nt.extractfile(q);qh=hashlib.sha256();qn=0\\n      while qb:=qf.read(1<<20):qh.update(qb);qn+=len(qb)\\n      assert qn==qr[\\\"bytes\\\"]and qh.hexdigest()==qr[\\\"sha256\\\"],qname\\n      nbytes+=qn;nfiles+=1\\n   while rdr.read(1<<20):pass\\n   size=sizes[0]\\n   assert nseen==set(nested_index)and len(nseen)==6810 and nfiles==6600 and nbytes==2304665866\\n   nested={\\\"entries\\\":len(nseen),\\\"regular_files\\\":nfiles,\\\"raw_bytes\\\":nbytes,\\\"complete\\\":True}\\n  elif member.size<=8<<20:\\n   raw=stream.read();h.update(raw);size=len(raw)\\n   if name.startswith(\\\"originals/\\\"):\\n    dest=O/\\\"selected-originals\\\"/name.removeprefix(\\\"originals/\\\")\\n    dest.parent.mkdir(mode=0o700,parents=True,exist_ok=True);dest.write_bytes(raw);dest.chmod(row[\\\"mode\\\"])\\n   if name==nested_manifest_key:\\n    assert sha(raw)==\\\"4f3f3f9aab0f4212b073dc7e0cbdc1e498e4df7857b3196e3675e0af457d4d8f\\\"\\n    nested_index=json.loads(raw)[\\\"files\\\"]\\n  else:\\n   while b:=stream.read(1<<20):h.update(b);size+=len(b)\\n  assert size==row[\\\"bytes\\\"]and h.hexdigest()==row[\\\"sha256\\\"],name\\n  files+=1;raw_bytes+=size\\nassert seen==set(expected)\\nassert ident(A.lstat())==ident(as0)\\nassert (O/\\\"manifest.json\\\").read_bytes()==manifest_raw\\nreport={\\\"status\\\":\\\"COMPLETE_OUTER_AND_NESTED_ORIGINALS_INDEPENDENT_READBACK_PASS\\\",\\\"source_head\\\":m[\\\"source_head\\\"],\\\"source_tree\\\":m[\\\"source_tree\\\"],\\\"outer_entries\\\":len(seen),\\\"outer_files\\\":files,\\\"outer_raw_bytes\\\":raw_bytes,\\\"archive_bytes\\\":as0.st_size,\\\"archive_sha256\\\":\\\"d32b4bf3af4dbd34c4a0eaa125e4a5197bcc43a894924b287cb18d38c02c021a\\\",\\\"manifest_sha256\\\":sha(manifest_raw),\\\"nested_backend\\\":nested,\\\"whole_wheel_qualified\\\":False,\\\"native_cold_pass\\\":True,\\\"original_17_plus_3_run\\\":False,\\\"machine112_run\\\":False,\\\"seconds\\\":time.monotonic()-start}\\n(O/\\\"mac-readback.json\\\").write_text(json.dumps(report,sort_keys=True,indent=2)+\\\"\\\\n\\\")\\nprint(json.dumps(report),flush=True)\\n\""))
(D/"selected-archive-read-observer.py").write_text(json.loads("\"from pathlib import Path,PurePosixPath\\nimport json,hashlib,tarfile,time\\nB=Path(\\\"/home/qian-qi/hia-strict-native-wheel-343c-rog-20261128-2ac5\\\");Q=B/\\\"strict-whole-wheel-pep517-388a-v1/completed-backend-work\\\";O=B/\\\"388a-first-failure-read-v1\\\";O.mkdir(mode=0o700)\\nraw=(Q/\\\"manifest.json\\\").read_bytes();j=json.loads(raw);rows=j[\\\"files\\\"];print(type(rows).__name__)\\nprint(json.dumps(list(rows)[:5] if isinstance(rows,dict)else rows[:3]))\\nif isinstance(rows,dict):wanted={k:v for k,v in rows.items() if \\\"source-entry\\\" in k or k in [\\\"cold.json\\\",\\\"cold.generations.json\\\"]}\\nelse:wanted={r[\\\"path\\\"]:r for r in rows if \\\"source-entry\\\" in r[\\\"path\\\"] or r[\\\"path\\\"] in [\\\"cold.json\\\",\\\"cold.generations.json\\\"]}\\nprint(json.dumps({\\\"wanted\\\":wanted}),flush=True)\\ncaptured={}\\nwith tarfile.open(Q/\\\"original.tar.gz\\\",\\\"r|gz\\\") as t:\\n for m in t:\\n  name=m.name[2:] if m.name.startswith(\\\"./\\\") else m.name\\n  if name not in wanted or not m.isfile():continue\\n  f=t.extractfile(m);data=f.read();dest=O/name;dest.parent.mkdir(parents=True,exist_ok=True);dest.open(\\\"xb\\\").write(data)\\n  meta={\\\"bytes\\\":len(data),\\\"sha256\\\":hashlib.sha256(data).hexdigest()};captured[name]=meta\\n  if \\\"source-entry\\\" in name and len(data)<65536:meta[\\\"text\\\"]=data.decode(\\\"utf8\\\",\\\"replace\\\")\\n  if name==\\\"cold.json\\\":\\n   d=json.loads(data);meta[\\\"scalars\\\"]={k:v for k,v in d.items() if isinstance(v,(str,int,float,bool))or v is None};meta[\\\"dictkeys\\\"]={k:len(v)for k,v in d.items()if isinstance(v,dict)}\\n  print(json.dumps({\\\"path\\\":name,**meta}),flush=True)\\n(O/\\\"readback.json\\\").write_text(json.dumps({\\\"manifest_sha256\\\":hashlib.sha256(raw).hexdigest(),\\\"captured\\\":captured},indent=2)+\\\"\\\\n\\\")\\n\""))

from pathlib import Path
import hashlib,io,json,os,stat,sys,tarfile,time,traceback
W=Path('/Users/qianqi/work/hia-ndu-release-member-names-20261128-2ac5')
O=W/'strict388a-complete-evidence-v1';O.mkdir(mode=0o700)
(O/'producer.py').write_text(sys.argv[1])
ROOTS={'388a':W/'strict388a-complete-failure-readback-v1','source-audit':W/'388a-ndu-source-resource-audit-v1'}
CAS=O/'cas';CAS.mkdir(mode=0o700);CHUNK=64<<20
HEAD='388ab2a578e7ed3be00bd3849ca22705edc9bfab'
TREE='c079f3724c503ca404b18c083ebb4a7d859a2335'
def sha(b):return hashlib.sha256(b).hexdigest()
def enc(v):return (json.dumps(v,sort_keys=True,indent=2)+'\n').encode()
def identity(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def digest(p):
 h=hashlib.sha256()
 with p.open('rb')as f:
  while b:=f.read(1<<20):h.update(b)
 return h.hexdigest()
ARCHIVES={
'388a/originals.tar.gz':{
 'bytes':2375914381,'sha256':'d32b4bf3af4dbd34c4a0eaa125e4a5197bcc43a894924b287cb18d38c02c021a',
 'index_path':ROOTS['388a']/'manifest.json',
 'index_sha256':'f1c4c1be89758e8dc299839f12d2ad6885eb965bd8b09d303bf852847826d657','prefix':'originals/'}
}
indexes={};lookup={}
for key,a in ARCHIVES.items():
 raw=a['index_path'].read_bytes();assert sha(raw)==a['index_sha256']
 j=json.loads(raw);indexes[key]=j
 for name,row in j['files'].items():
  if row['kind']=='file':
   lookup.setdefault((row['bytes'],row['sha256']),[]).append({'archive':key,'member':a['prefix']+name})
cas={};records={};before={};directories={};began=time.monotonic()
for alias,root in ROOTS.items():
 assert root.is_dir() and not root.is_symlink()
 for d,ds,fs in os.walk(root,followlinks=False):
  ds.sort();fs.sort();directory=Path(d);di=directory.lstat()
  assert stat.S_ISDIR(di.st_mode)
  relative=directory.relative_to(root).as_posix();dn=alias if relative=='.'else alias+'/'+relative
  directories[dn]={'mode':stat.S_IMODE(di.st_mode),'original_path':str(directory)}
  for name in ds:assert not (directory/name).is_symlink()
  for name in fs:
   p=directory/name;s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
   rel=alias+'/'+p.relative_to(root).as_posix();before[rel]=identity(s)
   h=hashlib.sha256()
   with p.open('rb')as f:
    assert identity(os.fstat(f.fileno()))==before[rel]
    while raw:=f.read(1<<20):h.update(raw)
    assert identity(os.fstat(f.fileno()))==before[rel]
   assert identity(p.lstat())==before[rel]
   records[rel]={'original_path':str(p),'bytes':s.st_size,'sha256':h.hexdigest(),'mode':stat.S_IMODE(s.st_mode),'physical_identity':before[rel]}
assert records and '388a/originals.tar.gz' in records
for rel,row in records.items():
 p=Path(row['original_path']);pair=(row['bytes'],row['sha256'])
 if row['bytes']>8<<20 and rel not in ARCHIVES:
  assert pair in lookup,('large original has no complete retained archive member',rel)
  choices=lookup[pair];preferred=[x for x in choices if x['archive'].split('/')[0]==rel.split('/')[0]]
  content={'kind':'complete_archive_member',**(preferred or choices)[0]}
 else:
  parts=[]
  with p.open('rb')as f:
   assert identity(os.fstat(f.fileno()))==before[rel]
   while raw:=f.read(CHUNK):
    key=sha(raw);size=len(raw);destination=CAS/key
    if key not in cas:
     with destination.open('xb')as out:out.write(raw)
     destination.chmod(0o400)
     cas[key]={'bytes':size,'sha256':key,'mode':0o400}
    else:assert cas[key]['bytes']==size
    parts.append({'sha256':key,'bytes':size})
   assert identity(os.fstat(f.fileno()))==before[rel]
  content={'kind':'exact_parts','parts':parts}
 assert identity(p.lstat())==before[rel]
 row['content']=content
for key,a in ARCHIVES.items():
 assert {k:records[key][k]for k in ('bytes','sha256')}=={k:a[k]for k in ('bytes','sha256')}
 assert records[key]['content']['kind']=='exact_parts'
manifest={'schema':'hepta.qa.strict388a-complete-originals-and-resource-inventory.v1','source_head':HEAD,'source_tree':TREE,
 'qualification_status':'388A_NATIVE_COLD_PASS_THEN_PEP517_NDU_SOURCE_OMISSION_FAIL',
 'whole_wheel_qualified':False,'machine112_qualified':False,'native_execution_performed_by_this_capture':False,
 'roots':{k:str(v)for k,v in ROOTS.items()},'files':records,'directories':directories,'cas':cas,
 'archives':{k:{'bytes':a['bytes'],'sha256':a['sha256'],'index_sha256':a['index_sha256'],'prefix':a['prefix']}for k,a in ARCHIVES.items()},
 'total_files':len(records),'total_raw_bytes':sum(x['bytes']for x in records.values()),
 'derived_large_records':sum(x['content']['kind']=='complete_archive_member'for x in records.values()),
 'all_original_files_remain':True,'source_dependency':'Complete actual 9818 input manifest plus immutable original 388a normal Git tree; fixed original whole run failed before the complete wheel. No new native execution is performed by this capture.'}
manifest_raw=enc(manifest);(O/'manifest.json').write_bytes(manifest_raw)
for key,row in cas.items():
 p=CAS/key;assert stat.S_IMODE(p.stat().st_mode)==0o400 and p.stat().st_size==row['bytes']and digest(p)==key
class PartStream:
 def __init__(self,parts):
  self.parts=iter(parts);self.f=None;self.h=hashlib.sha256();self.n=0
 def read(self,n=-1):
  if n<0:
   blocks=[]
   while b:=self.read(1<<20):blocks.append(b)
   return b''.join(blocks)
  out=[]
  while n:
   if self.f is None:
    try:r=next(self.parts)
    except StopIteration:break
    self.f=(CAS/r['sha256']).open('rb')
   b=self.f.read(n)
   if not b:self.f.close();self.f=None;continue
   out.append(b);self.h.update(b);self.n+=len(b);n-=len(b)
  return b''.join(out)
 def close(self):
  if self.f is not None:self.f.close();self.f=None
member_pins={}
for key,a in ARCHIVES.items():
 expected={a['prefix']+name:row for name,row in indexes[key]['files'].items()}
 if a['prefix']:
  mr=a['index_path'].read_bytes();ar=(ROOTS['388a']/'capture.py').read_bytes()
  expected.update({'MANIFEST.json':{'kind':'file','mode':0o400,'bytes':len(mr),'sha256':sha(mr)},
                   'ARCHIVE_OBSERVER.py':{'kind':'file','mode':0o400,'bytes':len(ar),'sha256':sha(ar)}})
 stream=PartStream(records[key]['content']['parts']);seen=set();total=0
 try:
  with tarfile.open(fileobj=stream,mode='r|gz')as tf:
   for m in tf:
    name=m.name.rstrip('/')if m.isdir()else m.name
    assert name in expected and name not in seen,(key,name);seen.add(name);e=expected[name]
    assert m.mode==e['mode'],(key,name,'mode')
    if e['kind']=='directory':assert m.isdir()
    elif e['kind']=='symlink':assert m.issym()and m.linkname==e['target']
    else:
     assert m.isfile()and m.size==e['bytes'];h=hashlib.sha256();n=0;f=tf.extractfile(m)
     while b:=f.read(1<<20):h.update(b);n+=len(b)
     assert n==e['bytes']and h.hexdigest()==e['sha256'],(key,name)
     member_pins[(key,name)]={'bytes':n,'sha256':h.hexdigest()};total+=n
  while stream.read(1<<20):pass
  assert seen==set(expected)and stream.n==a['bytes']and stream.h.hexdigest()==a['sha256']
 finally:stream.close()
 print('COMPLETE_RECONSTRUCTED_ARCHIVE_READBACK',key,len(seen),total,flush=True)
for rel,row in records.items():
 content=row['content']
 if content['kind']=='complete_archive_member':
  assert member_pins[(content['archive'],content['member'])]=={k:row[k]for k in('bytes','sha256')},rel
 else:
  h=hashlib.sha256();n=0
  for r in content['parts']:
   raw=(CAS/r['sha256']).read_bytes();assert len(raw)==r['bytes']and sha(raw)==r['sha256'];h.update(raw);n+=len(raw)
  assert n==row['bytes']and h.hexdigest()==row['sha256'],rel
 p=Path(row['original_path']);assert identity(p.lstat())==before[rel]and digest(p)==row['sha256']and identity(p.lstat())==before[rel],rel
assert (O/'manifest.json').read_bytes()==manifest_raw
readback={'schema':'hepta.qa.strict388a-originals-cas-readback.v1','status':'COMPLETE_CUSTODY_PASS_PRODUCT_FAILURES_UNCHANGED',
 'source_head':HEAD,'files':len(records),'raw_bytes':manifest['total_raw_bytes'],
 'manifest_sha256':sha((O/'manifest.json').read_bytes()),'cas_objects':len(cas),'cas_bytes':sum(v['bytes']for v in cas.values()),
 'archive_members_verified':len(member_pins),'derived_large_records':manifest['derived_large_records'],
 'all_original_file_bytes_modes_identities_unchanged':True,'native_execution':False,
 'whole_wheel_qualified':False,'machine112_qualified':False,'seconds':time.monotonic()-began}
(O/'readback.json').write_bytes(enc(readback))
print(json.dumps(readback,sort_keys=True),flush=True)

source=json.loads((ROOTS['388a']/'selected-originals/incoming-388a/source-manifest.json').read_bytes())
print("SOURCE_MANIFEST_SHAPE",json.dumps({"type":type(source).__name__,"keys":list(source)[:30],"files_type":type(source.get("files")).__name__ if isinstance(source,dict) else None,"sample":next(iter(source.get("files",{}).items())) if isinstance(source,dict) and isinstance(source.get("files"),dict) else None},sort_keys=True))
