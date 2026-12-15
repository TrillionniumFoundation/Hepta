import base64, fcntl, gzip, hashlib, io, json, os, platform, shutil, stat, subprocess, sys, time, traceback, urllib.error, urllib.parse, urllib.request, zipfile
from pathlib import Path, PurePosixPath
assert sys.platform=="linux" and sys.version_info[:2]==(3,12)
assert os.environ.get("GITHUB_EVENT_NAME")=="push"
assert os.environ.get("GITHUB_REF")=="refs/heads/audit/hia-1242-construct-custody-actions-38b4-v1"
assert os.environ.get("GITHUB_RUN_ATTEMPT")=="1"
assert os.environ.get("GITHUB_REPOSITORY")=="TrillionniumFoundation/Hepta"
audit=Path(__file__).resolve().parent
run_id=os.environ["GITHUB_RUN_ID"]
assert run_id.isdecimal()
root=Path(os.environ["RUNNER_TEMP"])/("hia-1242-construct-custody-"+run_id+"-1")
head=subprocess.check_output(["/usr/bin/git","-C",str(audit),"rev-parse","HEAD"],text=True,timeout=30).strip()
assert head==os.environ["GITHUB_SHA"]
runner={}
for item in subprocess.check_output(["/usr/bin/git","-C",str(audit),"ls-tree","-rz","HEAD"],timeout=30).split(b"\0"):
 if not item:continue
 meta,name=item.split(b"\t",1);mode,kind,digest=meta.decode().split();name=name.decode()
 assert mode=="100644" and kind=="blob" and name in (".github/workflows/hia-1242-construct-custody.yml","read_construct_artifact.py")
 b=(audit/name).read_bytes()
 assert hashlib.sha1(b"blob "+str(len(b)).encode()+b"\0"+b).hexdigest()==digest
 runner[name]={"bytes":len(b),"sha256":hashlib.sha256(b).hexdigest(),"git_blob":digest}
assert len(runner)==2
available=sorted(os.sched_getaffinity(0));assert available
os.sched_setaffinity(0,{available[0]});os.nice(max(0,10-os.getpriority(os.PRIO_PROCESS,0)))
class NoRedirect(urllib.request.HTTPRedirectHandler):
 def redirect_request(self,req,fp,code,msg,headers,newurl):return None
