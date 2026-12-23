"""Exact dependency graphs for the existing explicit module workspace.

This layer captures bounded files and exact package versions. Symbol resolution,
Core admission and native execution retain their existing owners.
"""
from __future__ import annotations

from dataclasses import dataclass
from hashlib import sha256
import os
from pathlib import Path
import re
import stat

from .hia_module_interface import (
    INTERFACE_SCHEMA, WORKSPACE_SCHEMA, TARGET, MAX_BYTES,
    _adapt_typed, _target, link_module_workspace,
)
from .hia_program_tools import bounded_json_wire, decode_json

PACKAGE_SCHEMA = "hepta.hia.package-graph.v1"
LOCK_SCHEMA = "hepta.hia.package-graph-lock.v1"
RESOLUTION_SCHEMA = "hepta.hia.package-graph-resolution.v1"
INTERFACE_PROFILE = "hia.module-interface.native-graph.v1"
MAX_PACKAGES = 64
MAX_MODULES = 64
MAX_FILES = MAX_PACKAGES + 2 * MAX_MODULES
MAX_DEPTH = 32
_NAME = re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,127}\Z")
_VERSION = re.compile(r"(?:0|[1-9][0-9]{0,8})\.(?:0|[1-9][0-9]{0,8})\.(?:0|[1-9][0-9]{0,8})\Z")
_DIGEST = re.compile(r"[0-9a-f]{64}\Z")


class ModulePackageRejected(ValueError):
    def __init__(self, message):
        self.code = "E_HIA_MODULE_PACKAGE"
        super().__init__(self.code + ": " + message)


def _require(value, message):
    if not value:
        raise ModulePackageRejected(message)


def _keys(value, expected, where):
    _require(type(value) is dict and set(value) == set(expected),
             where + " requires exactly " + ", ".join(sorted(expected)))


def _wire(value):
    return bounded_json_wire(value, MAX_BYTES, ensure_ascii=False)


def _document(raw, where):
    _require(type(raw) is bytes and 0 < len(raw) <= MAX_BYTES, where + " requires bounded bytes")
    try:
        value = decode_json(raw)
    except (ValueError, TypeError, UnicodeError, RecursionError) as error:
        raise ModulePackageRejected(where + " is not strict JSON") from error
    _require(type(value) is dict, where + " requires a JSON object")
    return value


def _name(value, where):
    _require(type(value) is str and _NAME.fullmatch(value) is not None, where + " requires an ASCII identifier")
    return value


def _version(value):
    _require(type(value) is str and _VERSION.fullmatch(value) is not None,
             "an exact numeric major.minor.patch version is required")
    return value


def _path(value):
    _require(type(value) is str and 0 < len(value.encode("utf-8")) <= 512
             and "\\" not in value and not any(ord(c) < 32 or ord(c) == 127 for c in value),
             "bounded root-relative POSIX source path required")
    parts = value.split("/")
    _require(len(parts) <= MAX_DEPTH and all(p not in {"", ".", ".."} for p in parts),
             "source paths must be canonical and cannot leave the explicit root")
    return value


def _digest(value):
    _require(type(value) is str and _DIGEST.fullmatch(value) is not None, "lowercase SHA-256 required")
    return value


def _identity(value):
    return (value.st_dev, value.st_ino, value.st_mode, value.st_nlink,
            value.st_size, value.st_mtime_ns, value.st_ctime_ns)


def _open_root(root):
    path = Path(root)
    _require(path.is_absolute() and all(p not in {".", ".."} for p in path.parts),
             "an explicit absolute canonical source root is required")
    _require(hasattr(os, "O_NOFOLLOW") and hasattr(os, "O_DIRECTORY")
             and os.open in os.supports_dir_fd, "descriptor-relative no-follow reads are required")
    flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
    descriptor = os.open(path.anchor, flags)
    try:
        for part in path.parts[1:]:
            child = os.open(part, flags, dir_fd=descriptor)
            os.close(descriptor)
            descriptor = child
        return descriptor
    except BaseException:
        os.close(descriptor)
        raise


