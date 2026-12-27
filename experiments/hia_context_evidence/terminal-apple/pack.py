"""Build the measurement input from approved source files on Linux, never execute it."""
from pathlib import Path
from hashlib import sha256
import io
import json
import sys
import zipfile

base = Path(__file__).resolve().parent
assert __debug__ and sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode
assert len(sys.argv) == 6, "use pack.py HEPTA Z3 CVC5 WORKLOAD.json NEW.zip"
sys.path.insert(0,str(base.parent/"terminal-plan"))
import check

result, objects = check.replay(sys.argv[1:4])
assert len(result["refused"]) == 16
assert result["agreement"]["z3"] == result["agreement"]["cvc5"] == "unsat"
target = "arm64-apple-macos13"
names = ["__main__.py","inputs.py","driver.c","rules.rs","rules.cpp"]
files = {n:(base/n).read_bytes() for n in names}
files["old.o"] = objects[target]
files["short.o"] = objects["csinc/"+target]
files["WORKLOAD.json"] = Path(sys.argv[4]).read_bytes()
hashes = {n:sha256(t).hexdigest() for n,t in files.items()}
for h in ("a","b"):
    assert hashes == json.loads((base/(h+"-build.json")).read_bytes())["hashes"]
files["manifest.json"] = json.dumps(hashes,sort_keys=True).encode()
raw = io.BytesIO()
with zipfile.ZipFile(raw,"w") as z:
    for n,t in sorted(files.items()):
        z.writestr(zipfile.ZipInfo(n,(2026,12,27,0,0,0)),t,compress_type=zipfile.ZIP_DEFLATED,compresslevel=9)
data = raw.getvalue()
with Path(sys.argv[5]).open("xb") as out:
    out.write(data)
print(sha256(data).hexdigest())
