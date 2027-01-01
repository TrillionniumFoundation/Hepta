"""Isolated source-only controls for explicit pinned module continuation.

The committed candidate is observed in full. The original process owner and
unittest gate retain their acceptance rules. No cold or native qualification is
requested; the separate native fixture is parsed but never loaded by discovery.
"""
from __future__ import annotations
import hashlib, importlib.util, json, os, stat, subprocess, sys, time, traceback
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
PLAN = ROOT / ".github/hia-module-selfhost-source24/PLAN.json"
FIELDS = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
          "st_size", "st_mtime_ns", "st_ctime_ns")

def require(value, message):
    if not value:
        raise ValueError(message)

def sha(raw):
    return hashlib.sha256(raw).hexdigest()

def wire(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()

def stamp(value):
    return {name: getattr(value, name) for name in FIELDS}

def ordinary(path, maximum=536870912):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path, "noncanonical file")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_uid in (0, os.geteuid()) and not before.st_mode & 0o022,
                "ordinary file guard: " + str(path))
        require(0 <= before.st_size <= maximum, "file capacity: " + str(path))
        with os.fdopen(descriptor, "rb", closefd=False) as stream:
            raw = stream.read(before.st_size + 1)
        require(len(raw) == before.st_size
                and stamp(before) == stamp(os.fstat(descriptor)) == stamp(path.stat()),
                "file changed during complete read: " + str(path))
    finally:
        os.close(descriptor)
    return raw, {"path": str(path), "bytes": len(raw), "sha256": sha(raw),
                 "native9": stamp(before)}

def save(path, raw):
    path = Path(path)
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        require(stream.write(raw) == len(raw), "short evidence write")
        stream.flush()
        os.fsync(stream.fileno())
    observed, reference = ordinary(path)
    require(observed == raw, "complete evidence readback differs")
    return reference

def load_plan():
    raw, reference = ordinary(PLAN, 1048576)
    value = json.loads(raw)
    require(value["schema"] == "hepta.audit.module-selfhost-source24-plan.v1",
            "plan schema differs")
    require(value["qualification_seconds"] == 180 and value["cleanup_seconds"] == 3
            and value["whole_seconds"] == 570, "original budgets differ")
    require(len(value["methods"]) == 24 and len(set(value["methods"])) == 24,
            "declared test method domain differs")
    for row in [*value["project_files"], value["owner"], value["gate"]]:
        content, _ = ordinary(ROOT / row["path"])
        blob = hashlib.sha1(b"blob " + str(len(content)).encode() + b"\0" + content).hexdigest()
        require(len(content) == row["bytes"] and sha(content) == row["sha256"]
                and blob == row["git_blob"], "planned source differs: " + row["path"])
    return value, reference

def child(report_path):
    began = time.monotonic()
    report = {"schema": "hepta.audit.module-selfhost-source24-child.v1", "status": "STARTED",
              "parsed": [], "discovered": [], "strict_gate_accepted": False,
              "native_qualification": False, "cold_qualification": False}
    code = 1
    try:
        plan, report["plan"] = load_plan()
        for row in plan["project_files"]:
            if row["parse_python"]:
                raw, reference = ordinary(ROOT / row["path"])
                compile(raw, str(ROOT / row["path"]), "exec", dont_inherit=True)
                report["parsed"].append({"path": row["path"], "reference": reference,
                                         "scope": row["scope"]})
        require(len(report["parsed"]) == 6, "Python parse domain differs")
        sys.path.insert(0, str(ROOT))
        import unittest
        from tools import run_hia_unittest_gate as gate
        suite = unittest.defaultTestLoader.loadTestsFromNames([plan["suite"]])
        def cases(value):
            for member in value:
                if isinstance(member, unittest.TestSuite):
                    yield from cases(member)
                else:
                    yield member.id()
        names = list(cases(suite))
        expected = [plan["suite"] + "." + name for name in plan["methods"]]
        require(suite.countTestCases() == 24 and len(names) == 24
                and len(set(names)) == 24 and sorted(names) == sorted(expected),
                "complete declared source discovery differs")
        report["discovered"] = names
        report["discovered_count"] = suite.countTestCases()
        report["gate_started_ns"] = time.monotonic_ns()
        report["strict_gate_accepted"] = gate.run_suite(suite)
        report["gate_ended_ns"] = time.monotonic_ns()
        require(report["strict_gate_accepted"],
                "original complete_result rejected source controls")
        report["status"] = "PASS_SOURCE24"
        code = 0
    except BaseException:
        report["status"] = "FAIL_SOURCE24"
        report["error"] = traceback.format_exc()
    finally:
        report["elapsed_seconds"] = time.monotonic() - began
        save(report_path, wire(report))
    return code

