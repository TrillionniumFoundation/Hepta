"""Bounded observation of the uncommitted discovery source draft."""
from pathlib import Path
import hashlib, json, os, subprocess, sys, time
ROOT = Path("/tmp/hia-main-native-composition-38b4")
SOURCE = ROOT / "source-discovery"
OUT = ROOT / "discovery-generation-counts-001"
OUT.mkdir(exist_ok=False)
def snapshot():
    result = {}
    for path in sorted(SOURCE.rglob("*")):
        if path.is_file():
            raw = path.read_bytes()
            st = path.stat()
            result[path.relative_to(SOURCE).as_posix()] = {
                "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
                "inode": str(st.st_ino), "mtime_ns": str(st.st_mtime_ns),
                "ctime_ns": str(st.st_ctime_ns), "mode": st.st_mode}
    return result
code = r"""
import sys,json
sys.path.insert(0,"/tmp/hia-main-native-composition-38b4/source-discovery")
from tools import generate_hia_cli_discovery_json as g
s,m=g.source_program()
d=g.document(s,word_memory=True)
r=[{"function":f["name"],"parameters":len(f["params"]),"blocks":len(f["blocks"]),"operations":sum(len(b["ops"]) for b in f["blocks"]),"ssa":sum(len(o["out"]) for b in f["blocks"] for o in b["ops"])+len(f["params"])+sum(len(b["params"]) for b in f["blocks"])} for f in d["functions"]]
print(json.dumps({"scope":"diagnostic after original limit refusal; not admission","native_execution":False,"qualified":False,"counts":{"functions":len(r),"blocks":sum(x["blocks"] for x in r),"operations":sum(x["operations"] for x in r),"max_ssa":max(x["ssa"] for x in r)},"source_bytes":len(g.render_assembly(d).encode()),"functions":r},indent=2))
"""
before = snapshot()
argv = [sys.executable, "-I", "-S", "-B", "-c", code]
report = {"schema": "hia.discovery.draft.generation-diagnostic.v1",
          "subject": "uncommitted source-discovery draft; not a frozen product",
          "argv": argv, "timeout_seconds": 60, "before": before,
          "native_execution": False, "normal_generation": False,
          "installation_run": False, "cold_run": False}
start = time.monotonic_ns()
try:
    observed = subprocess.run(argv, cwd=SOURCE, env={"PATH":"/usr/bin:/bin", "LANG":"C.UTF-8"},
                              capture_output=True, timeout=60)
    report["returncode"] = observed.returncode
    (OUT / "stdout").write_bytes(observed.stdout)
    (OUT / "stderr").write_bytes(observed.stderr)
except BaseException as error:
    report["exception"] = {"type":type(error).__name__, "message":str(error)}
finally:
    report["elapsed_ns"] = str(time.monotonic_ns() - start)
    report["after"] = snapshot()
    report["source_unchanged"] = before == report["after"]
    report["passed"] = report.get("returncode") == 0 and report["source_unchanged"]
    (OUT / "RESULT.json").write_text(json.dumps(report, indent=2) + "\n")
print(json.dumps({k:report[k] for k in ("passed","source_unchanged","elapsed_ns")}))
raise SystemExit(0 if report["passed"] else 1)

