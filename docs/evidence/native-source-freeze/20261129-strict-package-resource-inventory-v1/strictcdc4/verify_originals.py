from pathlib import Path
import argparse,hashlib,json,os,stat,subprocess,tarfile,time
HEAD='cdc4f9a918436ed06ae6a1c92ff21dbb7016f629'
TREE='8b5e5e19108389cb173b7add1d191ba2618c53b6'
MANIFEST='85c9db92d6d255ca5abb0daa0677fd5d76c7e9a9a4f4074b0736071935ecc943'
def sha(raw):return hashlib.sha256(raw).hexdigest()
def ident(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def main():
 p=argparse.ArgumentParser();p.add_argument('--packet',type=Path,default=Path(__file__).resolve().parent);p.add_argument('--repository',type=Path,required=True);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
 root=a.packet.resolve(strict=True);cas=root/'cas';start=time.monotonic()
 raw=(root/'manifest.json').read_bytes();assert sha(raw)==MANIFEST
 m=json.loads(raw);assert m['source_head']==HEAD and m['source_tree']==TREE
 rows=m['files'];assert len(rows)==m['total_files']==83
 assert sum(x['bytes']for x in rows.values())==m['total_raw_bytes']==1304054293
 assert m['whole_wheel_qualified']is False and m['machine112_qualified']is False
 assert set(x.name for x in cas.iterdir())==set(m['cas'])
 initial={}
 for key,r in m['cas'].items():
  f=cas/key;s=f.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==r['mode']==0o400
  b=f.read_bytes();assert len(b)==r['bytes']and sha(b)==r['sha256']==key and ident(f.lstat())==ident(s)
  initial[key]=ident(s)
 def record(key):
  r=rows[key];c=r['content'];assert c['kind']=='exact_parts'
  b=b''.join((cas/v['sha256']).read_bytes()for v in c['parts'])
  assert len(b)==r['bytes']and sha(b)==r['sha256'];return b
 used=set()
 for key,r in rows.items():
  assert not key.startswith('/')and all(x not in ('','.','..')for x in key.split('/'))
  c=r['content']
  if c['kind']=='exact_parts':
   h=hashlib.sha256();n=0
   for v in c['parts']:
    e=m['cas'][v['sha256']];assert v['bytes']==e['bytes'];used.add(v['sha256'])
    b=(cas/v['sha256']).read_bytes();h.update(b);n+=len(b)
   assert n==r['bytes']and h.hexdigest()==r['sha256'],key
  else:assert c['kind']=='complete_archive_member'and c['archive']in m['archives']
 assert used==set(m['cas'])
 class Parts:
  def __init__(self,parts):self.parts=iter(parts);self.f=None;self.h=hashlib.sha256();self.n=0
  def read(self,n=-1):
   if n<0:
    out=[]
    while b:=self.read(1<<20):out.append(b)
    return b''.join(out)
   out=[]
   while n:
    if self.f is None:
     try:v=next(self.parts)
     except StopIteration:break
     self.f=(cas/v['sha256']).open('rb')
    b=self.f.read(n)
    if not b:self.f.close();self.f=None;continue
    self.h.update(b);self.n+=len(b);n-=len(b);out.append(b)
   return b''.join(out)
  def close(self):
   if self.f is not None:self.f.close();self.f=None
 memberpins={};counts={};nested_counts={}
 for key,r in m['archives'].items():
  indexkey='cdc4/manifest.json'
  indexraw=record(indexkey);assert sha(indexraw)==r['index_sha256'];index=json.loads(indexraw)
  expected={r['prefix']+k:v for k,v in index['files'].items()}
  if r['prefix']:
   observer=record('cdc4/archive-observer.py')
   expected.update({'MANIFEST.json':{'kind':'file','mode':0o400,'bytes':len(indexraw),'sha256':sha(indexraw)},
    'ARCHIVE_OBSERVER.py':{'kind':'file','mode':0o400,'bytes':len(observer),'sha256':sha(observer)}})
  stream=Parts(rows[key]['content']['parts']);seen=set()
  try:
   with tarfile.open(fileobj=stream,mode='r|gz')as tf:
    for v in tf:
     name=v.name.rstrip('/')if v.isdir()else v.name
     assert name in expected and name not in seen;seen.add(name);e=expected[name];assert v.mode==e['mode']
     if e['kind']=='directory':assert v.isdir()
     elif e['kind']=='symlink':assert v.issym()and v.linkname==e['target']
     else:
      assert v.isfile()and v.size==e['bytes'];h=hashlib.sha256();n=0;f=tf.extractfile(v)
      if name=='originals/strict-whole-wheel-pep517-cdc4-v1/completed-backend-work/original.tar.gz':
       nr=record('cdc4/selected-originals/strict-whole-wheel-pep517-cdc4-v1/completed-backend-work/manifest.json')
       assert sha(nr)=='fe0245cf4a7c3fec90157196176288bb721baaa18ce4f3e832a977942a1b7d88'
       nm=json.loads(nr);ne=nm['files'];assert len(ne)==6268
       class Hashed:
        def read(self,amount=-1):
         nonlocal n
         b=f.read(amount);h.update(b);n+=len(b);return b
       nrdr=Hashed();ns=set();nb=0;nf=0
       with tarfile.open(fileobj=nrdr,mode='r|gz')as nt:
        for q in nt:
         qname=q.name.rstrip('/')if q.isdir()else q.name
         assert qname in ne and qname not in ns;ns.add(qname);qe=ne[qname]
         assert q.mode==qe['mode']
         if qe['kind']=='directory':assert q.isdir()
         elif qe['kind']=='symlink':assert q.issym()and q.linkname==qe['target']
         else:
          assert q.isfile()and q.size==qe['bytes'];qh=hashlib.sha256();qn=0;qf=nt.extractfile(q)
          while qb:=qf.read(1<<20):qh.update(qb);qn+=len(qb)
          assert qn==qe['bytes']and qh.hexdigest()==qe['sha256'];nb+=qn;nf+=1
       while nrdr.read(1<<20):pass
       assert ns==set(ne)and nf==6077 and nb==2141007027
       nested_counts[name]={'entries':len(ns),'regular_files':nf,'bytes':nb}
      else:
       while b:=f.read(1<<20):h.update(b);n+=len(b)
      assert n==e['bytes']and h.hexdigest()==e['sha256']
      memberpins[(key,name)]={'bytes':n,'sha256':h.hexdigest()}
   while stream.read(1<<20):pass
   assert seen==set(expected)and stream.n==r['bytes']and stream.h.hexdigest()==r['sha256']
  finally:stream.close()
  counts[key]=len(seen)
 for key,r in rows.items():
  c=r['content']
  if c['kind']=='complete_archive_member':assert memberpins[(c['archive'],c['member'])]=={k:r[k]for k in('bytes','sha256')}
 source=json.loads(record('cdc4/selected-originals/incoming-cdc4/source-manifest.json'));assert len(source)==9569
 env={**os.environ,'GIT_NO_LAZY_FETCH':'1','GIT_OPTIONAL_LOCKS':'0'}
 def git(*args):return subprocess.check_output(['git','-C',str(a.repository),*args],env=env)
 assert git('rev-parse',HEAD+'^{tree}').decode().strip()==TREE
 tree={}
 for entry in git('ls-tree','-r','-z',HEAD).split(b'\0'):
  if not entry:continue
  header,name=entry.split(b'\t',1);mode,kind,oid=header.decode().split();assert kind=='blob'
  tree[name.decode()]={'git_blob':oid,'mode':0o755 if mode=='100755'else 0o644}
 assert set(tree)==set(source)
 blobs={}
 for name,r in source.items():
  assert all(tree[name][k]==r[k]for k in('git_blob','mode'))
  pin={k:r[k]for k in('bytes','sha256')};oid=r['git_blob'];assert oid not in blobs or blobs[oid]==pin;blobs[oid]=pin
 child=subprocess.Popen(['git','-C',str(a.repository),'cat-file','--batch'],env=env,stdin=subprocess.PIPE,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 try:
  for oid,r in sorted(blobs.items()):
   child.stdin.write((oid+'\n').encode());child.stdin.flush()
   header=child.stdout.readline().decode().split();assert header[:2]==[oid,'blob']
   size=int(header[2]);h=hashlib.sha256();g=hashlib.sha1(b'blob '+str(size).encode()+b'\0');remaining=size
   while remaining:
    b=child.stdout.read(min(1<<20,remaining));assert b;h.update(b);g.update(b);remaining-=len(b)
   assert child.stdout.read(1)==b'\n'
   assert size==r['bytes']and h.hexdigest()==r['sha256']and g.hexdigest()==oid
  child.stdin.close();child.wait(timeout=30);assert child.returncode==0 and not child.stderr.read()
 finally:
  if child.poll()is None:child.kill();child.wait()
 assert (root/'manifest.json').read_bytes()==raw
 for key,r in m['cas'].items():
  f=cas/key;assert ident(f.lstat())==initial[key]
  b=f.read_bytes();assert len(b)==r['bytes']and sha(b)==key and ident(f.lstat())==initial[key]
 result={'status':'PORTABLE_COMPLETE_ORIGINALS_AND_ALL_SOURCE_GIT_BLOBS_PASS','qualification_status':m['qualification_status'],
 'source_head':HEAD,'source_tree':TREE,'source_files':len(source),'unique_source_blobs':len(blobs),
 'manifest_sha256':MANIFEST,'logical_files':len(rows),'logical_bytes':m['total_raw_bytes'],'cas_objects':len(m['cas']),
 'cas_bytes':sum(r['bytes']for r in m['cas'].values()),'archive_members':counts,'nested_archives':nested_counts,'native_execution':False,
 'whole_wheel_qualified':False,'machine112_qualified':False,'seconds':time.monotonic()-start}
 with a.report.open('x')as f:json.dump(result,f,sort_keys=True,indent=2);f.write('\n')
 print(json.dumps(result,sort_keys=True))
if __name__=='__main__':main()
