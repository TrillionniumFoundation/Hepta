"""Current proof custody for observed native inputs and actual checker sources.

Observation never selects an optional owner. Ordinary admission notifies this
scope only after it has selected an image. Fresh package-default owners remain
legal; each actual mapping used by the proof is retained and checked again.
The trusted Python/import boundary is the same as hia_loaded_source. Neither
this input identity nor a serialized report proves native semantic refinement.
"""
from __future__ import annotations

from contextlib import contextmanager
from contextvars import ContextVar
import ctypes
from hashlib import sha256
import json
import mmap
import os
from pathlib import Path
import sys
import threading
from types import ModuleType

from .hia_current_checker_sources import SourceSnapshot, read_source_record

PROFILE = "hepta.hia.current-checker-execution.v1"
_SCOPES = ContextVar("hia_current_checker_scopes", default=())


class CurrentCheckerIdentityRejected(ValueError):
    pass


def _require(condition, message):
    if not condition:
        raise CurrentCheckerIdentityRejected("E_HIA_CURRENT_CHECKER_IDENTITY: " + message)


def _selectors():
    # Presence matters: an explicitly empty selection is not an absent key.
    return {name: value for name, value in os.environ.items()
            if name.startswith("HEPTA_HIA_") and name.endswith("_MANIFEST")}


def _bundle():
    module = sys.modules.get(__package__ + ".hia_native_helpers")
    if module is None:
        return None, None, {}
    _require(type(module) is ModuleType, "native helper module was replaced")
    namespace = vars(module)
    active, owner = namespace.get("_ACTIVE"), namespace.get("_SCOPE_OWNER")
    if active is None and owner is None:
        return None, None, {}
    identity = namespace["native_helpers_identity"]()
    return active, owner, identity


def _same_bundle(before, after):
    return before[0] is after[0] and before[1:] == after[1:]


def _mapped_image(selected, source, schema, factory, sources):
    from .hia_json_preflight_native import NativeHiaJsonImage, MAX_IMAGE_BYTES
    _require(type(factory) is type and type(selected) is factory
             and issubclass(factory, NativeHiaJsonImage),
             "selected helper has no exact admitted image factory")
    module_name = factory.__module__
    relative = module_name.replace(".", "/") + ".py"
    _require(module_name.startswith("hepta.") and relative in sources.raw,
             "selected factory is outside the captured checker closure")
    module = sys.modules.get(module_name)
    _require(type(module) is ModuleType and vars(module).get(factory.__name__) is factory,
             "selected native factory is not its actual loaded definition")
    sources._check_modules(only={module_name, __package__ + ".hia_json_preflight_native"})
    source_name, source_sha = sources.source_identity(source)
    _require(source_sha == selected.admitted_source_sha256,
             "selected image is not bound to the captured source")
    mapping, entry = selected._mapping, selected._entry
    _require(type(mapping) is mmap.mmap and not mapping.closed
             and 0 < len(mapping) <= MAX_IMAGE_BYTES,
             "selected native mapping is unavailable or outside its original bound")
    _require(isinstance(entry, ctypes._CFuncPtr), "selected entry is not a native function")
    size = len(mapping)
    address = ctypes.cast(entry, ctypes.c_void_p).value
    _require(type(address) is int and address == selected._image_address
             and size == selected._image_size,
             "selected entry no longer addresses its admitted mapping")
    with open("/proc/self/maps", "rb") as stream:
        maps = stream.read((16 << 20) + 1)
    _require(len(maps) <= 16 << 20, "kernel mapping inventory exceeds its existing bound")
    matches = []
    for line in maps.splitlines():
        fields = line.split(None, 5)
        _require(len(fields) >= 5, "incomplete kernel mapping record")
        low, high = (int(word, 16) for word in fields[0].split(b"-"))
        if low <= address and address + size <= high:
            permissions = fields[1].decode("ascii")
            _require(permissions.startswith("r-x") and "w" not in permissions,
                     "selected native image is not readable executable and nonwritable")
            matches.append(permissions)
    _require(len(matches) == 1, "selected entry has no unique complete executable mapping")
    actual = sha256(mapping[:]).hexdigest()
    _require(actual == selected.image_sha256, "actual mapped bytes differ from image admission")
    return (mapping, entry), {
        "factory": module_name + "." + factory.__name__, "schema": schema,
        "source": source_name, "source_sha256": source_sha,
        "image_sha256": actual, "image_bytes": size, "entry_address": address,
        "permissions": matches[0], "native_semantic_refinement_proved": False,
    }


