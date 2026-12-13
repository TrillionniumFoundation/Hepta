import hashlib,io,json,os,stat,subprocess,tarfile,time,tomllib,traceback
from pathlib import Path,PurePosixPath
ROOT=Path("/home/qian-qi/hia-audit-38b4-20261211")
SRC=ROOT/"runtime-c703-contract-profile-38b4"
BASE=ROOT/"evidence/runtime/c703-contract-profile-38b4/custody-v3"
OUT=ROOT/"runtime45ce-root-dependency-review-v1"
HEAD="45cebfd39d0827ebcff129b039dd5678694bb39c"
TREE="0fb3fa389ba8811cc9eb96385f436d38aadb82ef"
pins={
"RESULT.original.json":"9dd16859eb91943b4cfff74725861489e13d15440a6288f8ce7f394722ccb879",
"DEPENDENCY-SOURCES.original.json":"4538f4cf3c59ee5dbc5d61ef203308a6a439e5b614eed271e72d838ce2f6cdcc",
"cargo_metadata_host.stdout.json":"8f9c0a2dc407902a10f1ac49ebd7790857cd3edd16bca722eb4f8260b273199a",
"hepta-runtime-c703-native-v1":"f4b7fff53257283eed0b9d431a0b4a151d5f6be7dcede89dffcdda1226451306"}
started=time.monotonic()
observed={}
def sha(b):return hashlib.sha256(b).hexdigest()
def capture(p,limit=268435456):
 p=Path(p)
 if p.resolve(strict=True)!=p:raise ValueError("redirected input "+str(p))
 fd=os.open(p,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
 try:
  before=os.fstat(fd)
  if not stat.S_ISREG(before.st_mode) or not 0<=before.st_size<=limit:raise ValueError("input size/type")
  with os.fdopen(fd,"rb") as f:
   fd=None;b=f.read(limit+1);after=os.fstat(f.fileno())
 finally:
  if fd is not None:os.close(fd)
 identity=lambda s:(s.st_dev,s.st_ino,s.st_mode,s.st_size,s.st_mtime_ns,s.st_ctime_ns)
 if identity(before)!=identity(after) or len(b)!=before.st_size:raise ValueError("input changed "+str(p))
 observed[str(p)]=identity(after)
 return b
def record(b):return {"bytes":len(b),"sha256":sha(b)}
def git(*args):
 env={"PATH":"/usr/bin:/bin","GIT_CONFIG_NOSYSTEM":"1","GIT_CONFIG_GLOBAL":"/dev/null","GIT_NO_REPLACE_OBJECTS":"1","GIT_OPTIONAL_LOCKS":"0","GIT_NO_LAZY_FETCH":"1"}
 return subprocess.check_output(["git","-c","core.fsmonitor=false",*args],cwd=SRC,env=env,timeout=30)
def source_map():
 if git("rev-parse","HEAD").decode().strip()!=HEAD or git("rev-parse","HEAD^{tree}").decode().strip()!=TREE:raise ValueError("source head/tree")
 result={}
 for entry in git("ls-tree","-rz","--full-tree",HEAD).split(b"\0"):
  if not entry:continue
  fields,name=entry.split(b"\t",1);mode,kind,blob=fields.split()
  if kind!=b"blob" or mode not in (b"100644",b"100755"):raise ValueError("source entry type")
  name=name.decode();raw=capture(SRC/name)
  actual=hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()
  if actual!=blob.decode() or bool((SRC/name).stat().st_mode&stat.S_IXUSR)!=(mode==b"100755"):raise ValueError("source blob/mode "+name)
  result[name]={**record(raw),"git_blob":actual,"git_mode":mode.decode()}
 if len(result)!=5369:raise ValueError("source count")
 if git("status","--porcelain","--untracked-files=no"):raise ValueError("dirty tracked source")
 return result
def write(name,value):
 raw=json.dumps(value,sort_keys=True,indent=2,allow_nan=False).encode()+b"\n"
 with (OUT/name).open("xb") as f:f.write(raw)
 return record(raw)
OUT.mkdir(mode=0o700)
(OUT/"DRIVER.py").write_bytes(__driver_source__)
report={"schema":"hepta.audit.root.runtime45ce-source-and-registry-custody.v1","passed":False,"scope":"host-resolved Linux registry source superset including dev dependencies; not binary/compiler correctness proof","source":HEAD,"tree":TREE,"native_or_rust_execution_requested":False,"build_reexecuted":False,"compiler_correctness_proved":False,"whole_runtime_qualified":False,"registry_packages":[]}
try:
 inputs={n:capture(BASE/n) for n in pins}
 if any(sha(inputs[n])!=expected for n,expected in pins.items()):raise ValueError("producer input hash")
 custody=json.loads(inputs["RESULT.original.json"]);meta=json.loads(inputs["cargo_metadata_host.stdout.json"]);deps=json.loads(inputs["DEPENDENCY-SOURCES.original.json"])
 if deps["resolve"]!=meta["resolve"] or deps["workspace_members"]!=meta["workspace_members"]:raise ValueError("metadata projection")
 projected=[{k:p[k] for k in ("id","manifest_path","name","source","version")} for p in meta["packages"]]
 if projected!=deps["packages"]:raise ValueError("package projection")
 before=source_map();report["source_before"]=write("SOURCE-BEFORE.json",before)
 lock_bytes=capture(SRC/"Cargo.lock")
 if sha(lock_bytes)!="1509860cac0e7f26e6a845edfec1c87ae3bd92380ecaa357457e5263e861d631":raise ValueError("lock")
 lock=tomllib.loads(lock_bytes.decode());locked={}
 for p in lock["package"]:
  key=(p["name"],p["version"],p.get("source"))
  if key in locked:raise ValueError("duplicate lock identity")
  locked[key]=p
 files={};local=[]
 for p in meta["packages"]:
  key=(p["name"],p["version"],p.get("source"))
  if key not in locked:raise ValueError("metadata package absent from lock "+str(key))
  if p["source"] is None:
   manifest=Path(p["manifest_path"]);rel=manifest.relative_to(SRC).as_posix()
   if rel not in before or before[rel]["sha256"]!=sha(capture(manifest)):raise ValueError("local package")
   local.append({"id":p["id"],"manifest":rel});continue
  if p["source"]!="registry+https://github.com/rust-lang/crates.io-index":raise ValueError("unsupported source")
  root=Path(p["manifest_path"]).parent;name=p["name"]+"-"+p["version"]
  if root.name!=name or root.resolve(strict=True)!=root:raise ValueError("registry root")
  archive=root.parent.parent.parent/"cache"/root.parent.name/(name+".crate")
  raw=capture(archive);expected=locked[key]["checksum"]
  if sha(raw)!=expected:raise ValueError("locked crate checksum "+name)
  expected_files={}
  with tarfile.open(fileobj=io.BytesIO(raw),mode="r:gz") as tf:
   for member in tf.getmembers():
    path=PurePosixPath(member.name)
    if path.is_absolute() or any(x in ("..",".") for x in path.parts) or not path.parts or path.parts[0]!=name:raise ValueError("crate path")
    if member.isdir():continue
    if not member.isfile() or len(path.parts)<2:raise ValueError("nonregular crate member")
    rel=PurePosixPath(*path.parts[1:]).as_posix()
    if rel in expected_files:raise ValueError("duplicate crate path")
    stream=tf.extractfile(member)
    if stream is None:raise ValueError("unreadable crate file")
    body=stream.read(268435457)
    if len(body)!=member.size or len(body)>268435456:raise ValueError("crate file bound")
    actual=capture(root/rel)
    if actual!=body:raise ValueError("registry source mismatch "+name+"/"+rel)
    expected_files[rel]=record(body)
  actual_names=set()
  for directory,dirs,names in os.walk(root,followlinks=False):
   for d in dirs:
    if (Path(directory)/d).is_symlink():raise ValueError("registry directory symlink")
   for n in names:actual_names.add((Path(directory)/n).relative_to(root).as_posix())
  extras=actual_names-set(expected_files)
  if not extras.issubset({".cargo-ok",".cargo-checksum.json"}):raise ValueError("unexpected registry files "+name+repr(extras))
  if ".cargo-checksum.json" in extras:
   check=json.loads(capture(root/".cargo-checksum.json"))
   if check["package"]!=expected or check["files"]!={k:v["sha256"] for k,v in expected_files.items()}:raise ValueError("cargo checksum inventory")
  if ".cargo-ok" in extras:capture(root/".cargo-ok",65536)
  files[name]=expected_files
  report["registry_packages"].append({"id":p["id"],"name":p["name"],"version":p["version"],"archive":record(raw),"lock_checksum":expected,"source_files":len(expected_files),"source_bytes":sum(x["bytes"] for x in expected_files.values()),"source_manifest_sha256":sha(json.dumps(expected_files,sort_keys=True,separators=(",",":")).encode()),"allowed_cargo_metadata":sorted(extras)})
  if len(report["registry_packages"])%50==0:print(json.dumps({"registry_packages_verified":len(report["registry_packages"])}),flush=True)
 report["local_packages"]=local
 report["complete_registry_files"]=write("REGISTRY-FILES.json",files)
 report["metadata_packages"]=len(meta["packages"])
 report["registry_package_count"]=len(report["registry_packages"])
 report["registry_source_file_count"]=sum(x["source_files"] for x in report["registry_packages"])
 report["registry_source_bytes"]=sum(x["source_bytes"] for x in report["registry_packages"])
 report["lock"]=record(lock_bytes)
 report["frozen_binary"]=record(inputs["hepta-runtime-c703-native-v1"])
 report["producer_inputs"]={n:record(b) for n,b in inputs.items()}
 report["toolchain"]={}
 for name,row in custody["toolchain"].items():
  b=capture(row["path"])
  if record(b)!={"bytes":row["bytes"],"sha256":row["sha256"]}:raise ValueError("toolchain changed")
  report["toolchain"][name]=record(b)
 report["rustc_shared_libraries"]={}
 toolroot=Path(custody["toolchain"]["rustc"]["path"]).parent.parent
 for candidate in sorted((toolroot/"lib").glob("*.so*")):
  real=candidate.resolve(strict=True);name=real.relative_to(toolroot).as_posix()
  if name not in report["rustc_shared_libraries"]:report["rustc_shared_libraries"][name]=record(capture(real))
 report["toolchain_identity_scope"]="post-build file identities; no loaded-memory or source-to-binary proof"
 after=source_map();report["source_after"]=write("SOURCE-AFTER.json",after)
 if after!=before:raise ValueError("source changed over custody")
 for name,old in inputs.items():
  if capture(BASE/name)!=old:raise ValueError("frozen producer input changed")
 for name,identity in observed.items():
  now=os.stat(name,follow_symlinks=False)
  if (now.st_dev,now.st_ino,now.st_mode,now.st_size,now.st_mtime_ns,now.st_ctime_ns)!=identity:raise ValueError("captured file identity changed "+name)
 report.update(passed=True,status="COMPLETE_LOCKED_HOST_SOURCE_SUPERSET_VERIFIED",source_files=len(before),source_unchanged=True,all_observed_file_identities_unchanged=True,all_registered_crate_archive_bytes_and_full_extracted_source_matched=True,physical_files_observed=len(observed))
except BaseException:
 report["error"]=traceback.format_exc()
 raise
finally:
 report["elapsed_seconds"]=time.monotonic()-started
 pin=write("RESULT.json",report)
 print(json.dumps({"passed":report["passed"],"result":pin,"output":str(OUT),"packages":len(report["registry_packages"])}),flush=True)
