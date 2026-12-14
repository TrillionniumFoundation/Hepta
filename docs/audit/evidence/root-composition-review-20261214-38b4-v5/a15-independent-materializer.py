"""A15 source-only materialization in a distinct Git store; original UNKNOWN is retained."""
from __future__ import annotations
import gzip,hashlib,json,os,shutil,stat,subprocess,sys,time,traceback
from pathlib import Path
os.umask(0o022);os.sched_setaffinity(0,{31})
base=Path("/home/qq/hia-audit-38b4-20261213/current-snapshot-leaves-a15-materialized-v2-38b4")
source=base/"Hepta";out=base/"source-freeze-v1"
cache=Path("/home/qq/hia-audit-38b4-20261213/current-input-guard-a14-r2-38b4/Hepta")
head="117710ef692904e45338df5661bb2abf7a288551";tree="45337488757a529506eec6b8e1057efe0d896b04"
prior="b00863cdfe9d22794c452d048250dfa382bfeb3d"
prior_tree="dfdc3a36177d66a2231c78cf85781f0f70c9a957"
changed={"tools/hia_current_prepare_c6_source_generation_binding.py":"840b8e9a6d9c1a08ba14d75a7c5a2b9b297e4502","tests/test_hia_current_constructor_preparation.py":"128c946568502281566fbf9d0dfc0cd09c22f0df"}
OLD_UNKNOWN={"session_id":"dpty-49f56442b8dc1f8cbc81fdfdd989ba2cbd1192fa0dcbd5d70b55d170044b0381",
 "idempotency_key":"verification-platform-a15-117710ef-source-freeze-v1-20261214-38b4",
 "request_git_blob":"1d0e33394d7206bbd6eabb9b51037d8a3447705c",
 "terminal_known":False,"replayed":False,"original_directory_written":False}
OWNER_PINS={"tools/hia_reference_fixture_process_owner.py":{"bytes":7382,"sha256":"65a4e0454f6cc873f7ba45964cb790381ff7199a118e2c132123a771fc884544"},
 "tools/hia_selfhost_process_owner.py":{"bytes":17601,"sha256":"36946082b3345f45ee2b28f1f810a22936d182a586cd0404154dfb01b3bd53a2"}}
