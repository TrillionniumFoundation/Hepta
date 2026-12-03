from pathlib import Path
import os,json,hashlib,time,subprocess,shlex,tarfile,stat,shutil
from compression import zstd
os.umask(0o077);started=time.monotonic_ns()
root=Path("/Users/qianqi/HeptaRuntimeTasks/hia-common-E-original-independent-20261203-2c4ada-v1");root.mkdir(mode=0o700)
remote="/home/qian-qi/HeptaRuntimeTasks/hia-common-E-originals-20261203-2c4ada-v1"
expected={
 "INDEX.json":(4487969,"a0ce5bf8a3e4bdae2d81bce00ef3fcfe94657f1029d41c081f74e2861c00fffe"),
 "REPORT.json":(1049,"5bbb1e041d70970b43d7d58a161c03786cc01b4bd6e6be850156999bcb62e0a1"),
 "READBACK-v2.json":(111284,"c093963fdc68b78327800c90a11bee90cc5d47985811858ede7fb6a93ef6976b"),
 "REENCODING-v3.json":(1307,"deec403a8ebbb6c183926e980eb553b06bb25c6086879f1db0fb51d396c0aac7"),
 "campaign-E-originals.tar.zst":(1004198333,"9ff337a5301e214dbcf40f18464f380b9510180f84bbb92ea12aaf2fecaf1f5f")}
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def filepin(p):
 h=hashlib.sha256();n=0
 with p.open("rb") as f:
  while b:=f.read(1<<20):h.update(b);n+=len(b)
 return {"bytes":n,"sha256":h.hexdigest()}
def need(v,m):
 if not v:raise ValueError(m)
def strict(raw):
 def pairs(rows):
  d={}
  for k,v in rows:need(k not in d,"duplicate JSON key");d[k]=v
  return d
 return json.loads(raw,object_pairs_hook=pairs,parse_constant=lambda x:(_ for _ in ()).throw(ValueError(x)))
