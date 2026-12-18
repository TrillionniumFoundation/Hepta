"""Explicit operator selection for fresh scalar-call execution.

This selection grants no loading authority. Each disposable execution child
must independently discharge the original model and observe its complete RX.
"""
from contextlib import contextmanager
from contextvars import ContextVar
import os

PROFILE = "scalar-call-loaded-execution-v1"
_SELECTED = ContextVar("hia_operator_scalar_call_execution", default=None)


def require_reference_selection():
    from . import hia_native_helpers as helpers
    from .hia_compiler_producer import selected_compiler_producer
    from .hia_hosted_scalar_producer import selected_hosted_scalar_producer
    from .hia_typed_workspace_producer import selected_typed_workspace_producer
    from .hia_complete_pipeline_producer import selected_complete_pipeline_producer
    if (helpers._SCOPE_OWNER is not None or any(key.startswith("HEPTA_HIA_")
            and key.endswith("_MANIFEST") for key in os.environ)
            or any(selected() is not None for selected in (
                selected_compiler_producer, selected_hosted_scalar_producer,
                selected_typed_workspace_producer, selected_complete_pipeline_producer))):
        raise ValueError("scalar-call execution requires the unselected reference checker and direct producer")


def selected_scalar_call_execution():
    selected = _SELECTED.get()
    if selected is not None:
        require_reference_selection()
    return selected


def backend_identity(worker_sha256, implementation_sha256):
    from .hia_agent_store import digest
    return digest({"profile": PROFILE, "worker_sha256": worker_sha256,
                   "direct_implementation_sha256": implementation_sha256})


@contextmanager
def scalar_call_execution_scope(profile):
    if profile != PROFILE or _SELECTED.get() is not None:
        raise ValueError("one explicit scalar-call execution selection is required")
    require_reference_selection()
    token = _SELECTED.set(profile)
    try:
        yield profile
    finally:
        _SELECTED.reset(token)
