"""Copy fixed source bytes for isolated normal author work; no source imports."""
from pathlib import Path
import gzip,hashlib,json,os,time
ROOT=Path("/tmp/hepta-current-cold-wide-chunks-001")
SOURCE=Path("/tmp/hia-current-core-normal-consumer-recovery-002/source")
MAP=Path("/tmp/hepta-native-continuation-38b4-current-cold-original-001/readback/members/observation/SOURCE_BEFORE.json.gz")
def pin(b):
 return {"bytes":len(b),"git_blob":hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest(),"sha256":hashlib.sha256(b).hexdigest()}
def main():
 start=time.monotonic();mapping=MAP.read_bytes();assert pin(mapping)["git_blob"]=="179cc357d5134a14c020aa7c30110be522291d20"
 rows=json.loads(gzip.decompress(mapping));assert len(rows)==11353
 selected=[r for r in rows if r["path"].endswith(".py") and r["path"].split("/")[0] in ("tools","hepta")]
 good=[];missing=[]
 for r in selected:
  p=SOURCE/r["path"]
  if not p.is_file():missing.append(r|{"reason":"absent"});continue
  before=p.stat();b=p.read_bytes();after=p.stat();assert (before.st_dev,before.st_ino,before.st_mtime_ns,before.st_ctime_ns,before.st_size)==(after.st_dev,after.st_ino,after.st_mtime_ns,after.st_ctime_ns,after.st_size)
  if pin(b)!={k:r[k] for k in ("bytes","git_blob","sha256")}:missing.append(r|{"reason":"different","observed":pin(b)});continue
  q=ROOT/"reference"/r["path"];q.parent.mkdir(parents=True,exist_ok=True);q.open("xb").write(b);os.chmod(q,0o644)
  assert q.read_bytes()==b;good.append({k:r[k] for k in ("path","bytes","git_blob","sha256")})
 result={"schema":"hepta.audit.fixed-author-source-copy.v1","source_head":"1900c0382b5bd5a4fd4dc6d39f94f0c3a46b17b0","source_snapshot":pin(mapping),"copied":good,"missing":missing,"source_imports":0,"native_calls":0,"seconds":time.monotonic()-start}
 (ROOT/"SOURCE_COPY.json").open("x").write(json.dumps(result,indent=2,sort_keys=True)+"\n")
 print(json.dumps({"copied":len(good),"copied_bytes":sum(r["bytes"] for r in good),"missing":missing,"seconds":result["seconds"]},sort_keys=True))
if __name__=="__main__":main()
