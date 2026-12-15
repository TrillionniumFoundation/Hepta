"""Bounded observation of the uncommitted discovery source draft."""
from pathlib import Path
import hashlib, json, os, subprocess, sys, time
ROOT = Path("/tmp/hia-main-native-composition-38b4")
SOURCE = ROOT / "source-discovery"
OUT = ROOT / "discovery-source-probe-001"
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
import sys, ast, json, hashlib
from pathlib import Path
sys.path.insert(0, "/tmp/hia-main-native-composition-38b4/source-discovery")
from tools import generate_hia_cli_discovery_json as g
from tools.hia_build_profiles_source import build_profiles_from_source
from hepta import hia_core_api as api, cli
profiles = build_profiles_from_source(g.BASE, g._check_capability_module_bindings)
assert profiles == api.build_profiles()
capabilities = g.capabilities_from_source((g.BASE / "hepta/cli.py").read_text())
assert capabilities == cli.agent_capabilities()
table, cap, cat = g.structured_table()
bounds = g.current_table_bounds(table, len(g.metadata_domain()[0]))
source, metadata = g.source_program()
print(json.dumps({"source_projection_matches_api": True,
 "capabilities_projection_matches_api": True, "profiles": len(profiles),
 "wide_integer_atoms": [data for kind, flags, data in table.nodes if kind == 10],
 "bounds": bounds, "metadata": {k:v for k,v in metadata.items() if k != "structured_nodes"},
 "bounded_ast_sha256": hashlib.sha256(g.bounded_ast_dump(ast.parse(source)).encode()).hexdigest()},
 indent=2))
"""
before = snapshot()
argv = [sys.executable, "-I", "-S", "-B", "-c", code]
report = {"schema": "hia.discovery.draft.source-probe.v1",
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