def main(output, tool_report_path):
    began = time.monotonic()
    output = Path(output)
    require(output.is_absolute() and output.parent.resolve(strict=True) == output.parent
            and not output.exists(), "fresh canonical observation directory required")
    output.mkdir(mode=0o700)
    temporary = output / "tmp"
    temporary.mkdir(mode=0o700)
    metadata = output / "metadata"
    metadata.mkdir(mode=0o700)
    report = {"schema": "hepta.audit.module-selfhost-source24-component.v1", "status": "STARTED",
              "qualification_seconds": 180, "cleanup_seconds": 3, "whole_limit_seconds": 570,
              "source_only": True, "native_qualification": False, "cold_qualification": False,
              "release_qualification": False, "closure": [], "metadata_commands": []}
    before_source = before_git = before_tools = None
    git = Path("/usr/bin/git").resolve(strict=True)
    _, git_reference = ordinary(git)
    environment = {"HOME": os.environ["HOME"], "PATH": str(Path(sys.executable).parent) + ":/usr/bin:/bin",
                   "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8", "TMPDIR": str(temporary),
                   "PYTHONDONTWRITEBYTECODE": "1", "PYTHONNOUSERSITE": "1",
                   "GIT_OPTIONAL_LOCKS": "0"}
    report["metadata_git"] = git_reference
    report["environment"] = environment

    def git_read(arguments):
        argv = [str(git), "-c", "core.fsmonitor=false", "-c", "core.untrackedCache=false", *arguments]
        start = time.monotonic_ns()
        observed = subprocess.run(argv, cwd=ROOT, env=environment, stdin=subprocess.DEVNULL,
                                  capture_output=True, timeout=30, check=False)
        index = len(report["metadata_commands"])
        row = {"argv": argv, "started_ns": start, "ended_ns": time.monotonic_ns(),
               "returncode": observed.returncode,
               "stdout": save(metadata / (str(index) + ".stdout"), observed.stdout),
               "stderr": save(metadata / (str(index) + ".stderr"), observed.stderr)}
        report["metadata_commands"].append(row)
        require(observed.returncode == 0 and len(observed.stdout) <= 16777216,
                "read-only Git command failed")
        return observed.stdout

    def source_snapshot():
        raw = git_read(["ls-tree", "-rz", "--full-tree", "HEAD"])
        rows = {}
        for record in raw.split(b"\0"):
            if not record:
                continue
            header, name_raw = record.split(b"\t", 1)
            mode, kind, expected_blob = header.decode("ascii").split(" ")
            name = name_raw.decode("utf-8")
            require(kind == "blob" and mode in ("100644", "100755")
                    and name not in rows and not Path(name).is_absolute()
                    and all(part not in ("", ".", "..") for part in Path(name).parts),
                    "unsupported complete tracked source domain")
            data, reference = ordinary(ROOT / name)
            blob = hashlib.sha1(b"blob " + str(len(data)).encode() + b"\0" + data).hexdigest()
            require(blob == expected_blob
                    and bool(reference["native9"]["st_mode"] & 0o111) == (mode == "100755"),
                    "complete source differs from its Git object: " + name)
            rows[name] = {"mode": mode, "git_blob": blob, **reference}
        domain = set()
        for directory, directories, files in os.walk(ROOT, followlinks=False):
            folder = Path(directory)
            directories[:] = sorted(name for name in directories
                                    if not (folder == ROOT and name == ".git"))
            for name in directories:
                require(not (folder / name).is_symlink(), "source directory alias")
            for name in files:
                member = folder / name
                domain.add(member.relative_to(ROOT).as_posix())
        require(domain == set(rows), "complete source filesystem domain differs")
        return rows

    def git_snapshot():
        directory = ROOT / ".git"
        require(directory.is_dir() and directory.resolve(strict=True) == directory,
                "private ordinary Git directory required")
        result = {}
        for path in sorted(directory.rglob("*")):
            if path.is_dir():
                require(not path.is_symlink(), "Git directory alias")
            else:
                _, reference = ordinary(path)
                result[path.relative_to(directory).as_posix()] = reference
        return result

    def tools_snapshot():
        value_raw, value_reference = ordinary(Path(tool_report_path), 16777216)
        value = json.loads(value_raw)
        require(value["status"] == "PASS_PRIVATE_PYTHON_RELOCATION" and value["closure"] == []
                and value["source_mutations"] == 0, "private Python transport did not close")
        require(sys.version_info[:3] == (3, 14, 10)
                and Path(sys.executable).resolve(strict=True) == Path(value["executable"]["path"]),
                "actual private Python identity differs")
        manifest_reference = value["copied_files"]
        manifest_raw, actual_manifest = ordinary(Path(manifest_reference["path"]), 33554432)
        require(actual_manifest == manifest_reference, "private tool manifest changed")
        expected = json.loads(manifest_raw)
        result = {}
        for row in [*expected.values(), *value["actual_loader_files"].values()]:
            _, observed = ordinary(Path(row["path"]))
            require(observed == row, "complete tool reference differs: " + row["path"])
            result[row["path"]] = observed
        prefix = Path(value["destination"])
        domain = {path.relative_to(prefix).as_posix()
                  for path in prefix.rglob("*") if path.is_file() or path.is_symlink()}
        require(domain == set(expected), "private Python complete file domain differs")
        _, observed_git = ordinary(git)
        require(observed_git == git_reference, "metadata Git tool changed")
        result[str(git)] = observed_git
        result[str(tool_report_path)] = value_reference
        result[manifest_reference["path"]] = manifest_reference
        return result

    try:
        plan, report["plan"] = load_plan()
        report["base_commit"] = plan["base_commit"]
        report["frozen30_manifest_blob"] = plan["frozen30_manifest_blob"]
        report["candidate_packet"] = plan["candidate_packet"]
        actual_head = git_read(["rev-parse", "HEAD"]).decode("ascii").strip()
        require(actual_head == os.environ["GITHUB_SHA"], "workflow and checkout differ")
        report["commit"] = actual_head
        report["tree"] = git_read(["rev-parse", "HEAD^{tree}"]).decode("ascii").strip()
        before_source = source_snapshot()
        report["source_before"] = save(output / "SOURCE_BEFORE.json", wire(before_source))
        before_git = git_snapshot()
        report["git_before"] = save(output / "GIT_BEFORE.json", wire(before_git))
        before_tools = tools_snapshot()
        report["tools_before"] = save(output / "TOOLS_BEFORE.json", wire(before_tools))
        require(time.monotonic() - began < 570 - 183, "remaining original owner window unavailable")
        spec = importlib.util.spec_from_file_location("module_source24_owner", ROOT / plan["owner"]["path"])
        owner = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(owner)
        command = [sys.executable, "-I", "-B", str(Path(__file__).resolve()),
                   "--child", str(output / "CHILD_REPORT.json")]
        returned = owner.run_owned(command, cwd=ROOT, env=environment,
            stdout_path=output / "child.stdout", stderr_path=output / "child.stderr",
            receipt_path=output / "owner.json", qualification_seconds=180, cleanup_seconds=3)
        report["returned"] = save(output / "RETURNED.json", wire(returned))
        raw, report["owner_receipt"] = ordinary(output / "owner.json", 4194304)
        receipt = json.loads(raw)
        request_raw, report["owner_request"] = ordinary(output / "owner.json.request.json", 262144)
        request = json.loads(request_raw)
        require(set(returned) == set(receipt) | {"supervisor_returncode", "receipt_sha256"}
                and all(returned[key] == value for key, value in receipt.items())
                and returned["receipt_sha256"] == sha(raw), "complete receipt-returned relation differs")
        require(request["command"] == command and request["cwd"] == str(ROOT)
                and request["env"] == environment
                and request["qualification_seconds"] == 180 and request["cleanup_seconds"] == 3
                and request["deadline_ns"] == request["started_ns"] + 180000000000
                and request["implementation_sha256"] == plan["owner"]["sha256"]
                and receipt["request_sha256"] == sha(request_raw),
                "original owner request relation differs")
        cleanup = receipt["cleanup"]
        report["owner_status"] = receipt["status"]
        report["owner_qualification_seconds"] = (request["deadline_ns"] - request["started_ns"]) / 1e9
        require(receipt["status"] == "OWNED_PROCESS_COMPLETED" and receipt["returncode"] == 0
                and returned["supervisor_returncode"] == 0 and receipt["exit_observed_before_deadline"]
                and not receipt["timed_out"] and not receipt["event_overflow"]
                and receipt["interrupted_signals"] == [] and cleanup["complete"]
                and cleanup["observed_echild"] and cleanup["leader_reaped"]
                and not cleanup["deadline_exceeded"] and cleanup["errors"] == []
                and cleanup["remaining_direct_children"] == [], "source owner did not complete cleanly")
        child_raw, report["child_report"] = ordinary(output / "CHILD_REPORT.json", 1048576)
        result = json.loads(child_raw)
        require(result["status"] == "PASS_SOURCE24" and result["strict_gate_accepted"] is True
                and result["discovered_count"] == 24 and len(result["parsed"]) == 6,
                "complete source24 result differs")
        report["source_result"] = result
        report["status"] = "PASS_SOURCE24_COMPONENT"
    except BaseException:
        report["status"] = "FAIL_SOURCE24_COMPONENT"
        report["error"] = traceback.format_exc()
    finally:
        for label, previous, observe in (
                ("source", before_source, source_snapshot),
                ("git", before_git, git_snapshot),
                ("tools", before_tools, tools_snapshot)):
            if previous is not None:
                try:
                    after = observe()
                    report[label + "_after"] = save(output / (label.upper() + "_AFTER.json"), wire(after))
                    require(after == previous, "complete " + label + " closure differs")
                except BaseException:
                    report["closure"].append(label + ": " + traceback.format_exc())
        for name in ("child.stdout", "child.stderr", "owner.json",
                     "owner.json.request.json", "owner.json.stdout.log", "owner.json.stderr.log",
                     "RETURNED.json", "CHILD_REPORT.json"):
            path = output / name
            if path.exists():
                try:
                    _, reference = ordinary(path)
                    report.setdefault("originals", {})[name] = reference
                except BaseException:
                    report["closure"].append(name + ": " + traceback.format_exc())
        if report["closure"]:
            report["status"] = "FAIL_SOURCE24_COMPONENT"
        report["elapsed_seconds"] = time.monotonic() - began
        if report["elapsed_seconds"] > 570:
            report["status"] = "FAIL_SOURCE24_COMPONENT"
            report["closure"].append("whole 570 second deadline exceeded")
        reference = save(output / "REPORT.json", wire(report))
    ended = time.monotonic() - began
    print("HIA_MODULE_SOURCE24 " + json.dumps({
        "status": report["status"], "report": reference, "elapsed_seconds": ended,
        "owner_status": report.get("owner_status"),
        "discovered": report.get("source_result", {}).get("discovered_count"),
        "closure": report["closure"]}, sort_keys=True), flush=True)
    require(ended <= 570, "final publication exceeded original whole deadline")
    return 0 if report["status"] == "PASS_SOURCE24_COMPONENT" else 1

if __name__ == "__main__":
    if len(sys.argv) == 3 and sys.argv[1] == "--child":
        raise SystemExit(child(Path(sys.argv[2])))
    require(len(sys.argv) == 3, "usage: runner output-directory private-tool-report")
    raise SystemExit(main(sys.argv[1], sys.argv[2]))
