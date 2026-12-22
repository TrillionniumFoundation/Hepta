#!/usr/bin/env python3
"""One supplied-byte checker qualification, not a compiler or native runner.

Prepared by AST inspection only. The exact protocol digest and explicit
reviewed-once switch are required. No checker retry or deadline extension.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.metadata
import json
import os
from pathlib import Path
import resource
import signal
import stat
import sys
import time
import traceback

CPU_SOFT, CPU_HARD, WALL_SECONDS = 75, 80, 90
MEMORY_BYTES, FILE_BYTES = 1 << 30, 16 << 20
WRAPPER_METADATA_BYTES, OUTPUT_ACCEPTANCE_BYTES = 2 << 20, 68 << 20
STRATEGY = "terminal-cross-product.v1"
FORBIDDEN_MODULES = {"hepta.hia_program_native", "hepta.hia_machine_x64",
                     "hepta.hia_machine_elf", "hepta.hia_program_runtime"}


def encode(value):
    return (json.dumps(value, sort_keys=True, indent=2, ensure_ascii=False,
                       allow_nan=False) + "\n").encode()


def digest(data):
    return hashlib.sha256(data).hexdigest()


def regular_bytes(path, maximum):
    path = Path(path)
    info = path.lstat()
    if not stat.S_ISREG(info.st_mode) or info.st_nlink != 1 or info.st_size > maximum:
        raise ValueError("unsupported regular-file identity: " + str(path))
    with path.open("rb") as stream:
        data = stream.read(maximum + 1)
    again = path.lstat()
    if (info.st_dev, info.st_ino, info.st_size, info.st_mtime_ns, info.st_ctime_ns) != (
            again.st_dev, again.st_ino, again.st_size, again.st_mtime_ns, again.st_ctime_ns):
        raise ValueError("file changed while read: " + str(path))
    if len(data) != info.st_size:
        raise ValueError("bounded file read mismatch")
    return data


def file_pin(path, maximum=128 << 20):
    data = regular_bytes(path, maximum)
    return {"bytes": len(data), "sha256": digest(data)}


def verify_manifest(root, manifest):
    if manifest["schema"] != "wsp.partition-real-inputs.v1":
        raise ValueError("input manifest schema")
    seen = set()
    for item in manifest["files"]:
        name = item["path"]
        if (type(name) is not str or name.startswith("/") or ".." in Path(name).parts
                or name in seen):
            raise ValueError("input path contract")
        seen.add(name)
        if file_pin(root / name, 16 << 20) != {"bytes": item["bytes"], "sha256": item["sha256"]}:
            raise ValueError("input byte pin mismatch: " + name)
    actual = {str(p.relative_to(root)) for p in (root / "checker" / "hepta").rglob("*") if p.is_file()}
    if actual != {n for n in seen if n.startswith("checker/hepta/")}:
        raise ValueError("checker package inventory mismatch")


def observed_solver(profile):
    # Metadata only: no Z3 import or solver call.
    if sys.executable != profile["executable_as_invoked"] or sys.version != profile["python"]:
        raise ValueError("Python executable/version mismatch")
    if file_pin(Path(sys.executable).resolve(strict=True)) != {
            "bytes": profile["executable"]["bytes"], "sha256": profile["executable"]["sha256"]}:
        raise ValueError("Python byte identity mismatch")
    distribution = importlib.metadata.distribution("z3-solver")
    if (distribution.version != profile["distribution"]["version"]
            or str(distribution.locate_file("")) != profile["distribution"]["root"]):
        raise ValueError("solver distribution metadata mismatch")
    binding = hashlib.sha256()
    files = sorted(Path(distribution.locate_file("z3")).glob("*.py"))
    if [str(p) for p in files] != [p["path"] for p in profile["bindings"]]:
        raise ValueError("solver binding inventory mismatch")
    for path, expected in zip(files, profile["bindings"]):
        data = regular_bytes(path, 2 << 20)
        if len(data) != expected["bytes"] or digest(data) != expected["sha256"]:
            raise ValueError("solver binding bytes changed")
        binding.update(path.name.encode() + b"\0" + data + b"\0")
    if binding.hexdigest() != profile["binding_sha256"] or len(profile["libraries"]) != 1:
        raise ValueError("solver binding digest/library inventory")
    library = profile["libraries"][0]
    if file_pin(library["path"]) != {"bytes": library["bytes"], "sha256": library["sha256"]}:
        raise ValueError("solver library bytes changed")
    return {"name": "Z3", "version": "4.15.4", "binding_sha256": binding.hexdigest(),
            "library_sha256": library["sha256"]}


def cgroup_profile():
    rows = Path("/proc/self/cgroup").read_text().splitlines()
    v2 = [row[3:] for row in rows if row.startswith("0::")]
    if len(v2) != 1 or not v2[0].startswith("/") or ".." in Path(v2[0]).parts:
        raise ValueError("one unified Linux cgroup required")
    root = Path("/sys/fs/cgroup") / v2[0].lstrip("/")
    memory = (root / "memory.max").read_text().strip()
    cpu = (root / "cpu.max").read_text().strip().split()
    if memory != str(MEMORY_BYTES) or len(cpu) != 2 or cpu[0] == "max":
        raise ValueError("actual cgroup MemoryMax/CPUQuota missing")
    quota, period = map(int, cpu)
    if not 0 < quota == period:
        raise ValueError("actual cgroup CPUQuota is not 100 percent")
    return {"version": 2, "memory_max_bytes": int(memory), "cpu_quota_us": quota,
            "cpu_period_us": period, "cgroup": v2[0]}


def initialize_stdlib_ctypes(profile):
    """Initialize the pinned stdlib's process handle before the library gate.

    CPython ctypes executes PyDLL(None) during import. This is not loading the
    target ELF or Z3. Thereafter the installed hook only admits pinned libz3.
    """
    names = ("ctypes", "ctypes._endian", "_ctypes")
    if any(name in sys.modules for name in names):
        raise ValueError("stdlib ctypes unexpectedly preloaded")
    if len(profile["files"]) != 3:
        raise ValueError("ctypes metadata inventory")
    for item in profile["files"]:
        if file_pin(item["path"], 8 << 20) != {"bytes": item["bytes"], "sha256": item["sha256"]}:
            raise ValueError("stdlib ctypes file identity mismatch")
    import ctypes
    for name, item in zip(names, profile["files"]):
        module = sys.modules[name]
        if str(Path(module.__file__).resolve(strict=True)) != item["path"]:
            raise ValueError("stdlib ctypes imported origin mismatch")
    if not isinstance(ctypes.pythonapi, ctypes.PyDLL) or ctypes.pythonapi._name is not None:
        raise ValueError("stdlib current-process handle initialization mismatch")
    return {"files": profile["files"], "initialization_completed": True,
            "pythonapi_name": None, "initialization_before_restrictive_library_hook": True,
            "loader_event_count_before_hook_not_claimed": True,
            "target_artifact_loaded": False, "solver_imported": "z3" in sys.modules}


class Output:
    def __init__(self, root):
        self.root, self.used = root, 0
        root.mkdir(exist_ok=False)

    def save(self, name, value):
        data = encode(value)
        if len(data) > (1 << 20) or self.used + len(data) > WRAPPER_METADATA_BYTES:
            raise ValueError("wrapper metadata prewrite limit")
        self.used += len(data)
        with (self.root / name).open("xb") as stream:
            stream.write(data)
            stream.flush()
            os.fsync(stream.fileno())
        return {"bytes": len(data), "sha256": digest(data)}

    def inventory(self):
        return [{"path": str(p.relative_to(self.root)), **file_pin(p, FILE_BYTES)}
                for p in sorted(self.root.rglob("*")) if p.is_file()]

    def sync_all(self):
        for path in sorted(self.root.rglob("*")):
            if path.is_file():
                fd = os.open(path, os.O_RDONLY)
                try:
                    os.fsync(fd)
                finally:
                    os.close(fd)
        directories = [p for p in self.root.rglob("*") if p.is_dir()]
        for path in sorted(directories, key=lambda p: len(p.parts), reverse=True) + [self.root, self.root.parent]:
            fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
            try:
                os.fsync(fd)
            finally:
                os.close(fd)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--expected-protocol-sha256", required=True)
    parser.add_argument("--reviewed-once", action="store_true", required=True)
    args = parser.parse_args()
    root = Path(__file__).resolve().parent
    started_wall, started_cpu = time.monotonic(), time.process_time()
    resource.setrlimit(resource.RLIMIT_CPU, (CPU_SOFT, CPU_HARD))
    resource.setrlimit(resource.RLIMIT_AS, (MEMORY_BYTES, MEMORY_BYTES))
    resource.setrlimit(resource.RLIMIT_FSIZE, (FILE_BYTES, FILE_BYTES))
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))

    def deadline(_signum, _frame):
        raise TimeoutError("whole qualification wall limit")

    signal.signal(signal.SIGALRM, deadline)
    signal.setitimer(signal.ITIMER_REAL, WALL_SECONDS)
    if not hasattr(os, "sched_getaffinity"):
        raise ValueError("Linux CPU affinity required")
    previous_affinity = sorted(os.sched_getaffinity(0))
    os.sched_setaffinity(0, {previous_affinity[0]})
    if os.getpriority(os.PRIO_PROCESS, 0) != 15:
        raise ValueError("prepared nice=15 profile required")
    protocol_raw = regular_bytes(root / "PROTOCOL_FROZEN.json", 1 << 20)
    if digest(protocol_raw) != args.expected_protocol_sha256:
        raise ValueError("protocol SHA mismatch")
    protocol = json.loads(protocol_raw)
    if (protocol["schema"] != "wsp.partition-real-qualification.v1"
            or protocol["state"] != "FROZEN_FOR_ROOT_REVIEW"
            or str(root) != protocol["execution"]["isolated_root"]
            or protocol["validation"]["timeout_ms"] != 60000
            or protocol["validation"]["strategy"] != STRATEGY):
        raise ValueError("protocol literal contract mismatch")
    manifest_raw = regular_bytes(root / "INPUT_MANIFEST.json", 1 << 20)
    if digest(manifest_raw) != protocol["input_manifest_sha256"]:
        raise ValueError("input inventory SHA mismatch")
    manifest = json.loads(manifest_raw)
    verify_manifest(root, manifest)
    profile = json.loads(regular_bytes(root / "inputs" / "solver_profile.json", 1 << 20))
    solver_identity = observed_solver(profile)
    actual_cgroup = cgroup_profile()
    if "z3" in sys.modules or "hepta" in sys.modules:
        raise ValueError("unexpected preloaded checker/solver")
    forbidden_env = sorted(k for k in os.environ if k.startswith("HEPTA_HIA_"))
    if forbidden_env:
        raise ValueError("native helper selection outside isolated contract: " + repr(forbidden_env))
    output = Output(root / "output")
    output.save("EVENT_CLAIM.json", {
        "schema": "wsp.partition-real-claim.v1", "event": protocol["event"],
        "protocol_sha256": digest(protocol_raw), "input_manifest_sha256": digest(manifest_raw),
        "one_checker_invocation_maximum": 1, "original_unknown_preserved": True,
        "new_checker_identity": True, "old_checker_rerun": False,
        "old_core_object_final_bytes_used": True, "solver": solver_identity,
        "affinity_before": previous_affinity, "affinity_during": sorted(os.sched_getaffinity(0)),
        "nice": os.getpriority(os.PRIO_PROCESS, 0), "pid": os.getpid(),
        "actual_cgroup": actual_cgroup,
    })
    permitted_library = Path(profile["libraries"][0]["path"]).resolve(strict=True)
    audit = {"solver_library_loads": 0, "stdlib_ctypes_initialization_attempts": 0,
             "stdlib_ctypes_initializations_completed": 0}

    def audit_hook(event, values):
        if event in {"subprocess.Popen", "os.system", "os.fork", "os.forkpty", "os.posix_spawn"}:
            raise RuntimeError("subprocess/native candidate execution forbidden")
        if event in {"socket.connect", "socket.bind"}:
            raise RuntimeError("network forbidden in checker qualification")
        if event == "ctypes.dlopen":
            if not values or not values[0] or Path(values[0]).resolve(strict=True) != permitted_library:
                raise RuntimeError("only the pinned solver library may be loaded")
            audit["solver_library_loads"] += 1

    invocation_count, report, failure, status = 0, None, None, "setup_failed"
    try:
        ctypes_profile = json.loads(regular_bytes(root / "inputs" / "ctypes_profile.json", 1 << 20))
        audit["stdlib_ctypes_initialization_attempts"] += 1
        initialized = initialize_stdlib_ctypes(ctypes_profile)
        audit["stdlib_ctypes_initializations_completed"] += 1
        if initialized["solver_imported"]:
            raise ValueError("stdlib bootstrap must not import solver")
        output.save("STDLIB_CTYPES_INITIALIZATION.json", initialized)
        sys.addaudithook(audit_hook)
        sys.path.insert(0, str(root / "checker"))
        from hepta.hia_safe_core import SafeCoreRejected, validate_safe_core_artifact
        if FORBIDDEN_MODULES.intersection(sys.modules):
            raise RuntimeError("producer/runtime module unexpectedly imported")
        core = regular_bytes(root / "inputs" / "original_odd_v3.canonical.json", 1 << 20)
        obj = regular_bytes(root / "inputs" / "original_odd_v3.o", 1 << 20)
        final = regular_bytes(root / "inputs" / "original_odd_v3.so", 1 << 20)
        output.save("CHECKER_CALL_STARTED.json", {
            "protocol_sha256": digest(protocol_raw), "count": 1,
            "core_sha256": digest(core), "object_sha256": digest(obj), "final_sha256": digest(final),
            "kwargs": {"foreign_buffer_exports": [], "timeout_ms": 60000,
                       "profile_version": 1, "artifact_layout": None,
                       "scalar_instruction_profile": None, "final_refinement_strategy": STRATEGY},
            "before_cpu_seconds": time.process_time() - started_cpu,
            "before_wall_seconds": time.monotonic() - started_wall,
        })
        invocation_count = 1
        try:
            report = validate_safe_core_artifact(
                core, obj, final, foreign_buffer_exports=(), timeout_ms=60000,
                query_directory=output.root / "queries", profile_version=1,
                artifact_layout=None, scalar_instruction_profile=None,
                final_refinement_strategy=STRATEGY)
            status = "smt_validated" if report.get("ok") and report.get("complete") else "rejected"
        except SafeCoreRejected as exc:
            report = exc.validation
            failure = {"type": type(exc).__name__, "message": str(exc), "counterexample": exc.counterexample}
            status = "rejected"
        verify_manifest(root, manifest)
        if observed_solver(profile) != solver_identity:
            raise ValueError("post-validation solver identity changed")
        for item in ctypes_profile["files"]:
            if file_pin(item["path"], 8 << 20) != {"bytes": item["bytes"], "sha256": item["sha256"]}:
                raise ValueError("post-validation stdlib ctypes identity changed")
        if FORBIDDEN_MODULES.intersection(sys.modules):
            raise RuntimeError("producer/runtime module unexpectedly imported")
        if report is not None:
            if report.get("solver") != solver_identity:
                raise ValueError("report solver does not match frozen solver")
            subject = report["subject"]
            for name, expected in (("core_sha256", digest(core)), ("object_sha256", digest(obj)),
                                   ("final_image_sha256", digest(final))):
                if subject.get(name) != expected:
                    raise ValueError("report subject mismatch: " + name)
        if status == "smt_validated":
            expected_obligations = protocol["validation"]["original_obligations"]
            if [(r["name"], r["expected"]) for r in report["obligations"]] != [tuple(r) for r in expected_obligations]:
                raise ValueError("top-level obligation inventory changed")
            last = report["obligations"][-1]
            if (last.get("strategy") != STRATEGY or not last.get("complete")
                    or last["partition"]["cells_pruned"] != 0
                    or len(last["subobligations"]) != last["partition"]["total_queries"]
                    or any(r["result"] != r["expected"] for r in report["obligations"])
                    or any(r["result"] != "unsat" for r in last["subobligations"])):
                raise ValueError("partition proof is incomplete")
    except BaseException as exc:
        status = "wrapper_failed"
        failure = {"type": type(exc).__name__, "message": str(exc)[:16384],
                   "traceback": traceback.format_exc(limit=20)[-65536:],
                   "prior_checker_failure": failure}

    if report is not None:
        output.save("VALIDATION_REPORT.json", report)
    if failure is not None:
        output.save("FAILURE.json", failure)
    counts = {"checker_invocations": invocation_count, "old_checker_invocations": 0,
              "compiler_calls": 0, "candidate_native_executions": 0, "candidate_VM_executions": 0,
              "model_forward_calls": 0, "DP_calls": 0, "fit_calls": 0,
              "solver_library_loads": audit["solver_library_loads"],
              "stdlib_ctypes_initialization_attempts": audit["stdlib_ctypes_initialization_attempts"],
              "stdlib_ctypes_initializations_completed": audit["stdlib_ctypes_initializations_completed"]}
    counts["completed_solver_queries"] = (sum(1 if "subobligations" not in r else len(r["subobligations"])
                                             for r in report.get("obligations", [])) if report else None)
    output.save("QUALIFICATION_RESULT.json", {
        "schema": "wsp.partition-real-result.v1", "event": protocol["event"],
        "protocol_sha256": digest(protocol_raw), "status": status,
        "mathematical_model_proof_complete": status == "smt_validated", "counts": counts,
        "execution_authority_granted": False, "live_checker_installed": False,
        "model_quality_claimed": False, "requires_post_fsync_and_durable_terminal": True,
        "old_unknown_replaced": False,
    })
    output.save("OUTPUT_MANIFEST.json", {
        "schema": "wsp.partition-real-output.v1", "files": output.inventory(),
        "excludes_itself_and_terminal_receipt": True,
    })
    output.sync_all()
    current_rows = output.inventory()
    base_bytes = sum(r["bytes"] for r in current_rows)
    terminal = {"schema": "wsp.partition-real-terminal.v1", "status": status,
                "cpu_seconds_before_terminal_write": time.process_time() - started_cpu,
                "wall_seconds_before_terminal_write": time.monotonic() - started_wall,
                "maxrss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
                "output_bytes_including_this_receipt": base_bytes,
                "wrapper_metadata_bytes_before_this_receipt": output.used,
                "aggregate_output_is_completed_event_acceptance_not_cross_writer_hard_quota": True,
                "query_text_prewrite_aggregate_cap_bytes": 64 << 20,
                "all_queries_share_single_checker_deadline_ms": 60000,
                "counts": counts}
    terminal["resource_pass_before_terminal_write"] = (
        terminal["cpu_seconds_before_terminal_write"] <= CPU_SOFT
        and terminal["wall_seconds_before_terminal_write"] <= WALL_SECONDS
        and terminal["maxrss_kib"] * 1024 <= MEMORY_BYTES)
    for _ in range(10):
        size = base_bytes + len(encode(terminal))
        if size == terminal["output_bytes_including_this_receipt"]:
            break
        terminal["output_bytes_including_this_receipt"] = size
    else:
        raise RuntimeError("terminal byte-accounting fixed point failed")
    if terminal["output_bytes_including_this_receipt"] > OUTPUT_ACCEPTANCE_BYTES:
        terminal["resource_pass_before_terminal_write"] = False
        for _ in range(10):
            size = base_bytes + len(encode(terminal))
            if size == terminal["output_bytes_including_this_receipt"]:
                break
            terminal["output_bytes_including_this_receipt"] = size
        else:
            raise RuntimeError("failed terminal byte-accounting fixed point failed")
    output.save("TERMINAL_RESOURCE_CHECK.json", terminal)
    output.sync_all()
    final_bytes = sum(p.stat().st_size for p in output.root.rglob("*") if p.is_file())
    post = {"schema": "wsp.partition-real-post-fsync.v1", "event": protocol["event"],
            "status": status, "cpu_seconds": time.process_time() - started_cpu,
            "wall_seconds": time.monotonic() - started_wall,
            "maxrss_kib": resource.getrusage(resource.RUSAGE_SELF).ru_maxrss,
            "output_bytes": final_bytes, "counts": counts}
    post["resource_pass"] = (terminal["resource_pass_before_terminal_write"]
        and post["cpu_seconds"] <= CPU_SOFT and post["wall_seconds"] <= WALL_SECONDS
        and post["maxrss_kib"] * 1024 <= MEMORY_BYTES
        and final_bytes <= OUTPUT_ACCEPTANCE_BYTES
        and final_bytes == terminal["output_bytes_including_this_receipt"])
    print(json.dumps(post, sort_keys=True, allow_nan=False), flush=True)
    signal.setitimer(signal.ITIMER_REAL, 0)
    return 0 if status == "smt_validated" and post["resource_pass"] else 2


if __name__ == "__main__":
    raise SystemExit(main())
