"""Owned metadata launcher; no source or native qualification is claimed."""
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import sys
import time

def require(ok, message):
    if not ok:
        raise RuntimeError(message)

def wire(value):
    return (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()

def create(path, data):
    with Path(path).open("xb") as stream:
        stream.write(data)

def identity(path):
    raw = Path(path).read_bytes()
    return {"path": str(path), "bytes": len(raw), "sha256": sha256(raw).hexdigest()}

def main():
    began = time.monotonic()
    require(len(sys.argv) == 3, "input and exact input SHA required")
    path = Path(sys.argv[1])
    raw = path.read_bytes()
    require(len(raw) <= 8 * 1024 * 1024 and sha256(raw).hexdigest() == sys.argv[2],
            "metadata input differs")
    value = json.loads(raw)
    require(value["parent_binding_finalized"] is True and value["enabled"] is True,
            "disabled or unbound metadata cannot launch")
    require(value["schema"] == "hepta.audit.typed-workspace-unified.prepare-input.v1",
            "metadata input schema differs")
    require(value["qualification_seconds"] == 180 and value["cleanup_seconds"] == 3,
            "original metadata limits changed")
    require(not any(key.startswith("HEPTA_HIA_") and key.endswith("_MANIFEST")
                    for key in os.environ), "ambient native selection is not silently cleared")
    launcher = Path(__file__)
    workload = Path(value["workload_path"])
    owner = Path(value["owner_path"])
    before = {str(launcher): identity(launcher), str(workload): identity(workload),
              str(owner): identity(owner), str(path): identity(path)}
    require(before[str(launcher)]["sha256"] == value["launcher_sha256"]
            and before[str(workload)]["sha256"] == value["method_sha256"]
            and before[str(owner)]["sha256"] == value["owner_sha256"],
            "metadata method or original owner differs")
    output = Path(value["output"])
    require(not output.exists() and output.parent.is_dir(), "new metadata output required")
    output.mkdir(mode=0o700)
    temporary = output / "tmp"
    temporary.mkdir(mode=0o700)
    spec = importlib.util.spec_from_file_location("hia_typed_workspace_unified_metadata_process_owner", owner)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    env = {key: os.environ[key] for key in ("PATH", "LANG", "LC_ALL", "TZ") if key in os.environ}
    env.update(PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(temporary))
    owned = module.run_owned(
        [sys.executable, "-I", "-B", str(workload), str(path), sys.argv[2]],
        cwd=value["donor"], env=env,
        stdout_path=output / "metadata.stdout", stderr_path=output / "metadata.stderr",
        receipt_path=output / "process-owner.json",
        qualification_seconds=180, cleanup_seconds=3)
    create(output / "owned-result.json", wire(owned))
    after = {name: identity(name) for name in before}
    summary_path = output / "summary.json"
    summary = json.loads(summary_path.read_bytes()) if summary_path.is_file() else None
    accepted = (before == after and owned.get("status") == "OWNED_PROCESS_COMPLETED"
                and owned.get("returncode") == 0
                and owned.get("exit_observed_before_deadline") is True
                and owned.get("supervisor_returncode") == 0
                and owned.get("cleanup", {}).get("leader_reaped") is True
                and owned.get("cleanup", {}).get("complete") is True
                and owned.get("cleanup", {}).get("observed_echild") is True
                and owned.get("timed_out") is False
                and type(summary) is dict and summary.get("status") == "PASS")
    result = {
        "schema": "hepta.audit.typed-workspace-unified.metadata-owned-result.v1",
        "status": "PASS" if accepted else "FAIL",
        "scope": "METADATA_ONLY_NOT_QUALIFICATION", "qualification_seconds": 180,
        "cleanup_seconds": 3, "seconds": time.monotonic() - began,
        "input_sha256": sys.argv[2], "method_before": before, "method_after": after,
        "methods_unchanged": before == after, "owned": identity(output / "owned-result.json"),
        "summary": identity(summary_path) if summary_path.is_file() else None,
        "unittest_executions": 0, "native_qualification": False,
        "cold_qualification": False, "solver_qualification": False,
        "historical_descendant_inventory_complete": owned.get("historical_descendant_inventory_complete"),
    }
    create(output / "launcher-summary.json", wire(result))
    marker = {"schema": result["schema"], "status": result["status"],
              "scope": result["scope"], "original_summary": identity(output / "launcher-summary.json"),
              "qualification_seconds": 180, "cleanup_seconds": 3,
              "metadata_only": True, "qualification_pass": False}
    encoded = json.dumps(marker, sort_keys=True, separators=(",", ":"))
    require(len(encoded.encode("utf-8")) + 1 <= 8192, "bounded launcher log marker exceeded")
    print(encoded, flush=True)
    return 0 if accepted else 1

if __name__ == "__main__":
    raise SystemExit(main())
