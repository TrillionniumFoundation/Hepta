import sys,os,json,pathlib,stat,hashlib,subprocess,time,traceback
d=json.load(sys.stdin);task=pathlib.Path(d["task"]);source=task/"hepta";out=task/"chain-readback-v1"
out.mkdir(mode=0o700);start=time.monotonic();result={"schema":"hepta.hia.common-full-chain-readback.v1","passed":False,"head":d["head"],"tree":d["tree"],"whole_worker_qualified":False,"all_eleven_mcp_qualified":False,"rust_mcp_qualified":False}
def digest(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def regular(path):
 st=path.lstat()
 if not stat.S_ISREG(st.st_mode):raise ValueError("non-regular input")
 return st
try:
 report_path=task/"chain-v1/qualification.json";regular(report_path);raw=report_path.read_bytes()
 if digest(raw)!=d["report"]:raise ValueError("complete final chain report differs")
 report=json.loads(raw)
 if report["source_head"]!=d["head"] or report["passed"] is not True or report["installed_whole_source_rebuild_passed"] is not True or report["native_product_construction_installation_and_rebuild"] is not True:raise ValueError("original completed chain scope differs")
 if [c["label"] for c in report["commands"]]!=["full-cold","post-bootstrap","ordinary-release","depot-install","depot-verify","installed-source-rebuild"]:raise ValueError("original complete stages differ")
 if any(c["returncode"]!=0 or c["stderr"]["bytes"]!=0 or c["native_descendants_only"] is not True for c in report["commands"]):raise ValueError("original command failed")
 for name,want in (("HEAD",d["head"]),("HEAD^{tree}",d["tree"])):
  got=subprocess.check_output(["/usr/bin/git","--no-replace-objects","rev-parse",name],cwd=source,text=True).strip()
  if got!=want:raise ValueError("selected Git identity differs")
 entries=subprocess.check_output(["/usr/bin/git","--no-replace-objects","ls-tree","-r","-z","HEAD"],cwd=source).split(b"\0")
 count=0;total=0
 for entry in entries:
  if not entry:continue
  meta,name=entry.split(b"\t",1);mode,kind,blob=meta.split(b" ")
  if kind!=b"blob" or mode not in (b"100644",b"100755"):raise ValueError("unsupported selected tracked entry")
  path=source/os.fsdecode(name);st=regular(path)
  if path.is_symlink() or st.st_nlink!=1 or stat.S_IMODE(st.st_mode)!=(0o755 if mode==b"100755" else 0o644):raise ValueError("tracked physical mode differs")
  content=path.read_bytes()
  if hashlib.sha1(b"blob "+str(len(content)).encode()+b"\0"+content).hexdigest().encode()!=blob:raise ValueError("tracked complete Git blob differs")
  count+=1;total+=len(content)
 if count!=d["source_files"] or total!=d["source_bytes"]:raise ValueError("tracked complete source inventory differs")
 result["tracked_source"]={"files":count,"bytes":total,"complete_blobs_and_modes_match":True}
 a=task/"chain-v1/release/store.hiapack";b=task/"chain-v1/installed-rebuild/store.hiapack";sa=regular(a);sb=regular(b)
 if any(stat.S_IMODE(s.st_mode)!=0o400 or s.st_size!=d["package"]["bytes"] for s in (sa,sb)):raise ValueError("complete package physical metadata differs")
 def identity(s):return (s.st_dev,s.st_ino,s.st_size,s.st_mode,s.st_nlink,s.st_mtime_ns,s.st_ctime_ns)
 ha=hashlib.sha256();hb=hashlib.sha256();read_bytes=0
 with a.open("rb") as fa,b.open("rb") as fb:
  if identity(os.fstat(fa.fileno()))!=identity(sa) or identity(os.fstat(fb.fileno()))!=identity(sb):raise ValueError("opened package identity changed")
  while True:
   x=fa.read(8<<20);y=fb.read(8<<20)
   if x!=y:raise ValueError("installed complete rebuild bytes differ")
   if not x:break
   ha.update(x);hb.update(y);read_bytes+=len(x)
  if identity(os.fstat(fa.fileno()))!=identity(sa) or identity(os.fstat(fb.fileno()))!=identity(sb):raise ValueError("package metadata changed during readback")
 if identity(regular(a))!=identity(sa) or identity(regular(b))!=identity(sb):raise ValueError("package identity changed after readback")
 if {"bytes":read_bytes,"sha256":ha.hexdigest()}!=d["package"] or hb.hexdigest()!=ha.hexdigest():raise ValueError("complete package digest differs")
 if report_path.read_bytes()!=raw:raise ValueError("complete original report changed during readback")
 result.update(passed=True,complete_chain_report=d["report"],complete_packages=d["package"],full_package_bytes_equal=True,source_and_package_readback_only=True)
except BaseException as exc:
 result["failure_type"]=type(exc).__name__;result["failure"]=str(exc);traceback.print_exc()
result["elapsed_seconds"]=time.monotonic()-start
r=json.dumps(result,sort_keys=True,indent=2)+"\n";(out/"RESULT.json").write_text(r)
print(json.dumps({"passed":result["passed"],"report":digest(r.encode()),"elapsed_seconds":result["elapsed_seconds"]},sort_keys=True),flush=True)
if not result["passed"]:sys.exit(1)
