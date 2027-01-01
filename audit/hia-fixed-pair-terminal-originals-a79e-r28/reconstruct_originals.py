import base64,hashlib,json,lzma,sys
from pathlib import Path
p=Path(sys.argv[1]);out=Path(sys.argv[2]);out.mkdir(parents=True,exist_ok=True)
for row in json.loads(p.read_bytes())["files"]:
 b=base64.b64decode(row["xz_base64"],validate=True)
 assert len(b)==row["xz"]["bytes"] and hashlib.sha256(b).hexdigest()==row["xz"]["sha256"]
 raw=lzma.decompress(b);m=row["original"]
 assert len(raw)==m["bytes"] and hashlib.sha256(raw).hexdigest()==m["sha256"]
 assert hashlib.sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest()==m["git_blob"]
 name=Path(row["name"]);assert name.name==str(name)
 target=out/name
 with target.open("xb") as f:f.write(raw)
 print(name,len(raw),m["sha256"])
