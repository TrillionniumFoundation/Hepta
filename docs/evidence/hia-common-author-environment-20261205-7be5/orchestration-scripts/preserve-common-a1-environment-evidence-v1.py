#!/usr/bin/env python3
from pathlib import Path
from hashlib import sha256
import io,json,lzma,os,stat,subprocess,tarfile,time
ROOT=Path("/home/qq/hia-release-7be5b2c0120d")
OUT=ROOT/"common-a1-environment-evidence-v1"
OUT.mkdir(mode=0o700)
HEAD="bdf1e4e357fc051f9514582e2d67420f3a8ef19d"
TREE="c79c70658960baca45dfdca17556ec4d657b0edf"
RUNS=[
 ("common-a-bdf1e4-author-v1","1a2470b6a15-e37d-10a0f","strict custody 0644 rejected inherited umask 077 files",False),
 ("common-a-bdf1e4-author-022-v1","1a2470fb5f7-e37d-10a55","isolated official Python could not load libpython with the production empty environment",False),
 ("common-a-bdf1e4-author-selfcontained-v1","1a2471e635d-e37d-10b50","all original source preparation stages passed; A1 not published as F or qualified as D",True),
]
def pin(raw):return {"bytes":len(raw),"sha256":sha256(raw).hexdigest()}
def write(name,value):
 p=OUT/name;p.parent.mkdir(parents=True,exist_ok=True)
 p.write_text(json.dumps(value,indent=2,sort_keys=True)+"\n")
def git(cwd,*a):
 p=subprocess.run(["/usr/bin/git","--no-replace-objects",*a],cwd=cwd,capture_output=True,timeout=90)
 assert p.returncode==0,(a,p.returncode,p.stderr)
 return p.stdout
rows=[];members=[]
def include(path,member):
 s=path.lstat()
 assert stat.S_ISREG(s.st_mode),str(path)
 raw=path.read_bytes()
 members.append((path,member,{"path":member,**pin(raw),"mode":oct(stat.S_IMODE(s.st_mode))}))
def include_tree(name,exclude):
 directory=ROOT/name
 for current,dirs,files in os.walk(directory,followlinks=False):
  current=Path(current)
  if current==directory:dirs[:]=[d for d in dirs if d not in exclude]
  for filename in sorted(files):
   path=current/filename
   include(path,str(path.relative_to(ROOT)))
for name,job,diagnosis,passed in RUNS:
 directory=ROOT/name
 original=(directory/"orchestration.json").read_bytes()
 report=json.loads(original)
 assert report["passed"] is passed and report["requested_head"]==HEAD
 assert report["source_identity"]["tree"]==TREE
 source=directory/"source"
 assert git(source,"rev-parse","HEAD").decode().strip()==HEAD
 diff=git(source,"diff","--binary","--abbrev=40")
 status=git(source,"status","--porcelain=v1","--untracked-files=no").decode()
 patch_path=OUT/"post-run-source-diffs"/(name+".patch")
 patch_path.parent.mkdir(exist_ok=True)
 patch_path.write_bytes(diff)
 include(patch_path,str(patch_path.relative_to(OUT)))
 row={"run":name,"remote_job":job,"passed_source_preparation":passed,"diagnosis":diagnosis,
      "original_orchestration":pin(original),"post_run_git_diff":pin(diff),"post_run_tracked_status":status,
      "steps":[{"label":s["label"],"returncode":s["returncode"],"wall_ns":s["wall_ns"]} for s in report["steps"]]}
 if passed:
  assert pin(diff)==report["patch"]
  assert report["native_domain"]=={"paths":1910,"phases":60,"nodes":479890,"work_seconds":180,"cleanup_seconds":3}
  row["native_domain"]=report["native_domain"]
 rows.append(row)
 write("author-runs/"+name+".json",report)
 include_tree(name,{"source"})
for name in ("python-3.12.14-relocated-v2","native-install-prerequisites-relocated-v1","default-workflow-preflight-a1-v1"):
 include_tree(name,{"runtime","source","hia-native-default-tmp"})
include(ROOT/"python-3.12.14-official-v1/report.json","python-3.12.14-official-v1/report.json")
scripts=("prepare-common-source-v2.py","prepare-common-source-v3.py","prepare-common-source-v4.py",
 "derive-common-f-v4.py","qualify-common-d-default-v3.py","relocate-official-python-v1.py",
 "relocate-official-python-v2.py","prepare-relocated-install-venv-v1.py")
