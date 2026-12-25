"""Lossless complete original cold output archive; independent mode/byte readback."""
import argparse,hashlib,json,os,pathlib,stat,tarfile
p=argparse.ArgumentParser();p.add_argument('--source',type=pathlib.Path,required=True);p.add_argument('--archive',type=pathlib.Path,required=True);p.add_argument('--receipt',type=pathlib.Path,required=True);a=p.parse_args()
r=a.source.resolve();members=[r/'classic.json',r/'classic.cold'];assert all(x.exists() for x in members)
allp=[members[0],members[1],*sorted(members[1].rglob('*'))]
def sha(p):return hashlib.file_digest(p.open('rb'),'sha256').hexdigest()
rows={}
for q in allp:
 n=q.relative_to(r).as_posix();s=q.lstat()
 if stat.S_ISREG(s.st_mode):rows[n]={'kind':'file','bytes':s.st_size,'mode':stat.S_IMODE(s.st_mode),'sha256':sha(q)}
 elif stat.S_ISDIR(s.st_mode):rows[n]={'kind':'dir','mode':stat.S_IMODE(s.st_mode)}
 else:raise ValueError('unexpected raw entry '+n)
assert not a.archive.exists()
with tarfile.open(a.archive,'w:gz',compresslevel=1,dereference=False) as t:
 for q in allp:t.add(q,arcname=q.relative_to(r).as_posix(),recursive=False)
seen=set();nbytes=nfiles=0
with tarfile.open(a.archive,'r:gz') as t:
 for m in t:
  assert m.name not in seen and m.name in rows,m.name
  seen.add(m.name);e=rows[m.name];q=r/m.name;assert m.mode==e['mode'],m.name
  if e['kind']=='file':
   assert m.isfile() and m.size==e['bytes'] and hashlib.file_digest(t.extractfile(m),'sha256').hexdigest()==e['sha256']==sha(q),m.name
   nfiles+=1;nbytes+=m.size
  else:assert m.isdir()
assert seen==set(rows)
j={'status':'EXACT_COMPLETE_ACTUAL_COLD_NEGATIVE_ARCHIVE_READBACK','archive_sha256':sha(a.archive),'archive_bytes':a.archive.stat().st_size,'members':len(rows),'regular_files':nfiles,'raw_file_bytes':nbytes,'every_actual_byte_mode_and_path_verified':True,'source_archive_preserved':True,'archive_uploaded_to_github':False,'rows':rows}
a.receipt.write_text(json.dumps(j,sort_keys=True,separators=(',',':'))+'\n');print(json.dumps({k:v for k,v in j.items() if k!='rows'},sort_keys=True))
