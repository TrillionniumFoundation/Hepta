"""Registered same-package ABBA for native capture; original campaign stays FAILED."""
from pathlib import Path
from hashlib import sha256,sha1
import ast,json,os,re,stat,struct,subprocess,sys,time,traceback,types
CFG=json.loads("{\"original_common\":\"/home/qq/HeptaRuntimeTasks/hia-common-d749-2a-original-campaign-20261204-b1359-v1\",\"output\":\"/home/qq/HeptaRuntimeTasks/hia-default-install-capture-abba-20261204-b1359-v1/run-v1\",\"old_source\":\"/home/qq/HeptaRuntimeTasks/hia-common-d749-2a-original-campaign-20261204-b1359-v1/hepta/tools/qualify_hia_native_default_distribution.py\",\"new_source\":\"/home/qq/HeptaRuntimeTasks/hia-default-install-capture-abba-20261204-b1359-v1/qualify_hia_native_default_distribution.py\",\"owner_source\":\"/home/qq/HeptaRuntimeTasks/hia-common-d749-2a-original-campaign-20261204-b1359-v1/hepta/tools/hia_selfhost_process_owner.py\",\"parser_source\":\"/home/qq/HeptaRuntimeTasks/hia-common-d749-2a-original-campaign-20261204-b1359-v1/hepta/tools/hia_native_cold_chain.py\",\"distribution\":\"/home/qq/HeptaRuntimeTasks/hia-common-d749-2a-original-campaign-20261204-b1359-v1/campaign/native/acceptance/default-distribution/omitted/work-0/release/distribution.json\",\"build\":\"/home/qq/HeptaRuntimeTasks/hia-common-d749-2a-original-campaign-20261204-b1359-v1/campaign/native/acceptance/default-distribution/omitted/work-0/release/build.json\",\"package\":\"/home/qq/HeptaRuntimeTasks/hia-common-d749-2a-original-campaign-20261204-b1359-v1/campaign/native/acceptance/default-distribution/omitted/work-0/release/release/store.hiapack\",\"image\":\"/home/qq/HeptaRuntimeTasks/hia-common-d749-2a-original-campaign-20261204-b1359-v1/campaign/native/acceptance/default-distribution/omitted/work-0/release/source-bootstrap/hia-release-set\",\"package_sha256\":\"e0e7c2bd9a73e5b78b5df3017f39cf5f53c46af7e96fef258334a9d3e4e51bd8\",\"package_bytes\":314617743,\"image_sha256\":\"8cdc2c219a5b007cb238301adb508da517da952ee8969aa20e8155499f9941ba\",\"image_bytes\":270112,\"old_source_sha256\":\"1c860e072c6ba03a0fce000cd2d082ae96ddd486e5469e08c296bccefbe44486\",\"new_source_sha256\":\"da4f13e5145573349803cc6ea6132bf9264540339b96f7f0be847168a2b517a3\",\"owner_source_sha256\":\"36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2\",\"parser_source_sha256\":\"68ede1fa324a3ef427e091fdda35cf907afd8f2be9c3ae670644b8baee4a0d66\",\"distribution_sha256\":\"dbdcaf2a37948a6f968ef3ee1a2fb47f6d00b65b823f8eb9216d5d65722cd2fb\",\"build_sha256\":\"211c83060a074d798bda3473d7592d4aa2c3c212e82d219eef88c9b9113531b1\",\"python_sha256\":\"5ebcd7993f0e40cb4b16e15d2c4c3c343ecad419966299b8e8f6f9e6a36bf779\",\"source_commit\":\"2a03549ad6e9a6bf616a182b3888d10bdb2e134b\",\"source_tree\":\"b18e30cf14f211b24b94ae4122ca40c3ac5132d8\",\"arms\":[\"old\",\"new\",\"new\",\"old\"],\"native_timeout_seconds\":60,\"native_cleanup_seconds\":3,\"owner_seconds\":65,\"owner_cleanup_seconds\":3}")
OUT=Path(CFG["output"])
def pin(raw):return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
def stamp(s):return [s.st_dev,s.st_ino,s.st_mode,s.st_uid,s.st_gid,s.st_nlink,s.st_size,s.st_mtime_ns,s.st_ctime_ns]
def read(path,limit=500*1024*1024):
 p=Path(path)
 if not p.is_absolute() or p.parent.resolve(strict=True)!=p.parent:raise ValueError("absolute no-symlink path required")
 before=p.lstat();fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_NONBLOCK)
 try:
  s=os.fstat(fd)
  if not stat.S_ISREG(s.st_mode) or s.st_nlink<1 or not 0<=s.st_size<=limit:raise ValueError("regular bounded source required")
  chunks=[]
  while part:=os.read(fd,1048576):chunks.append(part)
  raw=b"".join(chunks)
  if len(raw)!=s.st_size or stamp(before)!=stamp(s) or stamp(s)!=stamp(os.fstat(fd)) or stamp(s)!=stamp(p.lstat()):raise ValueError("physical file changed")
  return raw,dict(pin(raw),path=str(p),physical=stamp(s),git_blob=sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest())
 finally:os.close(fd)