token=os.environ.pop("GITHUB_TOKEN")
request=urllib.request.Request("https://api.github.com/repos/TrillionniumFoundation/Hepta/actions/artifacts/16826027248/zip",headers={"Authorization":"Bearer "+token,"Accept":"application/vnd.github+json","X-GitHub-Api-Version":"2022-11-28"})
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
expected_archive={"bytes":93165455,"sha256":"08fe3f4cf92593a44a45f5042335ebf93a217b285454cbc721f2c7740deacba0"}
assert root.is_absolute() and not root.exists()
assert root.parent.is_dir() and not any(p.is_symlink() for p in (root.parent,*root.parents))
reserve=256*1024*1024
free=shutil.disk_usage(root.parent).free
assert free >= 8*1024*1024+reserve, ("insufficient-metadata-space",free)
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
result={"schema":"hepta.audit.construct-export-actions-memory-metadata-actions.v1","status":"RUNNING","run_id":49424757914,"job_id":152134115218,"artifact_id":16826027248,"source_reexecuted":False,"native_executed":False,"whole_cold_qualified":False,"whole_native_delivery_qualified":False,"free_before":free}
result["reader_runner"]={"head":head,"files":runner,"actual_cpu":sorted(os.sched_getaffinity(0)),"available_cpus":available,"nice":os.getpriority(os.PRIO_PROCESS,0),"python":sys.version,"run_id":run_id}
selected={
"observation/RESULT.json","observation/SOURCE_BEFORE.json.gz","observation/SOURCE_AFTER.json.gz",
"observation/construct.stdout","observation/construct.stderr","observation/export.stdout","observation/export.stderr",
"build/qualification.json","export/qualification.json","inputs/preparation/report.json",
"inputs/preparation/source-manifest.json","inputs/preparation/source-manifest.hiasxm",
"inputs/preparation/after-source-pins.json","build/toolchain/source.manifest.hiasxm",
"build/toolchain/toolchain.manifest.hiasxm"
}
try:
 with urllib.request.urlopen(cfg["url"],timeout=45) as response:
  archive_raw=response.read(expected_archive["bytes"]+1)
 assert len(archive_raw)==expected_archive["bytes"] and hashlib.sha256(archive_raw).hexdigest()==expected_archive["sha256"]
 result["archive"]=pin(archive_raw)
 result["archive_storage"]="The original ZIP is verified in memory; its immutable GitHub artifact remains the original container."
 rows=[];members={};seen=set();unique={}
 with zipfile.ZipFile(io.BytesIO(archive_raw)) as z:
  infos=z.infolist()
  assert len(infos)==2036 and sum(i.file_size for i in infos)<2*1024*1024*1024
  for info in infos:
   path=PurePosixPath(info.filename)
   assert not path.is_absolute() and ".." not in path.parts and "\\" not in info.filename and not info.is_dir()
   assert info.filename not in seen and not stat.S_ISLNK(info.external_attr>>16)
   seen.add(info.filename)
   sh=hashlib.sha256();gh=hashlib.sha1(b"blob "+str(info.file_size).encode()+b"\0");size=0;parts=[]
   with z.open(info) as f:
    while True:
     b=f.read(1048576)
     if not b:break
     size+=len(b);assert size<=info.file_size
     sh.update(b);gh.update(b)
     if info.filename in selected:parts.append(b)
   assert size==info.file_size
   row={"path":info.filename,"bytes":size,"sha256":sh.hexdigest(),"git_blob":gh.hexdigest(),"crc32":info.CRC,"zip_mode":info.external_attr>>16,"compressed_bytes":info.compress_size}
   rows.append(row);unique.setdefault((size,sh.hexdigest()),info.filename)
   if info.filename in selected:members[info.filename]=b"".join(parts)
 required=selected-{"build/toolchain/toolchain.manifest.hiasxm"}
 assert required<=members.keys(),sorted(required-members.keys())
 assert sum(map(len,members.values()))<8*1024*1024
 outer=json.loads(members["observation/RESULT.json"])
 assert outer["status"]=="PASS" and outer["source_head"]=="1242cc64b2d2d9eb09380e267b39c314dc0f2738"
 assert outer["source_tree"]=="71b410ab4689f08e301e8c539e6a615f460a34a3"
 assert outer["source_unchanged"] is True and outer["source_modified"] is False and outer["source_state_unchanged"]
 assert outer["runner_unchanged"] and not outer["postflight_errors"] and not outer["changed_sources"]
 assert outer["captured_inputs_before"]==outer["captured_inputs_after"] and outer["all_captured_inputs_attempted"]
 for name in ("preparation_reexecuted","preseed_reexecuted","prior_qualification_transferred","whole_cold_qualified","whole_native_delivery_qualified"):
  assert outer[name] is False
 assert [r["label"] for r in outer["calls"]]==["construct","export"]
 for row,limit in zip(outer["calls"],(480,180)):
  assert row["returncode"]==0 and row["terminal"] and row["leader_terminal"] and row["process_group_terminal"]
  assert row["observer_timeout_seconds"]==limit and not row.get("observer_timeout",False)
  for stream in ("stdout","stderr"):
   assert small_pin(pin(members["observation/"+row["label"]+"."+stream]))==row[stream]
  inner_name=("build" if row["label"]=="construct" else "export")+"/qualification.json"
  assert small_pin(pin(members[inner_name]))==small_pin(row["original_qualification"])
 maps=[]
 for label,key in (("SOURCE_BEFORE","source_before"),("SOURCE_AFTER","source_after")):
  raw=gzip.decompress(members["observation/"+label+".json.gz"]);rr=json.loads(raw);maps.append(rr)
  assert len(rr)==11227 and len({r["path"] for r in rr})==11227
  assert all(r["matches_git"] and r["git_blob"]==r["expected_git_blob"] and r["actual_mode"]==(0o755 if r["mode"]=="100755" else 0o644) for r in rr)
  assert sum(r["bytes"] for r in rr)==703586322
  assert tree(rr)==outer["source_tree"]
  assert not outer[key]["errors"] and not outer[key]["unknown"] and outer[key]["files"]==11227
  assert small_pin(pin(raw))==small_pin(outer[key])
 assert maps[0]==maps[1]
 build=json.loads(members["build/qualification.json"]);export=json.loads(members["export/qualification.json"])
 assert build["passed"] and export["passed"]
 assert build["source_head"]==export["source_head"]==outer["source_head"]
 assert build["source_count"]==export["current_source_count"]==1913 and len(build["stages"])==7
 assert build["native_qualification_limit_seconds"]==180 and build["native_cleanup_limit_seconds"]==3 and build["outer_observer_limit_seconds"]==360
 assert build["terminal"] and build["current_source_hashes_preserved"] and build["no_python_or_host_compiler_descendant"]
 assert [x["mode"] for x in export["cases"]]==[0,1]
 assert all(x["passed"] and x["returncode"]==0 for x in export["cases"])
 assert export["all_exported_files_exact"] and export["no_legacy_language_files"] and export["no_compiled_images"] and export["construction_input_sources_unchanged"]
 for r in (build,export):assert not r["whole_cold_qualified"] and not r["whole_native_delivery_qualified"]
 assert small_pin(pin(members["inputs/preparation/report.json"]))==small_pin(build["preparation"])
 assert small_pin(pin(members["build/qualification.json"]))==small_pin(export["build"])
 source_manifest=json.loads(members["inputs/preparation/source-manifest.json"])
 assert len(source_manifest)==1913
 rowmap={r["path"]:r for r in rows}
 prefix="export/run/source/"
 exported={p[len(prefix):]:r for p,r in rowmap.items() if p.startswith(prefix)}
 assert exported.keys()==source_manifest.keys()
 assert all(exported[n]["sha256"]==digest for n,digest in source_manifest.items())
 for name,expected in build["installed"].items():
  assert small_pin(rowmap["build/toolchain/"+name])==expected
 capacity_fd=lock_capacity()
 actual_free=shutil.disk_usage(root).free
 assert actual_free>=8*1024*1024+reserve, ("insufficient-metadata-custody-space",actual_free)
 result["capacity_lock"]=str(lock_path)
 result["all_original_bytes_verified_in_memory"]=True
 result["archive_container_preserved_in_github"]=True
 result["capsule_created"]=False
 for p,b in members.items():save("members/"+p,b)
 result.update(status="PASS",members=len(rows),expanded_bytes=sum(r["bytes"] for r in rows),unique_members=len(unique),unique_bytes=sum(k[0] for k in unique),
  original_outer=pin(members["observation/RESULT.json"]),original_build=pin(members["build/qualification.json"]),original_export=pin(members["export/qualification.json"]),
  source_head=outer["source_head"],source_tree=outer["source_tree"],source_files=11227,source_bytes=703586322,source_maps_equal=True,independent_source_tree=tree(maps[0]),
  original_outer_wall_seconds=outer["wall_seconds"],original_calls=[{k:r[k] for k in ("label","returncode","terminal","elapsed_ns","observer_timeout_seconds")} for r in outer["calls"]],
  native_source_count=1913,native_source_bytes=sum(r["bytes"] for r in exported.values()),installed_products=len(build["installed"]),stages=build["stages"],
  all_zip_members_crc_size_sha_git_checked=True,all_native_export_bytes_match_original_manifest=True,all_installed_product_bytes_match_original_report=True,
  original_limits=outer["limits"],original_build_native_ns=build["native_nested_ns"],original_build_cleanup_ns=build["native_cleanup_ns"])
 save("MANIFEST.json",canon({"archive":result["archive"],"members":rows}))