fields=("st_dev","st_ino","st_mode","st_uid","st_gid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")
def wire(x):return (json.dumps(x,sort_keys=True,indent=2,allow_nan=False)+"\n").encode()
def pin(raw):return {"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest()}
def save(name,x):
 raw=x if isinstance(x,bytes) else wire(x)
 with (out/name).open("xb") as f:f.write(raw);f.flush();os.fsync(f.fileno())
 return pin(raw)
def git(*args):return subprocess.check_output(["git","-c","core.fsmonitor=false","-C",str(source),*args],timeout=60)
def snapshot():
 hashes,physical={},{}
 for row in git("ls-files","--stage","-z").split(b"\0"):
  if not row:continue
  header,_,name=row.partition(b"\t");mode,blob,stage=header.split()
  assert stage==b"0" and mode in (b"100644",b"100755")
  name=name.decode();path=source/name
  assert path.resolve(strict=True)==path
  fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
  try:
   before=os.fstat(fd);assert stat.S_ISREG(before.st_mode) and before.st_nlink==1
   assert stat.S_IMODE(before.st_mode)==(0o644 if mode==b"100644" else 0o755)
   sha=hashlib.sha256();g=hashlib.sha1(("blob "+str(before.st_size)+"\0").encode());size=0
   while True:
    data=os.read(fd,1<<20)
    if not data:break
    sha.update(data);g.update(data);size+=len(data)
   after=os.fstat(fd);stamp=tuple(getattr(before,key)for key in fields)
   assert stamp==tuple(getattr(after,key)for key in fields) and size==before.st_size
   assert g.hexdigest()==blob.decode()
  finally:os.close(fd)
  hashes[name]=sha.hexdigest();physical[name]=list(stamp)
 assert len(hashes)==11027
 return hashes,physical

def git_at(root,*args):
 return subprocess.check_output(["git","-c","core.fsmonitor=false","-C",str(root),*args],timeout=60)
def isolated_store():
 gitdir=source/".git"
 assert gitdir.is_dir() and not gitdir.is_symlink()
 assert git("rev-parse","--absolute-git-dir").decode().strip()==str(gitdir)
 common=Path(git("rev-parse","--git-common-dir").decode().strip())
 if not common.is_absolute():common=source/common
 assert common.resolve(strict=True)==gitdir and not (gitdir/"commondir").exists()
 assert not (gitdir/"objects/info/alternates").exists()
 for directory,dirs,files in os.walk(gitdir):
  for name in dirs:assert not (Path(directory)/name).is_symlink()
  for name in files:
   info=(Path(directory)/name).lstat()
   assert stat.S_ISREG(info.st_mode) and info.st_nlink==1
 return {"private_git_directory":str(gitdir),"private_common_directory":str(gitdir),
         "alternates":False,"all_git_files_regular_single_link":True}
def materialize():
 started=time.monotonic();commands=[];result={"passed":False,"head":head,"tree":tree,"parent":prior,
  "native_calls":0,"source_tests_executed":False,"ordinary_qualified":False,"old_attempt":OLD_UNKNOWN}
 def command(label,argv,seconds):
  begin=time.monotonic()
  p=subprocess.run(argv,stdin=subprocess.DEVNULL,capture_output=True,timeout=seconds,check=False)
  stdout=save(label+".stdout.raw",p.stdout);stderr=save(label+".stderr.raw",p.stderr)
  row={"argv":argv,"returncode":p.returncode,"timeout_seconds":seconds,
       "elapsed_seconds":time.monotonic()-begin,"stdout":stdout,"stderr":stderr}
  commands.append(row);save(label+".json",row)
  assert p.returncode==0
 try:
  assert base.is_dir() and out.is_dir() and not source.exists()
  assert base.resolve(strict=True)==base and cache.resolve(strict=True)==cache
  for name in ("GIT_DIR","GIT_COMMON_DIR","GIT_WORK_TREE","GIT_INDEX_FILE","GIT_OBJECT_DIRECTORY","GIT_ALTERNATE_OBJECT_DIRECTORIES"):
   assert name not in os.environ
  resources={"cpu_affinity":sorted(os.sched_getaffinity(0)),"logical_cpus":os.cpu_count(),
   "loadavg":list(os.getloadavg()),"disk_free_before":shutil.disk_usage(base).free,
   "meminfo":Path("/proc/meminfo").read_text(),"source_cache":str(cache)}
  assert resources["cpu_affinity"]==[31] and resources["disk_free_before"] >= 8*(1<<30)
  save("RESOURCES.json",resources)
  assert git_at(cache,"rev-parse","HEAD").decode().strip()==prior
  assert git_at(cache,"rev-parse","HEAD^{tree}").decode().strip()==prior_tree
  # Normal local Git transport reads immutable objects; no shared index, hard links or alternates.
  command("01-clone",["git","-c","core.fsmonitor=false","clone","--no-local","--no-hardlinks",
   "--no-checkout","--single-branch","--",cache.as_uri(),str(source)],90)
  command("02-fetch",["git","-c","core.fsmonitor=false","-C",str(source),"-c","http.version=HTTP/1.1",
   "fetch","--no-tags","https://github.com/TrillionniumFoundation/Hepta.git",head],90)
  command("03-checkout",["git","-c","core.fsmonitor=false","-C",str(source),"checkout","--detach",head],30)
  assert git("rev-parse","HEAD").decode().strip()==head
  assert git("rev-parse","HEAD^{tree}").decode().strip()==tree
  assert git("status","--porcelain","--untracked-files=all")==b""
  git_custody=isolated_store()
  commit_raw=git("cat-file","commit",head);parent_raw=git("cat-file","commit",prior)
  for name,raw,expected in (("COMMIT.raw",commit_raw,head),("PARENT.raw",parent_raw,prior)):
   assert hashlib.sha1(("commit "+str(len(raw))+"\0").encode()+raw).hexdigest()==expected
   save(name,raw)
  headers=commit_raw.split(b"\n\n",1)[0].splitlines()
  assert [line[7:].decode() for line in headers if line.startswith(b"parent ")]==[prior]
  assert [line[5:].decode() for line in headers if line.startswith(b"tree ")]==[tree]
  assert parent_raw.startswith(("tree "+prior_tree+"\n").encode())
  for name,blob in changed.items():assert git("rev-parse","HEAD:"+name).decode().strip()==blob
  assert git_at(cache,"rev-parse","HEAD").decode().strip()==prior
  before,physical_before=snapshot()
  before_pins={"source_map":save("SOURCE_SHA256.json",before),"physical_map":save("SOURCE_PHYSICAL.json",physical_before)}
  manifest_raw=(source/"docs/hia_current_constructor_prepare_evidence/physical-manifest.json").read_bytes()
  assert pin(manifest_raw)=={"bytes":1121,"sha256":"1f3ce62efdd72d2ebe068652109866f52be0eb04bbf9bef979ca64ebbb6b5a9e"}
  manifest=json.loads(manifest_raw)
  packed=(source/"docs/hia_current_constructor_prepare_evidence/physical-current-components.json.gz").read_bytes()
  raw=gzip.decompress(packed)
  assert pin(raw)=={"bytes":3927712,"sha256":"8afb84780f70c28693f09b53fa77916437bd24f642fa6ba356aa027de4d6c69b"}
  assert pin(packed)==manifest["compressed"] and pin(raw)==manifest["expanded"]
  record=json.loads(raw);captures=record["source_inputs"];assert len(captures)==2209
  assert manifest["source"]==record["source_before"]==record["source_after"]=={"commit":"1fa1abbfbfdfa6587c2d144037b1ead6efd04c76","tree":"978d2dc666c5c2a0eda87f6ce0f11cdb9ae54033"}
  for name,p in captures.items():assert p=={"bytes":physical_before[name][6],"sha256":before[name]}
  authority=json.loads((source/"docs/HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes())
  assert authority["schema"]=="hepta.hia.native-source-authority.v1"
  native=authority["paths"];assert len(native)==len(set(native))==1889
  contract_name="docs/HIA_SELFHOST_CORE_SUPPORT.json"
  contract=json.loads((source/contract_name).read_bytes());files=contract["source_identity"]["files"]
  assert len(files)==1888 and set(native)==set(files)|{contract_name}
  assert all(before[name]==digest for name,digest in files.items())
  cold_path=Path("/home/qq/hia-audit-38b4-20261213/native-unified-1889-prepared-v1-38b4/frozen-81635e24-v1/native-cold-storage/cold/final-cold.json")
  cold_raw=cold_path.read_bytes()
  assert pin(cold_raw)=={"bytes":260558,"sha256":"54106a932eb6fdbcd08e379fcc3fb355c121f478ab8708831235e8dbfec72198"}
  cold=json.loads(cold_raw)
  assert cold["source_manifest"]=={name:before[name]for name in native}
  assets=sorted(name for name in before if name.startswith(("native/bootstrap/linux-x86_64/","native/frontend/linux-x86_64/")))
  assert len(assets)==13 and set(assets)<=set(captures)
  assert not set(changed)&(set(captures)|set(native))
  boundary={"schema":"hepta.audit.a15-original-domain-boundary.v1","changed_paths_from_b008":sorted(changed),"changed_paths_in_actual_component_capture":[],"changed_paths_in_native_authority":[],"actual_component_capture_count":2209,"all_2209_current_bytes_equal_original_A13_captures":True,"original_component_producer_source":manifest["source"],"original_report":pin(raw),"old_component_report_relabelled":False,"native_authority_paths":1889,"cold_source_paths":1888,"original_cold":pin(cold_raw),"all_native_cold_source_hashes_match":True,"canonical_asset_paths":assets,"all_13_canonical_assets_still_captured_and_unchanged":True,"new_source_gate_required":113,"source_budget_seconds":900,"ordinary_budget_seconds":1830,"cleanup_seconds":3,"source_gate_or_ordinary_pass_claimed":False}
  boundary_pin=save("BOUNDARY.json",boundary)
  after,physical_after=snapshot()
  assert before==after and physical_before==physical_after
  assert git("status","--porcelain","--untracked-files=all")==b""
  assert isolated_store()==git_custody
  save("AFTER_SOURCE_SHA256.json",after);save("AFTER_SOURCE_PHYSICAL.json",physical_after)
  result.update({"passed":True,"tracked":11027,**before_pins,"git_custody":git_custody,
   "physical_source_bytes_unchanged_during_freeze":True,"git_clean":True,"boundary":boundary_pin,
   "actual_component_capture_count":2209,"native_authority_paths":1889,"native_contract_file_count":1888,
   "original_cold_manifest_count":len(cold["source_manifest"]),"canonical_asset_count":13,
   "source_gate_expected":113,"source_budget_seconds":900,"cleanup_seconds":3,
   "new_component_executed":False,"materialization_seconds":time.monotonic()-started})
 except BaseException:
  result["exception"]=traceback.format_exc()
 result["commands"]=commands;result["elapsed_seconds"]=time.monotonic()-started
 save("FREEZE.json",result);print(json.dumps(result,sort_keys=True),flush=True)
 return 0 if result["passed"] else 1
if sys.argv[1:]==["--materialize"]:
 raise SystemExit(materialize())
assert sys.argv[1:]==[]
assert not base.exists()
base.mkdir(mode=0o700);out.mkdir(mode=0o700);(out/"tmp").mkdir(mode=0o700)
os.environ["TMPDIR"]=str(out/"tmp");os.environ["PYTHONDONTWRITEBYTECODE"]="1"
started=time.monotonic()
result={"schema":"hepta.audit.a15-distinct-source-materialization.v2","passed":False,
 "head":head,"tree":tree,"parent":prior,"old_attempt":OLD_UNKNOWN,
 "source_only_materialization":True,"native_calls":0,"source_tests_executed":False,
 "ordinary_qualified":False,"materialization_budget_seconds":240,"cleanup_seconds":3,
 "outer_operator_timeout_seconds":270,"exception":None}
try:
 before_owner={name:pin((cache/name).read_bytes()) for name in OWNER_PINS}
 assert before_owner==OWNER_PINS
 save("OWNER_INPUTS.json",{"source":prior,"paths":OWNER_PINS,"read_only_source":str(cache)})
 sys.path.insert(0,str(cache))
 from tools import hia_reference_fixture_process_owner as owner
 relation=owner.source_relation()
 assert relation["complete_byte_inverse_verified"] is True and relation["ordinary_cold_budget_seconds"]==180
 assert relation["qualification_seconds"]==1830 and relation["cleanup_seconds"]==3
 result["owner_source_relation"]=relation
 returned=owner.run_owned([sys.executable,"-I","-B",str(Path(__file__).resolve()),"--materialize"],
  cwd=base,env=dict(os.environ),stdout_path=out/"stdout.raw",stderr_path=out/"stderr.raw",
  receipt_path=out/"OWNER.json",qualification_seconds=240,cleanup_seconds=3)
 save("OWNER_RETURNED.json",returned);result["owner"]=returned
 if (out/"FREEZE.json").exists():
  raw=(out/"FREEZE.json").read_bytes();result["inner_freeze_pin"]=pin(raw)
  inner=json.loads(raw);result.update({name:value for name,value in inner.items() if name not in ("passed","schema","exception")})
  result["inner_exception"]=inner.get("exception")
 else:inner={}
 after_owner={name:pin((cache/name).read_bytes()) for name in OWNER_PINS}
 checks={"owned_completed":returned.get("status")=="OWNED_PROCESS_COMPLETED",
  "returncodes_zero":returned.get("returncode")==0 and returned.get("supervisor_returncode")==0,
  "metadata_deadline":returned.get("qualification_seconds")==240 and returned.get("cleanup_seconds")==3 and returned.get("timed_out") is False and returned.get("exit_observed_before_deadline") is True,
  "cleanup_complete":returned.get("cleanup",{}).get("complete") is True and returned.get("cleanup",{}).get("observed_echild") is True,
  "inner_freeze_passed":inner.get("passed") is True,"same_exact_source":inner.get("head")==head and inner.get("tree")==tree and inner.get("tracked")==11027,
  "complete_source_unchanged":inner.get("physical_source_bytes_unchanged_during_freeze") is True and inner.get("git_clean") is True,
  "original_owner_source_unchanged":before_owner==after_owner==OWNER_PINS,
  "qualification_not_transferred":inner.get("native_calls")==0 and inner.get("source_tests_executed") is False and inner.get("ordinary_qualified") is False}
 result["checks"]=checks;result["passed"]=all(checks.values())
except BaseException:
 result["exception"]=traceback.format_exc();result["passed"]=False
finally:
 result["elapsed_seconds"]=time.monotonic()-started
 result_pin=save("RESULT.json",result)
 print(json.dumps({"passed":result["passed"],"head":head,"tree":tree,"checks":result.get("checks"),
  "exception":result.get("exception"),"result_pin":result_pin},sort_keys=True),flush=True)
raise SystemExit(0 if result["passed"] else 1)
