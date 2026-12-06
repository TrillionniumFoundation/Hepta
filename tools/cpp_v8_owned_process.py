import ctypes,hashlib,json,os,signal,stat,subprocess,sys,time
from pathlib import Path
TERM_SECONDS=5
KILL_SECONDS=5
MAX_LOG_BYTES=64*1024*1024
OWNER_SOURCE_SHA256='40b3fa0d922920d04a88bea1ae736252daf04d8bf66fe17a8a68512e141fe089'
OWNER_FUNCTION_SHA256={'write_json': '5d83c644f74fc0ea63fc28c992733005416ec08eb0ca31a848edfdd380cf8f8c', 'file_identity': 'ad3c203abeaab8a79784c020cd6445548370c668742c4dfaf3632a220c81ea12', 'proc_identity': '11340d4ec0d9a495321dbd7b4d44450d0b7fc9b9a28993bed0f50bb11c20a9e1', 'direct_children': '362d4fb2735913cd3c45230d8d53423922ae2a491221ecc06edbcc9cff93cc39', 'enable_subreaper': '5fb903393d3344359981c17c632774b89855d5d4e154cc081587856b1d7d7bc5', 'signal_direct_child': '9c9f92e54684d99198a94c7d06bbcbda17479f734aacd2ca162f5e369ba03d61', 'reap_adopted': '656b335a79ed05f73d7ff6ccfff5e4593ef0301af4ab22b29d3a567f859939b0', 'no_children': '48db59107195c502d32eea1d01b0d0ca375621b48d9770c3146ed81f9ea90c03', 'run_owned': '8079cc9b1af649ba5cacf96ba265af4787644f0af45920687e1e61b33000a50f'}
ENVIRONMENT_POLICY_SHA256='092a1189a5e8bffed2f07c02ef49dc1bbb37a108563b19660d8088b2cb5edfef'
SOURCE_CONTROLS_SHA256='e99630b985841bac3b4545cbff73987ee17b8643d202d0e2048ee7cf2ea6cbd6'
_ALLOWED_AMBIENT_POLICY = frozenset((
    "RUST_BACKTRACE", "RUST_LOG", "CARGO_TERM_COLOR", "PYTHONDONTWRITEBYTECODE",
    "PYTHONUNBUFFERED", "PYTHON_VERSION",
))

_BLOCKED_AMBIENT_EXACT = frozenset((
    "CC", "CXX", "LD", "AR", "RANLIB", "STRIP", "OBJCOPY", "OBJDUMP",
    "BASH_ENV", "ENV", "SHELLOPTS", "BASHOPTS", "CDPATH", "MAKEFLAGS",
    "CMAKE_PREFIX_PATH", "PKG_CONFIG_PATH", "PKG_CONFIG_LIBDIR",
    "LIBRARY_PATH", "CPATH", "C_INCLUDE_PATH", "CPLUS_INCLUDE_PATH",
    "NODE_OPTIONS",
))

_BLOCKED_AMBIENT_PREFIXES = (
    "GIT_", "RUST", "CARGO_", "LD_", "DYLD_", "PYTHON",
    "PKG_CONFIG_", "CMAKE_", "OPENSSL_", "LIBCLANG_", "BINDGEN_", "CC_", "CXX_",
    "BASH_FUNC_",
)

_PRIVATE_ENV_KEEP = frozenset((
    "HOME", "USER", "LOGNAME", "LANG", "LC_ALL", "LC_CTYPE", "TZ", "TERM",
    "COLORTERM", "SHELL", "HTTP_PROXY", "HTTPS_PROXY", "ALL_PROXY", "NO_PROXY",
    "http_proxy", "https_proxy", "all_proxy", "no_proxy", "SSL_CERT_FILE",
    "SSL_CERT_DIR", "CURL_CA_BUNDLE", "REQUESTS_CA_BUNDLE",
    "RUST_BACKTRACE", "RUST_LOG", "CARGO_TERM_COLOR", "PYTHONUNBUFFERED", "PYTHON_VERSION",
))

def admit_private_environment(original):
    blocked = sorted(name for name in original
                     if name not in _ALLOWED_AMBIENT_POLICY
                     and (name in _BLOCKED_AMBIENT_EXACT
                          or name.startswith(_BLOCKED_AMBIENT_PREFIXES)))
    if blocked:
        raise RuntimeError("unreviewed inherited execution environment keys: " + ", ".join(blocked))
    selected = {name: value for name, value in original.items() if name in _PRIVATE_ENV_KEEP}
    receipt = {
        "inherited_execution_hooks_rejected": True,
        "retained_inherited_keys": sorted(selected),
        "omitted_inherited_keys": sorted(set(original) - set(selected)),
        "inherited_values_recorded": False,
        "source_guard_uses_unchanged_original_environment": True,
        "parent_environment_modified": False,
    }
    return selected, receipt

