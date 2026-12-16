import hashlib,json,os,pathlib,stat,zipfile
p=pathlib.Path("/home/qq/hepta-audit-38b4/ndu-49727016006-readback2/original.zip")
fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
with os.fdopen(fd,"rb") as f:
 a=os.fstat(f.fileno()); assert stat.S_ISREG(a.st_mode) and a.st_nlink==1
 h=hashlib.sha256()
 while True:
  b=f.read(1024*1024)
  if not b: break
  h.update(b)
 assert a.st_size==71519110 and h.hexdigest()=="fc45ee2aa9d3fb29ff7c8551124747a9b4a58b71310d4e22d3701bc54eb4c760"
 f.seek(0)
 with zipfile.ZipFile(f) as z:
  names=z.namelist(); assert len(names)==len(set(names))==267
  rb=z.read("product/report.json"); r=json.loads(rb)
  relevant=[{"path":i.filename,"bytes":i.file_size,"crc32":i.CRC,"mode":i.external_attr>>16} for i in z.infolist() if ("B0" in i.filename or any("B"+str(n) in i.filename for n in (1,2,3)) or i.filename.endswith("compiler-bootstrap/report.json"))]
  result={"schema":"hia-ndu-generations-original-inventory-v1","zip_bytes":a.st_size,"zip_sha256":h.hexdigest(),"report":{"bytes":len(rb),"sha256":hashlib.sha256(rb).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(rb)).encode()+b"\0"+rb).hexdigest()},"compiler":r["compiler"],"compiler_generations":r["compiler_generations"],"compile_receipts":r["compile_receipts"],"independent_seed_report":r["independent_seed_report"],"members":relevant,"project_imported":False,"native_executed":False}
  b=os.fstat(f.fileno()); c=p.lstat()
  stamp=lambda s:(s.st_dev,s.st_ino,s.st_size,s.st_mtime_ns,s.st_ctime_ns,s.st_mode,s.st_nlink)
  assert stamp(a)==stamp(b)==stamp(c)
print(json.dumps(result,sort_keys=True,indent=2))
