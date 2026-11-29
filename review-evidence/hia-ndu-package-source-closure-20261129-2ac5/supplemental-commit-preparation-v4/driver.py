from pathlib import Path
import hashlib,json,os,stat,subprocess,time
W=Path("/Users/qianqi/work/hia-ndu-release-member-names-20261128-2ac5")
N=W/"native-package-source"
P=N/"review-evidence/hia-ndu-package-source-closure-20261129-2ac5"
F=N/"review-evidence/hia-strict-wheel-388a-full-failure-20261129-2ac5"
BASE="388ab2a578e7ed3be00bd3849ca22705edc9bfab"
BRANCH="codex/hia-ndu-native-package-members-20261128-2ac5"
O=W/"ndu-package-source-closure-commit-v4";O.mkdir(mode=0o700)
env={**os.environ,"GIT_NO_LAZY_FETCH":"1","GIT_OPTIONAL_LOCKS":"0","PYTHONDONTWRITEBYTECODE":"1"}
def git(*a):
 p=subprocess.run(["git","-C",str(N),*a],env=env,capture_output=True)
 if p.returncode:
  (O/"failed-command.json").write_text(json.dumps({"argv":list(a),"returncode":p.returncode})+"\n")
  (O/"failed-command.stdout").write_bytes(p.stdout);(O/"failed-command.stderr").write_bytes(p.stderr)
  raise RuntimeError("git command failed: "+str(a))
 return p.stdout
def sha(b):return hashlib.sha256(b).hexdigest()
assert git("rev-parse","HEAD").decode().strip()==BASE
assert git("branch","--show-current").decode().strip()==BRANCH
audit=json.loads((P/"source-inverse.json").read_bytes());pins=audit["production_and_test_paths"];names=tuple(pins)
for n,pin in pins.items():
 raw=(N/n).read_bytes();assert len(raw)==pin["bytes"] and sha(raw)==pin["sha256"],n
old={n:git("show",BASE+":"+n) for n in names if n!="tests/test_hia_ndu_package_sources.py"}
raw=(N/"tools/hia_ndu_package.py").read_bytes();a=raw.index(b"def source_members(");b=raw.index(b"def package_input(")
assert raw[:a]+raw[b:]==old["tools/hia_ndu_package.py"]
new_import=b"        from tools.hia_ndu_package import host_source_members, source_members, stage_native_members\n        files.update(source_members(captured, files))\n        files.update(host_source_members(captured, files))\n"
assert (N/"tools/build_hia_default_release.py").read_bytes().replace(new_import,b"        from tools.hia_ndu_package import stage_native_members\n")==old["tools/build_hia_default_release.py"]
entry=b"    'tests/test_hia_ndu_package_sources.py',\n"
assert (N/"tools/hia_selfhost_contract.py").read_bytes().replace(entry,b"")==old["tools/hia_selfhost_contract.py"]
raw=(N/"MANIFEST.in").read_bytes();assert raw.startswith(old["MANIFEST.in"])
delta=raw[len(old["MANIFEST.in"]):];assert len(delta)==4308 and sha(delta)=="0dbd278f84c5b3c6de9922ac6db9a97e9afcc56fd59c61182df525a2a5051f51"
assert set(git("diff","--cached","--name-only").decode().splitlines())==set(names)
prefixes=tuple(p.relative_to(N).as_posix()+"/" for p in (P,F))
assert all(n.startswith(prefixes) for n in git("ls-files","--others","--exclude-standard").decode().splitlines())
Q=P/"supplemental-commit-preparation-v3";Q.mkdir(mode=0o700)
(Q/"driver.py").write_bytes((W/"ndu-package-source-closure-commit-driver-v3.py").read_bytes())
(Q/"original-pty.log").write_bytes(Path("/Users/qianqi/.local/state/hepta-runtime-mac-worker/terminals/dpty-9521252c39c54e63d012906563187710b92295b0386f962a4353e8fbb3fbb716/output.log").read_bytes())
(Q/"terminal.json").write_text(json.dumps({"status":"GIT_MODE_PREPARATION_REFUSAL","returncode":1,"head":BASE,"new_commit":False,"product_executed":False,"automatic_review_rejection":False,"cause":"new observer expected every non-0644 member to be 0400, but private metadata are 0600; exact all-byte data is unchanged"})+"\n")
mode_changes=[];cas=[]
for packet in (P,F):
 for path in sorted(packet.rglob("*")):
  if path.is_dir():continue
  st=path.lstat();assert stat.S_ISREG(st.st_mode) and st.st_nlink==1
  assert st.st_size<100<<20
  if stat.S_IMODE(st.st_mode)!=0o644:
   assert stat.S_IMODE(st.st_mode) in (0o400,0o600)
   mode_changes.append({"path":path.relative_to(N).as_posix(),"from":stat.S_IMODE(st.st_mode),"to":0o644});path.chmod(0o644)
  if path.parent.name=="cas":
   raw=path.read_bytes();assert sha(raw)==path.name
   cas.append({"path":path.relative_to(N).as_posix(),"bytes":len(raw),"sha256":path.name})
