"""Current compiler/proof input inventory without importing optional owners.

The ten build roles come from the actual retained contract declaration. They
identify this compiler/verification input domain, not a whole native release.
Every observation uses the existing descriptor-relative source opener and a
fresh stable read. A returned inventory is evidence, never execution authority.
"""
from __future__ import annotations

import ast
from hashlib import sha256
from functools import lru_cache
import json
import os
from pathlib import Path, PurePosixPath
import stat
import sys
from types import ModuleType

from .hia_loaded_source import _open_source_without_symlinks, MAX_SOURCE_BYTES
from .hia_native_admission_io import source_resource_path

PROFILE = "hepta.hia.current-checker-sources.v1"
BUILD_ROLES = (
    "NATIVE_SOURCE_FILES", "SOURCE_BUILD_FILES", "COMPILER_BUILD_FILES",
    "PUBLICATION_BUILD_FILES", "BACKEND_BUILD_FILES", "EMITTER_BUILD_FILES",
    "BYTE_WRAPPER_BUILD_FILES", "MACHINE_OBJECT_BUILD_FILES",
    "EXECUTION_OBSERVATION_BUILD_FILES", "CONTINUATION_BUILD_FILES",
)
CONTRACT = "hepta/hia_agent_contract.py"
PACKAGE = Path(__file__).resolve().parent
ROOT = PACKAGE.parent


class CurrentCheckerSourceRejected(ValueError):
    pass


def _require(condition, message):
    if not condition:
        raise CurrentCheckerSourceRejected("E_HIA_CURRENT_CHECKER_SOURCE: " + message)


def _relative(name):
    _require(type(name) is str and name.isascii() and "\\" not in name,
             "source path must be a relative ASCII name")
    path = PurePosixPath(name)
    _require(not path.is_absolute() and str(path) == name
             and all(part not in ("", ".", "..") for part in name.split("/")),
             "source path is outside the declared root")
    return name


def read_source_record(path):
    """Read even an empty Python package marker without following any symlink."""
    descriptor = _open_source_without_symlinks(Path(path))
    try:
        before = os.fstat(descriptor)
        _require(stat.S_ISREG(before.st_mode) and 0 <= before.st_size <= MAX_SOURCE_BYTES,
                 "input is not a bounded regular source")
        parts, remaining = [], MAX_SOURCE_BYTES + 1
        while remaining:
            chunk = os.read(descriptor, min(65536, remaining))
            if not chunk:
                break
            parts.append(chunk)
            remaining -= len(chunk)
        raw = b"".join(parts)
        after = os.fstat(descriptor)
        fields = ("st_dev", "st_ino", "st_mode", "st_size", "st_mtime_ns", "st_ctime_ns")
        _require(len(raw) == before.st_size
                 and all(getattr(before, name) == getattr(after, name) for name in fields),
                 "source changed during its descriptor read")
        return raw, stat.S_IMODE(before.st_mode)
    finally:
        os.close(descriptor)


def read_source_bytes(path):
    return read_source_record(path)[0]


@lru_cache(maxsize=8)
def _literal_build_roles(raw, role_names):
    """Parse immutable full contract bytes; retain no source or module authority."""
    declared = {}
    for node in ast.parse(raw).body:
        if not isinstance(node, (ast.Assign, ast.AnnAssign)):
            continue
        targets = node.targets if isinstance(node, ast.Assign) else (node.target,)
        for target in targets:
            if not isinstance(target, ast.Name) or target.id not in role_names:
                continue
            _require(target.id not in declared, "duplicate native build role declaration")
            try:
                values = ast.literal_eval(node.value)
            except (ValueError, TypeError, SyntaxError) as error:
                raise CurrentCheckerSourceRejected("native build roles must remain literal tuples") from error
            _require(type(values) is tuple and values, "empty or non-tuple native build role")
            names = tuple(_relative(value) for value in values)
            _require(len(set(names)) == len(names), "duplicate path in native build role")
            _require(all((name.startswith(("examples/hia_bootstrap/", "docs/", "tools/"))
                          or name.startswith("hepta/") and PurePosixPath(name).suffix == ".json")
                         and PurePosixPath(name).suffix in {".hepta", ".hiastd", ".hiadat", ".json", ".S", ".py"}
                         for name in names), "unreviewed native build source kind")
            declared[target.id] = names
    _require(set(declared) == set(role_names), "current native build role inventory differs")
    return tuple((role, declared[role]) for role in role_names)



