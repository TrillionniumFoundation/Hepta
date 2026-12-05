import hashlib,json,os
from pathlib import Path
import subprocess,sys
raw=sys.stdin.buffer.read(262145)
if len(raw)>262144 or hashlib.sha256(raw).hexdigest()!=sys.argv[1]:raise ValueError("input identity differs")
payload=json.loads(raw)
root=Path(payload["root"])
if not root.is_absolute() or str(root)!="/tmp/hia-wheel-source-entry-diagnostic-desktop-20261205-b1359-v1":raise ValueError("unexpected control root")
root.mkdir(mode=0o700,exist_ok=False)
(root/"tmp").mkdir(mode=0o700)
with (root/"input.json").open("xb") as stream:stream.write(raw)
os.chmod(root/"input.json",0o600)
for relative,text in payload["files"].items():
    if relative.startswith("/") or any(part in ("",".","..") for part in relative.split("/")):raise ValueError("invalid fixed file")
    path=root/relative
    path.parent.mkdir(mode=0o700,parents=True,exist_ok=True)
    data=text.encode()
    pin={"bytes":len(data),"sha256":hashlib.sha256(data).hexdigest(),"git_blob":hashlib.sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest()}
    if pin!=payload["pins"][relative]:raise ValueError("input pin mismatch")
    with path.open("xb") as stream:stream.write(data)
    os.chmod(path,0o600)
run=subprocess.run([sys.executable,"-I","-B",str(root/"main.py"),sys.argv[1]],cwd=root,
                   env={"PATH":"/usr/local/bin:/usr/bin:/bin","LANG":"C.UTF-8","TMPDIR":str(root/"tmp"),"PYTHONDONTWRITEBYTECODE":"1"})
raise SystemExit(run.returncode)
