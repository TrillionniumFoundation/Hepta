import hashlib,json,os,pathlib,stat
root=pathlib.Path('/home/qq/hia-main-controls-7be5-20261205')
selected=[]
for folder in ('execution-v1','source-controls-v1','source-controls-v2','source-controls-v3'):
 d=root/folder
 for p in sorted(d.iterdir()):
  if p.suffix in ('.json','.log'):selected.append(p)
for folder in ('normal-author-v1','normal-author-v2'):
 d=root/folder
 for p in sorted(d.iterdir()):
  if p.is_file() and p.suffix in ('.json','.stdout','.stderr','.trace'):selected.append(p)
d=root/'normal-author-v2'
for relative in ('preseed/report.json','preparation/report.json','preparation-products/report.json','source-input/report.json','preparation/before-source-pins.json','preparation/after-source-pins.json'):
 selected.append(d/relative)
for p in sorted((d/'preparation').rglob('*')):
 if p.is_file() and p.suffix in ('.stdout','.stderr','.trace','.command.json'):selected.append(p)
files={};total=0
def stamp(s):return (s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
for p in sorted(set(selected)):
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
 try:
  a=os.fstat(fd);assert stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_size<=2<<20
  chunks=[];left=a.st_size
  while left:
   part=os.read(fd,min(65536,left));assert part
   chunks.append(part);left-=len(part)
  assert not os.read(fd,1);raw=b''.join(chunks);b=os.fstat(fd)
  assert stamp(a)==stamp(b)==stamp(p.stat(follow_symlinks=False))
 finally:os.close(fd)
 text=raw.decode('utf8');total+=len(raw);assert total<=16<<20
 name=p.relative_to(root).as_posix()
 files[name]={'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'physical':list(stamp(a)),'text':text}
report={'schema':'hia.main-control-complete-public-capture-export.v1','raw_original_captures':True,'files':files,'total_bytes':total,'source_only_commit':'bd8d7d1d85a704ad44e3b0635a81f16c70d27078','native_whole_qualified':False}
p=root/'PUBLIC-CAPTURES-v1.json'
raw=(json.dumps(report,sort_keys=True,ensure_ascii=False,indent=2)+'\n').encode()
with p.open('xb') as f:f.write(raw)
print(json.dumps({'path':str(p),'bytes':len(raw),'sha256':hashlib.sha256(raw).hexdigest(),'count':len(files),'total_bytes':total,'files':[{ 'path':n,'bytes':r['bytes'],'sha256':r['sha256']} for n,r in files.items()]},sort_keys=True))
