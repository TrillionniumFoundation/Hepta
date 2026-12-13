"""Pinned complete nominal admission through one syscall-only HIA executable.

The process owns constructor, type, function, helper and outer continuations,
canonicalization and primitive admission. This adapter handles immutable byte
custody, bounded process lifetime and the two public result envelopes only.
"""
from __future__ import annotations

import base64
import csv
import ctypes
from hashlib import sha256
import io
import json
import math
import os
from pathlib import Path
import struct
import sys
import tempfile
import time

from .hia_nominal_selection import (
    SCHEMA,
    PROFILE,
    SELECTOR,
    PIN_SELECTOR,
    MAX_EXECUTABLE_BYTES,
    MAX_INPUT_BYTES,
    MAX_RESULT_BYTES,
    MAX_MANIFEST_BYTES,
    SEMANTIC_SOURCES,
    LEGACY_SELECTORS,
    FRAME,
    CONTRACT,
    SOURCE_FILES,
    PACKAGE_RESOURCES,
    _reject,
    _inspect_executable,
    manifest_value,
    _relative_member,
    _Selection,
)



# Additional checked-in sources required by the complete installed program.
# The remaining SOURCE_FILES are already in the explicit Agent resource list.












def lower_nominal(raw, *, timeout_seconds=30, deadline=None, native_program=None):
    """Return native original/Core bytes and a mechanical capture; never fall back."""
    return _admit_source(raw, timeout_seconds=timeout_seconds, deadline=deadline,
                         native_program=native_program, allow_primitive=False)


def selected_nominal_admission(raw):
    """Use a complete nominal owner for an ordinary detached composite input.

    A portable checkout or an explicitly selected reference/component domain
    remains unselected. Once a complete program or package is selected, every
    call executes its whole nominal and primitive admission; errors propagate.
    An active Worker never acquires an additional package authority here.
    """
    from . import hia_native_helpers as helpers

    helpers._check_scope_owner()
    if helpers._ACTIVE is not None or helpers._SCOPE_OWNER is not None:
        return None
    selectors = helpers._selectors()
    if any(key != SELECTOR for key in selectors):
        return None
    if SELECTOR in os.environ or PIN_SELECTOR in os.environ:
        if os.environ.get(SELECTOR) or os.environ.get(PIN_SELECTOR):
            return lower_nominal(raw)
        return None  # The existing explicit empty reference selection.
    if any(key in os.environ for key in LEGACY_SELECTORS):
        return None  # Including empty component selectors in reference controls.
    return _admit_source(raw, allow_primitive=False, optional_package=True)


def admit_source(raw, *, timeout_seconds=30, deadline=None):
    """Transport source bytes to the complete HIA source and Core owners."""
    return _admit_source(raw, timeout_seconds=timeout_seconds, deadline=deadline,
                         allow_primitive=True)


def _require_native_host():
    if (sys.platform != "linux" or os.uname().machine not in ("x86_64", "amd64")
            or sys.byteorder != "little" or ctypes.sizeof(ctypes.c_void_p) != 8
            or not hasattr(os, "memfd_create")):
        _reject("complete nominal execution requires Linux x86-64 LP64")


