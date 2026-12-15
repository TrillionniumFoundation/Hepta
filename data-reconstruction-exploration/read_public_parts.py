import hashlib,json,os,pathlib,shutil,subprocess,time
root=pathlib.Path("/tmp/platform-capsule-data-recovery-38b4-v1")
git=["git","-c","http.sslVerify=true","-c","http.sslCAInfo=/opt/codex/browser-runtime/acs-proxy-ca-bundle.pem","--git-dir="+str(root/"objects.git")]
def call(args,timeout=120):
 r=subprocess.run(git+args,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=timeout)
 if r.returncode: raise RuntimeError({"argv":args,"returncode":r.returncode,"stderr":r.stderr.decode(errors="replace")})
 return r.stdout
def pin(b):return {"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest()}
head=call(["rev-parse","HEAD"]).decode().strip()
assert head=="62e69f1a703f04664a10b0c04340eed86bacfe22",head
index=call(["cat-file","blob","899d9258cb74f2a7bb052417ee423615242f91af"])
assert pin(index)=={"bytes":11346,"sha256":"91da006f2e931624b48646afb52ba8113a8dc34629199b8e6288e3a3a9c6d598"}
manifest=json.loads(index)
assert manifest==json.loads((root/"ORIGINAL_PARTS.json").read_bytes())
parts=manifest["parts"]
assert manifest["complete"] is False and len(parts)==31 and {r["index"] for r in parts}==set(range(30))|{33}
tree=call(["ls-tree","-r","-z","HEAD","--",*(r["path"] for r in parts)])
rows={}
for entry in tree.split(b"\0"):
 if not entry:continue
 meta,path=entry.split(b"\t",1);mode,kind,oid=meta.split()
 assert mode==b"100644" and kind==b"blob"
 rows[path.decode()]=oid.decode()
assert rows=={r["path"]:r["git_blob"] for r in parts}
assert shutil.disk_usage(root).free>=sum(r["bytes"] for r in parts)+256*1024*1024
out=root/"parts";out.mkdir()
results=[];start=time.monotonic()
for part in parts:
 raw=call(["cat-file","blob",part["git_blob"]])
 assert pin(raw)=={k:part[k] for k in ("bytes","sha256")}
 assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==part["git_blob"]
 target=out/("part-"+str(part["index"]).zfill(3)+".bin")
 with target.open("xb") as f:
  f.write(raw);f.flush();os.fchmod(f.fileno(),0o400);os.fsync(f.fileno())
 assert target.read_bytes()==raw
 results.append({**part,"local_path":str(target),"complete_byte_readback":True})
 if len(results)%5==0:print(json.dumps({"read_parts":len(results),"bytes":sum(x["bytes"] for x in results)}),flush=True)
report={"schema":"hepta.audit.original-public-capsule-parts-owned-readback.v1","passed":True,"source_commit":head,"original_index":pin(index),"public_parts":31,"required_parts":61,"full_capsule_available":False,"native_gate_launched":False,"elapsed_seconds":time.monotonic()-start,"parts":results}
b=(json.dumps(report,sort_keys=True,indent=2)+"\n").encode()
p=pathlib.Path("/tmp/platform-capsule-data-recovery-38b4-v1/PUBLIC31_RESTORED_AFTER_RESET.json")
with p.open("xb") as f:f.write(b)
print(json.dumps({"report":str(p),**pin(b),"read_parts":len(results),"total_bytes":sum(r["bytes"] for r in results)}),flush=True)
