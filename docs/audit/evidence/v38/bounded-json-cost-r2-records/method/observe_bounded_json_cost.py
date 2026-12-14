"""Fixed workspace JSON before/after observation; ordinary Python Source only."""
from __future__ import annotations
import time as _clock
_ENTRY_WALL = _clock.monotonic_ns()
_ENTRY_CPU = _clock.process_time_ns()
import argparse
import hashlib
import importlib
import io
import json
import os
from pathlib import Path
import resource
import signal
import stat
import subprocess
import sys
import zipfile

SCHEMA = "hia.bounded-json-ascii-cost-method.v1"
LIMITS = {"child_seconds": 30, "cleanup_seconds": 3, "whole_seconds": 120,
          "post_seconds": 30, "stream_bytes": 4194304, "input_bytes": 2097152,
          "output_bytes": 8388608, "source_file_bytes": 16777216,
          "python_file_bytes": 67108864, "archive_bytes": 67108864,
          "address_space_bytes": 1073741824}
ENV = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8",
       "TZ": "UTC", "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1"}
PROGRAM_TOOLS = "hepta/hia_program_tools.py"
MEMBER = "evidence/product-task/public-f0/workspace.json"
EXPECTED = {"bytes": 1161321,
            "sha256": "835f346379a6f49b0b438dc41360c8aa2036e469f28c49647d47cc3fe73d1240",
            "git_blob": "7ac3a36ac801ab52db429d32ada8cee41100d783"}
ARCHIVE = {"bytes": 66599632,
           "sha256": "2e0e1eee2c717fc51937c8127366f8d8362f7bcdee1c9c849c491583dfcc8773"}
BEFORE_BLOB = "ff9eae40d474b8b74ceb90177863e211100e80bc"
AFTER_BLOB = "d4692ed9b46b593fa8180c6266717781b488cde5"

def require(condition, reason):
    if not condition:
        raise ValueError(reason)

def deadline_check(deadline):
    if _clock.monotonic() > deadline:
        raise TimeoutError("fixed Source observation deadline exceeded")

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def require_full_pin(value):
    require(type(value) is dict and set(value) == {"bytes", "sha256", "git_blob"}, "complete pin required")
    require(type(value["bytes"]) is int and value["bytes"] >= 0, "exact integer pin size required")
    for key, size in (("sha256", 64), ("git_blob", 40)):
        require(type(value[key]) is str and len(value[key]) == size
                and all(c in "0123456789abcdef" for c in value[key]), "invalid digest")

def signature(s):
    return (s.st_dev, s.st_ino, s.st_mode, s.st_nlink, s.st_uid, s.st_gid,
            s.st_size, s.st_mtime_ns, s.st_ctime_ns)

def read_regular(path, bound, deadline, expected=None):
    deadline_check(deadline)
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    fd = os.open(path, flags)
    try:
        before = os.fstat(fd)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and 0 <= before.st_size <= bound, "bounded ordinary single-link file required")
        pieces, count = [], 0
        while True:
            deadline_check(deadline)
            part = os.read(fd, min(1048576, bound + 1 - count))
            if not part:
                break
            pieces.append(part)
            count += len(part)
            require(count <= bound, "file byte limit exceeded")
        raw = b"".join(pieces)
        require(signature(before) == signature(os.fstat(fd))
                and len(raw) == before.st_size, "file changed during same-FD read")
        require(signature(before) == signature(os.stat(path, follow_symlinks=False)),
                "named file changed during read")
    finally:
        os.close(fd)
    if expected is not None:
        actual = pin(raw)
        require(all(actual.get(k) == v for k, v in expected.items()), "fixed file pin mismatch")
    deadline_check(deadline)
    return raw

def save(path, raw, deadline):
    deadline_check(deadline)
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    deadline_check(deadline)
    return pin(raw)