def _admit_source(raw, *, timeout_seconds=30, deadline=None, native_program=None,
                  allow_primitive=False, optional_package=False):
    from .hia_program import HIAProgramRejected
    from .hia_sealed_execution import _run, _sealed_executable
    from .hia_selected_input import _reject as reject_budget

    if not optional_package:
        _require_native_host()
    if (type(timeout_seconds) not in (int, float) or not math.isfinite(timeout_seconds)
            or not 0 < timeout_seconds <= 3600):
        _reject("complete nominal deadline must be finite and in (0,3600] seconds")
    if deadline is not None and (type(deadline) not in (int, float) or not math.isfinite(deadline)):
        reject_budget("E_HIA_SELFHOST_BUDGET", "absolute nominal deadline must be finite")
    started = time.monotonic()
    deadline = (started + timeout_seconds if deadline is None
                else min(deadline, started + timeout_seconds))

    def remaining():
        budget = deadline - time.monotonic()
        if budget <= 0:
            reject_budget("E_HIA_SELFHOST_TIMEOUT", "complete nominal admission exhausted its original wall-time budget")
        return budget

    if type(raw) is not bytes or not 0 < len(raw) <= MAX_INPUT_BYTES:
        _reject("complete nominal input must be immutable bytes within 8 MiB")
    path, expected = os.environ.get(SELECTOR), os.environ.get(PIN_SELECTOR)
    if bool(path) != bool(expected):
        _reject("complete nominal manifest and SHA256 must be supplied together")
    remaining()
    if optional_package:
        if native_program is not None or path or expected:
            _reject("optional package admission cannot combine another nominal selection")
        selection = _Selection.package(optional=True)
        if selection is None:
            return None
        _require_native_host()
    elif native_program is None:
        selection = _Selection(path, expected) if path else (_Selection.legacy() or _Selection.package())
    else:
        if SELECTOR in os.environ or PIN_SELECTOR in os.environ:
            _reject("explicit typed Worker program cannot be replaced by an ambient selection")
        from .hia_typed_workspace_worker_bundle import require_nominal_program
        selection = require_nominal_program(native_program)
    remaining()
    fd, seals = _sealed_executable(selection.executable)
    try:
        from .hia_nominal_program_observation import observe_program
        observe_program(selection, fd, seals)
        with tempfile.TemporaryDirectory(prefix="hia-nominal-") as directory:
            result, capture = _run(fd, raw, remaining(), directory, deadline=deadline,
                argv0="hia-admit-agent-json", stdout_limit=MAX_RESULT_BYTES, accepted_statuses=(0, 2, 3))
            remaining()
            if capture["returncode"] != 0:
                diagnostic, diagnostic_capture = _run(fd, raw, remaining(), directory, deadline=deadline,
                    argv0="hia-verify-core-json", stdout_limit=65536,
                    accepted_statuses=(2, 3) if allow_primitive else (2,))
                selection.check()
                remaining()
                try:
                    from .hia_selected_input import _decode
                    value = _decode(diagnostic)
                    rows = value["diagnostics"]
                    if (set(value) != {"diagnostics", "ok", "status"} or value["ok"] is not False
                            or value["status"] != "error" or type(rows) is not list or len(rows) != 1
                            or set(rows[0]) != {"code", "phase", "message"}):
                        raise ValueError("invalid diagnostic envelope")
                    message = rows[0]["message"]
                    if (type(message) is not str or not message or len(message) > 4096):
                        raise ValueError("invalid diagnostic message")
                    if rows[0]["code"] == "E_DRIVER" and rows[0]["phase"] == "driver":
                        code, separator, detail = message.partition(": ")
                        if not separator or not code.startswith("E_HIA_") or diagnostic_capture["returncode"] != 2:
                            raise ValueError("invalid semantic diagnostic")
                    elif (allow_primitive and rows[0]["phase"] == "assembly_syntax"
                          and rows[0]["code"] in ("E_HIA_ASSEMBLY", "E_HIA_ASSEMBLY_LIMIT")):
                        code, detail = rows[0]["code"], message
                        expected_status = 2 if code == "E_HIA_ASSEMBLY" else 3
                        if (capture["returncode"] != expected_status or diagnostic_capture["returncode"] != expected_status
                                or result != diagnostic):
                            raise ValueError("explicit-source diagnostic and terminal status differ")
                    else:
                        raise ValueError("unsupported native diagnostic owner")
                except (ValueError, TypeError, KeyError, AttributeError, UnicodeError) as error:
                    _reject("complete nominal program returned an unsupported refusal: " + str(error))
                rejection = HIAProgramRejected(detail, code)
                rejection.capture = {"admission": capture, "diagnostic": diagnostic_capture,
                                     "executable_sha256": selection.value["executable_sha256"]}
                remaining()
                raise rejection
        if len(result) < FRAME.size:
            _reject("complete nominal program omitted its result header")
        magic, action, error, profile, original_size, core_size, spare1, spare2 = FRAME.unpack_from(result)
        if (magic != b"HIAVCF01" or action or error or spare1 or spare2
                or not (1 <= profile <= 4 or allow_primitive and profile == 0)
                or not 0 < original_size <= MAX_INPUT_BYTES or not 0 < core_size <= MAX_INPUT_BYTES
                or len(result) != FRAME.size + original_size + core_size):
            _reject("complete nominal program returned an invalid result frame")
        end = FRAME.size + original_size
        receipt = {"selection_origin": selection.origin, "selection_sha256": selection.sha256,
                   "executable_sha256": selection.value["executable_sha256"],
                   "source_sha256": selection.value["source_sha256"],
                   "compiler_sha256": selection.value["compiler_sha256"],
                   "cold_report_sha256": selection.value["cold_report_sha256"],
                   "kernel_executable_seals": seals, "native_orchestration": True,
                   "host_semantic_fallback": False, "capture": capture}
        remaining()
        return result[FRAME.size:end], result[end:], profile, receipt
    finally:
        try:
            if native_program is not None:
                require_nominal_program(native_program)
            selection.check()
            remaining()
        finally:
            os.close(fd)


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
