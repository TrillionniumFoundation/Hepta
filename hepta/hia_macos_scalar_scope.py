"""Explicit operator selection for the finite ordinary Mac execution owner."""
from contextlib import contextmanager
from contextvars import ContextVar
from dataclasses import dataclass
from hashlib import sha256
import os
from pathlib import Path
import threading

from .hia_macos_scalar_profile import MODE, declaration

_SELECTED = ContextVar("hia_macos_ordinary_execution", default=None)


def _exclusive():
    from .hia_scalar_call_execution_scope import require_reference_selection, selected_scalar_call_execution
    require_reference_selection()
    if selected_scalar_call_execution() is not None:
        raise ValueError("Mac ordinary execution cannot mix the Linux scalar-call execution selection")


@dataclass(frozen=True)
class MacOSScalarSelection:
    mode: str
    clang: Path
    sdk: Path
    compiler: tuple
    pid: int
    thread: int

    def check_selection(self):
        from . import hia_macos_scalar_execution as execution
        if _SELECTED.get() is not self or self.pid != os.getpid() or self.thread != threading.get_ident():
            raise ValueError("Mac execution selection belongs to another scope, thread or process")
        _exclusive()
        execution._host()
        actual = execution._capture(self.clang, 256 << 20, system_tool=True)
        if (len(actual[0]), sha256(actual[0]).hexdigest(), actual[1]) != self.compiler:
            raise ValueError("Mac execution compiler changed")
        if self.sdk.resolve(strict=True) != self.sdk or not self.sdk.is_dir():
            raise ValueError("Mac execution SDK selection changed")

    def description(self):
        self.check_selection()
        return {"execution_mode": self.mode, "declaration": declaration(),
                "clang": {"path": str(self.clang), "bytes": self.compiler[0],
                          "sha256": self.compiler[1]}, "sdk": str(self.sdk)}

    def backend_identity(self, worker_sha256, direct_implementation_sha256):
        from .hia_agent_store import digest
        return digest({"selection": self.description(), "worker_sha256": worker_sha256,
                       "direct_implementation_sha256": direct_implementation_sha256})


def selected_macos_scalar_execution():
    selected = _SELECTED.get()
    if selected is not None:
        selected.check_selection()
    return selected


@contextmanager
def macos_scalar_execution_scope(mode, *, clang, sdk):
    from . import hia_macos_scalar_execution as execution
    if mode != MODE or _SELECTED.get() is not None:
        raise ValueError("one declared explicit Mac execution selection is required")
    _exclusive()
    execution._host()
    compiler = Path(clang).resolve(strict=True)
    sdk_root = Path(sdk).resolve(strict=True)
    if not sdk_root.is_dir():
        raise ValueError("actual SDK directory required")
    raw, physical = execution._capture(compiler, 256 << 20, system_tool=True)
    selected = MacOSScalarSelection(mode, compiler, sdk_root,
        (len(raw), sha256(raw).hexdigest(), physical), os.getpid(), threading.get_ident())
    token = _SELECTED.set(selected)
    try:
        selected.check_selection()
        yield selected
    finally:
        _SELECTED.reset(token)