class _FileReader:
    """Pin one root descriptor and retain/recheck every original file."""

    def __init__(self, root, expected):
        self.root = _open_root(root)
        self.expected = expected
        self.captured = {}
        self.total = 0

    def close(self):
        os.close(self.root)

    def _read(self, path, maximum):
        directory = os.dup(self.root)
        descriptor = None
        try:
            parts = _path(path).split("/")
            directory_flags = os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | getattr(os, "O_CLOEXEC", 0)
            for part in parts[:-1]:
                child = os.open(part, directory_flags, dir_fd=directory)
                os.close(directory)
                directory = child
            descriptor = os.open(parts[-1], os.O_RDONLY | os.O_NOFOLLOW
                                 | getattr(os, "O_NONBLOCK", 0) | getattr(os, "O_CLOEXEC", 0),
                                 dir_fd=directory)
            before = os.fstat(descriptor)
            _require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                     and 0 < before.st_size <= maximum, "source must be bounded, regular and single-link: " + path)
            chunks, count = [], 0
            while count <= before.st_size:
                part = os.read(descriptor, min(1 << 20, before.st_size + 1 - count))
                if not part:
                    break
                chunks.append(part)
                count += len(part)
            raw = b"".join(chunks)
            after = os.fstat(descriptor)
            _require(_identity(before) == _identity(after) and len(raw) == before.st_size,
                     "source changed during capture: " + path)
            return raw, _identity(after)
        finally:
            if descriptor is not None:
                os.close(descriptor)
            os.close(directory)

    def read(self, path):
        path = _path(path)
        if path in self.captured:
            return self.captured[path][0]
        _require(len(self.captured) < MAX_FILES, "source file count exceeds package profile")
        if self.expected is not None:
            _require(path in self.expected, "source is absent from the supplied lock: " + path)
        raw, identity = self._read(path, MAX_BYTES - self.total)
        if self.expected is not None:
            expected = self.expected[path]
            _require(len(raw) == expected["bytes"] and sha256(raw).hexdigest() == expected["sha256"],
                     "original source bytes differ from the supplied lock: " + path)
        self.total += len(raw)
        self.captured[path] = (raw, identity)
        return raw

    def recheck(self):
        for path, (original, identity) in sorted(self.captured.items()):
            raw, current = self._read(path, len(original))
            _require(raw == original and current == identity, "source changed after capture: " + path)


@dataclass(frozen=True)
class ModulePackageResolution:
    workspace_bytes: bytes
    lock_bytes: bytes
    report_bytes: bytes
    inputs: tuple[tuple[str, bytes], ...]


def _checked_lock(lockfile, manifest, entry, target):
    if lockfile is None:
        return None, None
    value = _document(lockfile, "package lock")
    _keys(value, {"schema", "root_manifest", "entry", "target", "interface_profile",
                  "packages", "files", "workspace_sha256"}, "package lock")
    _require(value["schema"] == LOCK_SCHEMA and value["root_manifest"] == manifest
             and value["entry"] == entry and value["target"] == target
             and value["interface_profile"] == INTERFACE_PROFILE,
             "lock source, entry, target or interface profile differs from the request")
    _digest(value["workspace_sha256"])
    _require(type(value["packages"]) is list and 1 <= len(value["packages"]) <= MAX_PACKAGES,
             "bounded locked package inventory required")
    _require(type(value["files"]) is list and 1 <= len(value["files"]) <= MAX_FILES,
             "bounded locked file inventory required")
    expected, total = {}, 0
    for row in value["files"]:
        _keys(row, {"path", "bytes", "sha256"}, "locked file")
        path = _path(row["path"])
        _require(path not in expected and type(row["bytes"]) is int and 0 < row["bytes"] <= MAX_BYTES,
                 "distinct locked files with bounded integer sizes required")
        _digest(row["sha256"])
        expected[path] = row
        total += row["bytes"]
    _require(list(expected) == sorted(expected) and manifest in expected and total <= MAX_BYTES,
             "locked file inventory must be complete, sorted and within the original byte cap")
    return value, expected


