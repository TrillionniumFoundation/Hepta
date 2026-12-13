"""Fixed-file environment provisioning for the isolated Host048 controller.

This is not a producer or a weaker file-custody class.  The ordinary caller
records the fixed executable before invoking this helper through sudo -n.
Only this exact executable may receive a UID/mode change; no contents, links,
directories, libraries, mounts, or source files are changed.
"""
from __future__ import annotations
import hashlib
import json
import os
import signal
import stat
import sys
import time
import traceback

TARGET = "/opt/hostedtoolcache/Python/3.14.10/x64/bin/python3.14"
BOOTSTRAP = "/usr/bin/python3.14"
SUDO = "/usr/bin/sudo"
MAX_BYTES = 32 << 20
ALLOWED_MUTATION_MODES = (0o755, 0o757, 0o775, 0o777)


def require(ok, message):
    if not ok:
        raise ValueError("E_HOST048_PYTHON_PROVISION: " + message)


def check(deadline):
    require(type(deadline) is int and time.monotonic_ns() < deadline,
            "original metadata deadline exhausted")


def identity(value):
    return [value.st_dev, value.st_ino, value.st_mode, value.st_uid,
            value.st_gid, value.st_nlink, value.st_size,
            value.st_mtime_ns, value.st_ctime_ns]


def wire(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"),
                       ensure_ascii=False, allow_nan=False) + "\n").encode()


def directory_key(value):
    return [value.st_dev, value.st_ino, value.st_mode, value.st_uid, value.st_gid]


def anchored_open(path, trace):
    require(path in (TARGET, BOOTSTRAP, SUDO), "fixed executable allowlist")
    parts = path.split("/")[1:]
    flags = os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW
    parents, fd = [], None
    try:
        root = os.open("/", flags | os.O_DIRECTORY)
        parents.append(("/", root, None, ""))
        for part in parts[:-1]:
            prior_path, prior_fd, _, _ = parents[-1]
            opened = os.open(part, flags | os.O_DIRECTORY, dir_fd=prior_fd)
            current_path = prior_path.rstrip("/") + "/" + part
            parents.append((current_path, opened, prior_fd, part))
        parent = parents[-1][1]
        before = os.stat(parts[-1], dir_fd=parent, follow_symlinks=False)
        trace["path"] = path
        trace["file_lstat"] = identity(before)
        trace["directories"] = [{"path": name, "stat": identity(os.fstat(pfd))}
                                for name, pfd, _, _ in parents]
        require(stat.S_ISREG(before.st_mode) and 0 < before.st_size <= MAX_BYTES,
                "bounded regular fixed executable")
        fd = os.open(parts[-1], flags, dir_fd=parent)
        require(identity(os.fstat(fd)) == identity(before), "file changed during open")
        check_anchor(path, fd, parents)
        return fd, parents
    except BaseException:
        if fd is not None:
            os.close(fd)
        for _, opened, _, _ in reversed(parents):
            os.close(opened)
        raise


def check_anchor(path, fd, parents):
    for name, opened, prior, leaf in parents:
        actual = os.fstat(opened)
        named = os.lstat("/") if prior is None else os.stat(
            leaf, dir_fd=prior, follow_symlinks=False)
        require(stat.S_ISDIR(actual.st_mode)
                and directory_key(actual) == directory_key(named),
                "anchored directory changed")
    current = os.stat(path.split("/")[-1], dir_fd=parents[-1][1],
                      follow_symlinks=False)
    require(identity(current) == identity(os.fstat(fd)), "named fixed file changed")
    # Independently join the current absolute name to the held descriptors.
    for name, opened, _, _ in parents:
        require(directory_key(os.lstat(name)) == directory_key(os.fstat(opened)),
                "absolute directory binding changed")
    require(identity(os.lstat(path)) == identity(current), "absolute file binding changed")


def read_open(path, fd, parents, deadline):
    check(deadline)
    before = os.fstat(fd)
    require(stat.S_ISREG(before.st_mode) and 0 < before.st_size <= MAX_BYTES,
            "bounded regular open executable")
    check_anchor(path, fd, parents)
    os.lseek(fd, 0, os.SEEK_SET)
    chunks, count = [], 0
    while True:
        check(deadline)
        part = os.read(fd, min(65536, MAX_BYTES + 1 - count))
        if not part:
            break
        chunks.append(part)
        count += len(part)
        require(count <= MAX_BYTES, "executable grew beyond capture limit")
    raw = b"".join(chunks)
    require(len(raw) == before.st_size
            and identity(os.fstat(fd)) == identity(before), "file changed during byte capture")
    check_anchor(path, fd, parents)
    return raw, {"path": path, "bytes": len(raw),
                 "sha256": hashlib.sha256(raw).hexdigest(), "stat": identity(before)}


def close_anchor(fd, parents):
    try:
        os.close(fd)
    finally:
        for _, opened, _, _ in reversed(parents):
            os.close(opened)


def capture(path, deadline, trace):
    """Observation only: this deliberately does not assert a trusted UID/mode."""
    fd, parents = anchored_open(path, trace)
    try:
        return read_open(path, fd, parents, deadline)
    finally:
        close_anchor(fd, parents)


def root_tool(path, expected, deadline, trace):
    raw, observed = capture(path, deadline, trace)
    require(observed == expected and observed["stat"][3] == 0
            and not observed["stat"][2] & 0o022
            and observed["stat"][2] & 0o111, "observed root bootstrap tool differs")
    return observed