def write(path,value):
 raw=(json.dumps(value,sort_keys=True,indent=2)+"\n").encode()
 fd=os.open(path,os.O_WRONLY|os.O_CREAT|os.O_EXCL|os.O_NOFOLLOW,0o400)
 with os.fdopen(fd,"wb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
 if read(path,len(raw))[0]!=raw:raise ValueError("report readback differs")
 return pin(raw)
def module(name,path,raw):
 m=types.ModuleType(name);m.__file__=str(path);sys.modules[name]=m;exec(compile(raw,str(path),"exec"),m.__dict__);return m
def checked(key):
 raw,row=read(CFG[key])
 if row["sha256"]!=CFG[key+"_sha256"]:raise ValueError(key+" digest differs")
 return raw,row
def parser():
 raw,row=checked("parser_source");selected=[]
 for n in ast.parse(raw,filename=CFG["parser_source"]).body:
  if isinstance(n,ast.FunctionDef) and n.name in {"pin","regular","collection_members"}:selected.append(n)
  elif isinstance(n,ast.Assign) and len(n.targets)==1 and isinstance(n.targets[0],ast.Name) and n.targets[0].id in {"COLLECTION_LIMIT","COLLECTION_MANIFEST_LIMIT","COLLECTION_VOLUME_LIMIT"}:selected.append(n)
 if len(selected)!=6:raise ValueError("original parser domain differs")
 ns={"Path":Path,"sha256":sha256,"os":os,"stat":stat,"re":re,"struct":struct}
 exec(compile(ast.Module(body=selected,type_ignores=[]),CFG["parser_source"],"exec"),ns)
 return ns,row
def source_identity():
 result={}
 for name,expr in (("commit","HEAD"),("tree","HEAD^{tree}")):
  p=subprocess.run(["/usr/bin/git","--no-replace-objects","-C",CFG["original_common"]+"/hepta","rev-parse",expr],stdin=subprocess.DEVNULL,stdout=subprocess.PIPE,stderr=subprocess.PIPE,timeout=5,env={"PATH":"/usr/bin:/bin","GIT_OPTIONAL_LOCKS":"0","GIT_NO_LAZY_FETCH":"1"})
  if p.returncode or p.stderr:raise ValueError("original Git identity unavailable")
  result[name]=p.stdout.decode().strip()
 if result!={"commit":CFG["source_commit"],"tree":CFG["source_tree"]}:raise ValueError("original source identity changed")
 return result
def child(number):
 if number not in range(4):raise ValueError("unregistered case")
 arm=CFG["arms"][number];case=OUT/(str(number)+"-"+arm);source=arm+"_source"
 raw,row=checked(source);image,ir=checked("image")
 if len(image)!=CFG["image_bytes"] or stat.S_IMODE(ir["physical"][2])!=0o500:raise ValueError("native installer differs")
 subject=module("subject_"+str(number),CFG[source],raw)
 outcome={"arm":arm,"case":number,"source":row,"image":ir,"product_qualification":False}
 try:
  outcome["capture"]=subject.capture(case,"install",[Path(CFG["image"]),"install",case/"depot",CFG["package_sha256"]],input_path=Path(CFG["package"]),native=True,timeout=CFG["native_timeout_seconds"])
  outcome["outcome"]="returned"
 except subprocess.TimeoutExpired:
  outcome["outcome"]="original_60_second_timeout"
 except BaseException as error:
  outcome.update(outcome="raised",error={"type":type(error).__name__,"message":str(error),"traceback":traceback.format_exc()})
 finally:
  outcome["capture_original"]=json.loads((case/"install.json").read_bytes()) if (case/"install.json").is_file() else None
  if checked(source)[1]!=row or checked("image")[1]!=ir:raise ValueError("child source/image changed")
  write(case/"CHILD.json",outcome)
 print(json.dumps({"case":number,"arm":arm,"outcome":outcome["outcome"],"seconds":outcome["capture_original"].get("seconds") if outcome["capture_original"] else None}),flush=True)
 return 0
def tree(root):
 rows={};directories={}
 def walk(p):
  s=p.lstat()
  if not stat.S_ISDIR(s.st_mode):raise ValueError("output directory changed")
  names=sorted(x.name for x in p.iterdir());directories[str(p.relative_to(root))]={"physical":stamp(s),"names":names}
  for name in names:
   q=p/name;x=q.lstat()
   if stat.S_ISDIR(x.st_mode):walk(q)
   elif stat.S_ISREG(x.st_mode):rows[str(q.relative_to(root))]=read(q)[1]
   else:raise ValueError("special output refused")
  if stamp(p.lstat())!=stamp(s) or sorted(x.name for x in p.iterdir())!=names:raise ValueError("output directory changed while reading")
 walk(root);return {"files":rows,"directories":directories}
def main():
 os.umask(0o077);OUT.mkdir(mode=0o700)
 started=time.monotonic_ns();report={"schema":"hepta.hia.native-capture-same-package-abba.v1","passed":False,"registered":CFG,"original_campaign_job":"1a240bda85b-e37d-9301","original_campaign_preserved_failed":True,"whole_candidate_qualified":False,"business_requests_replayed":False,"cases":[]}
 try:
  before={};raws={}
  for key in ("old_source","new_source","owner_source","parser_source","distribution","build","package","image"):
   raw,row=checked(key);before[key]=row
   if key=="package":package=raw
   else:raws[key]=raw
  if len(package)!=CFG["package_bytes"] or stat.S_IMODE(before["package"]["physical"][2])!=0o400:raise ValueError("package extent/mode")
  if len(raws["image"])!=CFG["image_bytes"] or stat.S_IMODE(before["image"]["physical"][2])!=0o500:raise ValueError("installer extent/mode")
  for name,p in (("observer",Path(__file__)),("python",Path(sys.executable).resolve()),("strace",Path("/usr/bin/strace"))):
   raw,row=read(p);before[name]=row
   if name=="python" and row["sha256"]!=CFG["python_sha256"]:raise ValueError("interpreter image changed")
  identity=source_identity()
  dist=json.loads(raws["distribution"]);build=json.loads(raws["build"])
  if not (dist["passed"] is True and build["passed"] is True and dist["installed_members_verified"]==369 and dist["package"]["sha256"]==CFG["package_sha256"] and build["source_head"]==CFG["source_commit"]):raise ValueError("original native authority differs")
  ns,parser_row=parser();members,collection=ns["collection_members"](package,CFG["package_sha256"])
  if len(members)!=369:raise ValueError("member set differs")
  original_dirs={}
  for key in ("package","image","old_source","owner_source","parser_source","distribution","build"):
   p=Path(CFG[key]).parent
   while str(p).startswith(CFG["original_common"]):
    s=p.lstat()
    if not stat.S_ISDIR(s.st_mode):raise ValueError("source parent not directory")
    original_dirs[str(p)]=stamp(s);p=p.parent
  owner=module("unchanged_original_owner",CFG["owner_source"],raws["owner_source"])
  report.update(initial_inputs=before,original_directories=original_dirs,source=identity,collection=collection,members=members,preparation_ns=time.monotonic_ns()-started)
  write(OUT/"PREFLIGHT.json",report)
  for number,arm in enumerate(CFG["arms"]):
   case=OUT/(str(number)+"-"+arm);case.mkdir(mode=0o700);(case/"depot").mkdir(mode=0o700)
   # Full package and installer reads are outside the original capture timer,
   # are charged separately, and are never substituted for the final reads.
   readback_started=time.monotonic_ns()
   if checked("package")[1]!=before["package"] or checked("image")[1]!=before["image"]:raise ValueError("input changed before case")
   entry_readback_ns=time.monotonic_ns()-readback_started
   receipt=owner.run_owned([sys.executable,"-I","-B",str(Path(__file__).absolute()),"--child",str(number)],cwd=case,env={"PATH":"/usr/bin:/bin","LANG":"C","LC_ALL":"C","PYTHONDONTWRITEBYTECODE":"1"},stdout_path=case/"child.stdout",stderr_path=case/"child.stderr",receipt_path=case/"owner.json",qualification_seconds=CFG["owner_seconds"],cleanup_seconds=CFG["owner_cleanup_seconds"])
   row={"number":number,"arm":arm,"owner":receipt,"entry_full_readback_ns":entry_readback_ns}
   if receipt.get("status")!="OWNED_PROCESS_COMPLETED" or not receipt.get("cleanup",{}).get("observed_echild") or not receipt["cleanup"].get("complete"):raise ValueError("case owner not terminal/ECHILD")
   child_raw,child_pin=read(case/"CHILD.json");row["child"]=json.loads(child_raw);row["child_pin"]=child_pin
   after_start=time.monotonic_ns();snapshot=tree(case/"depot")
   cap=row["child"].get("capture")
   success=row["child"]["outcome"]=="returned" and cap["returncode"]==0 and cap["stderr"]["bytes"]==0
   if success:
    raw_out=(case/"install.stdout").read_bytes();result=json.loads(raw_out)
    if result!={"schema":"hepta.hia.release-set-install.v1","sha256":CFG["package_sha256"],"files":369,"bytes":CFG["package_bytes"],"published":True,"volumes":collection["volumes"]}:raise ValueError("native installation receipt differs")
    depot=case/"depot"/CFG["package_sha256"]
    if sorted(p.name for p in depot.iterdir())!=sorted(members):raise ValueError("complete installed names differ")
    for name,member in members.items():
     p=depot/name;actual,physical=read(p,member["bytes"])
     if stat.S_IMODE(physical["physical"][2])!=member["mode"] or physical["physical"][5]!=1 or pin(actual)!={k:member[k] for k in ("bytes","sha256")} or actual!=package[member["offset"]:member["offset"]+member["bytes"]]:raise ValueError("installed member full byte/mode differs: "+name)
   # A separate complete second path read catches swaps, additions and removals.
   if tree(case/"depot")!=snapshot:raise ValueError("terminal installed output changed")
   if checked("package")[1]!=before["package"] or checked("image")[1]!=before["image"]:raise ValueError("terminal input changed")
   row.update(installation_within_original_limit=bool(success),complete_member_readback=bool(success),output_inventory=snapshot,terminal_readback_ns=time.monotonic_ns()-after_start)
   row["raw_captures"]={p.name:read(p)[1] for p in sorted(case.iterdir()) if p.is_file()}
   write(OUT/("CASE-"+str(number)+".json"),row);report["cases"].append(row)
   print(json.dumps({"case":number,"arm":arm,"install_pass":success,"capture_seconds":row["child"]["capture_original"]["seconds"],"owner_echild":True}),flush=True)
  after={}
  for key in before:
   path=CFG[key] if key in CFG else before[key]["path"]
   after[key]=read(path)[1]
  if after!=before:raise ValueError("full terminal input readback differs")
  if source_identity()!=identity or {p:stamp(Path(p).lstat()) for p in original_dirs}!=original_dirs:raise ValueError("original source directory identity changed")
  report.update(terminal_inputs=after,all_inputs_full_terminal_reread=True,all_original_budgets_retained=True,diagnostic_completed=True,new_installations_within_original_limit=all(r["installation_within_original_limit"] for r in report["cases"] if r["arm"]=="new"),old_installations_within_original_limit=[r["installation_within_original_limit"] for r in report["cases"] if r["arm"]=="old"])
  report["passed"]=report["new_installations_within_original_limit"]
 except BaseException:
  report["error"]=traceback.format_exc()
 finally:
  report["whole_observer_elapsed_ns"]=time.monotonic_ns()-started
  result=write(OUT/"REPORT.json",report)
  print(json.dumps({"passed":report["passed"],"report":result,"output":str(OUT),"whole_candidate_qualified":False}),flush=True)
 return 0 if report["passed"] else 1
if __name__=="__main__":
 if len(sys.argv)==3 and sys.argv[1]=="--child":raise SystemExit(child(int(sys.argv[2])))
 raise SystemExit(main())
