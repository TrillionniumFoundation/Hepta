"""Measure an original current publisher while passing its existing stdin pipe.

The original generic caller always supplies DEVNULL. A publisher that must read
private stdin after its own gate needs an explicit different producer. This
profile passes only an already-open anonymous read pipe; the measurement never
reads, peeks, buffers, hashes, substitutes or opens the pipe's contents. Only the
actual publisher decides when its unchanged original private gate permits a read.

The direct-child wait/stream primitives are reused from a complete pinned source.
This module uses distinct live and terminal types and its own request schema.
It grants no private, parent, descendant-cleanup, budget or economic authority.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha1, sha256
import fcntl
import os
from pathlib import Path
import re
import selectors
import signal
import stat
import subprocess
import sys
import time

from tools import hia_maintenance_caller_boundary as shared

SCHEMA = "hepta.hia.maintenance-current-pipe-caller-measurement.v1"
SELF = "tools/hia_maintenance_current_caller_boundary.py"
SHARED = "tools/hia_maintenance_caller_boundary.py"
SHARED_GIT_BLOB = "30c2ae6e2876fbe380d76c2f9cf51c695a2c6ba3"
MAX_STREAM, MAX_OBSERVE_NS = shared.MAX_STREAM, shared.MAX_OBSERVE_NS
_RESERVED = shared._RESERVED
_LIVE, _TERMINAL = object(), object()
require, encoded, pin = shared.require, shared.encoded, shared.pin
integer, digest, stamp = shared.integer, shared.digest, shared.stamp
_proc_identity, _clock = shared._proc_identity, shared._clock
_create_captured = shared._create_captured
MeasurementUnsettled = shared.MeasurementUnsettled


def validate_pipe_reference(value):
    require(type(value) is dict and set(value) == {
        "kind", "device", "inode", "mode", "uid", "gid", "access_mode",
        "contents_observed_by_measurement", "private_read_authority_granted"},
        "complete original anonymous stdin pipe binding required")
    require(value["kind"] == "anonymous-read-pipe"
            and all(type(value[key]) is int and value[key] >= 0
                    for key in ("device", "inode", "mode", "uid", "gid", "access_mode"))
            and stat.S_ISFIFO(value["mode"]) and value["access_mode"] == os.O_RDONLY
            and value["contents_observed_by_measurement"] is False
            and value["private_read_authority_granted"] is False,
            "original pipe type, read direction or no-read contract differs")
    return deepcopy(value)


def pipe_reference(descriptor):
    require(type(descriptor) is int and descriptor >= 0, "actual original stdin descriptor required")
    info = os.fstat(descriptor)
    flags = fcntl.fcntl(descriptor, fcntl.F_GETFL)
    require(stat.S_ISFIFO(info.st_mode) and info.st_uid == os.geteuid()
            and flags & os.O_ACCMODE == os.O_RDONLY
            and os.readlink("/proc/self/fd/" + str(descriptor)) == "pipe:[" + str(info.st_ino) + "]",
            "only an actual same-user anonymous read pipe can pass through")
    return validate_pipe_reference({"kind": "anonymous-read-pipe", "device": info.st_dev,
        "inode": info.st_ino, "mode": info.st_mode, "uid": info.st_uid, "gid": info.st_gid,
        "access_mode": flags & os.O_ACCMODE, "contents_observed_by_measurement": False,
        "private_read_authority_granted": False})


class OriginalCaller(shared.OriginalCaller):
    def __init__(self, token):
        require(token is _LIVE, "current pipe handles require an actual original launch")
        super().__init__(shared._LIVE)

    @property
    def snapshot(self):
        value = shared.OriginalCaller.snapshot.fget(self)
        value["schema"] = SCHEMA
        value["stdin_passthrough"] = deepcopy(self._request["stdin_passthrough"])
        return value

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
            "stdin_passthrough": deepcopy(self._request["stdin_passthrough"]),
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


class TerminalCallerMeasurement(shared.TerminalCallerMeasurement):
    def __init__(self, token, caller, document, terminal_ref):
        require(token is _TERMINAL and type(caller) is OriginalCaller
                and caller._waitid is not None and caller._waitpid is not None
                and document["schema"] == SCHEMA,
                "current terminal requires its actual original pipe spawn/wait lifecycle")
        self._caller = caller
        self._document = deepcopy(document)
        self._binding = {"request": deepcopy(caller._request_reference),
                         "launch": deepcopy(caller._launch_reference),
                         "terminal": deepcopy(terminal_ref),
                         "plan_reference": deepcopy(caller._request["plan_reference"]),
                         "clock": deepcopy(caller._request["clock"])}
        self._broken = False


def start_original_caller(*, namespace, episode_id, argv, cwd, env, plan_reference,
                          source_references, stdin_fd, expected_outputs=(), max_stream_bytes=MAX_STREAM):
    """Create exactly one new episode. Existing output is never resumed by spawn.

    The caller supplies an already selected original command and pinned inputs.
    No model, task or private-data authority is granted by this measurement API.
    Observation timeouts never extend a business deadline or repeat the command.
    """
    started = time.monotonic_ns()
    pipe = pipe_reference(stdin_fd)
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
    helper = caller._files.capture(Path(shared.__file__).resolve(strict=True))
    helper_raw = caller._files.bytes(helper)
    require(sha1(b"blob " + str(len(helper_raw)).encode() + b"\0" + helper_raw).hexdigest() == SHARED_GIT_BLOB,
            "whole unchanged terminal measurement source differs")
    require(len(sources) < 32 or any(ref == helper for ref in sources),
            "complete source bound must include the unchanged helper")
    if helper not in sources:
        sources.append(helper)
    output = namespace / episode_id
    os.mkdir(output, 0o700)  # Permanent once used, including launch failure.
    caller._output = output
    caller._request = {"schema": SCHEMA, "episode_id": episode_id, "started_ns": started,
        "argv": deepcopy(argv), "cwd": str(cwd), "env": deepcopy(env), "namespace": str(namespace),
        "plan_reference": plan_ref, "source_references": sources, "executable": executable_ref,
        "implementation": implementation, "shared_implementation": helper,
        "stdin_passthrough": pipe, "observer": _proc_identity(os.getpid()), "clock": _clock(),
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
    passed_fd = None
    try:
        require(pipe_reference(stdin_fd) == pipe, "original pass-through stdin pipe changed before spawn")
        passed_fd = os.dup(stdin_fd)
        require(pipe_reference(passed_fd) == pipe, "duplicated original stdin pipe changed")
        caller._files.check()
        caller._spawn_started_ns = time.monotonic_ns()
        caller._process = subprocess.Popen(argv, cwd=cwd, env=env, stdin=passed_fd,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE, close_fds=True)
        spawned = time.monotonic_ns()
        caller._identity = _proc_identity(caller._process.pid)
        require(caller._identity["ppid"] == os.getpid(), "launched caller is not the actual direct child")
        require(pipe_reference(passed_fd) == pipe, "original stdin pipe changed during spawn")
        launch = {"schema": SCHEMA, "request_sha256": caller.request_sha256,
                  "stdin_passthrough": deepcopy(pipe),
                  "caller": caller._identity, "spawn_started_ns": caller._spawn_started_ns,
                  "spawn_returned_ns": spawned}
        caller._launch_reference = _create_captured(caller._files, output / "LAUNCH.json",
                                                    encoded(launch))
    except Exception as error:
        caller._error(type(error).__name__ + ": " + str(error)[:512])
    finally:
        if passed_fd is not None:
            os.close(passed_fd)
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
