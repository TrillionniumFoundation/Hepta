import base64, fcntl, gzip, hashlib, io, json, os, platform, shutil, stat, subprocess, sys, time, traceback, urllib.error, urllib.parse, urllib.request, zipfile
from pathlib import Path, PurePosixPath
assert sys.platform=="linux" and sys.version_info[:2]==(3,12)
assert os.environ.get("GITHUB_EVENT_NAME")=="push"
assert os.environ.get("GITHUB_REF")=="refs/heads/audit/hia-1242-cold-failure-custody-actions-38b4-v1"
assert os.environ.get("GITHUB_RUN_ATTEMPT")=="1"
assert os.environ.get("GITHUB_REPOSITORY")=="TrillionniumFoundation/Hepta"
audit=Path(__file__).resolve().parent
run_id=os.environ["GITHUB_RUN_ID"]
assert run_id.isdecimal()
root=Path(os.environ["RUNNER_TEMP"])/("hia-1242-cold-failure-custody-"+run_id+"-1")
head=subprocess.check_output(["/usr/bin/git","-C",str(audit),"rev-parse","HEAD"],text=True,timeout=30).strip()
assert head==os.environ["GITHUB_SHA"]
runner={}
for item in subprocess.check_output(["/usr/bin/git","-C",str(audit),"ls-tree","-rz","HEAD"],timeout=30).split(b"\0"):
 if not item:continue
 meta,name=item.split(b"\t",1);mode,kind,digest=meta.decode().split();name=name.decode()
 assert mode=="100644" and kind=="blob" and name in (".github/workflows/hia-1242-cold-failure-custody.yml","read_cold_failure_artifact.py")
 b=(audit/name).read_bytes()
 assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==digest
 runner[name]={"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":digest}
assert len(runner)==2
available=sorted(os.sched_getaffinity(0));assert available
os.sched_setaffinity(0,{available[0]});os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):return None
token=os.environ.pop("GITHUB_TOKEN")
request=urllib.request.Request("https://api.github.com/repos/TrillionniumFoundation/Hepta/actions/artifacts/16829446700/zip",headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"})
try:
 urllib.request.build_opener(NoRedirect()).open(request,timeout=30)
except urllib.error.HTTPError as error:
 assert error.code in (301,302,303,307,308)
 location=error.headers["Location"]
else:
 raise AssertionError("artifact API did not supply the expected download redirect")
del request,token
u=urllib.parse.urlsplit(location)
assert u.scheme=="https" and u.username is None and u.password is None and u.hostname
assert u.hostname.endswith((".blob.core.windows.net",".githubusercontent.com",".amazonaws.com"))
cfg={"url":location}
expected_archive={"bytes":103604220,"sha256":"5f647db5cbf8855331b21d91a3b5f808743389533f3b141f84b81660764575d2"}
assert root.is_absolute() and not root.exists()
assert root.parent.is_dir() and not any(p.is_symlink() for p in (root.parent,*root.parents))
reserve=256*1024*1024
free=shutil.disk_usage(root.parent).free
assert free >= 64*1024*1024+reserve, ("insufficient-metadata-space",free)
root.mkdir(mode=0o700)
started=time.monotonic()
capacity_fd=None
lock_path=root.parent/"hia-1242-custody-capacity.lock"
def lock_capacity():
 assert not any(p.is_symlink() for p in (lock_path,*lock_path.parents))
 fd=os.open(lock_path,os.O_CREAT|os.O_NOFOLLOW|os.O_CLOEXEC|os.O_RDWR,0o600)
 try:
  fcntl.flock(fd,fcntl.LOCK_EX)
  a=os.fstat(fd);b=lock_path.lstat()
  assert stat.S_ISREG(a.st_mode) and a.st_nlink==1 and a.st_uid==os.geteuid() and stat.S_IMODE(a.st_mode)==0o600 and a.st_size==0
  assert (a.st_dev,a.st_ino)==(b.st_dev,b.st_ino)
  return fd
 except BaseException:
  os.close(fd);raise
def pin(raw):
 return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()}