def interrupted(signum, _frame):
    raise TimeoutError("provision command interrupted by signal " + str(signum))


def main():
    result = {"schema": "hepta.audit.host048-python-root-provision.v1", "status": "FAIL",
              "mutation_attempted": False, "content_write_operations": 0,
              "whole_descendant_cleanup_proved": False}
    fd, parents, failure = None, [], None
    deadline = None
    try:
        require(len(sys.argv) == 2 and len(sys.argv[1]) <= 16384, "one bounded frozen request")
        request = json.loads(sys.argv[1])
        require(type(request) is dict and set(request) == {
            "schema", "target", "caller_uid", "deadline_ns", "before", "bootstrap", "sudo"},
            "exact request fields")
        require(request["schema"] == "hepta.audit.host048-python-root-request.v1"
                and request["target"] == TARGET, "fixed target request")
        deadline = request["deadline_ns"]
        check(deadline)
        require(deadline <= time.monotonic_ns() + 90_000_000_000, "no enlarged deadline")
        caller_uid = request["caller_uid"]
        require(type(caller_uid) is int and caller_uid > 0
                and os.getuid() == 0 and os.geteuid() == 0
                and os.environ.get("SUDO_UID") == str(caller_uid),
                "actual noninteractive sudo root capability for this caller required")
        require(not any(key in os.environ for key in
                        ("GH_READ_TOKEN", "GITHUB_TOKEN", "ACTIONS_RUNTIME_TOKEN")),
                "no GitHub credential environment in provisioning")
        require(os.path.realpath(sys.executable) == BOOTSTRAP
                and sys.flags.isolated == 1 and sys.flags.no_site == 1,
                "fixed isolated preinstalled root bootstrap")
        result.update(actual_uid=os.getuid(), actual_euid=os.geteuid(),
                      sudo_uid=int(os.environ["SUDO_UID"]), bootstrap_executable=sys.executable,
                      bootstrap_version=list(sys.version_info[:3]),
                      original_deadline_ns=deadline)
        for name in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
            signal.signal(name, interrupted)
        result["bootstrap_trace"], result["sudo_trace"] = {}, {}
        root_tool(BOOTSTRAP, request["bootstrap"], deadline, result["bootstrap_trace"])
        root_tool(SUDO, request["sudo"], deadline, result["sudo_trace"])
        result["target_trace"] = {}
        fd, parents = anchored_open(TARGET, result["target_trace"])
        actual = os.fstat(fd)
        result["opened_stat"] = identity(actual)
        require(actual.st_uid in (0, caller_uid) and actual.st_nlink == 1
                and stat.S_IMODE(actual.st_mode) in ALLOWED_MUTATION_MODES,
                "only the current runner or root single-link executable may be narrowed")
        before_raw, before = read_open(TARGET, fd, parents, deadline)
        result["before"] = before
        require(before == request["before"], "actual fixed file differs from saved before evidence")
        require(actual.st_uid != 0 or actual.st_mode & 0o022,
                "already compliant executable must not enter mutation helper")
        result["operations"] = []
        check(deadline)
        if actual.st_uid != 0:
            result["mutation_attempted"] = True
            result["operations"].append({"operation": "fchown", "uid": 0, "gid": -1,
                                         "state": "STARTED"})
            os.fchown(fd, 0, -1)
            result["operations"][-1]["state"] = "RETURNED"
        check(deadline)
        if actual.st_mode & 0o022:
            result["mutation_attempted"] = True
            result["operations"].append({"operation": "fchmod", "mode": stat.S_IMODE(actual.st_mode) & ~0o022,
                                         "state": "STARTED"})
            os.fchmod(fd, stat.S_IMODE(actual.st_mode) & ~0o022)
            result["operations"][-1]["state"] = "RETURNED"
        os.fsync(fd)
        after_raw, after = read_open(TARGET, fd, parents, deadline)
        result["after"] = after
        expected = list(before["stat"])
        expected[2] &= ~0o022
        expected[3] = 0
        require(after_raw == before_raw and after["sha256"] == before["sha256"]
                and after["bytes"] == before["bytes"], "executable contents changed")
        require(after["stat"][:8] == expected[:8]
                and after["stat"][8] >= before["stat"][8],
                "only UID, removal of write bits, and ctime may change")
        require(stat.S_IMODE(after["stat"][2]) == 0o755, "narrowed executable must remain 0755")
        check(deadline)
        result["status"] = "PROVISIONED"
    except BaseException as error:
        failure = error
        result["error"] = {"type": type(error).__name__, "message": str(error),
                           "traceback": traceback.format_exc()}
    finally:
        if fd is not None:
            try:
                result["final_fd_stat"] = identity(os.fstat(fd))
                check_anchor(TARGET, fd, parents)
                result["final_path_matches_fd"] = True
            except BaseException as error:
                result["status"] = "FAIL"
                result["final_observation_error"] = {"type": type(error).__name__, "message": str(error)}
            finally:
                try:
                    close_anchor(fd, parents)
                except BaseException as error:
                    result["status"] = "FAIL"
                    result["close_error"] = {"type": type(error).__name__, "message": str(error)}
        # Raw cumulative output survives even a failure or partially applied metadata change.
        sys.stdout.buffer.write(wire(result))
        sys.stdout.buffer.flush()
    if deadline is not None:
        check(deadline)
    return 0 if result["status"] == "PROVISIONED" and failure is None else 1


if __name__ == "__main__":
    raise SystemExit(main())
