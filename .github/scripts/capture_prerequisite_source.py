"""Capture every physical file of the actual combined Git candidate."""
import hashlib,json,os,pathlib,stat,subprocess,sys
ROOT=pathlib.Path(sys.argv[2]).resolve(strict=True)
EXECUTION_CONTROL = len(sys.argv) == 4 and sys.argv[3] == "execution"
OUT=pathlib.Path(os.environ["RUNNER_TEMP"])/("original-prerequisite-execution-custody" if EXECUTION_CONTROL else "original-prerequisite-product-custody")
OUT.mkdir(mode=0o700,exist_ok=True)
BASE="951a1f8f10463a194e7121ff7fea082eb69cccc1"
OVERRIDES={}
def run(*args):
 return subprocess.check_output(["git","-C",str(ROOT),*args],timeout=30)
def stamp(s):
 return [getattr(s,k) for k in ("st_dev","st_ino","st_mode","st_uid","st_nlink","st_size","st_mtime_ns","st_ctime_ns")]
if run("rev-parse","HEAD").decode().strip()!=BASE:raise ValueError("original checkout commit differs")
tree=run("ls-tree","-rz","--full-tree",BASE)
selected={}
for entry in tree.split(b"\0"):
 if not entry:continue
 meta,name=entry.split(b"\t",1);mode,kind,blob=meta.decode("ascii").split()
 name=name.decode("utf-8")
 if kind!="blob" or mode not in ("100644","100755") or name in selected:raise ValueError("unexpected source tree entry")
 selected[name]={"git_blob":blob,"git_mode":mode}
selected.update(OVERRIDES)
files={}
for name,expected in sorted(selected.items()):
 path=ROOT/name;fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW)
 try:
  first=os.fstat(fd)
  if not stat.S_ISREG(first.st_mode) or first.st_nlink!=1:raise ValueError("source is not a singly owned regular file")
  with os.fdopen(fd,"rb",closefd=False) as stream:raw=stream.read()
  last=os.fstat(fd)
  if stamp(first)!=stamp(last) or stamp(last)!=stamp(path.lstat()):raise ValueError("source identity changed during full capture")
 finally:os.close(fd)
 actual={"bytes":len(raw),"sha256":hashlib.sha256(raw).hexdigest(),
         "git_blob":hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest(),
         "git_mode":"100755" if stat.S_IMODE(first.st_mode)&0o111 else "100644"}
 if any(actual[k]!=v for k,v in expected.items()):raise ValueError("complete source differs: "+name)
 files[name]={**actual,"identity":stamp(first)}
value={"schema":"hepta.bootstrap-proof-source-candidate-complete-custody.v1","base":BASE,
       "candidate_overrides":OVERRIDES,"files":files,"file_count":len(files),
       "total_bytes":sum(x["bytes"] for x in files.values()),
       "original_product_qualified":False}
raw=(json.dumps(value,sort_keys=True)+"\n").encode()
phase=sys.argv[1]
if phase=="before":
 (OUT/"source-before.json").write_bytes(raw)
elif phase=="after":
 (OUT/"source-after.json").write_bytes(raw)
 previous_raw=(OUT/"source-before.json").read_bytes()
 if EXECUTION_CONTROL:
  previous=json.loads(previous_raw)
  old_files=previous["files"]
  if set(old_files)!=set(files):
   raise ValueError("original regeneration changed the Git source path domain")
  changed=[]
  for name,row in files.items():
   if {k:v for k,v in row.items() if k!="identity"}!={k:v for k,v in old_files[name].items() if k!="identity"}:
    raise ValueError("original regeneration changed source bytes, modes or Git identity")
   if row["identity"]!=old_files[name]["identity"]:
    changed.append({"path":name,"before":old_files[name]["identity"],"after":row["identity"]})
  if {k:v for k,v in value.items() if k!="files"}!={k:v for k,v in previous.items() if k!="files"}:
   raise ValueError("original regeneration changed source metadata")
  # The original generator intentionally rewrites generated files. Its exact
  # gate is git diff --exit-code; full byte/mode/Git validation above preserves it.
  changes=(json.dumps({"schema":"hepta.original-source-regeneration-effects.v1","original_git_diff_gate_preserved":True,
   "execution_copy_only":True,"all_files_bytes_modes_git_unchanged":True,"changes":changed},sort_keys=True)+"\n").encode()
  (OUT/"original-generator-physical-effects.json").write_bytes(changes)
  print("ORIGINAL_GENERATION_EFFECTS "+json.dumps({"changed_file_identities":len(changed),"all_source_bytes_modes_git_unchanged":True,
   "effects_bytes":len(changes),"effects_sha256":hashlib.sha256(changes).hexdigest()},sort_keys=True),flush=True)
 elif raw!=previous_raw:
  raise ValueError("complete source or any selected file identity changed")
else:raise ValueError("unknown capture phase")
print("BOOTSTRAP_COMPLETE_SOURCE "+json.dumps({"phase":phase,"count":value["file_count"],
      "total_bytes":value["total_bytes"],"report_bytes":len(raw),
      "report_sha256":hashlib.sha256(raw).hexdigest(),"all_git_objects_and_modes_verified":True,
      "all_eight_identity_fields_unchanged":phase=="after" and not EXECUTION_CONTROL,
      "original_source_regeneration":EXECUTION_CONTROL},sort_keys=True),flush=True)
