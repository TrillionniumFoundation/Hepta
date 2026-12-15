"""Prepare only Git data for the original normal package observer."""
from pathlib import Path
import hashlib,json,os,re,subprocess
HERE=Path(__file__).absolute().parent
SOURCE=Path(os.environ["HIA_PACKAGE_SOURCE"]).absolute()
ROOT=Path(os.environ["HIA_PACKAGE_OBSERVATION_ROOT"]).absolute()
binding=json.loads((HERE/"INPUTS.json").read_bytes())
assert binding["schema"]=="hepta.normal-package-cloud-inputs.v1"
assert os.environ.get("GITHUB_ACTIONS")=="true" and os.environ.get("GITHUB_EVENT_NAME")=="push"
assert os.environ.get("GITHUB_RUN_ATTEMPT")=="1"
assert os.environ.get("GITHUB_REF")=="refs/heads/"+binding["branch"]
assert os.environ.get("GITHUB_REPOSITORY")=="TrillionniumFoundation/Hepta"
expected=binding["source"]
assert all(type(expected[k]) is str and re.fullmatch("[0-9a-f]{40}",expected[k]) for k in ("head","tree"))
assert type(expected["files"]) is int and type(expected["bytes"]) is int
assert not ROOT.exists() and not ROOT.is_relative_to(SOURCE) and not SOURCE.is_relative_to(ROOT)
def git(*args):
 return subprocess.run(["git","-C",str(SOURCE),*args],capture_output=True,check=True,timeout=60,stdin=subprocess.DEVNULL).stdout
assert git("rev-parse","HEAD","HEAD^{tree}").decode().splitlines()==[expected["head"],expected["tree"]]
assert git("status","--porcelain","--untracked-files=all")==b""
commit=git("cat-file","commit",expected["head"])
assert hashlib.sha1(b"commit "+str(len(commit)).encode()+b"\0"+commit).hexdigest()==expected["head"]
old=binding["retained_base"]
old_commit=git("cat-file","commit",old["head"])
assert hashlib.sha1(b"commit "+str(len(old_commit)).encode()+b"\0"+old_commit).hexdigest()==old["head"]
assert old_commit.split(b"\n",1)[0]==("tree "+old["tree"]).encode()
entries=[]
for raw in git("ls-tree","-r","-l","-z","--full-tree",expected["head"]).split(b"\0"):
 if not raw:continue
 fields,name=raw.split(b"\t",1)
 mode,kind,sha,size=fields.decode("ascii").split()
 assert kind=="blob" and mode in ("100644","100755")
 entries.append({"path":name.decode("utf-8"),"mode":mode,"sha":sha,"size":int(size)})
assert len(entries)==expected["files"] and len({r["path"] for r in entries})==len(entries)
assert sum(r["size"] for r in entries)==expected["bytes"]
observer=(HERE/"observe_normal_package.py").read_bytes()
assert len(observer)==binding["observer"]["bytes"]
assert hashlib.sha256(observer).hexdigest()==binding["observer"]["sha256"]
ROOT.mkdir(mode=0o700)
(ROOT/"INPUT_TREE.json").write_text(json.dumps({"entries":entries},sort_keys=True,separators=(",",":"))+"\n")
(ROOT/"INPUT_COMMIT.bin").write_bytes(commit)
(ROOT/"RETAINED_BASE_COMMIT.bin").write_bytes(old_commit)
(ROOT/"PREFLIGHT.json").write_text(json.dumps({"schema":"hepta.normal-package-preflight.v1","source":expected,"retained_base":old,"project_imported":False,"native_vm_install_worker_executed":False},sort_keys=True,indent=2)+"\n")
print(json.dumps({"preflight":"PASS","source":expected},sort_keys=True))
