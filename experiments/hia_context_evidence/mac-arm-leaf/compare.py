"""Rebuild and cross-check both receipt summaries without executing any Apple binary."""
import json
from pathlib import Path
import subprocess
import sys
from hashlib import sha256
base = Path(__file__).resolve().parent
kit = base.parent/"v5-arm-run"/"arm-leaf-mac.zip"
assert __debug__ and sha256(kit.read_bytes()).hexdigest()=="aab3a7daa82a93f711dcd489eee82a62cf452b1c85b2f8103073e44ae4d27b1a"
runs = []
for label in "ab":
    raw = (base/("run-"+label+".json")).read_bytes()
    r = json.loads(raw)
    v = subprocess.check_output([sys.executable, "-I", "-B", kit, "--verify"], input=raw)
    assert v == (base/("verify-"+label+".json")).read_bytes()
    exe = r["execution"]
    assert exe["results"]==json.loads(v)["results"] and exe["records"]==2112 and exe["stderr_bytes"]==0
    assert len(exe["images"])==4 and r["native_execution"] and r["ok"]
    runs.append(exe)
    ios = json.loads((base/("ios-"+label+".json")).read_bytes())
    assert not ios["native_execution"] and ios["ok"] and ios["mode"]=="--ios-link"
    assert ios["archive_sha256"] == r["archive_sha256"] and not ios["execution"]["stderr_bytes"]
    images = ios["execution"]["images"]
    assert len(images)==4 and all(x["direct_caller_edges"]==5 and x["rx"] for x in images)
    assert len({(x["target"], x["alt"]) for x in images})==4
assert (base/"ios-a.json").read_bytes()==(base/"ios-b.json").read_bytes()
for k in ("apple_clang","images","checks","cpp","order","macos","python"):
    assert runs[0][k]==runs[1][k]
assert runs[0]["raw_sha256"] != runs[1]["raw_sha256"]
print("| Rule | Workload | Pairs per host | A | B |")
print("|---|---|---:|---:|---:|")
for a,b in zip(runs[0]["results"],runs[1]["results"],strict=True):
    assert all(a[k]==b[k] for k in ("rule","profile","pairs"))
    print(f'| {a["rule"]} | {a["profile"]} | {a["pairs"]} | {a["ratio"]:.6f} | {b["ratio"]:.6f} |')