class CheckerCapture:
    def __init__(self, filenames):
        self.filenames = tuple(filenames)
        self.owner = os.getpid(), threading.get_ident()
        self.selectors, self.bundle = _selectors(), _bundle()
        self.sources = SourceSnapshot(self.filenames)
        self.images = []
        self.selections = {}
        from .hia_nominal_program_observation import NominalProgramCapture
        self.programs = NominalProgramCapture()
        self._check_route()

    def _check_route(self):
        _require(self.owner == (os.getpid(), threading.get_ident()),
                 "checker proof moved to another process or thread")
        _require(_selectors() == self.selectors, "native selection changed during the proof")
        _require(_same_bundle(self.bundle, _bundle()), "actual native helper owner changed")

    def observe(self, manifest, source, schema, factory, image, origin):
        self._check_route()
        _require(origin in ("installed", "pinned", "package"), "unknown native selection origin")
        path = Path(manifest)
        _require(path.is_absolute(), "selected native manifest is not an absolute admitted path")
        manifest_record = read_source_record(path)
        _require(len(manifest_record[0]) <= 16384, "selected manifest exceeds its original bound")
        stamp, identity = _mapped_image(image, source, schema, factory, self.sources)
        record = json.loads(manifest_record[0])
        _require(record.get("schema") == schema
                 and record.get("source_sha256") == identity["source_sha256"]
                 and record.get("image_sha256") == identity["image_sha256"],
                 "actual selection differs from its admitted manifest")
        key = str(path), str(Path(source)), schema, factory, origin
        previous = self.selections.get(key)
        if previous is not None:
            _require(previous[1] == manifest_record,
                     "one selected native manifest changed during the proof")
            if origin != "package":
                _require(previous[0] is image, "selected input owner was replaced")
        else:
            self.selections[key] = image, manifest_record
        binding = getattr(image, "_default_package_binding", None)
        if origin == "package":
            _require(binding is not None, "package image has no physical source binding")
            binding.check_files()
        if origin == "pinned":
            active = self.bundle[0]
            _require(active is not None and active.images.get(key[:4]) is image,
                     "actual pinned image differs from its live bundle")
        for observed in self.images:
            if observed[0] is image:
                _require(observed[1:5] == (path, Path(source), schema, factory)
                         and observed[6] == stamp and observed[7] == identity
                         and observed[8] is binding,
                         "one observed native mapping or its source changed")
                return
        self.images.append((image, path, Path(source), schema, factory, origin,
                            stamp, identity, binding, manifest_record))

    def check(self):
        self._check_route()
        self.programs.check_owners()
        # Finish all owner callbacks before the final physical observations.
        # A late callback must not hide a change to an earlier source/image.
        for image, _, _, _, _, _, _, _, binding, _ in self.images:
            _require(getattr(image, "_default_package_binding", None) is binding,
                     "selected package custody owner changed")
            if binding is not None:
                binding.check_files()
        self._check_route()
        self.sources.check()
        records = []
        for image, manifest, source, schema, factory, origin, stamp, identity, binding, raw in self.images:
            _require(read_source_record(manifest) == raw, "selected manifest changed after execution")
            current_stamp, current = _mapped_image(image, source, schema, factory, self.sources)
            _require(current_stamp[0] is stamp[0] and current_stamp[1] is stamp[1]
                     and current == identity, "actual selected RX owner changed after execution")
            _require(getattr(image, "_default_package_binding", None) is binding,
                     "selected package custody owner changed")
            if origin == "pinned":
                key = str(manifest), str(source), schema, factory
                _require(self.bundle[0].images.get(key) is image, "pinned image index was replaced")
            records.append({"manifest": str(manifest), "origin": origin, **identity})
        self.sources.check()
        self.programs.records()
        return records

    def identity(self):
        self.check()
        return self.sources.digest()

    def finish(self):
        records = self.check()
        programs = self.programs.records()
        result = {"profile": PROFILE, "source_identity": self.sources.digest(),
                "sources": json.loads(json.dumps(self.sources._identity)), "selectors": dict(self.selectors),
                "native_bundle": dict(self.bundle[2]), "observed_native_images": records,
                "whole_native_stack_qualified": False,
                "native_semantic_refinement_proved": False,
                "serialized_evidence_is_authority": False}
        if programs:
            result["observed_native_programs"] = programs
        return result


def current_capture(filenames):
    names = tuple(filenames)
    return next((scope for scope in reversed(_SCOPES.get()) if scope.filenames == names), None)


def checker_sources(filenames):
    capture = current_capture(filenames)
    return capture.sources if capture is not None else SourceSnapshot(filenames)


def checker_identity(filenames):
    capture = current_capture(filenames)
    return capture.identity() if capture is not None else SourceSnapshot(filenames).identity()


@contextmanager
def checker_scope(filenames):
    from .hia_json_preflight_native import _CURRENT_CHECKER_IMAGE_OBSERVERS, _INPUT_IMAGE_SELECTIONS
    from .hia_nominal_program_observation import _OBSERVERS
    scope = CheckerCapture(filenames)
    scope_token = _SCOPES.set((*_SCOPES.get(), scope))
    selections = _INPUT_IMAGE_SELECTIONS.get()
    selection_token = _INPUT_IMAGE_SELECTIONS.set({} if selections is None else selections)
    observer_token = _CURRENT_CHECKER_IMAGE_OBSERVERS.set(
        (*_CURRENT_CHECKER_IMAGE_OBSERVERS.get(), scope.observe))
    program_token = _OBSERVERS.set((*_OBSERVERS.get(), scope.programs.observe))
    try:
        yield scope
    finally:
        _OBSERVERS.reset(program_token)
        _CURRENT_CHECKER_IMAGE_OBSERVERS.reset(observer_token)
        _INPUT_IMAGE_SELECTIONS.reset(selection_token)
        _SCOPES.reset(scope_token)


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