def build_source_roles(root=ROOT):
    """Freshly read the authority twice; cache only its literal syntax result."""
    root = Path(root)
    raw = read_source_bytes(root / CONTRACT)
    declared = _literal_build_roles(raw, tuple(BUILD_ROLES))
    _require(read_source_bytes(root / CONTRACT) == raw, "build role authority changed")
    return dict(declared)

def build_asset_paths(root=ROOT):
    roles = build_source_roles(root)
    return tuple(dict.fromkeys(name for role in BUILD_ROLES for name in roles[role]))


def _physical(name, *, root=ROOT):
    _relative(name)
    if name.startswith("hepta/"):
        return Path(root) / name
    if Path(root) == ROOT:
        return source_resource_path(__file__, name)
    return Path(root) / name


def _physical_paths(names, *, root=ROOT):
    """Derive one phase's names from a freshly observed resource location.

    Only the common pathname prefix is shared. Every source still has its own
    descriptor-relative, no-follow read. Callers compare the complete path map
    again after their reads and callbacks, so this is not a cached location or
    a retained filesystem capability.
    """
    root = Path(root)
    names = tuple(names)
    _require(all(type(name) is str and name.isascii() and "\\" not in name for name in names),
             "source path must be a relative ASCII name")
    resources = (source_resource_path(__file__, "") if root == ROOT else root)
    return dict(_path_projection(root, resources, names))


@lru_cache(maxsize=32)
def _path_projection(root, resources, names):
    """Reuse only immutable pathname arithmetic after a fresh prefix lookup.

    No descriptor, file observation, manifest, selected owner or admission is
    retained here. The public phase function returns a separate mapping.
    """
    return tuple((name, (root if name.startswith("hepta/") else resources) / _relative(name))
                 for name in names)


def _module_path(module, *, root, captured):
    if module == "hepta":
        candidate = "hepta/__init__.py"
    elif module.startswith("hepta."):
        candidate = module.replace(".", "/") + ".py"
    else:
        return None
    path = Path(root) / candidate
    try:
        if candidate not in captured:
            captured[candidate] = read_source_record(path)
    except FileNotFoundError:
        package = candidate[:-3] + "/__init__.py"
        try:
            if package not in captured:
                captured[package] = read_source_record(Path(root) / package)
        except FileNotFoundError:
            return None
        return package
    return candidate


@lru_cache(maxsize=512)
def _static_import_names(name, raw):
    """Cache only immutable syntax results keyed by full source bytes and name.

    The bounded cache owns no path, physical read, module resolution, role,
    manifest, loaded owner, or executable identity.
    """
    names = []
    module = name[:-3].replace("/", ".")
    package = module if module.endswith(".__init__") else module.rsplit(".", 1)[0]
    if package.endswith(".__init__"):
        package = package[:-9]
    for node in ast.walk(ast.parse(raw)):
        modules = []
        if isinstance(node, ast.Import):
            modules.extend(item.name for item in node.names)
        elif isinstance(node, ast.ImportFrom):
            if node.level:
                parts = package.split(".")
                _require(node.level <= len(parts), "relative import escapes the checker package")
                prefix = ".".join(parts[:len(parts) - node.level + 1])
                imported = prefix + ("." + node.module if node.module else "")
            else:
                imported = node.module or ""
            modules.append(imported)
            if node.module is None or imported == "hepta":
                modules.extend(imported + "." + item.name for item in node.names if item.name != "*")
        names.extend(modules)
    return tuple(names)


def python_source_closure(seeds, *, root=ROOT):
    """Follow actual static package imports, including function-local imports."""
    root = Path(root)
    pending = list(dict.fromkeys(_relative(name) for name in seeds))
    result, captured, resolved = {}, {}, {}
    while pending:
        name = pending.pop()
        if name in result:
            continue
        _require(name.startswith("hepta/") and name.endswith(".py"),
                 "checker Python dependency must belong to its package")
        if name not in captured:
            captured[name] = read_source_record(root / name)
        raw, mode = captured[name]
        result[name] = raw, mode
        for imported in _static_import_names(name, raw):
            if imported not in resolved:
                resolved[imported] = _module_path(imported, root=root, captured=captured)
            selected = resolved[imported]
            if selected is not None and selected not in result:
                pending.append(selected)
    return result


