#!/usr/bin/env python3
from pathlib import Path
from hashlib import sha256
import json,sys,tarfile
root=Path(sys.argv[1]).resolve()
p=json.loads((root/"PUBLICATION.json").read_bytes())
assert p["source_head"]=="c981ee2e9a51406803735c230177321c5cdf59b4"
archive=root/"D6-original565-complete-evidence.tar.xz"
with archive.open("xb") as out:
 for row in p["parts"]:
  name=row["name"];assert Path(name).name==name
  raw=(root/name).read_bytes()
  assert len(raw)==row["bytes"] and sha256(raw).hexdigest()==row["sha256"]
  out.write(raw)
h=sha256()
with archive.open("rb") as f:
 while chunk:=f.read(1048576):h.update(chunk)
assert archive.stat().st_size==p["archive"]["bytes"] and h.hexdigest()==p["archive"]["sha256"]
manifest_raw=(root/"ARCHIVE-MANIFEST.json").read_bytes()
manifest=json.loads(manifest_raw);assert manifest["source_head"]==p["source_head"]
expected={r["path"]:r for r in manifest["files"]};assert len(expected)==len(manifest["files"])
seen=set()
with tarfile.open(archive,"r:xz") as tar:
 for member in tar:
  assert member.isfile() and member.name not in seen and not member.name.startswith("/") and ".." not in Path(member.name).parts
  seen.add(member.name);stream=tar.extractfile(member);digest=sha256();size=0
  while chunk:=stream.read(1048576):digest.update(chunk);size+=len(chunk)
  row={"bytes":len(manifest_raw),"sha256":sha256(manifest_raw).hexdigest()} if member.name=="ARCHIVE-MANIFEST.json" else expected[member.name]
  assert size==row["bytes"] and digest.hexdigest()==row["sha256"],member.name
assert seen==set(expected)|{"ARCHIVE-MANIFEST.json"}
print(json.dumps({"status":"COMPLETE_ARCHIVE_VERIFIED","members":len(seen),"source_head":p["source_head"],"test_rerun":False,"whole_hosted_ci_or_installed_campaign_claimed":False},sort_keys=True))