def resolve_module_package(root, manifest, *, entry, target, lockfile=None):
    """Capture exact local packages; return the unchanged module-workspace wire.

    All manifest paths are relative to the caller's single explicit root.
    A supplied lock is enforced before parsing or following any changed file.
    This function does not resolve symbols, admit Core or run a native owner.
    """
    _target(target)
    manifest, entry = _path(manifest), _name(entry, "entry module")
    locked, expected = _checked_lock(lockfile, manifest, entry, target)
    reader = None
    try:
        reader = _FileReader(root, expected)
        packages, visiting, names, ordered, modules, namespaces = {}, set(), {}, [], [], set()

        def visit(path, required=None, depth=0):
            _require(depth < MAX_DEPTH, "package dependency depth exceeds profile")
            _require(path not in visiting, "package dependency cycle: " + path)
            if path in packages:
                package = packages[path]
                _require(required is None or (package["name"], package["version"]) == required,
                         "dependency identity differs from the already captured package")
                return
            _require(len(names) < MAX_PACKAGES, "package count exceeds profile")
            original = reader.read(path)
            value = _document(original, "package manifest")
            _keys(value, {"schema", "name", "version", "modules", "dependencies"}, "package manifest")
            _require(value["schema"] == PACKAGE_SCHEMA, "explicit package-graph.v1 required")
            name, version = _name(value["name"], "package name"), _version(value["version"])
            _require(required is None or (name, version) == required, "declared dependency name/version differs")
            _require(name not in names or names[name] == path, "one package name cannot select multiple providers")
            names[name] = path
            _require(type(value["dependencies"]) is list and len(value["dependencies"]) <= MAX_PACKAGES,
                     "bounded explicit dependencies required")
            _require(type(value["modules"]) is list and 1 <= len(value["modules"]) <= MAX_MODULES,
                     "each package requires bounded explicit modules")
            dependencies, dependency_names = [], set()
            for row in value["dependencies"]:
                _keys(row, {"name", "version", "manifest"}, "package dependency")
                dependency_name = _name(row["name"], "dependency name")
                _require(dependency_name not in dependency_names, "duplicate dependency name")
                dependency_names.add(dependency_name)
                dependencies.append({"name": dependency_name, "version": _version(row["version"]),
                                     "manifest": _path(row["manifest"])})
            dependencies.sort(key=lambda row: (row["name"], row["version"], row["manifest"]))
            visiting.add(path)
            for dependency in dependencies:
                visit(dependency["manifest"], (dependency["name"], dependency["version"]), depth + 1)
            package_modules = []
            for row in value["modules"]:
                _keys(row, {"core", "interface"}, "package module")
                _require(len(modules) < MAX_MODULES, "combined module count exceeds package profile")
                core_path, interface_path = _path(row["core"]), _path(row["interface"])
                core_raw, interface_raw = reader.read(core_path), reader.read(interface_path)
                core, interface = _document(core_raw, "module Core"), _document(interface_raw, "module interface")
                namespace = _name(core.get("module"), "module namespace")
                _require(namespace not in namespaces, "duplicate module namespace in package closure")
                namespaces.add(namespace)
                modules.append({"core": core, "interface": interface})
                package_modules.append({"namespace": namespace, "core": core_path,
                    "core_sha256": sha256(core_raw).hexdigest(), "interface": interface_path,
                    "interface_sha256": sha256(interface_raw).hexdigest()})
            record = {"name": name, "version": version, "manifest": path,
                      "manifest_sha256": sha256(original).hexdigest(),
                      "dependencies": dependencies, "modules": package_modules}
            packages[path] = record
            ordered.append(record)
            visiting.remove(path)

        visit(manifest)
        _require(entry in namespaces, "entry module is absent from the package closure")
        workspace = {"schema": WORKSPACE_SCHEMA, "target": target, "entry": entry, "modules": modules}
        workspace_raw = _wire(workspace)
        # Shape/declared target checks only. The existing native graph remains
        # the only module-symbol resolver and whole-Core admission still follows.
        _, interfaces, _ = _adapt_typed(workspace_raw, target)
        # Package declarations constrain namespace availability only. The
        # native graph still resolves each imported symbol and checks visibility.
        owners = {item["namespace"]: package["name"]
                  for package in ordered for item in package["modules"]}
        direct = {package["name"]: {dependency["name"] for dependency in package["dependencies"]}
                  for package in ordered}
        for interface in interfaces:
            consumer = owners[interface["namespace"]]
            for imported in interface["imports"]:
                provider = owners.get(imported["namespace"])
                _require(provider is not None and
                         (provider == consumer or provider in direct[consumer]),
                         "import namespace is outside the package and its direct dependencies: "
                         + interface["namespace"] + " -> " + imported["namespace"])
        files = [{"path": path, "bytes": len(raw), "sha256": sha256(raw).hexdigest()}
                 for path, (raw, _) in sorted(reader.captured.items())]
        generated_lock = {"schema": LOCK_SCHEMA, "root_manifest": manifest, "entry": entry,
            "target": target, "interface_profile": INTERFACE_PROFILE, "packages": ordered,
            "files": files, "workspace_sha256": sha256(workspace_raw).hexdigest()}
        if locked is not None:
            _require(set(expected) == set(reader.captured), "supplied lock has unused or missing files")
            _require(locked == generated_lock, "supplied lock differs from actual package resolution")
        reader.recheck()
        lock_raw = _wire(generated_lock)
        report = {"schema": RESOLUTION_SCHEMA, "status": "RESOLVED_UNADMITTED",
            "root_manifest": manifest, "target": target, "entry": entry,
            "package_count": len(ordered), "module_count": len(modules),
            "source_bytes": reader.total, "files": files,
            "workspace_sha256": sha256(workspace_raw).hexdigest(),
            "lock_sha256": sha256(lock_raw).hexdigest(),
            "supplied_lock_sha256": None if lockfile is None else sha256(lockfile).hexdigest(),
            "locked": locked is not None, "source_files_rechecked": True,
            "direct_package_dependencies_checked": True,
            "native_graph_invocations": 0, "whole_core_admission_checked": False,
            "execution_authority_granted": False}
        return ModulePackageResolution(workspace_raw, lock_raw, _wire(report),
            tuple((path, raw) for path, (raw, _) in sorted(reader.captured.items())))
    except OSError as error:
        raise ModulePackageRejected("source capture failed: " + str(error)) from error
    finally:
        if reader is not None:
            reader.close()