groups=[];group=[];total=0
for row in cas:
 if group and total+row["bytes"]>900*(1<<20):
  groups.append(group);group=[];total=0
 group.append(row);total+=row["bytes"]
if group:groups.append(group)
plan={"schema":"hia.ordinary.evidence-commit-plan.v1","base":BASE,"branch":BRANCH,"maximum_logical_cas_bytes_per_commit":900*(1<<20),"ordinary_fast_forward_only":True,"reason":"preserve complete original CAS with normal commits suitable for GitHub's 2GiB single-push transport boundary","groups":groups,"source_pins":pins,"qualification_scope":{"component_source65":True,"component_17_plus_3_plus_97":True,"fresh_whole":False,"machine112":False}}
(P/"ordinary-commit-plan.json").write_text(json.dumps(plan,sort_keys=True,indent=2)+"\n")
(O/"physical-mode-representation.json").write_text(json.dumps({"original_external_CAS_untouched":True,"changes":mode_changes},sort_keys=True,indent=2)+"\n")
git("restore","--staged","--",*names)
assert git("diff","--cached","--name-only")==b""
commits=[];previous=BASE;started=time.monotonic()
def commit(paths,title,label):
 global previous
 git("add","--sparse","--",*paths)
 staged=git("diff","--cached","--name-only").decode().splitlines();assert set(staged)==set(paths),(label,staged)
 git("diff","--cached","--check")
 body=O/(label+"-message.txt")
 body.write_text(title+"\n\nPreserve complete original bytes and explicitly recorded qualification scopes.\nNo test, source limit, original failure or native qualification is removed.\n")
 p=subprocess.run(["git","-C",str(N),"commit","--file",str(body)],env=env,capture_output=True)
 (O/(label+".stdout")).write_bytes(p.stdout);(O/(label+".stderr")).write_bytes(p.stderr);p.check_returncode()
 head=git("rev-parse","HEAD").decode().strip();assert git("rev-parse","HEAD^").decode().strip()==previous
 record={"head":head,"parent":previous,"tree":git("rev-parse","HEAD^{tree}").decode().strip(),"paths":len(paths),"label":label}
 commits.append(record);previous=head
 (O/"progress.json").write_text(json.dumps({"commits":commits},sort_keys=True,indent=2)+"\n")
 print(json.dumps({"event":"NORMAL_COMMIT",**record}),flush=True)
for i,g in enumerate(groups,1):
 commit([r["path"] for r in g],f"Preserve NDU strict-build and component originals, CAS part {i}/{len(groups)}",f"cas-{i}")
final=list(names)
for packet in (P,F):
 for path in sorted(packet.rglob("*")):
  if path.is_file() and path.parent.name!="cas":final.append(path.relative_to(N).as_posix())
commit(final,"Package the complete NDU source domain and bound policy self-source","source-and-complete-packets")
assert git("status","--porcelain=v1")==b"",git("status","--porcelain=v1")
for n,pin in pins.items():
 raw=git("show","HEAD:"+n);assert len(raw)==pin["bytes"] and sha(raw)==pin["sha256"]
for packet in (P,F):
 actual={p.relative_to(N).as_posix() for p in packet.rglob("*") if p.is_file()}
 tracked=set(git("ls-files","--",packet.relative_to(N).as_posix()).decode().splitlines())
 assert actual==tracked
report={"status":"NORMAL_COMPLETE_SOURCE_AND_EVIDENCE_HISTORY","head":previous,"tree":git("rev-parse","HEAD^{tree}").decode().strip(),"base":BASE,"branch":BRANCH,"commits":commits,"source_pins":pins,"cas_files":len(cas),"cas_bytes":sum(r["bytes"] for r in cas),"source_controls":65,"component_17_plus_3_plus_97":True,"whole_native_delivery_qualified":False,"machine112_qualified":False,"clean":True,"seconds":time.monotonic()-started}
(O/"terminal.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
(W/"ndu-package-source-closure-commit.json").write_text(json.dumps(report,sort_keys=True,indent=2)+"\n")
print(json.dumps(report),flush=True)
