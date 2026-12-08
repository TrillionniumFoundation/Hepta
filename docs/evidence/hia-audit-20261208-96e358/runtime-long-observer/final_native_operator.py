"""Owned operator for the unchanged final current-native/Rust/workspace chain.

The original child observers remain 51300 and 3600 seconds. The new 57600-second
operational cap is an additional failure boundary, not a previously existing
protocol deadline or a reproduction of GitHub's 19800-second hosted run step.
No old source, build, installation, request, or successful report is substituted.
"""
from pathlib import Path
import argparse
import hashlib
import importlib.metadata
import json
import os
import re
import shutil
import signal
import stat
import subprocess
import sys
import sysconfig
import time
import traceback


READER_BYTES = 13579
READER_SHA256 = "d410d558b18d4bba8fe1791fc5711be10e823579f22841b82013ce1483414cf2"
OWNER_BYTES = 7896
OWNER_SHA256 = "62f703626faf526b1c8adf642b6706318343e0734f2d28b74659c21f582a3f3f"
OPERATIONAL_SECONDS = 57600
FAILED_EVIDENCE_SECONDS = 300
OUTER_TERM_GRACE_SECONDS = 30
ORIGINAL_NATIVE_CHILD_SECONDS = 51300
ORIGINAL_RUST_CHILD_SECONDS = 3600
ORIGINAL_CAPTURE_OWNER_WAIT_SECONDS = 22
CONTROL_MODULES = (
    "test_hia_current_native_protocol", "test_hia_current_native_acceptance",
    "test_hia_current_native_lifecycle", "test_hia_current_native_campaign",
    "test_hia_current_native_agent", "test_hia_current_native_installation",
    "test_hia_current_rust_native_acceptance", "test_hia_current_rust_native_campaign",
    "test_hia_current_native_workspace", "test_hia_current_rust_native_workspace",
)
DEPENDENCIES = {"z3-solver": "4.15.4.0", "jsonschema": "4.26.0",
                "setuptools": "78.1.1", "wheel": "0.46.3"}
TOOL_NAMES = ("git", "ssh", "strace", "prlimit", "cc", "ar", "as", "ld", "readelf", "objdump")
ABSOLUTE_PROTOCOL_TOOLS = {name: "/usr/bin/" + name for name in ("git", "ssh", "strace", "prlimit")}


