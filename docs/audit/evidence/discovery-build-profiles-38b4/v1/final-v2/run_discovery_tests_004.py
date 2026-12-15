"""Bounded observation of the uncommitted discovery source draft."""
from pathlib import Path
import hashlib, json, os, subprocess, sys, time
ROOT = Path("/tmp/hia-main-native-composition-38b4")
SOURCE = ROOT / "source-discovery"
OUT = Path('/workspace/scratch/38b49c2e4241/discovery-v2-originals/source-tests-004')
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
import sys, unittest
sys.path.insert(0, "/tmp/hia-main-native-composition-38b4/source-discovery")
suite = unittest.defaultTestLoader.loadTestsFromName("tests.test_hia_build_profile_source_projection")
result = unittest.TextTestRunner(verbosity=2).run(suite)
raise SystemExit(0 if result.wasSuccessful() and not result.skipped else 1)
"""
before = snapshot()
argv = [sys.executable, "-I", "-S", "-B", "-c", code]
report = {"schema": "hia.discovery.draft.source-tests.v1",
          "subject": "uncommitted source-discovery draft; not a frozen product",
          "argv": argv, "timeout_seconds": 60, "before": before,
          "native_execution": False, "normal_generation": True, "hia_core_vm_execution": True,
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