for name in scripts:
 include(ROOT/name,"orchestration-scripts/"+name)
 (OUT/"orchestration-scripts").mkdir(exist_ok=True)
 (OUT/"orchestration-scripts"/name).write_bytes((ROOT/name).read_bytes())
jobs=[r[1] for r in RUNS]+["1a2470b085b-e37d-10a08","1a24719e892-e37d-10b10",
 "1a2471c214a-e37d-10b37","1a2471fc279-e37d-10b62","1a247265402-e37d-10bd8"]
jobroot=Path("/home/qq/.local/state/hepta-runtime-mac-worker/jobs")
for job in jobs:
 directory=jobroot/job
 assert directory.is_dir(),str(directory)
 for name in ("request.json","started.json","launch.json","stdout.log","stderr.log","exit.json","exit.witness.json","child.json","owner-intent.json"):
  path=directory/name
  assert path.is_file(),str(path)
  include(path,"remote-job-records/"+job+"/"+name)
assert len({row["path"] for _,_,row in members})==len(members)
members.sort(key=lambda x:x[1])
manifest={"schema":"hia.original-common-author-records-manifest.v1","member_count":len(members),
 "uncompressed_file_bytes":sum(row["bytes"] for _,_,row in members),
 "excluded_reproducible_source_checkout":{"head":HEAD,"tree":TREE,
  "reason":"All source input captures are archived; exact Git A1 is durable; each preserved tree's post-run binary diff is included."},
 "excluded_official_python_archive":{"bytes":95088884,"sha256":"5a03168292516f6dd6dcf630f4bf5369b108abd7c699a7e1db37f1e622257fff",
 "reason":"Original public release archive remains unmodified remotely; included official report identifies the release asset."},
 "files":[row for _,_,row in members]}
write("original-records-manifest.json",manifest)
archive=OUT/"original-source-preparation-records.tar.xz"
started=time.monotonic_ns()
with lzma.open(archive,"xb",preset=6) as compressed:
 with tarfile.open(fileobj=compressed,mode="w") as tar:
  for path,name,row in members:
   raw=path.read_bytes();assert pin(raw)=={k:row[k] for k in ("bytes","sha256")},name
   info=tar.gettarinfo(str(path),arcname=name)
   assert info.isfile()
   tar.addfile(info,io.BytesIO(raw))
with tarfile.open(archive,"r:xz") as tar:
 observed=tar.getmembers();assert len(observed)==len(members)
 for record,(_path,name,row) in zip(observed,members):
  assert record.name==name
  raw=tar.extractfile(record).read()
  assert pin(raw)=={k:row[k] for k in ("bytes","sha256")}
summary={"schema":"hia.a1-source-preparation-environment-evidence.v1","source":{"head":HEAD,"tree":TREE},
 "generated_unix_ns":time.time_ns(),"scope":"A1 source preparation and environment repair only",
 "runs":rows,"archive":pin(archive.read_bytes()),"manifest":pin((OUT/"original-records-manifest.json").read_bytes()),
 "archive_roundtrip_every_member_verified":True,"archive_elapsed_ns":time.monotonic_ns()-started,
 "A1_source_preparation_passed":True,"A1_frozen_F_published":False,"A1_D_derived":False,
 "whole_cold_qualified":False,"default_install_executed":False,
 "A2_required_for_known_worker_admission_and_JSON_guard_fixes":True,
 "original_deadlines_or_native_runtime_environment_relaxed":False,
 "original_records_reconstructed":False,
 "post_run_source_diffs_captured_from_unchanged_preserved_worktrees":True}
write("summary.json",summary)
(OUT/"python-relocation-report.json").write_bytes((ROOT/"python-3.12.14-relocated-v2/report.json").read_bytes())
(OUT/"python-prerequisites-report.json").write_bytes((ROOT/"native-install-prerequisites-relocated-v1/report.json").read_bytes())
(OUT/"default-workflow-preflight-report.json").write_bytes((ROOT/"default-workflow-preflight-a1-v1/result.json").read_bytes())
print(json.dumps({"passed":True,"output":str(OUT),"archive":summary["archive"],"manifest":summary["manifest"],"member_count":manifest["member_count"],"raw_bytes":manifest["uncompressed_file_bytes"],"scope":summary["scope"]},sort_keys=True),flush=True)
