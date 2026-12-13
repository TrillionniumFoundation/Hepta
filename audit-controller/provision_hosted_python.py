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



def observe_sudo_alias(deadline, trace):
    """Observe only the fixed requested alias; never guess its canonical target."""
    check(deadline)
    requested = SUDO
    observed = os.lstat(requested)
    trace["requested"] = requested
    trace["requested_lstat"] = identity(observed)
    require(observed.st_uid == 0
            and (stat.S_ISREG(observed.st_mode) or stat.S_ISLNK(observed.st_mode)),
            "requested sudo must be a root-owned regular file or symlink")
    link = os.readlink(requested) if stat.S_ISLNK(observed.st_mode) else None
    trace["requested_link"] = link
    require(link is None or (type(link) is str and 0 < len(link) <= 4096),
            "bounded requested sudo link")
    resolved = os.path.realpath(requested, strict=True)
    trace["resolved"] = resolved
    require(type(resolved) is str and resolved.startswith("/")
            and len(resolved) <= 4096 and os.path.normpath(resolved) == resolved,
            "actual normalized canonical sudo path")
    trace["resolved_lstat"] = identity(os.lstat(resolved))
    directories, seen = [], set()
    for named in (requested, resolved):
        current = "/"
        names = [current]
        for part in named.split("/")[1:-1]:
            current = current.rstrip("/") + "/" + part
            names.append(current)
        for name in names:
            if name in seen:
                continue
            check(deadline)
            seen.add(name)
            value = os.lstat(name)
            trace.setdefault("directories", []).append({"path": name, "stat": identity(value)})
            require(stat.S_ISDIR(value.st_mode) and value.st_uid == 0
                    and not value.st_mode & 0o022
                    and os.path.realpath(name, strict=True) == name,
                    "canonical sudo and requested alias need stable root-owned nonwritable parents")
            directories.append({"path": name, "key": directory_key(value)})
    check(deadline)
    require(identity(os.lstat(requested)) == identity(observed)
            and (os.readlink(requested) if stat.S_ISLNK(observed.st_mode) else None) == link
            and os.path.realpath(requested, strict=True) == resolved,
            "requested sudo alias changed during observation")
    for item in directories:
        require(directory_key(os.lstat(item["path"])) == item["key"],
                "sudo parent directory changed during observation")
    return {"requested": requested, "requested_lstat": identity(observed),
            "requested_link": link, "resolved": resolved, "parents": directories}


def anchored_open(path, trace, *, sudo_path=None):
    require(path in (TARGET, BOOTSTRAP, SUDO)
            or (type(sudo_path) is str and path == sudo_path), "fixed executable allowlist")
    if sudo_path is not None:
        require(path == sudo_path and os.path.realpath(SUDO, strict=True) == path,
                "canonical executable must still resolve from the fixed sudo alias")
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
        if sudo_path is not None:
            require(all(os.fstat(pfd).st_uid == 0 and not os.fstat(pfd).st_mode & 0o022
                        for _, pfd, _, _ in parents), "canonical sudo parent custody")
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


def capture(path, deadline, trace, *, sudo_path=None):
    """Observation only: this deliberately does not assert a trusted UID/mode."""
    fd, parents = anchored_open(path, trace, sudo_path=sudo_path)
    try:
        return read_open(path, fd, parents, deadline)
    finally:
        close_anchor(fd, parents)


def root_tool(path, expected, deadline, trace, *, sudo_binding=None):
    sudo_path = None
    if sudo_binding is not None:
        trace["alias_before"] = {}
        actual = observe_sudo_alias(deadline, trace["alias_before"])
        require(actual == sudo_binding and path == actual["resolved"],
                "root child must independently observe the same fixed sudo alias")
        sudo_path = actual["resolved"]
    raw, observed = capture(path, deadline, trace, sudo_path=sudo_path)
    require(observed == expected and observed["stat"][3] == 0
            and not observed["stat"][2] & 0o022
            and observed["stat"][2] & 0o111, "observed root bootstrap tool differs")
    if sudo_binding is not None:
        trace["alias_after"] = {}
        require(observe_sudo_alias(deadline, trace["alias_after"]) == sudo_binding,
                "fixed sudo alias changed during root-tool capture")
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
            "schema", "target", "caller_uid", "deadline_ns", "before", "bootstrap", "sudo", "sudo_alias"},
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
        require(type(request["sudo_alias"]) is dict and type(request["sudo"]) is dict
                and request["sudo"].get("path") == request["sudo_alias"].get("resolved"),
                "observed sudo canonical identity is required")
        root_tool(request["sudo"]["path"], request["sudo"], deadline, result["sudo_trace"],
                  sudo_binding=request["sudo_alias"])
        result["sudo_alias_binding"] = request["sudo_alias"]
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