def save_json(path, value, deadline):
    return save(path, (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode(), deadline)

def load_plan(path, digest, deadline):
    raw = read_regular(path, 32768, deadline, {"sha256": digest})
    plan = json.loads(raw)
    require(plan.get("schema") == SCHEMA and plan.get("enabled") is True,
            "cost observation plan remains disabled")
    require(plan.get("Native_enabled") is False and plan.get("performance_qualification") is False,
            "Source-only scope required")
    require(json.dumps(plan.get("limits"), sort_keys=True) == json.dumps(LIMITS, sort_keys=True),
            "fixed limits differ")
    require(type(plan.get("after")) is dict and type(plan.get("before")) is dict,
            "reviewed combined source identity is absent")
    require(plan["before"].get("commit") == "c6604cfdb3e7007b29b52c7f2998288e50034783",
            "baseline commit differs")
    require(json.dumps(plan.get("input"), sort_keys=True) == json.dumps(EXPECTED, sort_keys=True)
            and json.dumps(plan.get("archive"), sort_keys=True) == json.dumps(ARCHIVE, sort_keys=True),
            "original input identity differs")
    require_full_pin(plan.get("method"))
    for variant in ("before", "after"):
        require_full_pin(plan[variant].get("map"))
        tree = plan[variant].get("tree")
        require(type(tree) is str and len(tree) == 40 and all(c in "0123456789abcdef" for c in tree),
                "complete reviewed source tree required")
    require(plan["before"]["tree"] == "86ae7a84b62871d57d004556e6eecf1a3144c95f"
            and plan["before"]["map"]["git_blob"] == "0fe8caecbe48c9f46a6b248798b904ba8b8423c9",
            "fixed baseline map/tree differs")
    read_regular(Path(__file__).resolve(), 65536, deadline, plan["method"])
    return plan

def load_map(path, expected, deadline):
    raw = read_regular(path, 2097152, deadline, expected)
    value = json.loads(raw)
    require(type(value.get("files")) is list and len(value["files"]) == 3394
            and value.get("file_count") == 3394, "exact complete source map required")
    rows = value["files"]
    names = []
    for row in rows:
        name = row["path"]
        require(type(name) is str and name and not name.startswith("/")
                and all(p not in ("", ".", "..") for p in name.split("/")), "invalid source path")
        require(row["mode"] in ("100644", "100755") and type(row["bytes"]) is int
                and 0 <= row["bytes"] <= LIMITS["source_file_bytes"], "invalid source file bound")
        names.append(name)
    require(len(set(names)) == 3394, "source paths not unique")
    require(value["total_bytes"] == sum(r["bytes"] for r in rows), "source total differs")
    return raw, value

def snapshot(root, source_map, deadline):
    rows = source_map["files"]
    wanted = {r["path"] for r in rows}
    directories = {""}
    for name in wanted:
        parts = name.split("/")
        directories.update("/".join(parts[:n]) for n in range(1, len(parts)))
    seen, count = set(), 0
    for relative in sorted(directories):
        folder = root / relative
        require(stat.S_ISDIR(folder.lstat().st_mode), "source directory is not ordinary")
        with os.scandir(folder) as entries:
            for entry in entries:
                deadline_check(deadline)
                count += 1
                require(count <= len(wanted) + len(directories) - 1, "source membership exceeds exact map")
                name = relative + "/" + entry.name if relative else entry.name
                if name in directories:
                    require(entry.is_dir(follow_symlinks=False), "source directory alias refused")
                else:
                    require(name in wanted and entry.is_file(follow_symlinks=False), "unmapped source entry")
                    seen.add(name)
    require(seen == wanted, "source membership differs")
    for row in rows:
        path = root / row["path"]
        info = path.lstat()
        mode = "100755" if info.st_mode & 0o111 else "100644"
        require(mode == row["mode"], "source mode differs")
        read_regular(path, LIMITS["source_file_bytes"], deadline,
                     {k: row[k] for k in ("bytes", "sha256", "git_blob")})
    return {"file_count": len(rows), "total_bytes": source_map["total_bytes"], "all_files_equal": True}

def runtime_pin(deadline):
    executable = Path(sys.executable).resolve(strict=True)
    raw = read_regular(executable, LIMITS["python_file_bytes"], deadline)
    return {"path": str(executable), "version": sys.version, "version_info": list(sys.version_info), **pin(raw)}

def timed(observations, label, function):
    wall, cpu = _clock.monotonic_ns(), _clock.process_time_ns()
    try:
        return function()
    finally:
        observations[label] = {"wall_ns": _clock.monotonic_ns() - wall,
                               "cpu_ns": _clock.process_time_ns() - cpu}

def custody_platform():
    require(sys.platform.startswith("linux") and os.name == "posix", "Linux/POSIX custody required")
    require(signal.getsignal(signal.SIGCHLD) == signal.SIG_DFL, "default SIGCHLD required")
    require(all(callable(getattr(os, n, None)) for n in ("waitid", "getpgid", "getsid", "killpg")),
            "custody operations missing")
    require(all(type(getattr(os, n, None)) is int and getattr(os, n) > 0
                for n in ("WEXITED", "WNOHANG", "WNOWAIT", "P_PID")), "non-reaping wait flags missing")

def child_limits():
    resource.setrlimit(resource.RLIMIT_FSIZE, (LIMITS["stream_bytes"], LIMITS["stream_bytes"]))
    resource.setrlimit(resource.RLIMIT_AS, (LIMITS["address_space_bytes"], LIMITS["address_space_bytes"]))

def child(args):
    deadline = _clock.monotonic() + LIMITS["child_seconds"]
    output = Path(args.output).resolve(strict=True)
    observations = {"script_bootstrap": {"wall_ns": _clock.monotonic_ns() - _ENTRY_WALL,
                                          "cpu_ns": _clock.process_time_ns() - _ENTRY_CPU}}
    status = {"schema": SCHEMA, "phase": "child", "variant": args.child,
              "Native_execution": False, "performance_qualification": False}
    audit_counts = {key: 0 for key in ("subprocess.Popen", "os.system", "os.exec", "os.fork",
                    "os.forkpty", "os.posix_spawn", "pty.spawn", "ctypes.dlopen",
                    "ctypes.dlsym", "ctypes.dlsym/handle", "mmap.__new__")}
    bootstrap = {"active": False, "interpreter_handle_count": 0}
    def audit(event, values):
        if (event == "ctypes.dlopen" and values == (None,) and bootstrap["active"]
                and bootstrap["interpreter_handle_count"] == 0):
            bootstrap["interpreter_handle_count"] += 1
            return
        if event in audit_counts:
            audit_counts[event] += 1
            raise RuntimeError("Source-only cost observer refused " + event)
    sys.addaudithook(audit)
    try:
        plan = load_plan(Path(args.plan), args.plan_sha256, deadline)
        source = Path(args.source).resolve(strict=True)
        map_raw, source_map = load_map(Path(args.source_map), plan[args.child]["map"], deadline)
        rows = {r["path"]: r for r in source_map["files"]}
        require(rows[PROGRAM_TOOLS]["git_blob"] == {"before": BEFORE_BLOB, "after": AFTER_BLOB}[args.child],
                "bounded JSON implementation is not the reviewed version")
        status["source_before"] = timed(observations, "source_before_check",
                                        lambda: snapshot(source, source_map, deadline))
        save(output / "source-before.json", map_raw, deadline)
        status["runtime_before"] = timed(observations, "runtime_before_check", lambda: runtime_pin(deadline))
        require(status["runtime_before"]["sha256"] == args.runtime_sha256, "Python identity changed before child")
        def import_product():
            # The single ordinary interpreter handle is explicit and timed in
            # both fresh children. Named libraries and all later loads refuse.
            bootstrap["active"] = True
            import ctypes
            bootstrap["active"] = False
            require(bootstrap["interpreter_handle_count"] == 1, "unexpected ctypes bootstrap")
            sys.path.insert(0, str(source))
            value = importlib.import_module("hepta.hia_program_tools")
            require(Path(value.__file__).resolve(strict=True) == source / PROGRAM_TOOLS,
                    "program_tools import resolved outside the fixed source")
            return value
        module = timed(observations, "product_and_ctypes_import", import_product)
        raw = timed(observations, "input_read_and_pin",
                    lambda: read_regular(Path(args.input), LIMITS["input_bytes"], deadline, EXPECTED))
        value = timed(observations, "JSON_decode", lambda: json.loads(raw))
        deadline_check(deadline)
        # This is the only call to bounded_json_wire in this fresh process.
        encoded = timed(observations, "first_bounded_json_wire",
                        lambda: module.bounded_json_wire(value, LIMITS["output_bytes"],
                                                        ensure_ascii=True, sort_keys=True,
                                                        float_renderer=None))
        deadline_check(deadline)
        def compare_and_save():
            require(type(encoded) is bytes and encoded == raw, "complete original expected bytes differ")
            require(pin(encoded) == EXPECTED, "encoded output pin differs")
            return save(output / "encoded.json", encoded, deadline)
        status["encoded"] = timed(observations, "full_compare_hash_and_save", compare_and_save)
        status["input_after"] = timed(observations, "input_after_check",
            lambda: pin(read_regular(Path(args.input), LIMITS["input_bytes"], deadline, EXPECTED)))
        status["source_after"] = timed(observations, "source_after_check",
                                       lambda: snapshot(source, source_map, deadline))
        save(output / "source-after.json", map_raw, deadline)
        status["runtime_after"] = timed(observations, "runtime_after_check", lambda: runtime_pin(deadline))
        require(status["runtime_before"] == status["runtime_after"], "Python identity changed")
        require(status["source_before"] == status["source_after"], "source bytes changed")
        require(not any(audit_counts.values()), "forbidden event observed")
        status.update(status="SOURCE_BYTES_EQUAL", input=EXPECTED, source_map=pin(map_raw),
                      first_call_count=1, observations=observations,
                      bootstrap=bootstrap, audit_counts=audit_counts,
                      child_until_report_wall_ns=_clock.monotonic_ns() - _ENTRY_WALL,
                      child_until_report_cpu_ns=_clock.process_time_ns() - _ENTRY_CPU)
        save_start, save_cpu = _clock.monotonic_ns(), _clock.process_time_ns()
        result_pin = save_json(output / "result.json", status, deadline)
        terminal = {"schema": SCHEMA, "phase": "child-terminal", "variant": args.child,
                    "result": result_pin, "report_save_wall_ns": _clock.monotonic_ns() - save_start,
                    "report_save_cpu_ns": _clock.process_time_ns() - save_cpu,
                    "status": "SOURCE_BYTES_EQUAL", "Native_execution": False}
        terminal_pin = save_json(output / "terminal.json", terminal, deadline)
        print(json.dumps({"terminal": terminal_pin, "variant": args.child}, sort_keys=True), flush=True)
        deadline_check(deadline)
        return 0
    except BaseException as exc:
        failure = {**status, "status": "FAILURE", "observations": observations,
                   "audit_counts": audit_counts, "bootstrap": bootstrap,
                   "error": {"type": type(exc).__name__, "message": str(exc)}}
        # No deadline renewal. If exhausted, preserve raw stderr and the parent
        # terminal instead of granting a late-success or evidence-write reserve.
        try:
            save_json(output / "failure.json", failure, deadline)
        except BaseException:
            pass
        raise

def run_child(command, cwd, output, deadline):
    custody_platform()
    process, returncode, error, observed = None, None, None, None
    cleanup = {"signal_before_reap": False, "leader_reaped": False, "ECHILD": False}
    started = _clock.monotonic_ns()
    cpu_start = resource.getrusage(resource.RUSAGE_CHILDREN)
    child_deadline = min(_clock.monotonic() + LIMITS["child_seconds"], deadline - LIMITS["post_seconds"])
    require(child_deadline > _clock.monotonic(), "no complete Source child window remains")
    try:
        with (output / "stdout").open("xb") as stdout, (output / "stderr").open("xb") as stderr:
            process = subprocess.Popen(command, cwd=cwd, env=ENV, stdin=subprocess.DEVNULL,
                                       stdout=stdout, stderr=stderr, start_new_session=True,
                                       preexec_fn=child_limits)
            while True:
                current = os.waitid(os.P_PID, process.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                if current is not None:
                    observed = {"si_code": current.si_code, "si_status": current.si_status}
                    deadline_check(child_deadline)
                    break
                deadline_check(child_deadline)
                _clock.sleep(0.005)
    except BaseException as exc:
        error = {"type": type(exc).__name__, "message": str(exc)}
    finally:
        if process is not None:
            try:
                # waitid retained the leader. Its present PGID and SID must
                # still match before the only real signal; reap comes last.
                require(os.getpgid(process.pid) == process.pid and os.getsid(process.pid) == process.pid,
                        "retained process identity changed before cleanup")
                os.killpg(process.pid, signal.SIGKILL)
                cleanup["signal_before_reap"] = True
                returncode = process.wait(timeout=LIMITS["cleanup_seconds"])
                cleanup["leader_reaped"] = True
                try:
                    os.waitpid(-1, os.WNOHANG)
                except ChildProcessError:
                    cleanup["ECHILD"] = True
            except BaseException as exc:
                cleanup["error"] = {"type": type(exc).__name__, "message": str(exc)}
                error = error or cleanup["error"]
    cpu_end = resource.getrusage(resource.RUSAGE_CHILDREN)
    record = {"argv": command, "cwd": str(cwd), "env": ENV,
              "returncode": returncode, "error": error, "waitid": observed, "cleanup": cleanup,
              "outer_lifetime_wall_ns": _clock.monotonic_ns() - started,
              "all_child_user_cpu_seconds": cpu_end.ru_utime - cpu_start.ru_utime,
              "all_child_system_cpu_seconds": cpu_end.ru_stime - cpu_start.ru_stime,
              "Native_execution": False}
    for name in ("stdout", "stderr"):
        record[name] = pin(read_regular(output / name, LIMITS["stream_bytes"], deadline))
    save_json(output / "outer.json", record, deadline)
    require(error is None and returncode == 0 and all(cleanup.get(k) is True for k in
            ("signal_before_reap", "leader_reaped", "ECHILD")), "Source child or cleanup failed")
    require(not (output / "failure.json").exists(), "child retained a failure")
    return record

def parent(args):
    started = _clock.monotonic_ns()
    deadline = _clock.monotonic() + LIMITS["whole_seconds"]
    plan = load_plan(Path(args.plan), args.plan_sha256, deadline)
    custody_platform()
    roots = {"before": Path(args.before_source).resolve(strict=True),
             "after": Path(args.after_source).resolve(strict=True)}
    map_paths = {"before": Path(args.before_map).resolve(strict=True),
                 "after": Path(args.after_map).resolve(strict=True)}
    archive_path = Path(args.archive).resolve(strict=True)
    output = Path(args.output).resolve()
    require(roots["before"] != roots["after"], "independent source directories required")
    require(not output.exists() and all(not output.is_relative_to(p) for p in roots.values()),
            "new output directory outside both source trees required")
    output.mkdir(mode=0o700)
    state = {"schema": SCHEMA, "status": "PENDING", "plan": pin(read_regular(Path(args.plan), 32768, deadline)),
             "method": pin(read_regular(Path(__file__).resolve(), 65536, deadline)),
             "Native_execution": False, "performance_qualification": False, "variants": {}}
    preparation = {}
    try:
        maps = {}
        for variant in ("before", "after"):
            raw, value = load_map(map_paths[variant], plan[variant]["map"], deadline)
            maps[variant] = (raw, value)
            expected_blob = {"before": BEFORE_BLOB, "after": AFTER_BLOB}[variant]
            require(next(r for r in value["files"] if r["path"] == PROGRAM_TOOLS)["git_blob"] == expected_blob,
                    "source map does not bind reviewed program_tools")
            timed(preparation, variant + "_source_before", lambda v=variant: snapshot(roots[v], maps[v][1], deadline))
            save(output / (variant + "-map.json"), raw, deadline)
        require([r["path"] for r in maps["before"][1]["files"]]
                == [r["path"] for r in maps["after"][1]["files"]], "source path sets differ")
        state["runtime_before"] = timed(preparation, "runtime_before", lambda: runtime_pin(deadline))
        def prepare_input():
            archive = read_regular(archive_path, LIMITS["archive_bytes"], deadline, ARCHIVE)
            state["archive_before"] = pin(archive)
            with zipfile.ZipFile(io.BytesIO(archive)) as zipped:
                entries = zipped.infolist()
                require(len(entries) == 2187 and len({r.filename for r in entries}) == 2187,
                        "fixed original archive membership differs")
                entry = zipped.getinfo(MEMBER)
                require(entry.file_size == EXPECTED["bytes"] and entry.CRC == 0x46fef7a9,
                        "original workspace directory pin differs")
                # Decode only this original JSON member. No ELF/image is read
                # as a member, loaded, run or rewritten by this method.
                raw = zipped.read(entry)
            require(pin(raw) == EXPECTED, "original workspace bytes differ")
            save(output / "workspace-original.json", raw, deadline)
            return EXPECTED
        state["input"] = timed(preparation, "original_archive_and_input_prepare", prepare_input)
        state["preparation_observations"] = preparation
        save_json(output / "prepared.json", state, deadline)
        for variant in ("before", "after"):
            folder = output / variant
            folder.mkdir(mode=0o700)
            command = [state["runtime_before"]["path"], "-I", "-B", str(Path(__file__).resolve()),
                       "--child", variant, "--plan", str(Path(args.plan).resolve()),
                       "--plan-sha256", args.plan_sha256, "--source", str(roots[variant]),
                       "--source-map", str(map_paths[variant]), "--input", str(output / "workspace-original.json"),
                       "--runtime-sha256", state["runtime_before"]["sha256"], "--output", str(folder)]
            save_json(folder / "request.json", {"argv": command, "cwd": str(roots[variant]),
                                                "env": ENV, "limits": LIMITS}, deadline)
            outer = run_child(command, roots[variant], folder, deadline)
            terminal_raw = read_regular(folder / "terminal.json", 65536, deadline)
            terminal = json.loads(terminal_raw)
            require(terminal.get("schema") == SCHEMA and terminal.get("variant") == variant
                    and terminal.get("status") == "SOURCE_BYTES_EQUAL", "child terminal differs")
            marker = json.loads(read_regular(folder / "stdout", LIMITS["stream_bytes"], deadline))
            require(marker == {"terminal": pin(terminal_raw), "variant": variant}, "terminal marker mismatch")
            result_raw = read_regular(folder / "result.json", 131072, deadline, terminal["result"])
            result = json.loads(result_raw)
            require(result.get("schema") == SCHEMA and result.get("variant") == variant
                    and result.get("status") == "SOURCE_BYTES_EQUAL" and result.get("input") == EXPECTED
                    and result.get("encoded") == EXPECTED and result.get("source_map") == pin(maps[variant][0])
                    and type(result.get("first_call_count")) is int and result["first_call_count"] == 1
                    and result.get("runtime_before") == state["runtime_before"]
                    and result.get("runtime_after") == state["runtime_before"]
                    and result.get("Native_execution") is False, "complete child result binding differs")
            for name in ("source-before.json", "source-after.json"):
                require(read_regular(folder / name, 2097152, deadline) == maps[variant][0],
                        "child source snapshot differs")
            encoded = read_regular(folder / "encoded.json", LIMITS["output_bytes"], deadline, EXPECTED)
            original = read_regular(output / "workspace-original.json", LIMITS["input_bytes"], deadline, EXPECTED)
            require(encoded == original, "parent full original-output comparison differs")
            state["variants"][variant] = {"result": pin(result_raw), "terminal": pin(terminal_raw),
                                           "outer": outer, "complete_expected_bytes_equal": True,
                                           "observations": result["observations"]}
            save_json(output / (variant + "-accepted.json"), state["variants"][variant], deadline)
        post_started = _clock.monotonic()
        post_deadline = min(deadline, post_started + LIMITS["post_seconds"])
        for variant in ("before", "after"):
            timed(preparation, variant + "_source_after", lambda v=variant:
                  snapshot(roots[v], maps[v][1], post_deadline))
            read_regular(map_paths[variant], 2097152, post_deadline, plan[variant]["map"])
        state["runtime_after"] = runtime_pin(post_deadline)
        require(state["runtime_before"] == state["runtime_after"], "parent Python identity changed")
        state["archive_after"] = pin(read_regular(archive_path, LIMITS["archive_bytes"], post_deadline, ARCHIVE))
        require(state["archive_after"] == state["archive_before"], "original archive identity changed")
        read_regular(Path(args.plan), 32768, post_deadline, {"sha256": args.plan_sha256})
        read_regular(Path(__file__).resolve(), 65536, post_deadline, plan["method"])
        state.update(status="ONE_PAIR_SOURCE_BYTES_EQUAL",
                     post_seconds=_clock.monotonic() - post_started,
                     all_parent_until_report_wall_ns=_clock.monotonic_ns() - started,
                     all_parent_until_report_cpu_ns=_clock.process_time_ns() - _ENTRY_CPU,
                     interpretation="one ordered Python Source observation; no general speedup, native or 2s qualification")
        result_pin = save_json(output / "result.json", state, post_deadline)
        print(json.dumps({"status": state["status"], "result": result_pin}, sort_keys=True), flush=True)
        deadline_check(post_deadline)
        return 0
    except BaseException as exc:
        state.update(status="FAILURE", error={"type": type(exc).__name__, "message": str(exc)})
        try:
            save_json(output / "failure.json", state, deadline)
        except BaseException:
            pass
        raise

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--plan", required=True)
    parser.add_argument("--plan-sha256", required=True)
    parser.add_argument("--output", required=True)
    parser.add_argument("--child", choices=("before", "after"))
    parser.add_argument("--source")
    parser.add_argument("--source-map")
    parser.add_argument("--input")
    parser.add_argument("--runtime-sha256")
    parser.add_argument("--before-source")
    parser.add_argument("--after-source")
    parser.add_argument("--before-map")
    parser.add_argument("--after-map")
    parser.add_argument("--archive")
    args = parser.parse_args()
    if args.child:
        require(all((args.source, args.source_map, args.input, args.runtime_sha256)), "child paths absent")
        return child(args)
    require(all((args.before_source, args.after_source, args.before_map, args.after_map, args.archive)),
            "parent inputs absent")
    return parent(args)

if __name__ == "__main__":
    raise SystemExit(main())