def bootstrap_reader(path, deadline):
    path = Path(path)
    if not path.is_absolute() or path.resolve(strict=True) != path:
        raise ValueError("reader path must be canonical")
    if time.monotonic() >= deadline:
        raise TimeoutError("operator cap expired before reader admission")
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    with os.fdopen(fd, "rb") as stream:
        before = os.fstat(stream.fileno())
        if not stat.S_ISREG(before.st_mode) or before.st_nlink != 1 or before.st_size != READER_BYTES:
            raise ValueError("reader is not its complete single-link source file")
        raw = stream.read(READER_BYTES + 1)
        after = os.fstat(stream.fileno())
    identity = lambda value: tuple(getattr(value, name) for name in
        ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns"))
    if (identity(before) != identity(after) or identity(before) != identity(path.lstat()) or len(raw) != READER_BYTES
            or hashlib.sha256(raw).hexdigest() != READER_SHA256 or time.monotonic() >= deadline):
        raise ValueError("reader source changed")
    namespace = {"__name__": "fixed_native_operator_inputs", "__file__": str(path)}
    exec(compile(raw, str(path), "exec", dont_inherit=True), namespace)
    return namespace


def method_observation(raw):
    text = raw.decode("utf-8")
    counts = re.findall(r"^Ran (\d+) tests? in ([0-9.]+)s$", text, re.M)
    methods = re.findall(r"^test_[A-Za-z0-9_]+ \(([^)\r\n]+)\) \.\.\. ok$", text, re.M)
    skipped = re.findall(r"^test_[A-Za-z0-9_]+ \(([^)\r\n]+)\) \.\.\. skipped (.*)$", text, re.M)
    return {"ran_summaries": [{"methods": int(n), "seconds": float(s)} for n, s in counts],
            "unique_ok_method_ids": sorted(set(methods)), "ok_occurrences": len(methods),
            "skipped_method_rows": skipped, "terminal_summary": text.rstrip().splitlines()[-1:]}


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reader", type=Path, required=True)
    parser.add_argument("--baseline", type=Path, required=True)
    parser.add_argument("--baseline-bytes", type=int, required=True)
    parser.add_argument("--baseline-sha256", required=True)
    args = parser.parse_args(argv)
    began = time.monotonic()
    deadline = began + OPERATIONAL_SECONDS
    r = bootstrap_reader(args.reader, deadline)
    need, read, pin, strict, check = (r[name] for name in
        ("require", "read_regular", "digest_bytes", "strict_json", "check_time"))
    need(sys.version_info[:3] == (3, 12, 14) and sys.flags.isolated
         and sys.dont_write_bytecode and not sys.flags.optimize and sys.platform == "linux"
         and os.uname().machine == "x86_64" and os.geteuid() != 0,
         "requires non-root Linux x86-64, real Python 3.12.14 -I -B")
    need(0 < args.baseline_bytes <= 262144 and re.fullmatch("[0-9a-f]{64}", args.baseline_sha256),
         "complete frozen baseline pin is required")
    baseline_record, raw = read(r["canonical"](args.baseline), deadline=deadline,
                                expected_size=args.baseline_bytes, collect=True)
    need(baseline_record["sha256"] == args.baseline_sha256, "frozen operator baseline differs")
    cfg = strict(raw)
    def descriptor(value, label, *, fields=("path", "bytes", "sha256"), maximum=None):
        need(type(value) is dict and set(value) == set(fields), "descriptor fields differ: " + label)
        need(type(value["bytes"]) is int and value["bytes"] > 0
             and type(value["sha256"]) is str and re.fullmatch("[0-9a-f]{64}", value["sha256"]),
             "complete descriptor pin differs: " + label)
        for name in set(fields) - {"bytes", "sha256"}:
            need(type(value[name]) is str and "\0" not in value[name] and Path(value[name]).is_absolute(),
                 "descriptor path is not absolute: " + label + "." + name)
        if maximum is not None:
            need(value["bytes"] <= maximum, "descriptor exceeds original input bound: " + label)

    need(set(cfg) == {"schema", "runner", "reader", "owner", "sources", "release", "environment",
                      "ssh_target", "output", "short_tmp"}
         and cfg["schema"] == "hepta.audit.final-current-rust-native-inputs.v1", "operator baseline schema differs")
    descriptor(cfg["runner"], "runner", fields=("bytes", "sha256"))
    for name in ("reader", "owner"):
        descriptor(cfg[name], name)
    need(set(cfg["sources"]) == set(r["SOURCES"]), "three complete sources are required")
    for name, item in cfg["sources"].items():
        need(type(item) is dict and set(item) == {"path", "input_manifest"}
             and type(item["path"]) is str, "source descriptor fields differ: " + name)
        descriptor(item["input_manifest"], "source map " + name)
    need(type(cfg["release"]) is dict and set(cfg["release"]) == {"result", "archive", "manifest"},
         "complete release descriptor set differs")
    for name, item in cfg["release"].items():
        descriptor(item, "release " + name,
                   maximum={"archive": 512 << 20, "manifest": 16 << 20}.get(name))
    roots = {name: r["canonical"](item["path"]) for name, item in cfg["sources"].items()}
    for name, path in roots.items():
        need(path.is_dir() and all(path != other and not path.is_relative_to(other)
                                  and not other.is_relative_to(path) for key, other in roots.items() if key != name),
             "source trees must be separate ordinary directories")
    runtime, source, distribution = (roots[name] for name in ("runtime", "source", "distribution"))
    need(cfg["ssh_target"] == "localhost", "this reviewed desktop profile consumes its existing localhost SSH endpoint")
    env_cfg = cfg["environment"]
    need(type(env_cfg) is dict and set(env_cfg) == {
        "python", "venv_prefix", "ld_library_path", "system_path", "files", "tool_commands"},
         "declared environment fields differ")
    need(type(env_cfg["python"]) is str and type(env_cfg["venv_prefix"]) is str
         and type(env_cfg["ld_library_path"]) is str and "\0" not in env_cfg["ld_library_path"]
         and type(env_cfg["system_path"]) is list and env_cfg["system_path"]
         and all(type(item) is str and "\0" not in item and Path(item).is_absolute()
                 for item in env_cfg["system_path"]), "declared interpreter or PATH shape differs")
    need(type(env_cfg["files"]) is dict and env_cfg["files"], "declared environment files absent")
    for name, item in env_cfg["files"].items():
        need(type(name) is str and name, "environment file label differs")
        descriptor(item, "environment " + name)
    need(type(env_cfg["tool_commands"]) is dict and set(env_cfg["tool_commands"]) == set(TOOL_NAMES),
         "complete prerequisite tool set differs")
    for name, item in env_cfg["tool_commands"].items():
        descriptor(item, "tool " + name, fields=("command", "resolved", "bytes", "sha256"))
    python = Path(env_cfg["python"])
    need(python.is_absolute() and python.samefile(sys.executable)
         and Path(sys.prefix) == Path(env_cfg["venv_prefix"]), "actual private qualification interpreter differs")
    need(os.environ.get("LD_LIBRARY_PATH", "") == env_cfg["ld_library_path"],
         "Python must start with the exact declared loader path")
    out, short = Path(cfg["output"]), Path(cfg["short_tmp"])
    for path in (out, short):
        need(path.is_absolute() and path.parent.resolve(strict=True) == path.parent
             and not path.exists() and not path.is_symlink()
             and all(not path.is_relative_to(root) and not root.is_relative_to(path) for root in roots.values()),
             "output and TMPDIR must be new independent canonical paths")
    need(out != short and not out.is_relative_to(short) and not short.is_relative_to(out), "output and temporary root overlap")
    need(len(str(short).encode()) + 40 <= 108, "private TMPDIR violates the retained Linux socket pathname bound")
    os.umask(0o022)
    out.mkdir(mode=0o700)
    (out / "logs").mkdir(mode=0o700)
    short.mkdir(mode=0o700)
    report = {
        "schema": "hepta.audit.final-current-rust-native-operator.v1", "status": "RUNNING",
        "sources": r["SOURCES"], "commands": [], "controls": [], "cleanup_errors": [],
        "budgets": {"new_operational_cap_seconds": OPERATIONAL_SECONDS,
                    "original_external_operator_total_seconds": None,
                    "original_native_child_observer_seconds": ORIGINAL_NATIVE_CHILD_SECONDS,
                    "original_rust_child_observer_seconds": ORIGINAL_RUST_CHILD_SECONDS,
                    "original_capture_owner_final_wait_seconds": ORIGINAL_CAPTURE_OWNER_WAIT_SECONDS,
                    "new_failure_only_outer_TERM_grace_seconds": OUTER_TERM_GRACE_SECONDS,
                    "new_failure_only_total_evidence_seconds": FAILED_EVIDENCE_SECONDS,
                    "hosted_execution_step_seconds_not_used_by_this_profile": 19800,
                    "hosted_job_seconds_not_used_by_this_profile": 21600,
                    "child_ceiling_sum_is_not_an_original_global_deadline": True},
        "github_actions_execution": False, "existing_ssh_target": cfg["ssh_target"],
        "no_replaced_source_or_installation_or_old_report": True,
        "environment_scope": "Declared preparation/wheel/ELF/module-metadata files, actual Python identity, tool targets and fixed dependency versions; not every stdlib/site-packages/OS file.",
        "claims": {"original_current_native_rust_workspace_chain_passed": False,
                   "complete_three_source_terminal_readback": False,
                   "complete_private_rust_release_inputs_terminal_readback": False,
                   "declared_environment_terminal_readback": False,
                   "whole_native_worker_qualified": False, "general_136_handlers_replaced": False,
                   "historical_F_D_qualified": False, "historical_1146_protocol_qualified": False,
                   "unseen_fresh_agent_qualified": False, "NDU_advantage_qualified": False,
                   "production_activated": False},
        "baseline": r["content"](baseline_record), "reuses_original600_pass": False,
    }
    owner = None
    owner_ns = None
    initial_sources, maps, source_after = {}, {}, {}
    auxiliary = {str(args.baseline): baseline_record}
    environment_before = None
    initial_release = {}
    completed_reports = {}
    product_complete = False
    failed_at = None
    sequence = 0
    result_sequence = 0
    phase = "initial"

    def mark_failure():
        nonlocal failed_at
        if failed_at is None:
            failed_at = time.monotonic()
        return failed_at + FAILED_EVIDENCE_SECONDS

    def error_record(error):
        return {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}

    def save():
        nonlocal result_sequence
        raw = (json.dumps(report, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()
        path = out / ("RESULT.%06d.next.json" % result_sequence)
        result_sequence += 1
        write_new(path, raw)
        os.replace(path, out / "RESULT.json")
        return raw

    def write_new(path, raw):
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC
                             | os.O_NOFOLLOW | os.O_NONBLOCK, 0o600)
        with os.fdopen(descriptor, "wb") as stream:
            stream.write(raw)
            stream.flush()
            os.fsync(stream.fileno())

    env = dict(os.environ)
    for name in list(env):
        if (name.startswith(("HEPTA_", "HIA_", "PYTHON", "GITHUB_", "RUNNER_", "CARGO_", "RUSTFLAGS", "NEXTEST_", "GIT_"))
                or name in {"RUSTC_WRAPPER", "RUSTC_WORKSPACE_WRAPPER", "RUSTC_BOOTSTRAP", "VIRTUAL_ENV",
                            "LD_PRELOAD", "BASH_ENV", "ENV", "CDPATH", "GIT_CONFIG_PARAMETERS", "GIT_CONFIG_COUNT"}):
            env.pop(name, None)
    env.update(PATH=os.pathsep.join([str(python.parent), *env_cfg["system_path"]]),
               LD_LIBRARY_PATH=env_cfg["ld_library_path"], PYTHONDONTWRITEBYTECODE="1", TMPDIR=str(short),
               GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1", GIT_TERMINAL_PROMPT="0",
               LANG="C.UTF-8", LC_ALL="C.UTF-8", RUSTUP_AUTO_INSTALL="0")

    def run(label, command, *, end, cwd=runtime, graceful=False, cap=None):
        nonlocal sequence
        need(owner is not None and not owner.hold, "owned process launcher unavailable")
        check(end)
        started = time.monotonic()
        limit = end if cap is None else min(end, started + cap)
        stdout = out / "logs" / (f"{sequence:03d}-" + label + ".stdout")
        stderr = out / "logs" / (f"{sequence:03d}-" + label + ".stderr")
        sequence += 1
        row = {"label": label, "argv": list(map(str, command)), "cwd": str(cwd),
               "observer_seconds": limit - started, "started_after_seconds": started - began,
               "status": "RUNNING", "uses_new_failure_TERM_grace": graceful}
        report["active_command"] = row
        save()
        execution_failed = False
        try:
            with stdout.open("xb") as sout, stderr.open("xb") as serr:
                if not graceful:
                    owner_ns["run_owned_workflow_step"](owner, row["argv"], cwd=cwd, env=env,
                        stdout=sout, stderr=serr, deadline=limit, row=row)
                else:
                    child, pidfd = None, None
                    try:
                        check(limit)
                        child = subprocess.Popen(row["argv"], cwd=cwd, env=env, stdout=sout,
                                                 stderr=serr, start_new_session=True)
                        # No thread/handler has reaped this direct child; its
                        # retained pidfd never targets an unrelated reused PID.
                        pidfd = os.pidfd_open(child.pid, 0)
                        row["leader_identity"] = owner.identity(child.pid)
                        remaining = limit - time.monotonic()
                        if remaining <= 0:
                            raise subprocess.TimeoutExpired(row["argv"], 0)
                        child.wait(timeout=remaining)
                        check(limit)
                    except BaseException as error:
                        failure_end = mark_failure()
                        row["timed_out"] = isinstance(error, (TimeoutError, subprocess.TimeoutExpired))
                        if child is not None and child.poll() is None and pidfd is not None:
                            grace_start = time.monotonic()
                            grace_end = min(failure_end, grace_start + OUTER_TERM_GRACE_SECONDS)
                            row["failure_only_grace"] = {"seconds": OUTER_TERM_GRACE_SECONDS,
                                "signal": "SIGTERM", "target": "held_pidfd", "extends_original_inner_deadlines": False}
                            try:
                                signal.pidfd_send_signal(pidfd, signal.SIGTERM)
                                remaining = grace_end - time.monotonic()
                                if remaining <= 0:
                                    raise TimeoutError("failure-only TERM grace exhausted")
                                child.wait(timeout=remaining)
                            except BaseException as grace_error:
                                row["failure_only_grace"]["error"] = error_record(grace_error)
                            row["failure_only_grace"]["elapsed_seconds"] = time.monotonic() - grace_start
                        raise
                    finally:
                        if pidfd is not None:
                            os.close(pidfd)
                        row["process_ownership"] = owner.finish(child)
                        row["exit_code"] = None if child is None else child.returncode
                    close = row["process_ownership"]
                    need(close["complete"] and close["observed_echild"]
                         and not close["live_children_killed"] and row["exit_code"] == 0,
                         "outer original campaign did not return with an empty owned local tree")
            row["status"] = "PASSED"
        except BaseException as error:
            execution_failed = True
            mark_failure()
            row["status"] = "FAILED"
            row["error"] = error_record(error)
            raise
        finally:
            row["elapsed_seconds"] = time.monotonic() - started
            log_failure = None
            for name, path in (("stdout", stdout), ("stderr", stderr)):
                try:
                    log_end = limit if failed_at is None else failed_at + FAILED_EVIDENCE_SECONDS
                    record, _ = read(path, deadline=log_end)
                    row[name] = {"path": str(path.relative_to(out)), **r["content"](record),
                                 "complete_file_record": record}
                except BaseException as log_error:
                    mark_failure()
                    row.setdefault("log_observation_errors", []).append({"stream": name, **error_record(log_error)})
                    if log_failure is None:
                        log_failure = log_error
            if log_failure is not None:
                row["status"] = "FAILED"
            report["commands"].append(row)
            report.pop("active_command", None)
            try:
                save()
            except BaseException as persistence_error:
                mark_failure()
                row["report_persistence_error"] = error_record(persistence_error)
                if not execution_failed:
                    raise
                # Preserve the pending original execution exception. The
                # final observer will attempt a separate terminal save.
            if log_failure is not None and not execution_failed:
                raise RuntimeError("complete owned command log observation failed") from log_failure
        check(end)
        return stdout, stderr, row

    def completed_output(path, row, stream, end):
        expected = row[stream]["complete_file_record"]
        observed, raw = read(path, deadline=end, expected_size=expected["bytes"], collect=True)
        need(observed == expected, "complete owned command output changed before use: " + stream)
        return raw

    def git(label, root, arguments, end):
        stdout, _, row = run(phase + "-" + label,
            ["/usr/bin/git", "--no-replace-objects", "-C", root, *arguments], end=end, cap=180)
        return completed_output(stdout, row, "stdout", end)

    def admit(descriptor, *, collect=True):
        path = r["canonical"](descriptor["path"])
        row, raw = read(path, deadline=deadline, expected_size=descriptor["bytes"], collect=collect)
        r["require_pin"](row, descriptor, str(path))
        auxiliary[str(path)] = row
        return row, raw

    def loaded_libpython(rows, end):
        shared = sysconfig.get_config_var("Py_ENABLE_SHARED")
        need(type(shared) is int and shared in (0, 1), "unknown Python shared-library configuration")
        if shared == 0:
            return {"Py_ENABLE_SHARED": 0, "shared_libpython_required": False}
        need("libpython" in rows, "shared Python requires a complete declared libpython input")
        # The already admitted owner imports ctypes. Bind the real Python C
        # API symbol to its current kernel file mapping, rather than accepting
        # a similarly named unused .so supplied by the baseline.
        import ctypes
        address = ctypes.cast(ctypes.pythonapi.Py_GetVersion, ctypes.c_void_p).value
        need(type(address) is int and address > 0, "actual Python C API address unavailable")
        check(end)
        descriptor = os.open("/proc/self/maps", os.O_RDONLY | os.O_CLOEXEC | os.O_NONBLOCK)
        with os.fdopen(descriptor, "rb") as stream:
            maps_raw = stream.read((1 << 20) + 1)
        check(end)
        need(len(maps_raw) <= 1 << 20, "bounded self mapping observation exceeded")
        selected = []
        for line in maps_raw.splitlines():
            fields = line.split(None, 5)
            need(len(fields) in (5, 6), "invalid kernel mapping row")
            low, high = (int(value, 16) for value in fields[0].split(b"-"))
            if low <= address < high:
                selected.append(fields)
        need(len(selected) == 1 and len(selected[0]) == 6, "actual Python API is not in one named file mapping")
        fields = selected[0]
        mapped_path = re.sub(rb"\\([0-7]{3})", lambda match: bytes([int(match.group(1), 8)]), fields[5]).decode()
        major, minor = (int(value, 16) for value in fields[3].split(b":"))
        expected = rows["libpython"]
        physical = expected["physical"]
        need(mapped_path == expected["path"] and b"x" in fields[1]
             and [major, minor] == [os.major(physical[0]), os.minor(physical[0])]
             and int(fields[4]) == physical[1], "actual loaded libpython differs from its complete declared input")
        return {"Py_ENABLE_SHARED": 1, "shared_libpython_required": True,
                "actual_Py_GetVersion_mapping_matches_declared_file": True,
                "path": mapped_path, "device_major_minor": [major, minor],
                "inode": int(fields[4]), "mapping_permissions": fields[1].decode()}

    def environment_snapshot(end):
        need(sys.version_info[:3] == (3, 12, 14) and Path(sys.prefix) == Path(env_cfg["venv_prefix"]),
             "actual interpreter identity changed")
        need(set(env_cfg["tool_commands"]) == set(TOOL_NAMES), "complete prerequisite tool set differs")
        rows = {}
        for label, descriptor in env_cfg["files"].items():
            path = r["canonical"](descriptor["path"])
            row, _ = read(path, deadline=end, expected_size=descriptor["bytes"])
            r["require_pin"](row, descriptor, "environment " + label)
            rows[label] = {"path": str(path), **row}
        need({"preparation", "python_elf", "fcntl", "metadata-jsonschema", "metadata-z3-solver",
              "metadata-setuptools", "metadata-wheel"} <= set(rows), "critical environment inputs absent")
        need(Path("/proc/self/exe").resolve(strict=True) == Path(rows["python_elf"]["path"])
             and python.resolve(strict=True) == Path(rows["python_elf"]["path"]), "actual Python ELF differs")
        import fcntl
        need(Path(fcntl.__file__).resolve(strict=True) == Path(rows["fcntl"]["path"]), "actual fcntl extension differs")
        shared_library = loaded_libpython(rows, end)
        dependencies = {}
        for name, wanted in DEPENDENCIES.items():
            dist = importlib.metadata.distribution(name)
            need(dist.version == wanted, "original dependency version differs: " + name)
            names = [item for item in dist.files or () if str(item).endswith(".dist-info/METADATA")]
            need(len(names) == 1 and Path(dist.locate_file(names[0])).resolve(strict=True)
                 == Path(rows["metadata-" + name]["path"]), "actual dependency metadata path differs")
            dependencies[name] = dist.version
        tools = {}
        for name in TOOL_NAMES:
            descriptor = env_cfg["tool_commands"][name]
            command = Path(descriptor["command"])
            found = shutil.which(name, path=env["PATH"])
            need(command.is_absolute() and found and Path(found).samefile(command), "PATH tool binding differs: " + name)
            if name in ABSOLUTE_PROTOCOL_TOOLS:
                need(Path(ABSOLUTE_PROTOCOL_TOOLS[name]).samefile(command),
                     "fixed absolute protocol tool differs from its PATH target: " + name)
            target = command.resolve(strict=True)
            need(target == Path(descriptor["resolved"]), "tool symlink target differs: " + name)
            row, _ = read(target, deadline=end, expected_size=descriptor["bytes"])
            r["require_pin"](row, descriptor, "tool " + name)
            tools[name] = {"command": str(command), "resolved": str(target), "record": row}
        return {"files": rows, "tools": tools, "dependencies": dependencies,
                "shared_library": shared_library,
                "python": {"version": sys.version, "executable": sys.executable, "prefix": sys.prefix,
                           "base_prefix": sys.base_prefix,
                           "sysconfig": {name: sysconfig.get_config_var(name) for name in
                               ("CONFIG_ARGS", "Py_DEBUG", "Py_ENABLE_SHARED", "CFLAGS", "LDLIBRARY", "SOABI", "MULTIARCH")}},
                "declared_loader_path": env_cfg["ld_library_path"]}

    def source_capture(name, which, end):
        value = r["capture_source"](name, roots[name], maps[name], git=git, deadline=end)
        raw = (json.dumps(value, indent=2, sort_keys=True) + "\n").encode()
        write_new(out / (which + "-" + name + ".json"), raw)
        report.setdefault(which, {})[name] = {"identity": r["SOURCES"][name], "manifest": pin(raw)}
        return value

    def original_report(path, maximum=64 << 20):
        extent = path.lstat().st_size
        need(0 <= extent <= maximum, "original report exceeds original bound")
        row, raw = read(path, deadline=deadline, expected_size=extent, collect=True)
        completed_reports[str(path)] = row
        value = strict(raw)
        need(value.get("status") == "PASS" and value.get("cleanup_errors") == [], "original report is not PASS")
        return value, row

    save()
    try:
        runner = r["canonical"](Path(__file__).absolute())
        admit({**cfg["runner"], "path": str(runner)}, collect=False)
        need(Path(cfg["reader"]["path"]) == args.reader
             and cfg["reader"]["bytes"] == READER_BYTES and cfg["reader"]["sha256"] == READER_SHA256,
             "complete reader descriptor differs")
        admit(cfg["reader"], collect=False)
        need(cfg["owner"]["bytes"] == OWNER_BYTES and cfg["owner"]["sha256"] == OWNER_SHA256,
             "reviewed local owner differs")
        _, raw = admit(cfg["owner"])
        owner_ns = {"__name__": "fixed_native_operator_owner", "__file__": cfg["owner"]["path"]}
        exec(compile(raw, cfg["owner"]["path"], "exec", dont_inherit=True), owner_ns)
        owner = owner_ns["WorkflowProcessOwner"]()
        for name, value in cfg["sources"].items():
            need(set(value) == {"path", "input_manifest"}, "source descriptor has unknown fields")
            _, raw = admit(value["input_manifest"])
            maps[name] = strict(raw)
        r["require_fixed_runtime_inputs"](maps["runtime"])
        environment_before = environment_snapshot(deadline)
        report["environment_before"] = environment_before
        for name in ("runtime", "source", "distribution"):
            # Preserve each completed admission even if a later source fails.
            initial_sources[name] = source_capture(name, "SOURCE_BEFORE", deadline)
        workspace = r["workspace_capture"](runtime, maps["runtime"], deadline=deadline)
        report["workspace_inputs"] = workspace
        for name, root, relative in (("runtime", runtime, "src/mcp/hia_tool_catalog.json"),
                                     ("source", source, "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"),
                                     ("distribution", distribution, "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json")):
            entry = maps[name][relative]
            need((entry["bytes"], entry["sha256"]) == r["CATALOG"], "complete shared native catalog differs")
        need(set(cfg["release"]) == {"result", "archive", "manifest"}, "complete actual release inputs required")
        release_bytes = {}
        for name, descriptor in cfg["release"].items():
            initial_release[name], release_bytes[name] = admit(descriptor, collect=name != "archive")
        release = strict(release_bytes["result"])
        need(release.get("status") == "FINAL_RUNTIME_ORIGINAL_PRIVATE_RELEASE_PASS" and release.get("passed") is True
             and release.get("source_commit") == r["SOURCES"]["runtime"]["commit"]
             and release.get("source_tree") == r["SOURCES"]["runtime"]["tree"]
             and release.get("source_parents") == r["SOURCES"]["runtime"]["parents"]
             and release.get("qualification_deadline_met") is True and not release.get("error")
             and not release.get("terminal_evidence_error"), "same exact public Runtime original release did not pass")
        need(release.get("original_whole_job_seconds") == 5400
             and all(release.get("claims", {}).get(name) is True for name in
                 ("all_original_release_blocks_passed", "historical_2732_executed_ids_retained_and_passed",
                  "release_artifact_fully_verified", "full_source_terminal_custody")),
             "original complete release qualification is absent")
        for name in ("archive", "manifest"):
            need(r["content"](initial_release[name]) == r["content"](release["release"][name]),
                 "frozen release input does not match actual successful original release")
        manifest = strict(release_bytes["manifest"])
        need(manifest["source_commit"] == r["SOURCES"]["runtime"]["commit"]
             and manifest["source_tree"] == r["SOURCES"]["runtime"]["tree"]
             and manifest["cargo_lock_sha256"] == maps["runtime"]["Cargo.lock"]["sha256"]
             and manifest["build_command"] == "cargo +1.95.0 build --locked --release", "release manifest source differs")
        report["release_inputs_before"] = initial_release
        report["release_source"] = {"commit": manifest["source_commit"], "tree": manifest["source_tree"]}
        # This is the existing desktop endpoint. No sshd, credentials, host-key
        # files or authorized_keys are created. The original consumer later
        # independently proves boot ID, private nonce and same filesystem.
        run("existing-SSH-batch-preflight", ["/usr/bin/ssh", "-oBatchMode=yes", "-oStrictHostKeyChecking=yes",
            "-oConnectTimeout=10", cfg["ssh_target"], "/usr/bin/true"], end=deadline, cap=30)
        selection = out / "source-selection.json"
        run("actual-common-source-selection", [python, "-I", "-B", runtime / ".github/scripts/hia_common_candidate.py",
            "select", "--runtime-source", runtime, "--expected-runtime-source", r["SOURCES"]["runtime"]["commit"],
            "--event", "workflow_dispatch", "--source", r["SOURCES"]["source"]["commit"],
            "--distribution", r["SOURCES"]["distribution"]["commit"],
            "--github-env", out / "selected-env.txt", "--output", selection], end=deadline)
        # The exact verify CLI is fixed from the successfully executed original
        # 600 driver; the baseline may not supply or change argv.
        run("actual-common-source-verification", [python, "-I", "-B", runtime / ".github/scripts/hia_common_candidate.py",
            "verify", "--runtime-source", runtime, "--selection", selection, "--hepta", source,
            "--distribution-root", distribution, "--output", out / "source-verification.json"], end=deadline)
        for module in CONTROL_MODULES:
            stdout, stderr, row = run(module, [python, "-I", "-B", runtime / "tests" / (module + ".py"), "-v"], end=deadline)
            observation = method_observation(completed_output(stdout, row, "stdout", deadline)
                + b"\n" + completed_output(stderr, row, "stderr", deadline))
            need(observation["ran_summaries"], "complete original module produced no unittest terminal summary")
            report["controls"].append({"module": module, "command": row["label"], **observation})
            save()
        for label, command in (
            ("original-loaded-image-controls", [python, "-I", "-B", runtime / "tests/test_hia_current_native_agent_loaded.py",
                "--hepta", distribution, "--runtime-source", runtime, "--output", out / "loaded-controls", "-v"]),
            ("original-complete-archive-controls", [python, "-I", "-B", runtime / ".github/scripts/test_hia_native_complete_transport.py", "-v"]),
        ):
            stdout, stderr, row = run(label, command, end=deadline)
            observation = method_observation(completed_output(stdout, row, "stdout", deadline)
                + b"\n" + completed_output(stderr, row, "stderr", deadline))
            need(observation["ran_summaries"], "original additional controls produced no terminal summary")
            report["controls"].append({"module": label, "command": row["label"], **observation})
            save()
        campaign_out = out / "campaign"
        command = [python, "-I", "-B", runtime / "tests/hia_current_rust_native_campaign.py",
            "--runtime-source", runtime, "--hepta", distribution,
            "--expected-runtime-source", r["SOURCES"]["runtime"]["commit"],
            "--expected-hepta-source", r["SOURCES"]["distribution"]["commit"],
            "--runtime-release-archive", cfg["release"]["archive"]["path"],
            "--runtime-release-manifest", cfg["release"]["manifest"]["path"],
            "--runtime-release-archive-sha256", initial_release["archive"]["sha256"],
            "--runtime-release-manifest-sha256", initial_release["manifest"]["sha256"],
            "--workspace-inputs", runtime / r["WORKSPACE_DIRECTORY"] / "manifest.json",
            "--output", campaign_out, "--ssh-target", cfg["ssh_target"]]
        run("original-complete-current-native-rust-workspace", command, end=deadline, graceful=True)
        outer, outer_record = original_report(campaign_out / "report.json")
        native, native_record = original_report(campaign_out / "native/report.json")
        accepted, accepted_record = original_report(campaign_out / "native/acceptance/report.json")
        lifecycle, lifecycle_record = original_report(campaign_out / "native/lifecycle/report.json")
        rust, rust_record = original_report(campaign_out / "rust/report.json")
        need(outer["schema"] == "hepta.runtime.current-rust-native-campaign.v2"
             and native["schema"] == "hepta.runtime.current-native-campaign.v2", "original outer schemas differ")
        need(outer["workspace_inputs"] == workspace == native["workspace_inputs"], "same six workspace physical inputs were not retained")
        need(outer["native_report"] == r["content"](native_record)
             and outer["rust_report"] == r["content"](rust_record)
             and outer["parent_acceptance"] == native["parent_acceptance"] == r["content"](accepted_record)
             and native["lifecycle_report"] == r["content"](lifecycle_record), "original parent/child report bytes differ")
        need([row["timeout_seconds"] for row in outer["commands"]] == [51300, 3600]
             and [row["timeout_seconds"] for row in native["commands"]] == [43200, 8100], "original child observer limits changed")
        for row in [*outer["commands"], *native["commands"]]:
            need(row["automatic_retry"] is False and row["timed_out"] is False
                 and row["output_finalized"] is True and row["exit_code"] == 0
                 and row["owner_exit_code"] == 0 and row["owner"]["owned_tree_empty"] is True
                 and row["owner"]["closure_proof"] == "waitpid_echild"
                 and not row["owner"].get("descendants_after_leader_exit")
                 and not row["owner"].get("cancelled"), "original command owner or request outcome is incomplete")
        need(outer["claims"]["same_source_installed_rust_native_mcp_recovery"] is True
             and all(value is True for value in outer["checks"].values())
             and set(outer["checks"]) == {"complete_same_source_private_rust_release_admitted",
                 "native_complete_consumer_passed", "rust_complete_consumer_passed",
                 "terminal_sources_parent_and_release_unchanged"}, "complete original outer chain did not qualify")
        need(all(native["claims"].get(key) is False for key in
            ("production_activated", "general_136_routes_replaced", "historical_F_D_qualified",
             "historical_1146_protocol_qualified", "whole_worker_qualified")), "original limited qualification scope changed")
        report["original_reports"] = {"outer": outer_record, "native": native_record,
            "acceptance": accepted_record, "lifecycle": lifecycle_record, "rust": rust_record}
        report["original_remote_job_cleanup_confirmed_by_complete_original_chain"] = True
        product_complete = True
    except BaseException as error:
        mark_failure()
        report["error"] = error_record(error)
    finally:
        report["pre_readback_local_owner"] = (owner.finish() if owner is not None else
            {"complete": False, "observed_echild": False, "reason": "owner not established"})
        if time.monotonic() >= deadline:
            mark_failure()
        phase = "terminal"
        terminal_errors = []

        def evidence_deadline():
            # The first failure establishes one shared evidence deadline. A
            # later observation failure cannot restart or extend that budget.
            return deadline if failed_at is None else failed_at + FAILED_EVIDENCE_SECONDS

        def observe_terminal(label, operation):
            try:
                check(evidence_deadline())
                value = operation(evidence_deadline())
                return True, value
            except BaseException as error:
                mark_failure()
                terminal_errors.append({"label": label, **error_record(error)})
                return False, None

        def unchanged_file(path, before, end):
            now, _ = read(path, deadline=end, expected_size=before["bytes"])
            need(now == before, "complete frozen file changed: " + str(path))
            return now

        pre = report["pre_readback_local_owner"]
        can_readback = bool(owner is not None and not owner.hold
                            and pre.get("complete") and pre.get("observed_echild"))
        if not can_readback:
            mark_failure()
            terminal_errors.append({"label": "local-owner-before-readback", "type": "OwnershipUnavailable",
                "message": "No readback claim: the local owned process tree was not confirmed empty."})
        else:
            if pre.get("live_children_killed") or pre.get("errors") or owner.signals:
                mark_failure()
            # Each already-authenticated map is observed independently. A
            # mismatch in one tree cannot suppress the other two observations.
            for name in ("runtime", "source", "distribution"):
                if name not in maps:
                    terminal_errors.append({"label": "source-" + name, "type": "NotAdmitted",
                        "message": "No authenticated complete input map was admitted before failure."})
                    mark_failure()
                    continue
                ok, value = observe_terminal("source-" + name,
                    lambda end, name=name: source_capture(name, "SOURCE_AFTER", end))
                if ok:
                    source_after[name] = value
                    observe_terminal("source-before-after-" + name,
                        lambda end, name=name: need(name in initial_sources
                            and source_after[name] == initial_sources[name],
                            "complete source bytes/modes/physical/commit/index domain changed or lacks its before capture"))

            auxiliary_after = {}
            for name, before in auxiliary.items():
                ok, value = observe_terminal("auxiliary-" + name,
                    lambda end, name=name, before=before: unchanged_file(Path(name), before, end))
                if ok:
                    auxiliary_after[name] = value
            report["auxiliary_before"] = auxiliary
            report["auxiliary_after"] = auxiliary_after

            release_after = {}
            for name, before in initial_release.items():
                ok, value = observe_terminal("release-" + name,
                    lambda end, name=name, before=before:
                        unchanged_file(Path(cfg["release"][name]["path"]), before, end))
                if ok:
                    release_after[name] = value
            report["release_inputs_after"] = release_after
            report["claims"]["complete_private_rust_release_inputs_terminal_readback"] = (
                set(release_after) == set(initial_release) == {"result", "archive", "manifest"})

            ok, environment_after = observe_terminal("declared-environment", environment_snapshot)
            if ok:
                report["environment_after"] = environment_after
                same, _ = observe_terminal("declared-environment-before-after", lambda end:
                    need(environment_before is not None and environment_after == environment_before,
                         "declared execution environment changed or lacks its before capture"))
                report["claims"]["declared_environment_terminal_readback"] = same

            for name, before in completed_reports.items():
                observe_terminal("original-completed-report-" + name,
                    lambda end, name=name, before=before: unchanged_file(Path(name), before, end))
            # This last full byte sweep has no Git/import/child callbacks after
            # it. Earlier source captures cannot hide changes by a later child.
            final_sweeps = {}
            for name in ("runtime", "source", "distribution"):
                if name in source_after:
                    ok, value = observe_terminal("no-command-source-sweep-" + name,
                        lambda end, name=name: r["source_reread_without_commands"](
                            name, roots[name], maps[name], source_after[name], deadline=end))
                    if ok:
                        final_sweeps[name] = value
            report["terminal_no_command_source_sweeps"] = final_sweeps
            report["claims"]["complete_three_source_terminal_readback"] = (
                set(final_sweeps) == set(initial_sources) == set(source_after) == set(r["SOURCES"])
                and source_after == initial_sources)
        report["terminal_observation_errors"] = terminal_errors
        if terminal_errors:
            report["terminal_evidence_error"] = {"type": "IncompleteTerminalEvidence",
                "message": "One or more independent terminal observations did not complete unchanged.",
                "observations": len(terminal_errors)}
        report["failure_only_evidence_budget_used"] = failed_at is not None
        report["failure_evidence_deadline_exceeds_operational_cap"] = (
            failed_at is not None and failed_at + FAILED_EVIDENCE_SECONDS > deadline)
        report["final_local_owner"] = (owner.finish() if owner is not None else
            {"complete": False, "observed_echild": False})
        elapsed = time.monotonic() - began
        report["elapsed_seconds"] = elapsed
        report["new_operational_deadline_met"] = elapsed <= OPERATIONAL_SECONDS
        owners = [report["pre_readback_local_owner"], report["final_local_owner"]]
        local_closed = all(item.get("complete") and item.get("observed_echild")
            and not item.get("live_children_killed") and not item.get("errors")
            and not item.get("remaining_direct_children") for item in owners)
        passed = bool(product_complete and failed_at is None and not report.get("error")
            and not report.get("terminal_evidence_error") and report["new_operational_deadline_met"]
            and local_closed and owner is not None and not owner.signals
            and len(report["controls"]) == 12
            and all(report["claims"][name] for name in
                ("complete_three_source_terminal_readback", "complete_private_rust_release_inputs_terminal_readback",
                 "declared_environment_terminal_readback")))
        report["claims"]["original_current_native_rust_workspace_chain_passed"] = passed
        report["status"] = "FINAL_CURRENT_NATIVE_RUST_WORKSPACE_OPERATOR_PASS" if passed else "HOLD"
        report["passed"] = passed
        if not passed:
            report.setdefault("original_remote_job_cleanup_confirmed_by_complete_original_chain", False)
        raw = save()
        print(json.dumps({"status": report["status"], "passed": passed, "result": pin(raw),
            "error": report.get("error"), "terminal_evidence_error": report.get("terminal_evidence_error")},
            sort_keys=True), flush=True)
    return 0 if report["passed"] else 1


if __name__ == "__main__":
    raise SystemExit(main())
