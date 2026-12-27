"""Verify the complete eight-run matrix before comparing per-run median ratios."""
from pathlib import Path
from statistics import median
import json
import sys
import hashlib
import subprocess
import zipfile

HERE = Path(__file__).resolve().parent
versions = {
    1: ("v5-arm-run","arm-leaf-mac.zip","aab3a7daa82a93f711dcd489eee82a62cf452b1c85b2f8103073e44ae4d27b1a"),
    2: ("v5-arm-tune","arm-leaf-fast.zip","317c20921ba06ba99fc7c880243673c5fd5e419da4d4eeb6fefbd9f19fc58e8d"),
    3: ("v5-arm-ccmp","arm-leaf-reg.zip","f52a1739dcea823fcb5d1d900520fa57a604c79f5d0ab73bfad9848e24f43bcd"),
}
assert __debug__ and len(sys.argv) == 2
v = int(sys.argv[1])
assert v in (2, 3)
a, b = v-1, v
series = {2: ("1221", "2112"), 3: ("3223", "2332")}[v]
folder = HERE.parent/versions[v][0]
runners = {}
controls = []
for k in [a,b]:
    parent, archive, pin = versions[k]
    path = HERE.parent/parent/archive
    assert hashlib.sha256(path.read_bytes()).hexdigest() == pin
    runners[k] = path
    with zipfile.ZipFile(path) as bundle:
        manifest = json.loads(bundle.read("manifest.json"))
        controls.append([manifest["inputs"], *[bundle.read(f) for f in ("reference.cpp","driver.c","cases.json.gz")],
                         [(x,y["source_sha256"],y["canonical_sha256"],y["core_sha256"])
                          for x,y in sorted(manifest["plans"].items())]])
assert controls[0] == controls[1]
rows, identities, inputs, seen = {}, {}, [], set()
for host, order in zip("ab", series):
    for i, code in enumerate(order):
        k = int(code)
        path = folder/(host + str(i) + "v" + code + ".json")
        payload = path.read_bytes()
        item = json.loads(payload)
        assert item["ok"] and item["native_execution"] and item["archive_sha256"] == versions[k][2]
        evidence = item["execution"]
        assert evidence["stderr_bytes"] == 0 and evidence["records"] == 2112
        assert evidence["raw_sha256"] not in seen
        seen.add(evidence["raw_sha256"])
        cmd = [sys.executable,"-I","-B",runners[k],"--verify"]
        checked = json.loads(subprocess.check_output(cmd, input=payload))
        assert checked["ok"] and checked["results"] == evidence["results"]
        assert checked["receipt_sha256"] == hashlib.sha256(payload).hexdigest()
        inputs.append([evidence[l] for l in ("apple_clang","cpp","macos","order","python")])
        signature = [evidence["images"],evidence["checks"]]
        assert identities.setdefault(k,signature) == signature
        for row in checked["results"]:
            key = row["rule"]+"/"+row["profile"]
            group = rows.setdefault(key, {})
            group.setdefault((host,k),[]).append(row)
assert len(rows)==14 and len(seen)==8 and all(s==inputs[0] for s in inputs)
def med(row, key):
    return median(d[key] for d in row)
result = {}
for key in sorted(rows):
    group = rows[key]
    per = {}
    for host in "ab":
        old, new = group[host,a], group[host,b]
        assert len(old)==len(new)==2
        per[host] = dict(old_ratio=med(old,"ratio"),new_ratio=med(new,"ratio"),
            wall_vs_prior=round(med(new,"hia_ns")/med(old,"hia_ns"),6),
            new_per_run=[d["ratio"] for d in new],
            new_layout_range=[f(x for d in new for x in d["layout_ratios"]) for f in (min,max)])
    result[key] = per
print(json.dumps(dict(round=v, order=series, records=len(seen)*2112, outcomes=result),
                 sort_keys=True,indent=2,allow_nan=False))