report={"schema":"hepta.common-E-independent-original-failure-custody.v1","status":"HOLD","original_parent_status":"HOLD","product_reexecuted":False,"original_ROG_tree_modified":False,"commands":[]}
try:
 need(shutil.disk_usage(root).free>2*(1<<30),"independent artifact capacity")
 for name,(size,digest) in expected.items():
  argv=["/usr/bin/ssh","-T","-o","BatchMode=yes","-o","ConnectTimeout=8","-o","StrictHostKeyChecking=yes","-o","ForwardAgent=no","rog",shlex.join(["/bin/cat","--",remote+"/"+name])]
  begin=time.monotonic_ns()
  with (root/name).open("xb") as stdout,(root/(name+".ssh.stderr")).open("xb") as stderr:
   p=subprocess.run(argv,stdout=stdout,stderr=stderr,timeout=600)
   stdout.flush();os.fsync(stdout.fileno());stderr.flush();os.fsync(stderr.fileno())
  observed=filepin(root/name);errors=filepin(root/(name+".ssh.stderr"))
  report["commands"].append({"argv":argv,"returncode":p.returncode,"wall_ns":time.monotonic_ns()-begin,"stdout":observed,"stderr":errors})
  need(p.returncode==0 and errors["bytes"]==0 and observed=={"bytes":size,"sha256":digest},"full original transfer: "+name)
 index=strict((root/"INDEX.json").read_bytes());nodes=index["nodes"];rows={"campaign-E-v1/"+x["path"]:x for x in nodes}
 need(len(rows)==len(nodes)==9395,"closed complete original inventory")
 original=strict((root/"READBACK-v2.json").read_bytes());reencoding=strict((root/"REENCODING-v3.json").read_bytes())
 need(original["status"]=="PASS_COMPLETE_ORIGINAL_FAILURE_CUSTODY" and original["original_parent_status"]=="HOLD","original receipt scope")
 seen=set();verified={};logical=0;payload=0;hardlinks=[]
 class Counted:
  def __init__(self,stream):self.stream=stream;self.bytes=0;self.sha=hashlib.sha256()
  def read(self,n=-1):
   b=self.stream.read(n);self.bytes+=len(b);self.sha.update(b);return b
 with zstd.open(root/"campaign-E-originals.tar.zst","rb") as decoded:
  counted=Counted(decoded)
  with tarfile.open(fileobj=counted,mode="r|") as tar:
   for member in tar:
    need(member.name in rows and member.name not in seen,"unexpected original member");seen.add(member.name);row=rows[member.name]
    need((member.mode,member.uid,member.gid)==(stat.S_IMODE(row["stat"][2]),row["stat"][3],row["stat"][4]),"original archived metadata")
    if row["kind"]=="file":
     wanted={k:row[k] for k in ("bytes","sha256")}
     if member.islnk():
      need(member.linkname in verified and member.linkname in rows,"prior complete original hardlink target")
      need(row["stat"][:2]==rows[member.linkname]["stat"][:2] and row["stat"][5]>1,"original physical hardlink binding")
      need(verified[member.linkname]==wanted,"original hardlink content binding")
      hardlinks.append({"path":member.name,"target":member.linkname,**wanted})
     else:
      need(member.isfile(),"ordinary original file representation")
      stream=tar.extractfile(member);h=hashlib.sha256();n=0
      while b:=stream.read(1<<20):h.update(b);n+=len(b)
      need({"bytes":n,"sha256":h.hexdigest()}==wanted,"complete original bytes: "+member.name);payload+=n
     verified[member.name]=wanted;logical+=wanted["bytes"]
    elif row["kind"]=="directory":need(member.isdir(),"original directory representation")
    else:need(member.issym() and member.linkname==row["target"],"original symbolic link representation")
  while counted.read(1<<20):pass
  decoded_pin={"bytes":counted.bytes,"sha256":counted.sha.hexdigest()}
 need(seen==set(rows) and len(verified)==9051 and logical==12786324013 and len(hardlinks)==10,"complete original content counts")
 need(decoded_pin=={"bytes":9804584960,"sha256":"23c6e0065d4205d55df1a08aa7897e24b0898636a6d32583ff3c760d1b160b3b"},"byte-exact original tar after independent decompression")
 need(verified["campaign-E-v1/acceptance/report.json"]=={"bytes":139149,"sha256":"4e4aa180f72db7c683e9b05db1785e8ffa9575f8cd5d95261a4c656b4eb02e16"},"unchanged original failed acceptance")
 need(filepin(root/"campaign-E-originals.tar.zst")=={"bytes":1004198333,"sha256":"9ff337a5301e214dbcf40f18464f380b9510180f84bbb92ea12aaf2fecaf1f5f"},"independent archive unchanged")
 report.update(status="PASS_COMPLETE_INDEPENDENT_ORIGINAL_FAILURE_CUSTODY",nodes=len(nodes),regular_files=len(verified),actual_member_payload_bytes_read=payload,logical_original_regular_bytes=logical,hardlinks=hardlinks,decoded_original_tar=decoded_pin,zstd_full_eof_verified=True,original_gzip_preserved_on_ROG=True,complete_original_acceptance_report=verified["campaign-E-v1/acceptance/report.json"],whole_delivery_qualified=False)
except Exception as e:
 import traceback
 report["error"]=type(e).__name__+": "+str(e);report["traceback"]=traceback.format_exc()
report["wall_ns"]=time.monotonic_ns()-started
raw=(json.dumps(report,sort_keys=True,indent=2)+"\n").encode()
with (root/"INDEPENDENT-READBACK.json").open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
print(json.dumps({"status":report["status"],"report":str(root/"INDEPENDENT-READBACK.json"),"pin":pin(raw),"files":report.get("regular_files"),"wall_ns":report["wall_ns"],"error":report.get("error")},sort_keys=True))
raise SystemExit(0 if report["status"]=="PASS_COMPLETE_INDEPENDENT_ORIGINAL_FAILURE_CUSTODY" else 1)