def small_pin(p):return {k:p[k] for k in ("bytes","sha256")}
def canon(v):return (json.dumps(v,sort_keys=True,indent=2)+"\n").encode()
def save(name,raw):
 p=root/name;p.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
 with p.open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
 return pin(raw)
def tree(rows):
 base={}
 for row in rows:
  d=base;parts=row["path"].split("/")
  for part in parts[:-1]:d=d.setdefault(part,{})
  assert parts[-1] not in d and row["mode"] in ("100644","100755")
  d[parts[-1]]=(row["mode"],row["git_blob"])
 def walk(d):
  seq=[]
  for name,value in d.items():
   if isinstance(value,dict):mode,sha="40000",walk(value);key=name.encode()+b"/"
   else:mode,sha=value;key=name.encode()
   seq.append((key,mode.encode()+b" "+name.encode()+b"\0"+bytes.fromhex(sha)))
  raw=b"".join(v for _,v in sorted(seq))
  return hashlib.sha1(b"tree "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
 return walk(base)

result={"schema":"hepta.audit.full-cold-failure-artifact-reader.v1","status":"RUNNING",
 "original_run_id":49431346334,"original_job_id":152157000710,"artifact_id":16829446700,
 "source_reexecuted":False,"native_executed":False,"qualification_transferred":False,
 "free_before":free,"reader_runner":{"head":head,"files":runner,"actual_cpu":sorted(os.sched_getaffinity(0)),
 "available_cpus":available,"nice":os.getpriority(os.PRIO_PROCESS,0),"python":sys.version,"run_id":run_id}}
required={
 "observation/RESULT.json","observation/SOURCE_BEFORE.json.gz","observation/SOURCE_AFTER.json.gz",
 "observation/RESTORATION.json","observation/original-full-cold-post-chain.stdout",
 "observation/original-full-cold-post-chain.stderr","chain/qualification.json"
}
def selected(path,size):
 if path in required:return True
 if path.startswith(("observation/","chain/")) and size<=2*1024*1024:
  return path.endswith((".json",".jsonl",".stdout",".stderr",".trace",".log",".receipt",".hiaj",".hiaqj"))
 return False
rows=[];members={};seen=set();unique={}
try:
 with urllib.request.urlopen(cfg["url"],timeout=45) as response:
  archive_raw=response.read(expected_archive["bytes"]+1)
 assert len(archive_raw)==expected_archive["bytes"] and hashlib.sha256(archive_raw).hexdigest()==expected_archive["sha256"]
 result["archive"]=pin(archive_raw)
 result["archive_storage"]="Original immutable Actions artifact; all container/member bytes verified in memory, no product executed."
 with zipfile.ZipFile(io.BytesIO(archive_raw)) as z:
  infos=z.infolist()
  assert len(infos)==1959 and sum(i.file_size for i in infos)<2*1024*1024*1024
  selected_bytes=sum(i.file_size for i in infos if selected(i.filename,i.file_size))
  assert selected_bytes<=64*1024*1024,selected_bytes
  for info in infos:
   path=PurePosixPath(info.filename)
   assert not path.is_absolute() and ".." not in path.parts and "\\" not in info.filename and not info.is_dir()
   assert path.as_posix()==info.filename and info.filename not in seen and not stat.S_ISLNK(info.external_attr>>16)
   seen.add(info.filename)
   sh=hashlib.sha256();gh=hashlib.sha1(b"blob "+str(info.file_size).encode()+b"\0");size=0;parts=[]
   keep=selected(info.filename,info.file_size)
   with z.open(info) as f:
    while True:
     b=f.read(1048576)
     if not b:break
     size+=len(b);assert size<=info.file_size
     sh.update(b);gh.update(b)
     if keep:parts.append(b)
   assert size==info.file_size
   row={"path":info.filename,"bytes":size,"sha256":sh.hexdigest(),"git_blob":gh.hexdigest(),
        "crc32":info.CRC,"zip_mode":info.external_attr>>16,"compressed_bytes":info.compress_size}
   rows.append(row);unique.setdefault((size,sh.hexdigest()),info.filename)
   if keep:members[info.filename]=b"".join(parts)
 assert required<=members.keys(),sorted(required-members.keys())
 capacity_fd=lock_capacity()
 actual_free=shutil.disk_usage(root).free
 assert actual_free>=selected_bytes+2*1024*1024+reserve,("insufficient-metadata-custody-space",actual_free)
 for p,b in members.items():save("members/"+p,b)
 save("MANIFEST.json",canon({"archive":result["archive"],"members":rows}))
 outer=json.loads(members["observation/RESULT.json"])
 inner=json.loads(members["chain/qualification.json"])
 result["original_outer"]=pin(members["observation/RESULT.json"])
 result["original_inner"]=pin(members["chain/qualification.json"])
 result["original_observation"]={k:outer.get(k) for k in ("status","source_head","source_tree","source_unchanged",
  "source_modified","wall_seconds","whole_cold_qualified","ordinary_native_release_install_verify_rebuild_passed",
  "original_chain_observation","error","postflight_errors","calls")}
 result["original_chain"]={k:inner.get(k) for k in ("schema","passed","source_head","native_source",
  "whole_cold_qualified","whole_native_delivery_qualified","error","commands","qualification_wall_limit_seconds",
  "cleanup_wall_limit_seconds","ordinary_release_timeout_seconds","generations","phases","cold_checks")}
 checks={}
 def check(name,value):checks[name]=bool(value)
 check("outer_original_fail",outer.get("status")=="FAIL")
 check("exact_source",outer.get("source_head")=="1242cc64b2d2d9eb09380e267b39c314dc0f2738"
       and outer.get("source_tree")=="71b410ab4689f08e301e8c539e6a615f460a34a3")
 check("source_unchanged",outer.get("source_unchanged") is True and outer.get("source_modified") is False
       and outer.get("source_state_unchanged") is True and not outer.get("changed_sources") and not outer.get("postflight_errors"))
 check("captured_inputs_unchanged",outer.get("captured_inputs_before")==outer.get("captured_inputs_after")
       and outer.get("all_captured_inputs_attempted") is True)
 check("restored_inputs_unchanged",outer.get("restoration_complete") is True
       and outer.get("restored_all_members_and_directories_unchanged") is True)
 check("runner_unchanged",outer.get("runner_unchanged") is True)
 check("inner_original_fail",inner.get("passed") is False and inner.get("schema")=="hepta.hia.current-native-production-chain.v1")
 expected=outer.get("original_chain_report")
 check("original_inner_pin",isinstance(expected,dict) and small_pin(expected)==small_pin(result["original_inner"]))
 maps=[]
 for label,key in (("SOURCE_BEFORE","source_before"),("SOURCE_AFTER","source_after")):
  raw=gzip.decompress(members["observation/"+label+".json.gz"]);rr=json.loads(raw);maps.append(rr)
  check(label+"_complete",len(rr)==11227 and len({r["path"] for r in rr})==11227 and sum(r["bytes"] for r in rr)==703586322)
  check(label+"_git",all(r["matches_git"] and r["git_blob"]==r["expected_git_blob"]
       and r["actual_mode"]==(0o755 if r["mode"]=="100755" else 0o644) for r in rr))
  check(label+"_tree",tree(rr)=="71b410ab4689f08e301e8c539e6a615f460a34a3")
  check(label+"_report",not outer[key]["errors"] and not outer[key]["unknown"] and outer[key]["files"]==11227
       and small_pin(pin(raw))==small_pin(outer[key]))
 check("maps_equal",maps[0]==maps[1])
 for row in outer.get("calls",[]):
  label=row["label"]
  for stream in ("stdout","stderr"):
   name="observation/"+label+"."+stream
   check("outer_"+label+"_"+stream,name in members and small_pin(pin(members[name]))==small_pin(row[stream]))
 for row in inner.get("commands",[]):
  label=row["label"]
  for stream in ("stdout","stderr"):
   name="chain/"+label+"."+stream
   if stream in row:check("inner_"+label+"_"+stream,name in members and small_pin(pin(members[name]))==small_pin(row[stream]))
 result.update(status="PASS",members=len(rows),expanded_bytes=sum(r["bytes"] for r in rows),
  unique_members=len(unique),unique_bytes=sum(k[0] for k in unique),
  selected_members=len(members),selected_bytes=selected_bytes,
  all_zip_members_crc_size_sha_git_checked=True,original_failure_preserved=True,
  checks=checks,all_report_consistency_checks_passed=all(checks.values()))
 diagnostic={"original_run_id":49431346334,"original_job_id":152157000710,
  "outer":result["original_observation"],"chain":result["original_chain"],"checks":checks,
  "actual_chain_files":[r for r in rows if r["path"].startswith("chain/") and (r["bytes"]<262144 or r["path"].endswith(".json"))]}
 save("DIAGNOSTIC.json",canon(diagnostic))
except BaseException as error:
 result.update(status="FAIL",reader_error=repr(error),reader_traceback=traceback.format_exc())
 raise
finally:
 result["reader_wall_seconds"]=time.monotonic()-started
 result["free_after"]=shutil.disk_usage(root).free
 if capacity_fd is None:capacity_fd=lock_capacity()
 try:
  final_raw=canon(result)
  assert shutil.disk_usage(root).free>=len(final_raw)+reserve
  save("RESULT.json",final_raw)
 finally:
  fcntl.flock(capacity_fd,fcntl.LOCK_UN);os.close(capacity_fd)
 print("HIA_COLD_FAILURE_READER "+json.dumps({k:result.get(k) for k in ("status","archive","members","expanded_bytes",
  "selected_members","selected_bytes","original_outer","original_inner","reader_wall_seconds","checks","reader_error")},sort_keys=True),flush=True)
 if "original_chain" in result:print("HIA_ORIGINAL_CHAIN "+json.dumps(result["original_chain"],sort_keys=True),flush=True)
 for name in sorted(members):
  if name.startswith(("chain/","observation/original-")) and name.endswith(".stderr"):
   print("HIA_ORIGINAL_STDERR "+json.dumps({"path":name,**pin(members[name]),"utf8":members[name].decode("utf-8","replace")[:262144]},sort_keys=True),flush=True)

# These are exact original bytes, independently retained; no inference replaces them.
assert result["status"]=="PASS"
log_names=["RESULT.json","MANIFEST.json","DIAGNOSTIC.json"]
log_names+=["members/"+name for name in sorted(members) if
 name in required or name.endswith(("qualification.json","final-cold.json"))
 or (name.startswith("chain/") and name.endswith((".stdout",".stderr",".receipt",".jsonl")) and len(members[name])<=262144)]
assert len(set(log_names))==len(log_names)
assert sum((root/p).stat().st_size for p in log_names)<=32*1024*1024
for relative in log_names:
 b=(root/relative).read_bytes()
 print("HIA_CUSTODY_FILE_BEGIN "+json.dumps({"path":relative,**pin(b)},sort_keys=True),flush=True)
 for offset in range(0,len(b),12288):
  print("HIA_CUSTODY_FILE_CHUNK "+json.dumps({"path":relative,"offset":offset,"base64":base64.b64encode(b[offset:offset+12288]).decode()},sort_keys=True),flush=True)
 print("HIA_CUSTODY_FILE_END "+json.dumps({"path":relative,**pin(b)},sort_keys=True),flush=True)
assert {n:{"bytes":len((audit/n).read_bytes()),"sha256":hashlib.sha256((audit/n).read_bytes()).hexdigest(),
 "git_blob":hashlib.sha1(b"blob "+str(len((audit/n).read_bytes())).encode()+b"\0"+(audit/n).read_bytes()).hexdigest()} for n in runner}==runner
assert all(result["checks"].values()),result["checks"]
