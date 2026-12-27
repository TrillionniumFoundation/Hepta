"""Archive re-created Linux and macOS objects only after comparing all measured inputs."""
from pathlib import Path
from hashlib import sha256
import io
import json
import sys
import zipfile

here=Path(__file__).resolve().parent
if len(sys.argv)!=4:
    raise SystemExit("pack.py OLD_OBJECTS NEW_OBJECTS NEW_ARCHIVE")
d=Path(sys.argv[1])
sources={n:(here/n).read_bytes() for n in ("inputs.py","__main__.py","rules.cpp","rules.rs","driver.c")}
sources["linux.o"]=(d/"linux-x64.o").read_bytes()
sources["arm.o"]=(d/"arm64-apple-macos13.o").read_bytes()
c=Path(sys.argv[2])
for tag in ["a","b"]:
    leaf,arm=("p26","arm23") if tag=="a" else ("p27","armmax")
    sources["linux_"+tag+".o"]=(c/(leaf+"-linux-x64.o")).read_bytes()
    sources["arm_"+tag+".o"]=(c/(arm+"-arm64-apple-macos13.o")).read_bytes()
sources["EDGE_DOMAIN.json"]=(here.parent/"hia_interval_source/EDGE_DOMAIN.json").read_bytes()
hashes={k:sha256(v).hexdigest() for k,v in sources.items()}
for h in "abcd":
    if hashes!=json.loads((here/(h+".json")).read_bytes())["hashes"]:
        raise SystemExit("source or object mismatch")
sources["manifest.json"]=json.dumps(hashes,sort_keys=True).encode()
buf=io.BytesIO()
with zipfile.ZipFile(buf,"w") as z:
    for n,t in sorted(sources.items()):
        z.writestr(zipfile.ZipInfo(n,(2026,12,27,0,0,0)),t,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
with Path(sys.argv[3]).open("xb") as out:
    out.write(buf.getvalue())
print(sha256(buf.getvalue()).hexdigest())
