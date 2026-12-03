"""Capture every physical file of the actual combined Git candidate."""
import hashlib,json,os,pathlib,stat,subprocess,sys
ROOT=pathlib.Path(sys.argv[2]).resolve(strict=True)
EXECUTION_CONTROL = len(sys.argv) == 4 and sys.argv[3] == "execution"
OUT=pathlib.Path(os.environ["RUNNER_TEMP"])/("dispatch-execution-custody" if EXECUTION_CONTROL else "bootstrap-proof-source-custody")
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
  changed=[name for name,row in files.items() if row!=previous["files"][name]]
  if changed!=["hepta/hia_program_runtime.py"]:
   raise ValueError("private execution differs outside the exact original source-mutation control")
  name=changed[0]
  before_identity=previous["files"][name]["identity"]
  after_identity=files[name]["identity"]
  differences=[index for index,(a,b) in enumerate(zip(before_identity,after_identity)) if a!=b]
  if differences!=[6,7]:
   raise ValueError("private source control changed more than original mtime and ctime")
  normalized=json.loads(previous_raw)
  normalized["files"][name]["identity"][6:8]=after_identity[6:8]
  if normalized!=value:
   raise ValueError("private source bytes, modes, Git identity or other physical fields changed")
  print("DISPATCH_EXPECTED_PRIVATE_SOURCE_MUTATION "+json.dumps({
   "test":"tests.test_hia_program_runtime_dispatch.RuntimeDispatchAdmissionTests.test_whole_source_late_change_refuses_new_dispatch_and_is_restored",
   "path":name,"changed_fields":["st_mtime_ns","st_ctime_ns"],
   "before":before_identity,"after":after_identity,
   "all_bytes_modes_git_and_other_physical_fields_unchanged":True,
   "product_checkout_mutated":False},sort_keys=True),flush=True)
 elif raw!=previous_raw:
  raise ValueError("complete source or any selected file identity changed")
else:raise ValueError("unknown capture phase")
print("BOOTSTRAP_COMPLETE_SOURCE "+json.dumps({"phase":phase,"count":value["file_count"],
      "total_bytes":value["total_bytes"],"report_bytes":len(raw),
      "report_sha256":hashlib.sha256(raw).hexdigest(),"all_git_objects_and_modes_verified":True,
      "all_eight_identity_fields_unchanged":phase=="after" and not EXECUTION_CONTROL,
      "private_original_negative_control":EXECUTION_CONTROL},sort_keys=True),flush=True)
