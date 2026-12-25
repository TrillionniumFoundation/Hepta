"""Diagnose first-case Lean timeouts with a separate whole-file invocation.

This observer cannot satisfy, replace or reclassify the original timed gate.
It checks an existing positive witness without manufacturing extra evidence.
"""
from hashlib import sha256
import importlib
import json
from pathlib import Path
import resource
import subprocess
import sys
import time


def digest(data):
    return sha256(data).hexdigest()


def require(value, message):
    if not value:
        raise ValueError(message)


def main():
    root, lean, location, result = (Path(x).resolve() for x in sys.argv[1:])
    result.mkdir(mode=0o700, exist_ok=False)
    sys.path.insert(0, str(root))
    pin = "cb9167f7ccb31016b0b93e3b73fe09821dc56a27"
    lock = json.loads((root / "formal/toolchain-lock.json").read_bytes())
    require(digest(lean.read_bytes()) == lock["lean_binary_sha256"], "pinned Lean")
    require(subprocess.check_output(["git", "-C", root, "rev-parse", "HEAD"], text=True).strip() == pin
            and not subprocess.check_output(["git", "-C", root, "status", "--porcelain"]), "checkout")
    resource.setrlimit(resource.RLIMIT_STACK, (64 << 20, resource.getrlimit(resource.RLIMIT_STACK)[1]))
    summary = {"hepta": pin, "diagnostic_stack_kib": 65536, "lean_sha256": lock["lean_binary_sha256"],
               "jobs": 6, "elab_async": True, "diagnostic_only": True, "release_gate_satisfied": False,
               "driver_sha256": digest(Path(__file__).read_bytes()), "cases": {}}
    for name in ("linear_callee_memory_events", "branch_callee_memory_events", "nested_memory_events"):
        spec = importlib.import_module("tools.qualify_hia_" + name)
        original = location / name / "case_0"
        path, = original.glob("same-run-*.lean")
        witness = path.read_bytes()
        observed = json.loads((original / "process.json").read_bytes())
        require(observed["failure_kind"] == "case_deadline" and observed["timed_out"]
                and observed["original_case_seconds"] == 60.0
                and digest(witness) == observed["source_sha256"], "first witness identity")
        check = result / path.name
        check.write_bytes(witness)
        start = time.monotonic()
        run = subprocess.run([str(lean), "-s65536", "-j6", "-DElab.async=true", check.name], cwd=result,
                             env={"PATH": "/usr/bin:/bin", "HOME": str(result), "LANG": "C.UTF-8"},
                             capture_output=True, timeout=900)
        elapsed = time.monotonic() - start
        transcript = run.stdout + run.stderr
        (result / (name + ".log")).write_bytes(transcript)
        require(check.read_bytes() == witness == path.read_bytes(), "input drift")
        queries = spec._queries(witness.decode())
        axioms = spec._audit({"returncode": run.returncode, "timed_out": False,
                              "stdout": run.stdout.decode(), "stderr": run.stderr.decode()}, queries)
        row = {"original_process_sha256": digest((original / "process.json").read_bytes()),
               "failed_unit": observed["failed_unit"], "original_timeout": True,
               "witness_sha256": digest(witness), "original_lean_seconds": observed["kernel_seconds"],
               "original_deadline_seconds": observed["original_case_seconds"],
               "separate_wall_seconds": elapsed, "output_sha256": digest(transcript),
               "source": spec.CASES[0].relative_to(root).as_posix(),
               "source_sha256": digest(spec.CASES[0].read_bytes()), "returncode": run.returncode,
               "checked_queries": len(queries), "axioms": sorted(set().union(*axioms.values()))}
        summary["cases"][name] = row
        (result / "report.json").write_text(json.dumps(summary, indent=2, sort_keys=True) + "\n")
        print(name, len(queries), elapsed, flush=True)


if __name__ == "__main__":
    main()