def link_module_package(root, manifest, *, entry, target, lockfile, native, include_provenance=False):
    """Require a complete lock, then call the existing native graph once."""
    _require(type(lockfile) is bytes, "linking requires original explicit lock bytes")
    resolved = resolve_module_package(root, manifest, entry=entry, target=target, lockfile=lockfile)
    checked, report = link_module_workspace(resolved.workspace_bytes, native=native, target=target,
                                            include_provenance=include_provenance)
    report = {**report, "package_resolution": decode_json(resolved.report_bytes),
              "package_lock_sha256": sha256(resolved.lock_bytes).hexdigest()}
    return checked, report


def module_package_profile():
    return {"profile": "hia.package-graph.local-resolution.v1",
            "package_schema": PACKAGE_SCHEMA, "lock_schema": LOCK_SCHEMA,
            "workspace_schema": WORKSPACE_SCHEMA, "interface_schema": INTERFACE_SCHEMA,
            "targets": [TARGET], "max_packages": MAX_PACKAGES, "max_modules": MAX_MODULES,
            "max_source_bytes": MAX_BYTES, "versions": "exact numeric major.minor.patch",
            "paths": "explicit root-relative POSIX paths; no implicit search or fetching",
            "resolve_api": "hepta.hia_module_package_resolution.resolve_module_package",
            "link_api": "hepta.hia_module_package_resolution.link_module_package",
            "MCP_input_format": "module-workspace-json.v1",
            "MCP_package_filesystem_access": False, "native_graph_resolution_required": True,
            "import_scope": "same package or explicitly declared direct dependency",
            "nominal_type_linking": False, "execution_authority_granted": False}
