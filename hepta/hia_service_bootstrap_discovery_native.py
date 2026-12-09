"""Compose the retained HIA bootstrap graph with native discovery documents.

Version-one selectors keep the complete original adapter and six-section
profile domain.  The explicit version-two manifest binds two real HIA images.
Only the resources and manifest effects gain the discovery extension; their
CLAIM, success/error ACK, and terminal FINALIZE remain the original HIA graph.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import json
import os
from pathlib import Path
import stat

from . import hia_service_bootstrap_native as original
from .hia_agent_discovery_native import (
    NativeAgentDiscovery, SOURCE as DISCOVERY_SOURCE,
    installed_agent_discovery,
)
from .hia_json_preflight_native import _unique_manifest_pairs
from .hia_agent_store import decode_data

SCHEMA = "hepta.hia.service-bootstrap-discovery.v2"
COMPONENTS = {"bootstrap": "bootstrap/manifest.json",
              "discovery": "discovery/manifest.json"}
_FIELDS = ("st_dev", "st_ino", "st_uid", "st_gid", "st_nlink",
           "st_mode", "st_size", "st_mtime_ns", "st_ctime_ns")
_DIRECTORY_FIELDS = ("st_dev", "st_ino", "st_uid", "st_gid", "st_mode")


def _require(condition, message):
    if not condition:
        raise ValueError(message)


def _identity(info, fields=_FIELDS):
    return tuple(getattr(info, name) for name in fields)


@dataclass(frozen=True)
class _CapturedFile:
    path: Path
    raw: bytes
    identity: tuple
    parents: tuple

    def check(self):
        _require(_capture(self.path, len(self.raw)) == self,
                 "bootstrap discovery input changed: " + str(self.path))


def _capture(path, maximum):
    path = Path(path).absolute()
    _require(".." not in path.parts and path.name not in ("", ".", ".."),
             "bootstrap discovery input must have a fixed physical path")
    parent = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    parents = []
    opened = []
    descriptor = None
    try:
        for name in path.parts[1:-1]:
            info = os.fstat(parent)
            parents.append(_identity(info, _DIRECTORY_FIELDS))
            opened.append((parent, _identity(info, _DIRECTORY_FIELDS)))
            parent = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW,
                             dir_fd=parent)
        info = os.fstat(parent)
        parents.append(_identity(info, _DIRECTORY_FIELDS))
        opened.append((parent, _identity(info, _DIRECTORY_FIELDS)))
        descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK,
                             dir_fd=parent)
        before = os.fstat(descriptor)
        _require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                 and 0 < before.st_size <= maximum,
                 "bootstrap discovery input must be a bounded single-link file")
        with os.fdopen(descriptor, "rb") as stream:
            descriptor = None
            raw = stream.read(maximum + 1)
            after = os.fstat(stream.fileno())
        _require(len(raw) == before.st_size and _identity(before) == _identity(after)
                 and _identity(os.stat(path.name, dir_fd=parent, follow_symlinks=False))
                     == _identity(before),
                 "bootstrap discovery input changed during capture")
        _require(all(_identity(os.fstat(fd), _DIRECTORY_FIELDS) == identity
                     for fd, identity in opened),
                 "bootstrap discovery parent changed during capture")
        # A held old directory descriptor alone must not hide path replacement.
        current = Path("/")
        for name, expected in zip(("", *path.parts[1:-1]), parents):
            if name:
                current /= name
            _require(_identity(current.lstat(), _DIRECTORY_FIELDS) == expected,
                     "bootstrap discovery parent path was replaced")
        return _CapturedFile(path, raw, _identity(before), tuple(parents))
    finally:
        if descriptor is not None:
            os.close(descriptor)
        # Every opened ancestor is owned exactly once by this capture.
        if not opened or opened[-1][0] != parent:
            os.close(parent)
        for fd, _ in reversed(opened):
            os.close(fd)


@dataclass(frozen=True)
class BootstrapDiscoverySelection:
    bootstrap: original.NativeServiceBootstrap
    discovery: NativeAgentDiscovery
    files: tuple
    creator: int

    def check(self):
        _require(os.getpid() == self.creator,
                 "bootstrap discovery selection belongs to its creator")
        _require(type(self.bootstrap) is original.NativeServiceBootstrap
                 and type(self.discovery) is NativeAgentDiscovery,
                 "bootstrap discovery requires both admitted native images")
        for captured in self.files:
            captured.check()


def _hash(value):
    return (type(value) is str and len(value) == 64
            and all(c in "0123456789abcdef" for c in value))


def installed_service_bootstrap(manifest_path):
    # Run the original version-one admission unchanged. Only a declared
    # version-two manifest enters this separately bound component scope.
    try:
        return original.installed_service_bootstrap(manifest_path)
    except ValueError as original_error:
        try:
            path = Path(manifest_path).resolve(strict=True)
            raw = original._regular_bytes(path, 16384)
            value = json.loads(raw, object_pairs_hook=_unique_manifest_pairs)
        except (OSError, TypeError, ValueError):
            raise original_error
        if type(value) is not dict or value.get("schema") != SCHEMA:
            raise original_error
    from .hia_native_helpers import _SCOPE_OWNER, _check_scope_owner
    _check_scope_owner()
    _require(_SCOPE_OWNER is None,
             "bootstrap discovery composition requires its explicit component scope")
    selector = os.environ.get("HEPTA_HIA_AGENT_DISCOVERY_MANIFEST")
    _require(selector is None or bool(selector),
             "native discovery selector must not be empty")
    _require(Path(manifest_path).absolute() == path,
             "bootstrap discovery manifest cannot use a symbolic path")
    _require(set(value) == {"schema", "compiler_sha256", "components"}
             and _hash(value["compiler_sha256"])
             and type(value["components"]) is dict
             and set(value["components"]) == set(COMPONENTS),
             "invalid bootstrap discovery composition manifest")
    captured = [_capture(path, 16384)]
    _require(captured[0].raw == raw, "bootstrap composition changed during selection")
    manifests = {}
    for role, relative in COMPONENTS.items():
        member = value["components"][role]
        _require(type(member) is dict and set(member) == {"path", "sha256"}
                 and member["path"] == relative and _hash(member["sha256"]),
                 "bootstrap discovery component declaration differs")
        manifest = _capture(path.parent / relative, 16384)
        _require(sha256(manifest.raw).hexdigest() == member["sha256"],
                 "bootstrap discovery component manifest differs")
        metadata = json.loads(manifest.raw, object_pairs_hook=_unique_manifest_pairs)
        _require(type(metadata) is dict and set(metadata) == {
            "schema", "source_sha256", "image_path", "image_sha256", "compiler_sha256"}
            and metadata["compiler_sha256"] == value["compiler_sha256"],
            "bootstrap discovery components require one actual compiler")
        name = metadata["image_path"]
        _require(type(name) is str and name not in ("", ".", "..")
                 and Path(name).name == name and not any(ord(c) < 32 for c in name),
                 "bootstrap discovery image must be a sibling basename")
        captured.extend((manifest, _capture(manifest.path.parent / name, 1 << 20)))
        manifests[role] = manifest.path
    captured.extend((_capture(original.SOURCE, 8 << 20),
                     _capture(DISCOVERY_SOURCE, 8 << 20)))
    selection = BootstrapDiscoverySelection(
        original.installed_service_bootstrap(str(manifests["bootstrap"])),
        installed_agent_discovery(str(manifests["discovery"])),
        tuple(captured), os.getpid())
    selection.check()
    return selection


class _DiscoveryProfilesFrame(original.ServiceBootstrapFrame):
    def __init__(self, selection, mode, initial, **options):
        _require(type(selection) is BootstrapDiscoverySelection
                 and mode == original.PROFILES,
                 "native discovery composition requires the profiles mode")
        _require(options.get("service_options") is None,
                 "native discovery profiles have no ambient service options")
        selection.check()
        self._discovery_selection = selection
        super().__init__(selection.bootstrap, mode, initial, **options)

    def _port_profiles_resources(self):
        selection = self._discovery_selection
        selection.check()
        # Preserve the original six-section publication before extending it.
        original.ServiceBootstrapFrame._port_profiles_resources(self)
        service = self.data["self"]
        catalog = self._global("_agent_resource_path")(
            "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes()
        if sha256(catalog).hexdigest() != service.catalog_sha256:
            self._global("reject")(
                "E_HIA_CATALOG_STALE", "tool catalog changed before discovery publication")
        reference = service.store.put(catalog, "discovery")
        service.resources["tool_catalog"] = reference
        examples = selection.discovery.verification_examples(
            service.catalog_sha256, service.profiles, reference)
        for example in decode_data(examples)["examples"].values():
            service._validate_tool_arguments("hia_verify", example["arguments"])
        service.resources["verification_examples"] = service.store.put(examples, "discovery")
        selection.check()
        return 0

    def _port_profiles_manifest(self):
        selection = self._discovery_selection
        selection.check()
        service = self.data["self"]
        body = selection.discovery.manifest(
            service.identities, service.catalog_sha256, service.profiles,
            service.profile_artifacts, service.resources)
        service.manifest = service.store.put(body, "discovery")
        selection.check()
        return 0

    def finish(self):
        try:
            return super().finish()
        finally:
            self._discovery_selection.check()


def ServiceBootstrapFrame(selection, mode, initial, **options):
    if type(selection) is original.NativeServiceBootstrap:
        return original.ServiceBootstrapFrame(selection, mode, initial, **options)
    _require(type(selection) is BootstrapDiscoverySelection,
             "bootstrap requires an admitted original or discovery composition")
    selection.check()
    if mode == original.PROFILES:
        return _DiscoveryProfilesFrame(selection, mode, initial, **options)
    return original.ServiceBootstrapFrame(selection.bootstrap, mode, initial, **options)


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
