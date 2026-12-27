"""Recheck both reference implementations and all ten receipts, including pilot runs."""
import hashlib
import json
from pathlib import Path
from statistics import median
import subprocess
import sys
import zipfile

HERE = Path(__file__).resolve().parent
KITS = {
    3: (HERE.parent/"v5-arm-ccmp"/"arm-leaf-reg.zip", "f52a1739dcea823fcb5d1d900520fa57a604c79f5d0ab73bfad9848e24f43bcd", "cpp"),
    4: (HERE/"arm-leaf-rust.zip", "8943aa9431cd56367140be4aba2ea1d9b171394c70501ffcbf4ae135c62e661e", "rust")
}
assert __debug__ and sys.flags.isolated
images = {}
streams = []
for variant,(path,pin,lang) in KITS.items():
    assert hashlib.sha256(path.read_bytes()).hexdigest() == pin
    with zipfile.ZipFile(path) as kit:
        manifest = json.loads(kit.read("manifest.json"))
        images[lang] = {k:kit.read(k) for k in kit.namelist() if k.startswith(("objects/","samples/"))}
        streams.append([manifest["plans"],manifest["inputs"],kit.read("cases.json.gz"),
                        kit.read("driver.c").replace(b"rust_",b"cpp_")])
assert images["cpp"] == images["rust"] and streams[0] == streams[1]
runs, snapshots, seen = {}, {}, set()


def read(path, v):
    kit, digest, lang = KITS[v]
    raw = path.read_bytes()
    d = json.loads(raw)
    assert d["archive_sha256"] == digest and d["native_execution"] and d["ok"]
    r = d["execution"]
    assert r["raw_sha256"] not in seen and r["records"] == 2112 and not r["stderr_bytes"]
    seen.add(r["raw_sha256"])
    if v == 4:
        assert r["rust_release"]=="1.95.0"
        assert r["rustc"]=="b829b733131d4e1673eeebd1f34d06ae1e9ff4977b051313cf42e2a9e79ecf1c"
    out = subprocess.check_output([sys.executable,"-I","-B",kit,"--verify"],input=raw)
    checked = json.loads(out)
    assert checked["results"] == r["results"] and checked["ok"]
    assert checked["receipt_sha256"]==hashlib.sha256(raw).hexdigest()
    meta = {k:r[k] for k in ("apple_clang","macos","order","python","images","checks",lang)}
    assert snapshots.setdefault(lang,meta) == meta
    return r["results"]


for host, sequence in zip("ab", ["4334","3443"]):
    read(HERE/f"pilot-{host}.json",4)
    for index, letter in enumerate(sequence):
        v = int(letter)
        for row in read(HERE/f"{host}{index}v{letter}.json", v):
            key = row["rule"]+"/"+row["profile"]
            runs.setdefault(key,{}).setdefault((host,v),[]).append(row)
assert len(seen)==10 and len(runs)==14
assert all(snapshots["cpp"][k]==snapshots["rust"][k] for k in ("apple_clang","macos","order","python"))
result = dict(records_compared=8*2112,records_pilot_excluded=2*2112,identical_reference_text={},rows={})
for key, obj in snapshots["cpp"]["cpp"].items():
    name = key[4:]
    other = snapshots["rust"]["rust"]["rust_"+name]
    result["identical_reference_text"][name] = obj["text_sha256"] == other["text_sha256"]
for key in sorted(runs):
    outcome = {}
    for version, lang in ((3,"cpp"),(4,"rust")):
        for host in "ab":
            obs = runs[key][host,version]
            assert len(obs)==2
            ratio = [d["ratio"] for d in obs]
            layouts = [x for d in obs for x in d["layout_ratios"]]
            outcome[host+"_"+lang]=dict(median=round(median(ratio),6),repeats=ratio,
                                       layout_range=[min(layouts),max(layouts)])
    result["rows"][key] = outcome
print(json.dumps(result,indent=2,sort_keys=True))
