"""Capture the complete D93 checkout plus the two explicit candidate sources."""
import hashlib,json,os,pathlib,stat,subprocess,sys
ROOT=pathlib.Path(sys.argv[2]).resolve(strict=True)
OUT=pathlib.Path(os.environ["RUNNER_TEMP"])/"bootstrap-proof-source-custody"
OUT.mkdir(mode=0o700,exist_ok=True)
BASE="93dc38752bc4300664d57aee58086a7c6d92fda8"
OVERRIDES={
 "tools/hia_current_source_generation.py":{"bytes":172671,"sha256":"7d8bfd03c2383bbb60b213ff9ed98fe35193559faefbeca51e79f727caca99b7","git_blob":"288ee88abe30a0f5ba281a267a10d400ed9fe6f1","git_mode":"100644"},
 "tests/test_hia_bootstrap_proof_source_history.py":{"bytes":14845,"sha256":"ca00b2b62e0fa2058fa3a7a6dd54519b4b9f07d2bd90bcf2b0a960671b5b0919","git_blob":"3afc3500769c7cebeb3b2cfc25d6d280b93bc1a4","git_mode":"100644"}}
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
 if raw!=(OUT/"source-before.json").read_bytes():raise ValueError("complete source or any selected file identity changed")
 (OUT/"source-after.json").write_bytes(raw)
else:raise ValueError("unknown capture phase")
print("BOOTSTRAP_COMPLETE_SOURCE "+json.dumps({"phase":phase,"count":value["file_count"],
      "total_bytes":value["total_bytes"],"report_bytes":len(raw),
      "report_sha256":hashlib.sha256(raw).hexdigest(),"all_git_objects_and_modes_verified":True,
      "all_eight_identity_fields_unchanged":phase=="after"},sort_keys=True),flush=True)
