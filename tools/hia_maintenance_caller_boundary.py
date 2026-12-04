"""Measure one original caller's real terminal observation.

This is a process-measurement primitive, not a study scheduler or a replacement
for the existing 180+3 cell owner. It does not authenticate descendants,
provider usage, plan qualification or complete study economics. Only the live
spawn/wait lifecycle can mint a TerminalCallerMeasurement. Serialized receipts
are evidence to reread through that capability, never a way to recreate it.

The fixed measured interval begins before this request's preparation and ends
at the actual waitpid observation of its original direct child. The child's
final serialization and exit precede that observation. This is an observation
endpoint, not an inferred kernel exit timestamp. Measurement work after it is
reported separately as an observed prefix with an explicitly unmeasured tail.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import re
import selectors
import signal
import stat
import subprocess
import sys
import time

SCHEMA = "hepta.hia.maintenance-caller-measurement.v1"
MAX_FILE = 64 << 20
MAX_STREAM = 16 << 20
MAX_OBSERVE_NS = 30_000_000_000
_REFERENCE = {"path", "bytes", "sha256", "mode"}
_RESERVED = {"REQUEST.json", "LAUNCH.json", "TERMINAL.json", "stdout.raw", "stderr.raw"}
_LIVE = object()
_TERMINAL = object()


class MeasurementUnsettled(ValueError):
    pass


def require(condition, message):
    if not condition:
        raise MeasurementUnsettled("E_HIA_CALLER_MEASUREMENT: " + message)


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def integer(value, name, minimum=0, maximum=(1 << 63) - 1):
    require(type(value) is int and minimum <= value <= maximum, "exact integer: " + name)
    return value


def digest(value, name):
    require(type(value) is str and re.fullmatch(r"[0-9a-f]{64}", value), "complete SHA256: " + name)
    return value


def stamp(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def read_regular(path, maximum=MAX_FILE):
    path = Path(path)
    require(path.is_absolute() and path.parent.resolve(strict=True) == path.parent,
            "physical absolute regular-file path required")
    descriptor = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        info = os.fstat(descriptor)
        require(stat.S_ISREG(info.st_mode) and info.st_nlink == 1
                and info.st_uid in {0, os.geteuid()} and not info.st_mode & 0o022
                and 0 <= info.st_size <= maximum, "complete bounded private or system regular file required")
        chunks, remaining = [], info.st_size
        while remaining:
            part = os.read(descriptor, min(remaining, 1 << 20))
            require(bool(part), "short original file")
            chunks.append(part)
            remaining -= len(part)
        require(not os.read(descriptor, 1) and stamp(info) == stamp(os.fstat(descriptor))
                == stamp(path.lstat()), "original file changed during complete read")
        return b"".join(chunks), stamp(info)
    finally:
        os.close(descriptor)


def reference(path):
    """Capture a complete input reference; this alone grants no authority."""
    raw, physical = read_regular(path)
    return {"path": str(Path(path)), **pin(raw), "mode": stat.S_IMODE(physical[2])}


def _create(path, raw):
    descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL
                         | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    with os.fdopen(descriptor, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
        return stamp(os.fstat(stream.fileno()))


def _create_captured(files, path, raw):
    """Bind authored receipt bytes to their original descriptor and readback."""
    physical = _create(path, raw)
    ref = files.capture(path, {"path": str(Path(path)), **pin(raw), "mode": 0o600})
    require(files.rows[str(Path(path))]["physical"] == physical,
            "authored receipt descriptor and final receipt path differ")
    return ref


def _proc_identity(pid):
    raw = Path("/proc/%d/stat" % pid).read_bytes()
    end = raw.rfind(b")")
    fields = raw[end + 2:].split()
    require(len(raw) <= 65536 and raw.startswith((str(pid) + " (").encode())
            and end >= 0 and len(fields) >= 20, "complete original process identity")
    return {"pid": pid, "ppid": int(fields[1]), "start_ticks": int(fields[19])}


def _clock():
    # Match producer.timing_environment's exact machine-id bytes, including
    # its optional newline. This projection grants no hardware attestation.
    machine, unused = read_regular(Path("/etc/machine-id"), 4096)
    require(re.fullmatch(rb"[0-9a-f]{32}\n?", machine), "complete machine identity")
    boot = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
    require(re.fullmatch(r"[0-9a-f-]{36}", boot), "complete original boot identity")
    host = {"machine_id_sha256": sha256(machine).hexdigest(), "nodename": os.uname().nodename}
    return {"kind": "linux-monotonic-ns", "host_sha256": sha256(encoded(host)).hexdigest(),
            "boot_sha256": sha256(boot.encode()).hexdigest()}


class _OriginalFiles:
    def __init__(self):
        self.rows = {}
        self.absent = set()

    def capture(self, path, expected=None):
        path = str(Path(path))
        raw, physical = read_regular(Path(path))
        ref = {"path": path, **pin(raw), "mode": stat.S_IMODE(physical[2])}
        if expected is not None:
            require(type(expected) is dict and set(expected) == _REFERENCE
                    and encoded(ref) == encoded(expected), "original complete reference differs")
        old = self.rows.get(path)
        require(old is None or (old["raw"] == raw and old["physical"] == physical),
                "same original path changed identity")
        self.rows[path] = {"reference": ref, "physical": physical, "raw": raw}
        return deepcopy(ref)

    def check(self):
        for path, row in self.rows.items():
            require(read_regular(Path(path)) == (row["raw"], row["physical"]),
                    "captured original bytes or physical identity changed")
        for path in self.absent:
            require(not os.path.lexists(path), "missing original output appeared after terminal capture")

    def bytes(self, ref):
        require(type(ref) is dict and set(ref) == _REFERENCE, "exact captured reference required")
        row = self.rows.get(ref["path"])
        require(row is not None and encoded(row["reference"]) == encoded(ref),
                "reference is outside the original measurement capture")
        return row["raw"]


class OriginalCaller:
    def __init__(self, token):
        require(token is _LIVE, "caller handles come only from an actual original launch")
        self._process = None
        self._terminal = None
        self._errors = []
        self._waitid = None
        self._waitpid = None
        self._streams = {}
        self._selector = selectors.DefaultSelector()
        self._files = _OriginalFiles()
        self._operations = []
        self._broken = False

    @property
    def request_sha256(self):
        return self._request_reference["sha256"]

    @property
    def snapshot(self):
        """An explicit non-authoritative observation, including pending state."""
        return {"schema": SCHEMA, "request_sha256": self.request_sha256,
                "plan_reference": deepcopy(self._request["plan_reference"]),
                "episode_id": self._request["episode_id"],
                "caller": deepcopy(getattr(self, "_identity", None)),
                "waitid": deepcopy(self._waitid), "waitpid": deepcopy(self._waitpid),
                "status": "TERMINAL_MEASURED" if self._terminal is not None else "UNSETTLED",
                "errors": list(self._errors),
                "streams": {name: {"captured_bytes": row["bytes"], "eof": row["eof"]}
                            for name, row in self._streams.items()},
                "automatic_retry": False, "serialized_snapshot_is_authority": False,
                "descendant_cleanup_authenticated": False, "whole_study_complete": False}

    def captured_stream_bytes(self, name):
        """Original observed pipe bytes, including an unsettled bounded prefix.

        These bytes never imply EOF, descendant cleanup or settled usage.
        """
        require(name in self._streams, "original captured stream name required")
        return b"".join(self._streams[name]["chunks"])

    def _error(self, message):
        if message not in self._errors:
            self._errors.append(message)

    def _observe_wait(self):
        if self._process is None or self._waitpid is not None:
            return
        try:
            info = os.waitid(os.P_PID, self._process.pid, os.WEXITED | os.WNOHANG | os.WNOWAIT)
            observed = time.monotonic_ns()
            if info is None:
                return
            require(info.si_pid == self._identity["pid"]
                    and _proc_identity(info.si_pid) == self._identity,
                    "terminal wait changed the original unreaped child identity")
            self._waitid = {"pid": info.si_pid, "si_code": info.si_code,
                            "si_status": info.si_status, "observed_ns": observed}
            pid, status = os.waitpid(info.si_pid, os.WNOHANG)
            reaped = time.monotonic_ns()
            require(pid == info.si_pid, "original terminal child was not reaped")
            code = os.waitstatus_to_exitcode(status)
            expected = info.si_status if info.si_code == os.CLD_EXITED else -info.si_status
            require(code == expected, "waitid and waitpid disagree about the same child")
            self._process.returncode = code
            self._waitpid = {"pid": pid, "status": status, "returncode": code, "observed_ns": reaped}
        except (OSError, ValueError) as error:
            self._error(type(error).__name__ + ": " + str(error)[:512])

    def _drain(self, seconds):
        for key, unused in self._selector.select(seconds):
            row = key.data
            remaining = MAX_STREAM - row["bytes"]
            if remaining < 0:
                self._selector.unregister(row["pipe"])
                self._error("raw stream exceeds the complete-capture bound; retained prefix is not EOF")
                continue
            try:
                raw = os.read(row["pipe"].fileno(), min(65536, remaining + 1))
            except BlockingIOError:
                continue
            if raw:
                row["file"].write(raw)
                row["hasher"].update(raw)
                row["chunks"].append(raw)
                row["bytes"] += len(raw)
                if row["bytes"] > self._request["max_stream_bytes"]:
                    self._error("raw stream exceeds the original requested measurement bound")
            else:
                self._selector.unregister(row["pipe"])
                row["pipe"].close()
                row["file"].flush()
                os.fsync(row["file"].fileno())
                row["closed_physical"] = stamp(os.fstat(row["file"].fileno()))
                row["file"].close()
                row["eof"] = True

    def _finish(self):
        require(self._waitid is not None and self._waitpid is not None
                and all(row["eof"] for row in self._streams.values()) and not self._errors,
                "real terminal wait and complete original streams are required")
        self._files.check()
        require(_clock() == self._request["clock"], "original measurement host or boot changed")
        raw_refs = {}
        for name, row in self._streams.items():
            ref = self._files.capture(row["path"])
            captured = self._files.rows[str(row["path"])]
            require(ref["bytes"] == row["bytes"] and ref["sha256"] == row["hasher"].hexdigest()
                    and captured["physical"] == row["closed_physical"],
                    "original pipe bytes, closed descriptor and final stream path differ")
            raw_refs[name] = ref
        outputs, missing = [], []
        for relative in self._request["expected_outputs"]:
            path = self._output / relative
            try:
                ref = self._files.capture(path)
                outputs.append({"name": relative, "present": True, "reference": ref})
            except FileNotFoundError:
                self._files.absent.add(str(path))
                outputs.append({"name": relative, "present": False, "reference": None})
                missing.append("declared_original_output_absent:" + relative)
        endpoint = self._waitpid["observed_ns"]
        prefix_end = time.monotonic_ns()
        document = {"schema": SCHEMA, "request_sha256": self.request_sha256,
            "episode_id": self._request["episode_id"], "plan_reference": self._request["plan_reference"],
            "launch_reference": self._launch_reference, "clock": self._request["clock"],
            "caller": self._identity, "waitid": self._waitid, "waitpid": self._waitpid,
            "interval": {"start_ns": self._request["started_ns"], "end_ns": endpoint,
                         "observed_wall_ns": endpoint - self._request["started_ns"]},
            "raw_streams": raw_refs, "all_original_streams_reached_eof": True,
            "declared_outputs": outputs, "all_declared_outputs_captured": not missing,
            "missing_obligations": missing + ["original_descendant_owner_ECHILD_chain",
                "whole_study_orchestrator_and_cost_coverage_join",
                "measurement_final_serialization_and_return_cost"],
            "measurement_observed_prefix": {
                "start_ns": self._request["started_ns"], "end_ns": prefix_end,
                "pre_spawn_wall_ns": self._spawn_started_ns - self._request["started_ns"],
                "post_caller_observed_wall_ns": prefix_end - endpoint},
            "measurement_final_serialization_and_return_wall_ns": None,
            "measurement_cost_is_zero": False, "complete_economic_wall_ns": None,
            "measurement_scope": "one original direct caller episode",
            "endpoint_is_actual_wait_observation": True, "exact_kernel_exit_instant_claimed": False,
            "caller_final_serialization_precedes_terminal_wait": True,
            "descendant_cleanup_authenticated": False, "whole_study_complete": False,
            "original_cell_budget_extended": False, "additional_model_turns_granted": 0,
            "automatic_retry": False, "plan_qualification_authenticated": False,
            "serialized_receipt_is_authority": False}
        terminal_ref = _create_captured(self._files, self._output / "TERMINAL.json",
                                        encoded(document))
        self._selector.close()
        self._terminal = TerminalCallerMeasurement(_TERMINAL, self, document, terminal_ref)
        return self._terminal


class TerminalCallerMeasurement:
    def __init__(self, token, caller, document, terminal_ref):
        require(token is _TERMINAL and type(caller) is OriginalCaller
                and caller._waitid is not None and caller._waitpid is not None,
                "terminal measurement requires the original actual spawn/wait lifecycle")
        self._caller = caller
        self._document = deepcopy(document)
        self._binding = {"request": deepcopy(caller._request_reference),
                         "launch": deepcopy(caller._launch_reference),
                         "terminal": deepcopy(terminal_ref),
                         "plan_reference": deepcopy(caller._request["plan_reference"]),
                         "clock": deepcopy(caller._request["clock"])}
        self._broken = False

    @property
    def binding(self):
        return deepcopy(self._binding)

    @property
    def document(self):
        return deepcopy(self._document)

    @property
    def observation_costs(self):
        return {"operations": deepcopy(self._caller._operations),
                "final_serialization_and_return_wall_ns": None,
                "complete_measurement_cost_known": False,
                "additional_business_work_authorized": False}

    def check_files(self):
        require(not self._broken, "original measurement custody was already broken")
        start = time.monotonic_ns()
        try:
            require(os.getpid() == self._caller._request["observer"]["pid"]
                    and _proc_identity(os.getpid()) == self._caller._request["observer"],
                    "capability is not in its original observing process")
            require(_clock() == self._binding["clock"], "same original host and boot required")
            self._caller._files.check()
            return self.binding
        except Exception:
            self._broken = True
            raise
        finally:
            end = time.monotonic_ns()
            self._caller._operations.append({"operation": "same_id_terminal_full_readback",
                "start_ns": start, "end_ns": end, "wall_ns": end - start,
                "complete": not self._broken})

    def ref_bytes(self, original_reference):
        self.check_files()
        return self._caller._files.bytes(original_reference)


def start_original_caller(*, namespace, episode_id, argv, cwd, env, plan_reference,
                          source_references, expected_outputs=(), max_stream_bytes=MAX_STREAM):
    """Create exactly one new episode. Existing output is never resumed by spawn.

    The caller supplies an already selected original command and pinned inputs.
    No model, task or private-data authority is granted by this measurement API.
    Observation timeouts never extend a business deadline or repeat the command.
    """
    started = time.monotonic_ns()
    require(sys.platform == "linux" and all(hasattr(os, name) for name in
            ("waitid", "P_PID", "WEXITED", "WNOHANG", "WNOWAIT")),
            "Linux waitid(WNOWAIT) and waitpid are required")
    require(signal.getsignal(signal.SIGCHLD) == signal.SIG_DFL, "default SIGCHLD disposition required")
    require(type(episode_id) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", episode_id),
            "fixed original episode identity required")
    require(type(argv) is list and argv and all(type(v) is str and v and "\0" not in v for v in argv),
            "explicit nonempty shell-free argv required")
    require(type(env) is dict and all(type(k) is type(v) is str and k and "=" not in k
            and "\0" not in k + v for k, v in env.items()), "complete explicit child environment required")
    namespace, cwd = Path(namespace), Path(cwd)
    for path in (namespace, cwd):
        require(path.is_absolute() and path.resolve(strict=True) == path and path.is_dir(),
                "existing physical namespace and working directory required")
    info = namespace.stat()
    require(stat.S_IMODE(info.st_mode) == 0o700 and info.st_uid == os.geteuid(),
            "original episode namespace must be private and owned")
    executable = Path(argv[0])
    require(executable.is_absolute() and executable.resolve(strict=True) == executable,
            "complete physical executable path required")
    require(type(source_references) in (list, tuple) and 1 <= len(source_references) <= 32,
            "original caller source inventory required")
    require(type(expected_outputs) in (list, tuple) and len(expected_outputs) <= 32
            and len(set(expected_outputs)) == len(expected_outputs), "bounded distinct output inventory")
    for name in expected_outputs:
        require(type(name) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.-]{0,127}", name)
                and name not in _RESERVED, "declared output must be a new ordinary episode-local filename")
    integer(max_stream_bytes, "raw stream capture bound", 1, MAX_STREAM)
    caller = OriginalCaller(_LIVE)
    plan_ref = caller._files.capture(plan_reference["path"], plan_reference)
    sources = [caller._files.capture(ref["path"], ref) for ref in source_references]
    executable_ref = caller._files.capture(executable)
    implementation = caller._files.capture(Path(__file__).resolve(strict=True))
    output = namespace / episode_id
    os.mkdir(output, 0o700)  # Permanent once used, including launch failure.
    caller._output = output
    caller._request = {"schema": SCHEMA, "episode_id": episode_id, "started_ns": started,
        "argv": deepcopy(argv), "cwd": str(cwd), "env": deepcopy(env), "namespace": str(namespace),
        "plan_reference": plan_ref, "source_references": sources, "executable": executable_ref,
        "implementation": implementation, "observer": _proc_identity(os.getpid()), "clock": _clock(),
        "expected_outputs": list(expected_outputs), "max_stream_bytes": max_stream_bytes,
        "scope": "single_original_caller_terminal_measurement",
        "business_budget_or_deadline_supplied_by_this_api": False}
    caller._request_reference = _create_captured(caller._files, output / "REQUEST.json",
                                                 encoded(caller._request))
    files = {}
    for name in ("stdout", "stderr"):
        path = output / (name + ".raw")
        descriptor = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
        files[name] = (path, os.fdopen(descriptor, "wb", buffering=0))
    try:
        caller._files.check()
        caller._spawn_started_ns = time.monotonic_ns()
        caller._process = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
        spawned = time.monotonic_ns()
        caller._identity = _proc_identity(caller._process.pid)
        require(caller._identity["ppid"] == os.getpid(), "launched caller is not the actual direct child")
        launch = {"schema": SCHEMA, "request_sha256": caller.request_sha256,
                  "caller": caller._identity, "spawn_started_ns": caller._spawn_started_ns,
                  "spawn_returned_ns": spawned}
        caller._launch_reference = _create_captured(caller._files, output / "LAUNCH.json",
                                                    encoded(launch))
    except Exception as error:
        caller._error(type(error).__name__ + ": " + str(error)[:512])
    finally:
        for name, (path, stream) in files.items():
            pipe = None if caller._process is None else getattr(caller._process, name)
            if pipe is None:
                stream.close()
                continue
            os.set_blocking(pipe.fileno(), False)
            row = {"name": name, "path": path, "file": stream, "pipe": pipe, "bytes": 0, "eof": False,
                   "hasher": sha256(), "chunks": [], "closed_physical": None}
            caller._streams[name] = row
            caller._selector.register(pipe, selectors.EVENT_READ, row)
    return caller


def observe_original_caller(caller, *, expected_request_sha256, wait_ns=0):
    """Observe the same original child only; pending is not permission to retry."""
    require(type(caller) is OriginalCaller, "only an actual original caller handle may be observed")
    digest(expected_request_sha256, "original caller request")
    require(caller.request_sha256 == expected_request_sha256, "original request identity differs")
    integer(wait_ns, "bounded read-only observation", 0, MAX_OBSERVE_NS)
    require(_proc_identity(os.getpid()) == caller._request["observer"],
            "only the original direct parent can observe this caller")
    if caller._terminal is not None:
        caller._terminal.check_files()
        return caller._terminal
    started = time.monotonic_ns()
    deadline = started + wait_ns
    try:
        while True:
            caller._observe_wait()
            caller._drain(0)
            if (caller._waitpid is not None and len(caller._streams) == 2
                    and all(row["eof"] for row in caller._streams.values())):
                if not caller._errors:
                    try:
                        return caller._finish()
                    except Exception as error:
                        caller._error(type(error).__name__ + ": " + str(error)[:512])
                return caller.snapshot
            now = time.monotonic_ns()
            if now >= deadline or caller._process is None:
                return caller.snapshot
            caller._drain(min(0.01, (deadline - now) / 1e9))
    finally:
        end = time.monotonic_ns()
        caller._operations.append({"operation": "observe_original_direct_child",
            "start_ns": started, "end_ns": end, "wall_ns": end - started,
            "complete": caller._terminal is not None})


def reread_terminal(capability, *, expected_request_sha256):
    """Read the original receipt without spawning, polling another PID or replay."""
    require(type(capability) is TerminalCallerMeasurement,
            "serialized terminal JSON cannot create a live measurement capability")
    digest(expected_request_sha256, "original terminal request")
    require(capability.binding["request"]["sha256"] == expected_request_sha256,
            "terminal read selected another original request")
    capability.check_files()
    return capability.document