class SourceSnapshot:
    """Before-use and terminal byte custody for one current proof operation."""
    def __init__(self, filenames):
        self.root = ROOT
        seeds = tuple("hepta/" + name for name in filenames)
        seeds += ("hepta/hia_current_checker_sources.py", "hepta/hia_current_checker_identity.py")
        self.roles = build_source_roles(self.root)
        records = python_source_closure(seeds, root=self.root)
        names = (CONTRACT, *(name for role in BUILD_ROLES for name in self.roles[role]))
        paths = _physical_paths(dict.fromkeys((*records, *names)), root=self.root)
        for name in names:
            if name not in records:
                records[name] = read_source_record(paths[name])
        self.raw = {name: record[0] for name, record in records.items()}
        self.modes = {name: record[1] for name, record in records.items()}
        self.physical = {str(paths[name]): name for name in self.raw}
        self.loaded = {}
        self._check_modules()
        _require(_physical_paths(self.raw, root=self.root) == paths,
                 "checker source locations changed during capture")
        # Evidence is a pure projection of this capture, not admission authority.
        # Preserve immutable inputs now; ordinary custody-only callers never
        # need to hash all native sources merely to discard a report.
        self._evidence_roles = tuple((name, tuple(paths)) for name, paths in self.roles.items())
        self._evidence_records = tuple((name, raw, self.modes[name])
                                       for name, raw in sorted(self.raw.items()))
        self._identity_document = None

    @property
    def _identity(self):
        if self._identity_document is None:
            self._identity_document = {
                "profile": PROFILE,
                "build_roles": {name: list(paths) for name, paths in self._evidence_roles},
                "sources": {name: {"sha256": sha256(raw).hexdigest(), "bytes": len(raw),
                                   "mode": mode}
                            for name, raw, mode in self._evidence_records},
                "whole_native_stack_qualified": False,
            }
        return self._identity_document

    def _check_modules(self, *, only=None):
        from . import hia_loaded_source as loaded
        for name, raw in self.raw.items():
            if not name.startswith("hepta/") or not name.endswith(".py"):
                continue
            module_name = name[:-3].replace("/", ".")
            if module_name.endswith(".__init__"):
                module_name = module_name[:-9]
            if only is not None and module_name not in only:
                continue
            module = sys.modules.get(module_name)
            previous = self.loaded.get(module_name)
            if module is None:
                _require(previous is None, "an executed checker dependency disappeared")
                continue
            _require(type(module) is ModuleType, "checker dependency is not its actual module")
            namespace = vars(module)
            path = Path(namespace.get("__file__", ""))
            _require(path.is_absolute() and path == _physical(name, root=self.root),
                     "checker dependency was loaded from another source root: " + module_name)
            if previous is None:
                self.loaded[module_name] = (module, namespace)
            else:
                _require(previous[0] is module and previous[1] is namespace,
                         "checker dependency module was replaced")
            if module_name in loaded._MODULES:
                _require(loaded._module_identity(module_name) == sha256(raw).hexdigest(),
                         "executed checker source differs from its pre-use capture")

    def check(self):
        _require(self.roles == build_source_roles(self.root), "native build role authority changed")
        paths = _physical_paths(self.raw, root=self.root)
        _require({str(path): name for name, path in paths.items()} == self.physical,
                 "checker source locations changed")
        for name, raw in self.raw.items():
            _require(read_source_record(paths[name]) == (raw, self.modes[name]),
                     "checker source changed: " + name)
        self._check_modules()
        _require(_physical_paths(self.raw, root=self.root) == paths,
                 "checker source locations changed during their final reads")

    def source_identity(self, source):
        name = self.physical.get(str(Path(source)))
        _require(name is not None, "selected source is outside the captured checker root")
        _require(read_source_record(Path(source)) == (self.raw[name], self.modes[name]),
                 "selected source changed before native consumption: " + name)
        return name, sha256(self.raw[name]).hexdigest()

    def identity(self):
        self.check()
        return self.digest()

    def digest(self):
        return sha256(json.dumps(self._identity, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


from .hia_loaded_source import register_loaded_module as _register_loaded_source
_register_loaded_source(__name__)
