"""Copy only exact recognized historical development helper files for current package test."""
if not __debug__:raise SystemExit("qualification requires active assertions")
from pathlib import Path
import hashlib,json,shutil,sys
D,P=map(lambda x:Path(x).resolve(),sys.argv[1:3]);assert not D.exists();D.mkdir(mode=0o700)
raw=(P/"BUILD.json").read_bytes();build=json.loads(raw);assert build["baseline"]["public_head"]=="b280f4bb11a5094195d31e117e18ffcf0873a651" and not build["matching_cold"]
I=D/"images-exact";I.mkdir(mode=0o700);(I/"BUILD.json").write_bytes(raw)
for role,spec in build["helpers"].items():
 for kind in ("source","object","image"):
  s=P/spec[kind+"_path"];t=I/spec[kind+"_path"];t.parent.mkdir(exist_ok=True)
  b=s.read_bytes();assert hashlib.sha256(b).hexdigest()==spec[kind+"_sha256"];t.write_bytes(b);assert t.stat().st_nlink==1 and t.read_bytes()==b
print("copied exact recognized development artifacts only; no matching current cold claim for these DSOs")