def write_json(path, value):
    raw = json.dumps(value, sort_keys=True, indent=2).encode() + b"\n"
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    directory = os.open(path.parent, os.O_RDONLY | os.O_DIRECTORY)
    try:
        os.fsync(directory)
    finally:
        os.close(directory)
    return {"path": str(path), "bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def file_identity(path):
    flags = os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
    fd = os.open(path, flags)
    try:
        before = os.fstat(fd)
        if not stat.S_ISREG(before.st_mode):
            raise RuntimeError("required regular file: " + str(path))
        digest = hashlib.sha256()
        total = 0
        while True:
            chunk = os.read(fd, 1024 * 1024)
            if not chunk:
                break
            total += len(chunk)
            digest.update(chunk)
        after = os.fstat(fd)
        fields = lambda item: (item.st_dev, item.st_ino, item.st_size, item.st_mtime_ns, item.st_ctime_ns, item.st_mode)
        if fields(before) != fields(after) or total != before.st_size:
            raise RuntimeError("file changed during observation: " + str(path))
        return {"path": str(path), "bytes": total, "sha256": digest.hexdigest(),
                "mode": stat.S_IMODE(before.st_mode), "device": before.st_dev,
                "inode": before.st_ino, "mtime_ns": before.st_mtime_ns}
    finally:
        os.close(fd)

def proc_identity(pid):
    try:
        raw = Path(f"/proc/{pid}/stat").read_text()
    except FileNotFoundError:
        return None
    end = raw.rfind(")")
    if end < 0:
        raise RuntimeError("malformed proc identity")
    fields = raw[end + 2:].split()
    return {"pid": pid, "ppid": int(fields[1]), "start_ticks": int(fields[19]), "state": fields[0]}

def direct_children():
    result = set()
    observed_tasks = 0
    for task in Path("/proc/self/task").iterdir():
        try:
            result.update(int(pid) for pid in (task / "children").read_text().split())
        except FileNotFoundError:
            # A thread can disappear while its directory is being enumerated.
            # A live thread without this interface is not an empty inventory.
            if task.exists():
                raise RuntimeError("required procfs task/children interface is unavailable")
        else:
            observed_tasks += 1
    if not observed_tasks:
        raise RuntimeError("no readable procfs task/children inventory")
    return sorted(result)

def enable_subreaper():
    if sys.platform != "linux" or not all(hasattr(os, name) for name in ("pidfd_open", "P_PIDFD", "WNOWAIT")):
        raise RuntimeError("Linux pidfd/waitid ownership is required")
    if not hasattr(signal, "pidfd_send_signal"):
        raise RuntimeError("pidfd_send_signal is required")
    self_identity = proc_identity(os.getpid())
    proc_self_pid = int(Path("/proc/self/stat").read_text().split(" ", 1)[0])
    if self_identity is None or proc_self_pid != os.getpid():
        raise RuntimeError("procfs does not identify the current process namespace")
    children = direct_children()
    if children or not no_children():
        raise RuntimeError("ownership admission requires no existing children")
    descriptor = os.pidfd_open(os.getpid(), 0)
    try:
        signal.pidfd_send_signal(descriptor, 0, None, 0)
    finally:
        os.close(descriptor)
    libc = ctypes.CDLL(None, use_errno=True)
    if libc.prctl(36, 1, 0, 0, 0) != 0:
        raise OSError(ctypes.get_errno(), "PR_SET_CHILD_SUBREAPER")
    observed = ctypes.c_int()
    if libc.prctl(37, ctypes.byref(observed), 0, 0, 0) != 0 or observed.value != 1:
        raise RuntimeError("subreaper admission did not read back")
    return {"pid": os.getpid(), "start_ticks": self_identity["start_ticks"],
            "proc_task_children_available": True, "pidfd_self_probe": True,
            "subreaper_readback": observed.value, "initial_observed_echild": True}

def signal_direct_child(pid, sig, events):
    first = proc_identity(pid)
    if first is None:
        return
    if first["ppid"] != os.getpid():
        raise RuntimeError("child custody changed before signal")
    try:
        fd = os.pidfd_open(pid, 0)
    except ProcessLookupError:
        return
    try:
        second = proc_identity(pid)
        if second is None:
            return
        if second["ppid"] != os.getpid() or second["start_ticks"] != first["start_ticks"]:
            raise RuntimeError("child identity changed before pidfd signal")
        try:
            signal.pidfd_send_signal(fd, sig, None, 0)
            events.append({"pid": pid, "start_ticks": second["start_ticks"], "signal": sig})
        except ProcessLookupError:
            pass
    finally:
        os.close(fd)

def reap_adopted(leader_pid, reaped):
    for pid in direct_children():
        if pid == leader_pid:
            continue
        try:
            observed, status = os.waitpid(pid, os.WNOHANG)
        except ChildProcessError:
            continue
        if observed:
            reaped.append({"pid": observed, "wait_status": status})

def no_children():
    try:
        os.waitid(os.P_ALL, 0, os.WEXITED | os.WNOHANG | os.WNOWAIT)
    except ChildProcessError:
        return True
    return False

def run_owned(label, argv, cwd, env, deadline, logs):
    if direct_children() or not no_children():
        raise RuntimeError("previous owned children remain; command not started")
    began = time.monotonic_ns()
    write_json(logs / (label + ".intent.json"), {
        "argv": argv, "cwd": str(cwd), "remaining_lane_seconds": max(0, deadline - time.monotonic()),
        "stdout_stderr_limit_bytes_each": MAX_LOG_BYTES, "term_seconds": TERM_SECONDS,
        "kill_seconds": KILL_SECONDS, "start_new_session": True,
    })
    stdout = logs / (label + ".stdout")
    stderr = logs / (label + ".stderr")
    child = None
    pidfd = None
    timed_out = False
    log_limit = False
    error = None
    signals = []
    reaped = []
    unexpected_children = False
    leader_wait_completed = False
    group_absent = False
    try:
        with stdout.open("xb") as out, stderr.open("xb") as err:
            try:
                if time.monotonic() >= deadline:
                    timed_out = True
                    raise TimeoutError("lane deadline reached before launch")
                child = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                         stdout=out, stderr=err, start_new_session=True)
                pidfd = os.pidfd_open(child.pid, 0)
                # WNOWAIT retains the leader until any group signal has been sent;
                # its process-group number cannot be reused during this interval.
                while True:
                    reap_adopted(child.pid, reaped)
                    observed = os.waitid(os.P_PIDFD, pidfd, os.WEXITED | os.WNOHANG | os.WNOWAIT)
                    if observed is not None:
                        timed_out = time.monotonic() >= deadline
                        break
                    if time.monotonic() >= deadline:
                        timed_out = True
                        break
                    if max(os.fstat(out.fileno()).st_size, os.fstat(err.fileno()).st_size) > MAX_LOG_BYTES:
                        log_limit = True
                        break
                    time.sleep(0.025)
                if timed_out or log_limit:
                    try:
                        os.killpg(child.pid, signal.SIGTERM)
                    except ProcessLookupError:
                        pass
                    term_end = time.monotonic() + TERM_SECONDS
                    while time.monotonic() < term_end:
                        for pid in direct_children():
                            if pid != child.pid:
                                signal_direct_child(pid, signal.SIGTERM, signals)
                        reap_adopted(child.pid, reaped)
                        if os.waitid(os.P_PIDFD, pidfd, os.WEXITED | os.WNOHANG | os.WNOWAIT) is not None:
                            break
                        time.sleep(0.025)
                    # The leader still has not been reaped, even if it has exited.
                    try:
                        os.killpg(child.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                child.wait(timeout=KILL_SECONDS)
                leader_wait_completed = True
            except BaseException as exc:
                error = {"type": type(exc).__name__, "message": str(exc)}
                if child is not None and not leader_wait_completed:
                    try:
                        os.killpg(child.pid, signal.SIGKILL)
                    except ProcessLookupError:
                        pass
                    try:
                        child.wait(timeout=KILL_SECONDS)
                        leader_wait_completed = True
                    except subprocess.TimeoutExpired:
                        pass
            finally:
                if child is not None:
                    # A completed leader is insufficient: adopted descendants
                    # include children that started another session. Signals go
                    # only through a freshly checked direct-child pidfd here.
                    reap_adopted(child.pid if not leader_wait_completed else None, reaped)
                    unexpected_children = any(
                        item is not None and item["state"] != "Z"
                        for item in (proc_identity(pid) for pid in direct_children()))
                    cleanup_end = time.monotonic() + KILL_SECONDS
                    while not no_children() and time.monotonic() < cleanup_end:
                        for pid in direct_children():
                            signal_direct_child(pid, signal.SIGKILL, signals)
                        reap_adopted(child.pid if not leader_wait_completed else None, reaped)
                        if not leader_wait_completed and child.poll() is not None:
                            leader_wait_completed = True
                        time.sleep(0.025)
                    try:
                        os.killpg(child.pid, 0)
                    except ProcessLookupError:
                        group_absent = True
                    except PermissionError:
                        group_absent = False
                for stream in (out, err):
                    stream.flush()
                    os.fsync(stream.fileno())
                log_limit = log_limit or max(os.fstat(out.fileno()).st_size,
                                             os.fstat(err.fileno()).st_size) > MAX_LOG_BYTES
    finally:
        if pidfd is not None:
            os.close(pidfd)
    echild = no_children()
    timed_out = timed_out or time.monotonic() >= deadline
    result = {"label": label, "argv": argv, "returncode": child.returncode if child else None,
              "wall_ns": time.monotonic_ns() - began, "timed_out": timed_out,
              "log_limit": log_limit, "error": error, "leader_wait_completed": leader_wait_completed,
              "unexpected_children_after_leader": unexpected_children, "signals": signals,
              "adopted_children_reaped": reaped, "observed_echild": echild,
              "original_process_group_absent": group_absent,
              "stdout": file_identity(stdout), "stderr": file_identity(stderr)}
    result["passed"] = bool(child is not None and child.returncode == 0 and not timed_out and
                            not log_limit and error is None and not unexpected_children and
                            leader_wait_completed and echild and group_absent)
    result["cleanup_complete"] = leader_wait_completed and echild and group_absent
    write_json(logs / (label + ".result.json"), result)
    print(json.dumps({"phase": "command_terminal", "label": label, "passed": result["passed"],
                      "returncode": result["returncode"], "observed_echild": echild}, sort_keys=True), flush=True)
    return result

