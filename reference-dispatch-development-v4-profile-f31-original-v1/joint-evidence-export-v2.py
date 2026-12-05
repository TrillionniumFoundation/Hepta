"""Export fixed original evidence through content-addressed Git blobs; no product code executes."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import base64,gzip,hashlib,json,os,stat,subprocess,sys,time,zipfile,zlib
BASE=Path("/home/alex/HeptaRuntimeTasks/hia-f31-source49-runtime-r11-data-export-a0c846c577cc-v2")
PRIOR=Path("/home/alex/HeptaRuntimeTasks/hia-f31-source49-runtime-r11-data-export-a0c846c577cc-v1")
R11=Path("/home/alex/HeptaRuntimeTasks/hia-r11-final-current-source-195-a0c846c577cc-v1/actual-original-195.zip")
ZIP=Path("/home/alex/HeptaRuntimeTasks/hia-f31-source49-original-retention-a0c846c577cc-v1/original.zip")
VM=Path("/home/alex/HeptaRuntimeTasks/hia-source49-reference-v4-profile-a0c846c577cc-v1/evidence")
REPO="repos/TrillionniumFoundation/Hepta"
FIELDS=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def wire(v):return (json.dumps(v,indent=2,sort_keys=True,ensure_ascii=True,allow_nan=False)+"\n").encode()
def attrs(p):
 s=p.lstat();assert stat.S_ISREG(s.st_mode) and s.st_nlink==1
 return {k:str(getattr(s,k)) for k in FIELDS}
captures={}
def read(p):
 before=attrs(p);raw=p.read_bytes();assert attrs(p)==before
 captures[str(p)]={"pin":pin(raw),"nine_fields":before}
 return raw
def save(name,raw):
 p=BASE/name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 with p.open("xb") as f:assert f.write(raw)==len(raw);f.flush();os.fsync(f.fileno())
 assert p.read_bytes()==raw
 return pin(raw)
def api(args,data,name):
 result=subprocess.run(["/usr/bin/gh","api",*args],input=data,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=90,check=False)
 save(name+".api.stdout",result.stdout);save(name+".api.stderr",result.stderr)
 assert result.returncode==0 and result.stderr==b"",("Git data API failed; exact streams retained",result.returncode,name)
 return result.stdout
def one(row):
 name,raw,origin=row
 expected=pin(raw);path=BASE/name
 assert path.read_bytes()==raw
 previous=PRIOR/(name+".created.json")
 if previous.exists():
  created=read(previous);reused=True
 else:
  created=api(["--method","POST",REPO+"/git/blobs","--input","-"],wire({"content":raw.decode("ascii"),"encoding":"utf-8"}),name);reused=False
 response=json.loads(created);assert response["sha"]==expected["git_blob"]
 save(name+".created.json",created)
 return {"file":name,**expected,"origin":origin,"created":True,"reused_previous_successful_create":reused,"full_fresh_read_equal":False,"required_fresh_reader":"GitHub connector fetch_blob entire UTF-8 carrier; then full reconstruct CRC/SHA"}
def main():
 started=time.monotonic_ns();assert not BASE.exists();BASE.mkdir(mode=0o700)
 source=sys.stdin.buffer.read();assert source.decode()==sys.orig_argv[-1]
 reader=save("reader.py",source)
 artifact=read(ZIP);assert len(artifact)==9091301 and hashlib.sha256(artifact).hexdigest()=="bcc7ecdd574696de2bdab261ad0adcffdff6e15616934c9ee7f4512ce6d6c39d"
 runtime=read(R11);assert len(runtime)==10350006 and hashlib.sha256(runtime).hexdigest()=="db2639c76e15678733d8596f0a95cb7416a6bd73baa5adef5ce49a24664d2aed"
 r11_members=[]
 with zipfile.ZipFile(R11) as z:
  entries=z.infolist();assert 0<len(entries)<=100000 and sum(x.file_size for x in entries)<=16<<30
  seen=set()
  for info in entries:
   assert info.filename not in seen and not info.flag_bits&1;seen.add(info.filename)
   digest=hashlib.sha256();git=hashlib.sha1(b"blob "+str(info.file_size).encode()+b"\0");size=0;crc=0
   with z.open(info) as stream:
    while True:
     block=stream.read(1<<20)
     if not block:break
     size+=len(block);digest.update(block);git.update(block);crc=zlib.crc32(block,crc)
   assert size==info.file_size and crc==info.CRC
   r11_members.append({"path":info.filename,"bytes":size,"sha256":digest.hexdigest(),"git_blob":git.hexdigest(),"zip_crc32":"%08x"%crc,"compressed_bytes":info.compress_size,"compression":info.compress_type,"header_offset":info.header_offset,"date_time":list(info.date_time),"directory":info.is_dir(),"flag_bits":info.flag_bits,"external_attributes":info.external_attr,"internal_attributes":info.internal_attr})
 r11_inventory=wire({"original_zip":pin(runtime),"all_members":r11_members,"all_member_bytes_crc_sha_git_verified":True,"archive_members_executed":False,"original_195_failure_unchanged":True})
 save("r11-all-raw-members.json",r11_inventory)
 before=read(VM/"source-before.json.gz");after=read(VM/"source-after.json.gz")
 assert before==after and len(before)==781736 and hashlib.sha256(before).hexdigest()=="8698b86d001af81eeefe60dffda2e573c1a0507abc0313640334516e31982503"
 decoded=gzip.decompress(before)
 assert len(decoded)==4873319 and hashlib.sha256(decoded).hexdigest()=="0d7d30ec1f3bd8ef52fa50f1173e346154a15979d3ed3266ff086973ad45b47d"
 objects=[("f31-original.zip",artifact),("vm4-source-before-and-after.json.gz",before),("r11-original-195-failure.zip",runtime),("r11-all-raw-members.json",r11_inventory)]
 rows=[]
 for name,raw in objects:
  for i,start in enumerate(range(0,len(raw),524288)):
   part=raw[start:start+524288];carrier=base64.b64encode(part)+b"\n";target="carriers/"+name+"."+str(i).zfill(4)+".base64"
   save(target,carrier);rows.append((target,carrier,{"file":name,"offset":start,"part":pin(part),"whole":pin(raw)}))
 profile=read(VM/"observation/complete-profile.json")
 assert len(profile)==989357 and hashlib.sha256(profile).hexdigest()=="f7f7ebe816b5ebf0fa70c53184a0d64ed567358dd166f2fa3e06a2bf8d1b4978"
 save("complete-profile.json",profile);rows.append(("complete-profile.json",profile,{"file":"vm4-complete-profile.json","whole":pin(profile)}))
 pstats=read(VM/"observation/complete-profile.pstats")
 assert len(pstats)==146627 and hashlib.sha256(pstats).hexdigest()=="f8a00e13e88a36e10549ec1bee7c46055a3be7c21eb5d667afb67c6fca99f2ec"
 carrier=base64.b64encode(pstats)+b"\n";save("complete-profile.pstats.base64",carrier);rows.append(("complete-profile.pstats.base64",carrier,{"file":"vm4-complete-profile.pstats","whole":pin(pstats)}))
 with ThreadPoolExecutor(max_workers=3) as pool:results=list(pool.map(one,rows))
 for path,expected in list(captures.items()):
  raw=read(Path(path));assert captures[path]==expected
 manifest={"schema":"hepta.f31-source49-vm4-runtime-r11-complete-data-export.v2","reader":reader,"reconstructable_objects":[{"file":name,**pin(raw)} for name,raw in objects],"carriers_and_raw_blobs":results,"source_captures":captures,"all_input_bytes_and_nine_fields_unchanged":True,"all_blobs_full_fresh_read_equal":False,"fresh_reads_pending":True,"prior_GET_failure_preserved":True,"subsequent_same_GET_returned_0_not_retroactive_cause_classification":True,"no_product_or_test_executed":True,"functional_refs_changed":False,"elapsed_ns":str(time.monotonic_ns()-started)}
 p=save("manifest.json",wire(manifest))
 print(json.dumps({"manifest":p,"files":len(results),"elapsed_ns":manifest["elapsed_ns"]}),flush=True)
if __name__=="__main__":main()