except BaseException as error:
 result.update(status="FAIL",error=repr(error),traceback=traceback.format_exc())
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
 print(json.dumps({k:result.get(k) for k in ("status","archive","capsule","members","expanded_bytes","unique_members","unique_bytes","original_outer","original_build","original_export","source_files","source_bytes","original_outer_wall_seconds","reader_wall_seconds","free_after","error")},sort_keys=True),flush=True)

# Exact file bytes are also retained in the official log for independent readback.
assert result["status"]=="PASS"
for relative in ["RESULT.json","MANIFEST.json"]+["members/"+name for name in sorted(members)]:
 b=(root/relative).read_bytes()
 print("HIA_CUSTODY_FILE_BEGIN "+json.dumps({"path":relative,**pin(b)},sort_keys=True),flush=True)
 for offset in range(0,len(b),12288):
  print("HIA_CUSTODY_FILE_CHUNK "+json.dumps({"path":relative,"offset":offset,"base64":base64.b64encode(b[offset:offset+12288]).decode()},sort_keys=True),flush=True)
 print("HIA_CUSTODY_FILE_END "+json.dumps({"path":relative,**pin(b)},sort_keys=True),flush=True)
assert {n:{"bytes":len((audit/n).read_bytes()),"sha256":hashlib.sha256((audit/n).read_bytes()).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len((audit/n).read_bytes())).encode()+b"\0"+(audit/n).read_bytes()).hexdigest()} for n in runner}==runner
