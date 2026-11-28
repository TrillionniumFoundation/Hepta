"""Read every exact source-staging original, including all archived members."""
from pathlib import Path
import argparse,hashlib,json,stat,tarfile,time
MANIFEST="168e6cf9f4496a749cf63eb4c4bc7b3c8a018076d7f20b3b6d76785081e7cfe1"
def sha(raw):return hashlib.sha256(raw).hexdigest()
def identity(s):return(s.st_dev,s.st_ino,s.st_mode,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
def main():
 p=argparse.ArgumentParser();p.add_argument("--packet",type=Path,default=Path(__file__).resolve().parent);p.add_argument("--report",type=Path,required=True);a=p.parse_args()
 root=a.packet.resolve(strict=True);start=time.monotonic();mr=(root/"manifest.json").read_bytes()
 assert sha(mr)==MANIFEST
 m=json.loads(mr);cas=root/"cas";initial={}
 assert set(v.name for v in cas.iterdir())==set(m["cas"])
 for key,row in m["cas"].items():
  f=cas/key;s=f.lstat();assert stat.S_ISREG(s.st_mode)and s.st_nlink==1 and stat.S_IMODE(s.st_mode)==0o644
  raw=f.read_bytes();assert len(raw)==row["bytes"]and sha(raw)==key==row["sha256"]
  assert identity(f.lstat())==identity(s);initial[key]=identity(s)
 rows=m["files"];used=set()
 def record(name):
  row=rows[name];parts=[]
  for part in row["parts"]:
   pin=m["cas"][part["sha256"]];assert part["bytes"]==pin["bytes"];used.add(part["sha256"])
   parts.append((cas/part["sha256"]).read_bytes())
  raw=b"".join(parts);assert len(raw)==row["bytes"]and sha(raw)==row["sha256"];return raw
 for name,row in rows.items():
  assert not name.startswith("/")and all(v not in("","..",".")for v in name.split("/"))
  h=hashlib.sha256();total=0
  for part in row["parts"]:
   assert part["bytes"]==m["cas"][part["sha256"]]["bytes"];used.add(part["sha256"])
   raw=(cas/part["sha256"]).read_bytes();h.update(raw);total+=len(raw)
  assert total==row["bytes"]and h.hexdigest()==row["sha256"],name
 assert used==set(m["cas"])
 indexraw=record("runtime-originals/manifest.json")
 assert sha(indexraw)=="71862077c0ec9de3c7a57b1ac839e4a761efa4f41288fc2a327f4be2b631364f"
 index=json.loads(indexraw);expected={"originals/"+n:r for n,r in index["files"].items()}
 observer=record("runtime-originals/capture.py")
 assert sha(observer)=="bb04040c4ff595c16b594826ee5fb06fc0dbae78c1f47a76c4c7cbb03ab2b9f5"
 expected["MANIFEST.json"]={"kind":"file","bytes":len(indexraw),"sha256":sha(indexraw),"mode":0o400}
 expected["CAPTURE.py"]={"kind":"file","bytes":len(observer),"sha256":sha(observer),"mode":0o400}
 class Parts:
  def __init__(self,parts):self.parts=iter(parts);self.file=None;self.h=hashlib.sha256();self.size=0
  def read(self,n=-1):
   if n<0:
    chunks=[]
    while b:=self.read(1<<20):chunks.append(b)
    return b"".join(chunks)
   chunks=[]
   while n:
    if self.file is None:
     try:part=next(self.parts)
     except StopIteration:break
     self.file=(cas/part["sha256"]).open("rb")
    b=self.file.read(n)
    if not b:self.file.close();self.file=None;continue
    chunks.append(b);n-=len(b);self.size+=len(b);self.h.update(b)
   return b"".join(chunks)
  def close(self):
   if self.file is not None:self.file.close();self.file=None
 archive=rows["runtime-originals/originals.tar.gz"];stream=Parts(archive["parts"]);seen=set();count=0;total=0
 try:
  with tarfile.open(fileobj=stream,mode="r|gz")as tf:
   for v in tf:
    name=v.name.rstrip("/")if v.isdir()else v.name
    assert name in expected and name not in seen;seen.add(name);row=expected[name];assert v.mode==row["mode"]
    if row["kind"]=="directory":assert v.isdir()
    elif row["kind"]=="symlink":assert v.issym()and v.linkname==row["target"]
    else:
     assert v.isfile()and v.size==row["bytes"];h=hashlib.sha256();n=0;f=tf.extractfile(v)
     while b:=f.read(1<<20):h.update(b);n+=len(b)
     assert n==row["bytes"]and h.hexdigest()==row["sha256"],name
     count+=1;total+=n
  while stream.read(1<<20):pass
 finally:stream.close()
 assert seen==set(expected)and len(seen)==15222 and count==15061 and total==1293731678
 assert stream.size==archive["bytes"]==482181655 and stream.h.hexdigest()==archive["sha256"]=="e911b8dfde14320bba6cd851ff2f849996062301c39f03a8ec9a26bfbb890c2e"
 for name,pin in m["candidate_sources"].items():
  raw=record("candidate-source/"+name)
  assert len(raw)==pin["bytes"]and sha(raw)==pin["sha256"]
  q=index["files"]["component-v3/source/"+name]
  assert len(raw)==q["bytes"]and sha(raw)==q["sha256"]
 final=index["results"]["component-v3"]
 assert final["status"]=="PASS"and final["physical_inputs_unchanged"]is True
 assert final["original_installed_methods"]==17 and final["default_entries"]==3 and final["rank_mutation_controls"]==97
 assert final["whole_native_delivery_qualified"]is False and final["matching_current_cold"]is False
 assert index["results"]["component-v1"]["status"]=="FAIL"and index["results"]["installed-v2"]["status"]=="FAIL"
 controls=json.loads(record("host-controls-v2/terminal.json"))
 assert controls["returncode"]==0 and controls["source_unchanged"]is True
 for key,pin in initial.items():
  f=cas/key;assert identity(f.lstat())==pin and sha(f.read_bytes())==key
 assert(root/"manifest.json").read_bytes()==mr
 result={"status":"COMPLETE_SOURCE_COMPONENT_ORIGINALS_READBACK_PASS","manifest_sha256":MANIFEST,"logical_files":len(rows),"logical_bytes":sum(r["bytes"]for r in rows.values()),"cas_objects":len(initial),"cas_bytes":sum(r["bytes"]for r in m["cas"].values()),"archive_entries":len(seen),"archive_regular_files":count,"archive_raw_bytes":total,"candidate_sources":m["candidate_sources"],"source_controls":65,"component_methods":17,"default_entries":3,"mutation_controls":97,"whole_native_delivery_qualified":False,"machine112_qualified":False,"seconds":time.monotonic()-start}
 with a.report.open("x")as f:json.dump(result,f,sort_keys=True,indent=2);f.write("\n")
 print(json.dumps(result),flush=True)
 return 0
if __name__=="__main__":raise SystemExit(main())
