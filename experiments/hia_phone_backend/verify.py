"""Audit two Linux backend builds from the original Android x86-64 export."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import runpy
import sys

HERE = Path(__file__).resolve().parent
PHONE = HERE.parent/"hia_a64_payloads/result"
DRIVER = HERE.parent/"hia_seed_backend"
FLAT = "3d9f7b971fed7fd344d0a0c4c7d558f7091a1acf04278b254ead83c2546fc43d"
EXEC = "5f41d2547479bed205590d1447eae0e10ac19796eea8b3f094e59d08a6f1a538"
SEED = "763df38d867534620301c4581108d5c4cda7cda15d07e4475f306c50c6ea8d60"
TRIAL = "402ef5686c86cec6e7f24b6fa857e88b1fc859efad7d0265556f7213a5efc1e0"
TRACE = "a256d10812b5abea1e5f8d5608786a49e631b905996ddab5a7d5ed2726cf3c84"


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def pin(path):
    need(path.is_file() and not path.is_symlink(), path.name)
    return sha256(path.read_bytes()).hexdigest()


def read(path):
    return json.loads(path.read_bytes())


def trace(file, root, expected):
    counts, pending = Counter(), set()
    for line in file.read_text().splitlines():
        need("execveat(" not in line and "connect(" not in line, "transport")
        if "execve(" in line:
            item = re.match(r'^\s*(\d+)\s+execve\("([^"]+)",',line)
            need(item and item[1] not in pending, "unexpected launch")
            name = item[2].removeprefix(str(root)+"/")
            if "<unfinished ...>" in line:
                pending.add(item[1])
            else:
                need(re.search(r"\s= 0$",line), "exec failed")
            counts[name] += 1
        elif "execve resumed>" in line:
            pid = line.split()[0]
            need(pid in pending and re.search(r"\s= 0$",line), "exec resume")
            pending.remove(pid)
    need(not pending and counts == expected, "process inventory")
    return pin(file)


def audit(root):
    phone = root/"results.json"
    log = root/"trace.json"
    need(pin(phone) == TRIAL and pin(log) == TRACE and read(log)["results_sha256"] == TRIAL, "phone trial")
    need(pin(root/"seed") == SEED and read(phone)["exports"]["x86-m3"] == [628650, SEED], "seed")
    need((root/"stdout").read_text() == "HIA_BACKEND_ROLLBACK_REBUILD_PASS\n" and
         not (root/"err").read_bytes(), "run")
    work = root/"init"
    profile = read(root/"checked.json")
    check = runpy.run_path(str(DRIVER/"check.py"))["verify"]
    for name in ("first","second"):
        need(check(work/name) == profile and pin(work/name/"candidates/compiler") == SEED, "inventory")
        need(pin(work/name/"candidates/roles/machine-encoding/manifest.json") ==
             "ec55118879eceafc9889238ab9b7c4f43c334559b72df27afcdcf17ee578f81e", "encoding")
    for part in ("products","candidates/roles"):
        for file in (work/"first"/part).rglob("*"):
            if file.is_file():
                other = work/"second"/file.relative_to(work/"first")
                need(not file.samefile(other) and file.read_bytes() == other.read_bytes(), "copied inventory")
    r = work/"release"
    packages = {}
    for name,p in (("flat",FLAT),("exec",EXEC)):
        f = r/(name+".pack")
        need(pin(f) == p and pin(r/"releases"/p/"hia-compiler") == SEED, "release")
        entries = {item.name:pin(item) for item in (r/"releases"/p).iterdir()}
        need(len(entries) == 8, "release count")
        packages[p] = dict(entries=entries,bytes=f.stat().st_size)
    selected = [read(r/("verified-"+str(i)+".json")) for i in range(1,4)]
    proc = read(HERE/"processes.json")
    loghash = trace(root/"rebuild.trace",root,proc)
    tests = (root/"test/tests.err").read_text()
    rows = re.findall(r"^test_.+? \(tests\..+?\) \.\.\. ok$",tests,re.M)
    need(len(rows) == len(set(rows)) == 95 and re.search(r"Ran 95 tests in [0-9.]+s\s+OK\s*$",tests), "suite")
    return dict(phone_trial=TRIAL,phone_trace=TRACE,seed=SEED,backend=profile,
                trace_sha256=loghash,processes_sha256=pin(HERE/"processes.json"),
                test_names_sha256=sha256("\n".join(sorted(rows)).encode()).hexdigest(),tests=len(rows),
                selections=selected,packages=packages,
                sources={f:pin(DRIVER/f) for f in ("check.py","run.sh","consumers.sh","from_seed.sh")})


def verify(data):
    for k,f in data["sources"].items():
        need(pin(DRIVER/k)==f,"driver drift")
    need(pin(HERE/"processes.json")==data["processes_sha256"], "inventory")
    starts = read(HERE/"processes.json")
    need(sum(starts.values())==8103 and sum(v for k,v in starts.items() if k.startswith("/"))==5774,
         "processes")
    backend = data["backend"]
    need(backend["total_images"]==128 and backend["total_manifests"]==133 and
         backend["image_bytes"]==25132686 and data["tests"]==95, "coverage")
    for k,p in data["packages"].items():
        need(k in (FLAT,EXEC) and p["entries"]["hia-compiler"]==SEED and len(p["entries"])==8, "release")
    for i,p in enumerate((FLAT,EXEC,FLAT)):
        need(data["selections"][i] == dict(schema="hepta.hia.release-selection.v1",operation="verify",
             sequence=i+1,current=p,previous=(None,FLAT,EXEC)[i],release_verified=True), "selection")


if __name__ == "__main__":
    if len(sys.argv) == 2:
        report = audit(Path(sys.argv[1]).resolve(strict=True))
        verify(report)
        print(json.dumps(report,sort_keys=True,indent=2))
    elif len(sys.argv) == 1:
        report = read(HERE/"observed.json")
        need(pin(HERE/"observed.json") == "239fa8f899651dfbe8ebace8e9b112f834318c75133d48134f4d14bd0d2b80d8", "receipt")
        verify(report)
        need(pin(PHONE/"phone/results.json") == report["phone_trial"] == TRIAL and
             pin(PHONE/"phone/trace.json") == report["phone_trace"] == TRACE, "device trial")
        cross = read(PHONE/"linux/cross.json")
        need(cross["trial"] == TRIAL and cross["executables"]["x86-m3"]["sha256"] ==
             cross["executables"]["host"]["sha256"] == report["seed"] == SEED and
             read(PHONE/"phone/results.json")["exports"]["x86-m3"] == [628650,SEED], "mobile export")
        print("Android M3 export matched Linux. Two inventories of 128 images and 133 manifests, 95 tests.")
    else:
        raise SystemExit("usage: verify.py [REPLAY]")
