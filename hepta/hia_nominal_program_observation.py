"""Scoped identities for actually captured complete nominal executables.

This is separate from flat mmap image observation. A callback sees the actual
sealed descriptor before the process runs and retains that selection for a
terminal check. Serialized records are evidence, never execution authority.
"""
from __future__ import annotations
from contextvars import ContextVar
from hashlib import sha256
import os
import threading

_OBSERVERS = ContextVar("hia_nominal_program_observers", default=())
SCHEMA = "hepta.hia.complete-nominal-program-observation.v1"


def observe_program(selection, descriptor, seals):
    for observer in _OBSERVERS.get():
        observer(selection, descriptor, seals)


def _require(condition, message):
    if not condition:
        raise ValueError("E_HIA_NOMINAL_OBSERVATION: " + message)


def _selection_identity(selection, seals):
    from .hia_nominal_program_native import (
        _Selection, SOURCE_FILES, MAX_EXECUTABLE_BYTES, _inspect_executable,
    )
    from .hia_program_selfhost import _digest, REQUIRED_SEALS
    from .hia_json_preflight_native import _source_resource_path

    _require(type(selection) is _Selection, "complete program has no exact selected owner")
    body, value = selection.executable, selection.value
    _require(type(body) is bytes and 176 < len(body) <= MAX_EXECUTABLE_BYTES,
             "selected executable bytes are unavailable or unbounded")
    _require(type(value) is dict and _digest(selection.sha256)
             and _digest(value.get("compiler_sha256"))
             and (value.get("cold_report_sha256") is None
                  or _digest(value["cold_report_sha256"])),
             "selected program metadata is incomplete")
    actual = sha256(body).hexdigest()
    _require(actual == value.get("executable_sha256"),
             "captured executable differs from the selected identity")
    _inspect_executable(body)
    sources = value.get("source_sha256")
    _require(type(sources) is dict and set(sources) == set(SOURCE_FILES)
             and all(_digest(digest) for digest in sources.values()),
             "complete program source identity is incomplete")
    for name, expected in sources.items():
        path = _source_resource_path(name)
        captured = [snapshot.raw for snapshot, _limit, _reader in selection.snapshots
                    if snapshot.path == path]
        _require(captured and all(sha256(raw).hexdigest() == expected for raw in captured),
                 "selected source metadata differs from its captured bytes: " + name)
    _require(selection.origin in ("operator-pinned-complete-program",
             "matching-source-wheel-record", "five-selected-groups-pinned-complete-program"),
             "complete program selection origin is unknown")
    _require(type(seals) is int and seals & REQUIRED_SEALS == REQUIRED_SEALS,
             "executed program descriptor lacked complete required seals")
    return {"schema": SCHEMA,
            "factory": "hepta.hia_nominal_program_native._Selection",
            "selection_origin": selection.origin,
            "selection_sha256": selection.sha256,
            "executable_sha256": actual, "executable_bytes": len(body),
            "compiler_sha256": value["compiler_sha256"],
            "cold_report_sha256": value["cold_report_sha256"],
            "source_sha256": dict(sources), "kernel_executable_seals": seals,
            "native_semantic_refinement_proved": False,
            "serialized_evidence_is_authority": False}


class NominalProgramCapture:
    """Retain every actual selection; fresh package captures remain legal."""

    def __init__(self):
        self.owner = os.getpid(), threading.get_ident()
        self.selectors = self._selectors()
        self.programs = []

    @staticmethod
    def _selectors():
        return tuple(sorted((name, value) for name, value in os.environ.items()
                            if name.startswith("HEPTA_HIA_")))

    def _check_route(self):
        _require(self.owner == (os.getpid(), threading.get_ident()),
                 "program observation changed process or thread")
        _require(self.selectors == self._selectors(),
                 "complete program selection changed during observation")

    def observe(self, selection, descriptor, seals):
        import fcntl
        from .hia_program_selfhost import F_GET_SEALS
        from .hia_nominal_program_native import _Selection

        self._check_route()
        _require(type(selection) is _Selection, "complete program has no exact selected owner")
        selection.check()
        identity = _selection_identity(selection, seals)
        _require(type(descriptor) is int and descriptor >= 0
                 and fcntl.fcntl(descriptor, F_GET_SEALS) == seals,
                 "actual executable descriptor seals differ")
        _require(os.pread(descriptor, len(selection.executable) + 1, 0) == selection.executable,
                 "actual sealed descriptor differs from captured executable bytes")
        self.programs.append((selection, seals, identity, tuple(selection.snapshots)))

    def check_owners(self):
        self._check_route()
        # Consumers finish every selected owner's callback before calling
        # records(), including callbacks belonging to other native helpers.
        for selection, _seals, _identity, snapshots in self.programs:
            _require(tuple(selection.snapshots) == snapshots,
                     "complete program source capture inventory changed")
            selection.check()
        self._check_route()

    def records(self):
        self._check_route()
        from .hia_loaded_source import _read_source
        # No selection callbacks follow this independent terminal byte sweep.
        # The executed descriptor was separately observed while still sealed.
        for _selection, _seals, _identity, snapshots in self.programs:
            for snapshot, _limit, _reader in snapshots:
                _require(_read_source(snapshot.path) == snapshot.raw,
                         "complete program input changed after owner callbacks")
        records = []
        for selection, seals, identity, snapshots in self.programs:
            _require(tuple(selection.snapshots) == snapshots,
                     "complete program source capture inventory changed")
            current = _selection_identity(selection, seals)
            _require(current == identity,
                     "actual program owner or its complete source binding changed")
            records.append(dict(current))
        return records

    def check(self):
        self.check_owners()
        return self.records()


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
