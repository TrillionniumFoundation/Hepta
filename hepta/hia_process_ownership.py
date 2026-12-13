"""Original non-reaping process ownership shared by bounded consumers.

This module owns process lifetime only. It imports no compiler, publisher or
platform launcher. The public capture adapter re-exports these exact objects.
"""
from __future__ import annotations

from dataclasses import dataclass
import os
import signal
import subprocess

class CaptureRejected(ValueError):
    def __init__(self, code: str, reason: str) -> None:
        self.code = code
        self.capture: CaptureFailure | None = None
        self.capture_error: str | None = None
        super().__init__(reason)


@dataclass(frozen=True)
class CaptureFailure:
    """Bounded raw evidence retained after the existing process cleanup.

    Prefix lengths never exceed the caller's original stream limits. Total
    lengths describe the file snapshots and can exceed those retained limits.
    The capture error code remains separate from the actual child exit code.
    """
    command: tuple[str, ...]
    returncode: int | None
    stdout: bytes
    stderr: bytes
    stdout_total_bytes: int
    stderr_total_bytes: int


def _require_posix_ownership() -> None:
    """Require the actual non-reaping interface before launching a child.

    CPython exposes waitid on macOS from 3.13 onward. Do not substitute a
    reaping poll on older/unsupported hosts. The trusted caller must keep the
    default SIGCHLD disposition and must not independently reap our children.
    """
    if (not callable(getattr(os, "waitid", None))
            or not callable(getattr(os, "killpg", None))
            or any(not hasattr(os, name) for name in
                   ("P_PID", "WEXITED", "WNOWAIT", "WNOHANG",
                    "CLD_EXITED", "CLD_KILLED", "CLD_DUMPED"))):
        raise CaptureRejected("E_CAPTURE_OWNERSHIP",
                              "POSIX compiler capture requires waitid(WNOWAIT); macOS CPython requires 3.13+")
    if signal.getsignal(signal.SIGCHLD) != signal.SIG_DFL:
        raise CaptureRejected("E_CAPTURE_OWNERSHIP", "Default SIGCHLD disposition is required")
    try:
        # Our own PID cannot be our child. ECHILD checks support for these
        # flags without waiting for or consuming another caller's child.
        os.waitid(os.P_PID, os.getpid(), os.WEXITED | os.WNOWAIT | os.WNOHANG)
    except ChildProcessError:
        return
    except OSError as error:
        raise CaptureRejected("E_CAPTURE_OWNERSHIP", "Non-reaping child observation unavailable") from error
    raise CaptureRejected("E_CAPTURE_OWNERSHIP", "Could not confirm non-reaping child observation")


def _posix_observe(proc: subprocess.Popen[bytes]):
    """Observe only this still-owned child, without releasing its PID."""
    if proc.returncode is not None:
        raise CaptureRejected("E_CAPTURE_OWNERSHIP", "Compiler leader was already reaped")
    try:
        info = os.waitid(os.P_PID, proc.pid, os.WEXITED | os.WNOWAIT | os.WNOHANG)
    except OSError as error:
        raise CaptureRejected("E_CAPTURE_OWNERSHIP", "Compiler leader ownership is no longer confirmed") from error
    if info is not None and info.si_pid != proc.pid:
        raise CaptureRejected("E_CAPTURE_OWNERSHIP", "Child observation names another process")
    return info


def _terminate(proc: subprocess.Popen[bytes], job=None) -> None:
    """One owned termination attempt; only the direct child is reaped here."""
    if job is not None and os.name == "nt":
        try:
            if job.cleanup(proc):
                return
            reason = "Windows compiler job cleanup remains pending"
        except OSError as error:
            reason = "Windows compiler job cleanup failed: " + str(error)
        job.retain(proc)
        raise CaptureRejected("E_CAPTURE_CLEANUP", reason)
    group_error = None
    guardian_exited = False
    if os.name == "posix":
        # Check that our original leader remains waitable before using its
        # numeric PGID. No wait/poll/kill method may reap it before this signal.
        observed = _posix_observe(proc)
        guardian_exited = (job is not None and observed is not None and
                          observed.si_code in {os.CLD_EXITED, os.CLD_KILLED, os.CLD_DUMPED})
        try:
            os.killpg(proc.pid, signal.SIGKILL)
        except ProcessLookupError as error:
            # A terminal, unreaped leader can outlive an empty process group
            # on a supported host. A missing group for a live leader cannot
            # be reported as successful cleanup.
            if job is not None or observed is None or observed.si_code not in {
                    os.CLD_EXITED, os.CLD_KILLED, os.CLD_DUMPED}:
                group_error = error
        except OSError as error:
            group_error = error
    try:
        # The final group signal has already been attempted. Popen.kill may
        # now reap a terminal leader; it preserves that original exit status.
        try:
            proc.kill()
        except ProcessLookupError:
            pass
        proc.wait(timeout=3)
    except (OSError, subprocess.TimeoutExpired) as error:
        raise CaptureRejected("E_CAPTURE_CLEANUP", f"Compiler leader reap was not confirmed: {error}") from error
    if group_error is not None:
        raise CaptureRejected("E_CAPTURE_CLEANUP",
                              f"Compiler process-group termination failed: errno={group_error.errno}; {group_error}") from group_error
    if job is not None and (guardian_exited or proc.returncode != -signal.SIGKILL):
        raise CaptureRejected("E_CAPTURE_GUARDIAN", "Darwin guardian did not remain alive until owned termination")


# Preserve public exception/helper identity while keeping consumer imports pure.
for _public in (CaptureRejected, CaptureRejected.__init__, CaptureFailure,
                _require_posix_ownership, _posix_observe, _terminate):
    _public.__module__ = __package__ + '.clang_capture'
for _public in vars(CaptureFailure).values():
    if callable(_public) and hasattr(_public, '__module__'):
        _public.__module__ = __package__ + '.clang_capture'
del _public


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
