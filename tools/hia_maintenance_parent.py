"""Read the exact 7fb/b0 installed Rust parent before maintenance dispatch.

This observer never builds, installs, starts a native service, or calls a model.
The successful outer report is an explicitly supplied authority, not a substitute
for reading its complete physical source, release, cold and installed inputs.
Every callback currently repeats that read. Its measured cost is charged to the
caller's existing deadline; there is no stamp-only cache or performance claim.

The qualification's mutable job and slot trees are not immutable code inputs.
New jobs therefore do not change this binding, while all original code/config,
receipt bytes, modes, inode identities and directory ancestry stay fixed.
"""
from __future__ import annotations

import base64
from copy import deepcopy
from dataclasses import dataclass, field
from hashlib import sha1, sha256
import importlib.abc
import importlib.machinery
import importlib.util
import json
import os
from pathlib import Path
import re
import signal
import stat
import subprocess
import sys
import time


SCHEMA = "hepta.hia.maintenance-qualified-parent.v3"
SOURCES = {
    "runtime": {"commit": "7fb905c5446d693ec89c00ef1dd31796af6e3357",
                "tree": "d8c44b26700f7b605c8b85dd3ca1acbf32cf834c"},
    "hepta": {"commit": "b0dd70ffeb9faf3190257f13b1ecac966e357c10",
              "tree": "8039ff62c9faa32389578313c3dedf38d4759100"},
}
CATALOG_SHA256 = "bc2f7371ba118e25a99b76f4cd81ac99417e061ab4cf21c75f51ebc13efd7b26"
RELEASE_MANIFEST = {"bytes": 21401, "sha256":
    "3cebdfbeb59f5b538f1f82cc9bf4961be90276325b1267dc73fd276b6a96bf61"}
RELEASE_ARCHIVE = {"bytes": 11039204, "sha256":
    "2e1b11a13b5e7dbd83493618f550003442a3de36af5cd52ca78d5f00c259f9fb"}
RUST_IMAGE = {"bytes": 24764968, "sha256":
    "8ed7b5df5d62865d6390d8c9bf5f775187fd1c054c87a470a4830f7500d09c60"}
HIA_TOOLS = frozenset(("hia_adopt", "hia_artifact", "hia_candidate", "hia_context",
    "hia_describe", "hia_emit", "hia_evaluate", "hia_inspect", "hia_read",
    "hia_rollback", "hia_verify"))
ENVIRONMENT = {"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8",
               "LC_ALL": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"}
MAX_OBJECT = 512 << 20
MAX_REPORT = 64 << 20
READ_SECONDS = 180


def require(ok, message):
    if not ok:
        raise ValueError("E_HIA_MAINTENANCE_PARENT: " + message)


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def strict_json(raw):
    def unique(pairs):
        result = {}
        for key, value in pairs:
            require(key not in result, "duplicate JSON field")
            result[key] = value
        return result
    def invalid(value):
        raise ValueError("nonfinite JSON value: " + value)
    return json.loads(raw, object_pairs_hook=unique, parse_constant=invalid)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def content(value):
    require(type(value) is dict and type(value.get("bytes")) is int
            and 0 <= value["bytes"] <= MAX_OBJECT
            and type(value.get("sha256")) is str
            and re.fullmatch("[0-9a-f]{64}", value["sha256"]) is not None,
            "complete physical content pin")
    return {key: value[key] for key in ("bytes", "sha256")}


def file_stamp(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def directory_identity(info):
    # Mutable children do not change the identity of their immutable ancestor.
    return [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid]


class PhysicalInputs:
    """Read full bytes through nofollow descriptors and re-open named ancestry.

    Leaf and scoped directory ctime are additional ABA checks, never substitutes
    for full byte reads. Shared ancestors outside the explicitly fixed roots
    retain nofollow identity checks, so unrelated tasks may create siblings.
    Only named mutable job containers may gain children inside a fixed root.
    """
    def __init__(self, fixed_roots=()):
        self.files = {}
        self.parents = {}
        self.directories = {}
        self.fixed_roots = tuple(Path(path) for path in fixed_roots)
        self.mutable_children = set()
        self.read_bytes = 0
        self.reads = 0

    def allow_new_jobs(self, *directories):
        for path in map(Path, directories):
            require(any(path.is_relative_to(root) and path != root for root in self.fixed_roots)
                    and str(path) not in self.parents and str(path) not in self.directories,
                    "mutable job container must be declared before its immutable receipts")
            self.mutable_children.add(str(path))

    def _directory_stamp(self, path, info):
        if str(path) not in self.mutable_children and any(
                path.is_relative_to(root) for root in self.fixed_roots):
            return file_stamp(info)
        return directory_identity(info)

    def _remember_parents(self, parents):
        for name, identity in parents.items():
            require(name not in self.parents or self.parents[name] == identity,
                    "immutable directory ancestor changed: " + name)
            self.parents[name] = identity

    def _parent(self, path):
        require(path.is_absolute() and all(part not in (".", "..") for part in path.parts),
                "absolute canonical physical input")
        descriptor = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)
        seen = {"/": self._directory_stamp(Path("/"), os.fstat(descriptor))}
        current = Path("/")
        try:
            for part in path.parts[1:-1]:
                following = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW
                                    | os.O_CLOEXEC, dir_fd=descriptor)
                os.close(descriptor)
                descriptor = following
                current /= part
                info = os.fstat(descriptor)
                require(stat.S_ISDIR(info.st_mode), "non-directory input ancestor")
                seen[str(current)] = self._directory_stamp(current, info)
            return descriptor, seen
        except BaseException:
            os.close(descriptor)
            raise

    def read(self, path, maximum=MAX_OBJECT, *, mode=None, single_link=True):
        path = Path(path)
        parent, before_parents = self._parent(path)
        descriptor = None
        try:
            descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK
                                 | os.O_CLOEXEC, dir_fd=parent)
            before = os.fstat(descriptor)
            require(stat.S_ISREG(before.st_mode) and before.st_uid in {0, os.geteuid()}
                    and before.st_mode & 0o022 == 0
                    and (before.st_nlink == 1 or not single_link)
                    and 0 <= before.st_size <= maximum, "unsafe immutable input: " + str(path))
            require(mode is None or stat.S_IMODE(before.st_mode) == mode,
                    "immutable input mode changed: " + str(path))
            pieces, remaining = [], before.st_size
            while remaining:
                part = os.read(descriptor, min(remaining, 1 << 20))
                require(bool(part), "short immutable input")
                pieces.append(part)
                remaining -= len(part)
            require(not os.read(descriptor, 1), "immutable input grew")
            after = os.fstat(descriptor)
            fresh, after_parents = self._parent(path)
            try:
                named = os.stat(path.name, dir_fd=fresh, follow_symlinks=False)
            finally:
                os.close(fresh)
            require(file_stamp(before) == file_stamp(after) == file_stamp(named)
                    and before_parents == after_parents, "immutable path changed during full read")
            raw = b"".join(pieces)
            row = {**pin(raw), "mode": stat.S_IMODE(before.st_mode),
                   "physical": file_stamp(before), "single_link": single_link}
            name = str(path)
            require(name not in self.files or self.files[name] == row,
                    "immutable bytes, mode or physical identity changed: " + name)
            self.files[name] = row
            self._remember_parents(before_parents)
            self.reads += 1
            self.read_bytes += len(raw)
            return raw
        finally:
            if descriptor is not None:
                os.close(descriptor)
            os.close(parent)

    def expected(self, path, expected, *, mode=None, single_link=True):
        wanted = content(expected)
        raw = self.read(path, max(1, wanted["bytes"]), mode=mode, single_link=single_link)
        require(pin(raw) == wanted, "complete immutable content differs: " + str(path))
        return raw

    def names(self, path):
        path = Path(path)
        require(str(path) not in self.mutable_children,
                "mutable job names are not an immutable code inventory")
        descriptor, parents = self._parent(path / "inventory-only")
        try:
            before = file_stamp(os.fstat(descriptor))
            names = sorted(os.listdir(descriptor))
            after = file_stamp(os.fstat(descriptor))
            require(before == after, "directory changed during complete name capture")
        finally:
            os.close(descriptor)
        fresh, current = self._parent(path / "inventory-only")
        try:
            require(before == file_stamp(os.fstat(fresh)) and parents == current
                    and names == sorted(os.listdir(fresh)), "directory changed during named readback")
        finally:
            os.close(fresh)
        self._remember_parents(parents)
        row = {"physical": before, "names": names}
        require(str(path) not in self.directories or self.directories[str(path)] == row,
                "complete immutable directory inventory changed")
        self.directories[str(path)] = row
        return set(names)

    def terminal(self):
        for name, row in list(self.files.items()):
            self.expected(Path(name), row, mode=row["mode"], single_link=row["single_link"])
        for name in list(self.directories):
            self.names(Path(name))

    def binding(self):
        inventory = {"files": self.files, "parents": self.parents,
                     "directories": self.directories,
                     "mutable_job_containers": sorted(self.mutable_children)}
        return {"files": len(self.files), "bytes": sum(row["bytes"] for row in self.files.values()),
                "inventory_sha256": sha256(encoded(inventory)).hexdigest()}


def git(root, *arguments):
    environment = {**ENVIRONMENT, "GIT_OPTIONAL_LOCKS": "0", "GIT_NO_LAZY_FETCH": "1",
        "GIT_CONFIG_NOSYSTEM": "1", "GIT_CONFIG_GLOBAL": "/dev/null"}
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(root),
                                    *arguments], env=environment, timeout=20)


def source_inventory(root, expected, audit):
    require(git(root, "rev-parse", "HEAD").decode().strip() == expected["commit"]
            and git(root, "rev-parse", "HEAD^{tree}").decode().strip() == expected["tree"],
            "source HEAD/tree differs from the explicit 7fb/b0 pair")
    raw_tree = git(root, "ls-tree", "-r", "-z", expected["commit"])
    result = {}
    for entry in raw_tree.split(b"\0"):
        if not entry:
            continue
        metadata, path_raw = entry.split(b"\t", 1)
        mode, kind, blob = metadata.split(b" ")
        name = path_raw.decode("utf-8")
        require(kind == b"blob" and mode in (b"100644", b"100755")
                and name and not name.startswith("/")
                and all(part not in ("", ".", "..") for part in name.split("/"))
                and name not in result, "complete ordinary tracked source inventory")
        raw = audit.read(root / name, mode=0o755 if mode == b"100755" else 0o644)
        actual = sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        require(actual == blob.decode(), "physical source differs from complete Git blob: " + name)
        info = audit.files[str(root / name)]["physical"]
        result[name] = {**pin(raw), "git_blob": actual, "mode": stat.S_IMODE(info[2]),
                       "device": info[0], "inode": info[1], "mtime_ns": info[7], "ctime_ns": info[8]}
    require(result, "empty source inventory")
    require(git(root, "rev-parse", "HEAD").decode().strip() == expected["commit"],
            "source changed during inventory")
    return result


def import_source_inventory(root, inventory, audit):
    """Admit the original complete import domain before executing any reader.

    This bootstrap uses the already checked full Git inventory, not code loaded
    from the repository to be checked. Its result is later compared with the
    unchanged original common reader's import inventory.
    """
    tracked_directories = {name.split("/", 1)[0] for name in inventory if "/" in name}
    subtrees = {"hepta", "tools", "deploy", "tests"}
    root_names = audit.names(root)
    for name in sorted(root_names):
        path = root / name
        if name.isidentifier() and path.is_dir():
            require(not path.is_symlink(), "source package is a symbolic link")
            if name not in {"target", "build", "dist"}:
                initializer = any(item.startswith("__init__.")
                    and Path(item).suffix.lower() in {".py", ".pyc", ".pyo", ".so", ".pyd"}
                    for item in audit.names(path))
                if name not in tracked_directories or initializer:
                    subtrees.add(name)
    tracked = {name: row for name, row in inventory.items() if name.endswith(".py")
               and ("/" not in name or name.split("/", 1)[0] in subtrees)}
    candidates = [root / name for name in root_names if not (root / name).is_dir()]
    for name in sorted(subtrees):
        directory = root / name
        require(not directory.is_symlink(), "source import directory is a symbolic link")
        if directory.is_dir():
            audit.names(directory)
            candidates.extend(directory.rglob("*"))
    actual = {}
    for path in candidates:
        require(not path.is_symlink(), "source import path is a symbolic link")
        if path.is_dir():
            audit.names(path)
            continue
        require(path.suffix.lower() not in {".pyc", ".pyo", ".so", ".pyd"},
                "compiled Python cache or extension shadow before any reader execution")
        if path.suffix == ".py":
            name = path.relative_to(root).as_posix()
            require(name in tracked, "untracked importable Python source")
            raw = audit.expected(path, tracked[name], mode=tracked[name]["mode"])
            actual[name] = sha256(raw).hexdigest()
    require(set(actual) == set(tracked), "complete Python source inventory differs before execution")
    return {"files": len(actual), "source_sha256": sha256(encoded(actual)).hexdigest()}


class CapturedSourceLoaders:
    """Capture nested spec/SourceFileLoader execution, including custom names.

    Patching the loader's method also covers existing FileFinder loader tables;
    replacing only sys.meta_path or the class name would leave that route open.
    The change is scoped to this isolated read-only worker and the two admitted
    repositories. System interpreter modules keep their original loaders.
    """
    def __init__(self, roots, audit):
        self.roots, self.audit = tuple(roots), audit
        self.previous = None

    def source(self, path):
        path = Path(path).absolute()
        physical = path.resolve(strict=True)
        for root, inventory in self.roots:
            if path.is_relative_to(root) or physical.is_relative_to(root):
                require(path == physical and path.is_relative_to(root),
                        "nested source loader used an alias")
                name = path.relative_to(root).as_posix()
                require(name.endswith(".py") and name in inventory, "untracked nested executable source")
                row = inventory[name]
                raw = self.audit.expected(path, row, mode=row["mode"])
                require(sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["git_blob"],
                        "nested executable source Git blob differs")
                return raw
        return None

    def compiled_shadow(self, path):
        path = Path(path).absolute()
        physical = path.resolve(strict=True)
        require(not any(path.is_relative_to(root) or physical.is_relative_to(root)
                        for root, _ in self.roots), "nested sourceless or extension source loader is forbidden")

    def __enter__(self):
        require(self.previous is None, "source loader custody already entered")
        file_loader = importlib.machinery.SourceFileLoader
        byte_loader = importlib.machinery.SourcelessFileLoader
        extension_loader = importlib.machinery.ExtensionFileLoader
        previous = (file_loader.get_code, byte_loader.get_code, extension_loader.create_module)
        self.previous = previous
        def get_code(loader, fullname):
            raw = self.source(loader.path)
            if raw is not None:
                return compile(raw, loader.path, "exec")
            return previous[0](loader, fullname)
        def byte_code(loader, fullname):
            self.compiled_shadow(loader.path)
            return previous[1](loader, fullname)
        def extension(loader, spec):
            self.compiled_shadow(loader.path)
            return previous[2](loader, spec)
        file_loader.get_code = get_code
        byte_loader.get_code = byte_code
        extension_loader.create_module = extension
        return self

    def __exit__(self, *_):
        if self.previous is not None:
            (importlib.machinery.SourceFileLoader.get_code,
             importlib.machinery.SourcelessFileLoader.get_code,
             importlib.machinery.ExtensionFileLoader.create_module) = self.previous
            self.previous = None


def captured_module(root, relative, inventory, audit, name):
    require(relative in inventory, "untracked reader source")
    row = inventory[relative]
    raw = audit.expected(root / relative, row, mode=row["mode"])
    require(sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["git_blob"],
            "reader Git blob differs")
    spec = importlib.util.spec_from_file_location(name, root / relative)
    module = importlib.util.module_from_spec(spec)
    require(name not in sys.modules, "foreign reader module was already imported")
    sys.modules[name] = module
    try:
        exec(compile(raw, str(root / relative), "exec"), module.__dict__)
    except BaseException:
        sys.modules.pop(name, None)
        raise
    return module


class CapturedImports(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """Select admitted full source buffers; never read Python bytecode caches."""
    def __init__(self, root, inventory, audit):
        self.root, self.inventory, self.audit = root, inventory, audit

    def find_spec(self, fullname, path=None, target=None):
        if fullname not in {"tools", "hepta"} and not fullname.startswith(("tools.", "hepta.")):
            return None
        relative = fullname.replace(".", "/")
        package, module = relative + "/__init__.py", relative + ".py"
        if package in self.inventory:
            spec = importlib.util.spec_from_loader(fullname, self, is_package=True)
            spec.loader_state = package
        elif module in self.inventory:
            spec = importlib.util.spec_from_loader(fullname, self, is_package=False)
            spec.loader_state = module
        else:
            require(any(name.startswith(relative + "/") for name in self.inventory),
                    "untracked source import: " + fullname)
            spec = importlib.util.spec_from_loader(fullname, self, is_package=True)
            spec.loader_state = None
        spec.origin = str(self.root / (spec.loader_state or relative))
        if spec.submodule_search_locations is not None:
            spec.submodule_search_locations[:] = [str(self.root / relative)]
        return spec

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        relative = module.__spec__.loader_state
        if relative is None:
            return
        row = self.inventory[relative]
        raw = self.audit.expected(self.root / relative, row, mode=row["mode"])
        module.__file__ = str(self.root / relative)
        exec(compile(raw, module.__file__, "exec"), module.__dict__)


def qualified_tools(rust_report, catalog_raw):
    """Bind the complete real listing to its original correlated wire result."""
    listing = rust_report.get("tools_list")
    require(type(listing) is list and listing
            and all(type(row) is dict and type(row.get("name")) is str and row["name"]
                    for row in listing), "complete original Rust tools/list is required")
    mapping = {row["name"]: row for row in listing}
    require(len(mapping) == len(listing), "duplicate original tool name")
    catalog = strict_json(catalog_raw)
    expected = {row["name"]: row for row in catalog["tools"]}
    require(set(expected) == HIA_TOOLS and len(catalog["tools"]) == 11
            and {name for name in mapping if name.startswith("hia_")} == HIA_TOOLS,
            "original catalog must have exactly the eleven HIA business tools")
    for name, row in expected.items():
        require(all(encoded(mapping[name].get(key)) == encoded(row[key])
                    for key in ("inputSchema", "outputSchema")), "original business schema differs")
    matches = []
    for session in rust_report.get("transport_sessions", []):
        require(type(session) is dict and session.get("returncode") == 0,
                "original Rust process did not close successfully")
        pending, cursor, cursors = None, None, set()
        for event in session.get("protocol", []):
            request, response = event.get("request", {}), event.get("response", {})
            if request.get("method") != "tools/list" or "id" not in response:
                continue
            require(type(request.get("id")) in {str, int}
                    and type(request["id"]) is type(response["id"])
                    and request["id"] == response["id"], "tools/list wire response has another identity")
            require(request.get("jsonrpc") == response.get("jsonrpc") == "2.0"
                    and "error" not in response
                    and type(response.get("result")) is dict
                    and type(response["result"].get("tools")) is list,
                    "incomplete or changed original tools/list response")
            if pending is None:
                require(request.get("params") == {}, "original tool listing omitted its first page")
                pending, cursors = [], set()
            else:
                require(request.get("params") == {"cursor": cursor}, "original tool-list cursor differs")
            pending.extend(response["result"]["tools"])
            cursor = response["result"].get("nextCursor")
            require(cursor is None or type(cursor) is str, "invalid original tool-list cursor")
            if cursor:
                require(cursor not in cursors and len(cursors) < 1024, "repeated original tool-list page")
                cursors.add(cursor)
            else:
                matches.append(pending)
                pending = None
        require(pending is None, "original tools/list pagination is incomplete")
    require(matches and all(encoded(value) == encoded(listing) for value in matches),
            "reported complete listing differs from the original real wire")
    return [deepcopy(mapping[name]) for name in sorted(mapping) if name not in HIA_TOOLS]


def _commands(parent, acceptance, installed_manifest, binding, config_path, binary):
    require(parent.get("configuration", {}).get("path") == str(config_path)
            and parent["configuration"].get("only_state_dir_changed") is True,
            "original Rust configuration path differs")
    return [str(binary), "mcp", "--path", str(acceptance), "--runtime-config", str(config_path),
            "--hia-controller-manifest", str(installed_manifest),
            "--hia-controller-sha256", binding["controller_manifest_sha256"]]


def validate_outer(value):
    checks = {"complete_same_source_private_rust_release_admitted",
              "native_complete_consumer_passed", "rust_complete_consumer_passed",
              "terminal_sources_parent_and_release_unchanged"}
    claims = {"same_source_installed_rust_native_mcp_recovery": True,
        "real_fresh_agent": False, "final_loaded_candidate_bytes_proved": False,
        "general_runtime_host_replacement": False, "NDU_advantage_qualified": False,
        "historical_F_D_qualified": False, "production_activated": False}
    require(type(value) is dict
            and value.get("schema") == "hepta.runtime.current-rust-native-campaign.v1"
            and value.get("status") == "PASS" and value.get("cleanup_errors") == []
            and value.get("sources") == SOURCES and value.get("claims") == claims
            and set(value.get("checks", {})) == checks
            and all(value["checks"][key] is True for key in checks),
            "the exact complete original outer campaign has not passed")
    release = value.get("private_rust_release", {})
    require(content(release.get("archive")) == RELEASE_ARCHIVE
            and content(release.get("manifest")) == RELEASE_MANIFEST
            and release.get("source_commit") == SOURCES["runtime"]["commit"]
            and release.get("source_tree") == SOURCES["runtime"]["tree"],
            "outer campaign selected another official private Rust release")


def _retained_images(campaign, native, installed, audit):
    rows = native.get("installed_images")
    require(type(rows) is dict and set(rows) == set(installed["roles"])
            | {"hia-agent-worker", "worker.json", "hia-mcp-service"},
            "complete original installed-image export")
    directory = campaign / "native/installed-images"
    require(audit.names(directory) == set(rows) | {"manifest.json"},
            "retained native image inventory changed")
    manifest = strict_json(audit.read(directory / "manifest.json", MAX_REPORT, mode=0o600))
    require(manifest == rows, "original retained-image manifest changed")
    for name, expected in rows.items():
        raw = audit.expected(directory / name, expected, mode=0o400)
        require(audit.read(Path(expected["original_path"])) == raw,
                "retained native image no longer equals its actual installed input")


def _lifecycle_images(campaign, source, runtime, value, parent_pin, installed, lifecycle, audit):
    require(value.get("schema") == "hepta.runtime.current-native-published-job-lifecycle.v1"
            and value.get("status") == "PASS" and value.get("cleanup_errors") == []
            and value.get("sources") == SOURCES
            and content(value.get("parent")) == parent_pin
            and value.get("installed_binding") == installed, "original full lifecycle identity")
    names = {"same_source_parent_package_compiler_cold_and_installation_read_back",
        "original_full_launch_producer_with_installed_images",
        "original_full_cancel_producer_with_installed_images",
        "rpc_cancellation_preserves_published_job_then_exact_artifact_completion",
        "installed_native_cancel_requires_original_terminal_and_witness",
        "crash_restart_reuses_original_live_job_and_completed_response",
        "final_original_jobs_sources_and_installed_bytes_read_back"}
    require(set(value.get("checks", {})) == names
            and all(value["checks"][name] is True for name in names
                    if not name.startswith("original_full_")), "complete original lifecycle checks")
    for name in ("actual_public_rpc_cancellation_after_publication",
                 "actual_installed_native_durable_cancellation", "actual_public_same_key_crash_recovery"):
        require(value.get("claims", {}).get(name) is True, "original lifecycle claim is incomplete")
    watched = value.get("watched_complete_inputs")
    require(type(watched) is dict and watched, "complete original lifecycle input pins")
    for name, row in watched.items():
        audit.expected(Path(name), row["pin"], mode=row["mode"])
    corpus = strict_json(audit.read(source / lifecycle.LAUNCH_CORPUS, 4 << 20))
    original_names = sorted({row["name"] for row in corpus["rows"]})
    runtime_pin = sha256(audit.read(runtime / "src/mcp/runtime/jobs.rs", 4 << 20)).hexdigest()
    for label in ("launch", "cancel"):
        actual = strict_json(audit.read(campaign / "native/lifecycle" / ("original-" + label)
                                       / "result.json", MAX_REPORT))
        checked = (lifecycle.validate_launch_report(actual, original_names, installed["roles"], runtime_pin)
                   if label == "launch" else
                   lifecycle.validate_cancel_report(actual, installed["roles"], runtime_pin))
        require(checked == value["checks"]["original_full_" + label + "_producer_with_installed_images"],
                "original lifecycle producer receipt changed")


def _published_jobs(rows, kind, configuration, installation, public, consumer, audit):
    """Re-read original published requests, terminal bytes, witnesses and streams.

    Local controller state and the set of later jobs are deliberately mutable.
    Each original terminal receipt remains bound to its original immutable
    request digest and owner directory. No status query or cancellation is run.
    """
    require(type(rows) is dict and rows, "original published jobs are missing")
    remote_jobs = Path(configuration["hosts"][consumer.HOST]["remote_state_dir"]) / "jobs"
    for name, row in rows.items():
        identifier = name.removesuffix(".json") if kind == "native" else name
        require(type(identifier) is str and re.fullmatch(r"[A-Za-z0-9_.-]{1,160}", identifier)
                and identifier not in {".", ".."} and type(row) is dict and "error" not in row,
                "original published job identity is incomplete")
        directory = remote_jobs / identifier
        record = row["record"]
        require(record.get("id") == identifier and record.get("host") == consumer.HOST
                and record.get("executable") == str(installation / "hia-agent-worker")
                and record.get("cwd") == str(installation)
                and record.get("remote_job_dir") == str(directory),
                "original completed job escaped its installed authority")
        if kind == "rust":
            require(row.get("directory") == str(directory), "Rust original owner directory differs")
            observed, expected_request = row["observation"], row["request"]
            expected_terminal, expected_witness = row["terminal"], row["witness"]
        elif kind == "native":
            observed, expected_request = row["observed"], None
            expected_terminal, expected_witness = row["terminal"], None
        else:
            require(kind == "lifecycle", "unknown immutable job receipt domain")
            original = row["terminal_readback"]
            observed, expected_request = original["observation"], original["request"]
            expected_terminal, expected_witness = original["terminal_bytes"], original["witness_bytes"]
        if kind != "rust":
            query = consumer.job_query(record, configuration, installation,
                                       configuration["hosts"][consumer.HOST]["ssh_target"])
            require(query == row["query"] and query["job_dir"] == str(directory),
                    "original job query changed installed authority")
        request_raw = audit.read(directory / "request.json", 16 << 20, mode=0o600)
        request = strict_json(request_raw)
        require(request.get("request_digest") == record.get("request_digest")
                and type(request.get("request_digest")) is str
                and re.fullmatch("[0-9a-f]{64}", request["request_digest"]),
                "original request digest differs from its durable report")
        if expected_request is not None:
            require(pin(request_raw) == content(expected_request), "original request bytes changed")
        if kind != "rust":
            require(all(request.get(key) == value for key, value in query.items()),
                    "original owner request differs from its complete query")
        terminal_raw = audit.expected(directory / "exit.json", expected_terminal, mode=0o600)
        witness_raw = audit.read(directory / "exit.witness.json", 1 << 20, mode=0o600)
        witness = strict_json(witness_raw)
        if expected_witness is not None:
            require(pin(witness_raw) == content(expected_witness), "original terminal witness bytes changed")
        else:
            require(witness == row["witness"], "original terminal witness changed")
        terminal = public.validate_witness(request, terminal_raw, witness, identifier)
        public.validate_observation(observed, identifier)
        require(terminal["exit_code"] == observed["exit_code"], "original published outcome differs")
        if kind == "lifecycle":
            require(terminal == row["terminal_readback"]["terminal"], "original lifecycle terminal changed")
        streams = {key: audit.read(directory / (key + ".log"), MAX_REPORT, mode=0o600)
                   for key in ("stdout", "stderr")}
        public.validate_output_counts(terminal, streams)


def _rust_process_receipts(campaign, report, command, binary, audit):
    executions, sessions = report.get("rust_executions"), report.get("transport_sessions")
    require(type(executions) is list and len(executions) == 3
            and type(sessions) is list and len(sessions) == 3,
            "the original three actual Rust process lifetimes are incomplete")
    info = audit.files[str(binary)]["physical"]
    identifiers = []
    for execution, session in zip(executions, sessions):
        identifier = execution.get("pid")
        require(type(identifier) is int and identifier > 0 and session.get("pid") == identifier
                and execution.get("command") == command
                and execution.get("actual_proc_exe") == RUST_IMAGE
                and execution.get("device") == info[0] and execution.get("inode") == info[1]
                and session.get("returncode") == 0,
                "original actual Rust image, argv or successful lifetime differs")
        identifiers.append(identifier)
        retained = session["stderr"]
        name = retained["path"]
        require(type(name) is str and Path(name).name == name and name not in {".", ".."},
                "original Rust stderr capture path differs")
        audit.expected(campaign / "rust" / name, retained)
    require(len(set(identifiers)) == 3, "original restart reused one Rust process")


def _read_parent(request):
    require(type(request) is dict and set(request) == {
        "runtime_source", "hepta_source", "campaign", "outer_sha256", "observer_sha256"},
        "closed parent-reader request")
    for name in ("outer_sha256", "observer_sha256"):
        require(type(request[name]) is str and re.fullmatch("[0-9a-f]{64}", request[name]) is not None,
                "explicit full parent and observer digests")
    require(sys.platform == "linux" and os.uname().machine == "x86_64"
            and sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize,
            "original Linux x86-64 isolated source-reader profile")
    started = time.monotonic_ns()
    runtime, source, campaign = (Path(request[name]) for name in
                                 ("runtime_source", "hepta_source", "campaign"))
    require(all(path.is_absolute() and path.resolve(strict=True) == path
                and path.is_dir() for path in (runtime, source, campaign)),
            "existing canonical source and campaign directories")
    require(all(not one.is_relative_to(two) and not two.is_relative_to(one)
                for one, two in ((runtime, source), (runtime, campaign), (source, campaign))),
            "independent original source and campaign roots")
    audit = PhysicalInputs((runtime, source, campaign))
    observer_raw = audit.read(Path(__file__), 1 << 20)
    require(sha256(observer_raw).hexdigest() == request["observer_sha256"], "reader source changed")
    outer_raw = audit.read(campaign / "report.json", MAX_REPORT, mode=0o600)
    require(sha256(outer_raw).hexdigest() == request["outer_sha256"], "original outer report digest differs")
    outer = strict_json(outer_raw)
    validate_outer(outer)

    inventories = {"runtime": source_inventory(runtime, SOURCES["runtime"], audit),
                   "hepta": source_inventory(source, SOURCES["hepta"], audit)}
    original_inventory = audit.expected(campaign / "complete-source-inventory.json",
                                         outer["complete_source_inventory"], mode=0o600)
    require(strict_json(original_inventory) == inventories,
            "original complete source bytes, modes or physical custody changed")
    imports = [import_source_inventory(root, inventories[key], audit)
               for root, key in ((source, "hepta"), (runtime, "runtime"))]
    source_loaders = CapturedSourceLoaders(((source, inventories["hepta"]),
                                           (runtime, inventories["runtime"])), audit)
    source_loaders.__enter__()
    loaded = {}
    for key, name in (("outer", "hia_current_rust_native_campaign.py"),
                      ("rust", "hia_current_rust_native_acceptance.py"),
                      ("common", "hia_native_helper_mcp_integration.py"),
                      ("native", "hia_current_native_campaign.py"),
                      ("consumer", "hia_current_native_acceptance.py"),
                      ("public", "hia_installed_public_jobs_integration.py"),
                      ("lifecycle", "hia_current_native_lifecycle.py")):
        loaded[key] = captured_module(runtime, "tests/" + name, inventories["runtime"], audit,
                                      "_hia_maintenance_parent_" + key)
    reader, rust, common, native, consumer, public, lifecycle = (loaded[key] for key in
        ("outer", "rust", "common", "native", "consumer", "public", "lifecycle"))
    require(imports == [common.source_import_inventory(root) for root in (source, runtime)],
            "original and bootstrap full source import admissions differ")
    require(not any(name in {"tools", "hepta"} or name.startswith(("tools.", "hepta."))
                    for name in sys.modules), "foreign repository module preceded source admission")
    finder = CapturedImports(source, inventories["hepta"], audit)
    sys.meta_path.insert(0, finder)
    try:
        from tools.hia_cold_compiler import read_cold_build_inputs
        from tools.hia_native_cold_chain import collection_members
        from tools.qualify_hia_native_default_distribution import producer_inputs

        acceptance = campaign / "native/acceptance"
        parent_raw = audit.expected(acceptance / "report.json", outer["parent_acceptance"], mode=0o600)
        parent = lifecycle.validate_parent(strict_json(parent_raw), SOURCES["runtime"]["commit"],
                                           SOURCES["hepta"]["commit"])
        native_raw = audit.expected(campaign / "native/report.json", outer["native_report"], mode=0o600)
        native_report = strict_json(native_raw)
        reader.native_result(native_report, SOURCES, native.PROFILE)
        rust_raw = audit.expected(campaign / "rust/report.json", outer["rust_report"], mode=0o600)
        rust_report = strict_json(rust_raw)
        reader.rust_result(rust_report, SOURCES, pin(parent_raw), RELEASE_MANIFEST)
        require(rust_report.get("source_imports") == imports
                and strict_json(audit.expected(campaign / "rust/complete-source-inventory.json",
                    rust_report["complete_source_inventory"], mode=0o600)) == inventories,
                "original Rust source admission changed")
        native.acceptance_parent(parent, SOURCES, CATALOG_SHA256)
        selected = native.candidate(strict_json(audit.read(runtime / native.PIN_PATH, 1 << 20)))
        require(selected == {**SOURCES["hepta"], "catalog_sha256": CATALOG_SHA256},
                "committed current candidate selector differs")
        catalog_raw = audit.read(source / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json", 1 << 20)
        catalogs = native.catalogs(selected, catalog_raw,
            audit.read(runtime / "src/mcp/hia_tool_catalog.json", 1 << 20),
            audit.read(runtime / "deploy/contracts/hepta-hia-agent-native-v1.json", 1 << 20))
        require(catalogs == outer["catalogs"] == native_report["catalogs"], "original complete catalog bindings differ")

        release_root = campaign / "release"
        release_manifest_path = release_root / "hepta-runtime/manifest.json"
        release_raw = audit.expected(release_manifest_path, RELEASE_MANIFEST, mode=0o644)
        release = strict_json(release_raw)
        release_files = rust.private_rust_release(release, SOURCES["runtime"],
            sha256(audit.read(runtime / "Cargo.lock")).hexdigest(),
            [name for name in inventories["runtime"] if name.startswith("deploy/")])
        expected_release = {"hepta-runtime/" + name: row for name, row in release_files.items()}
        expected_release["hepta-runtime/manifest.json"] = {**RELEASE_MANIFEST, "mode": "0644"}
        require(reader.release_inventory(release_root, expected_release, audit.read)
                == outer["private_rust_release"]["members"], "complete original private release changed")
        for name, row in release_files.items():
            raw = audit.expected(release_manifest_path.parent / name, row, mode=int(row["mode"], 8))
            if name.startswith("deploy/"):
                require(raw == audit.read(runtime / name), "installed deploy member differs from source")
        binary = release_manifest_path.parent / "bin/hepta-runtime"
        audit.expected(binary, RUST_IMAGE, mode=0o755)
        require(content(rust_report["private_rust_release"]["runtime_image"]) == RUST_IMAGE,
                "the original Rust consumer used another image")

        default_raw = audit.expected(acceptance / "default-distribution/result.json", parent["public_default_report"])
        cases = consumer.validate_default_report(strict_json(default_raw), SOURCES["hepta"]["commit"])
        physical = parent.get("distribution_inputs")
        require(type(physical) is list and len(physical) == 2, "both complete original physical native distributions")
        cold_inputs = []
        for case, selected_distribution in zip(cases, physical):
            folder = acceptance / "default-distribution" / case["name"]
            construction = folder / "work-0/release"
            receipt_raw = audit.expected(construction / "distribution.json", selected_distribution["native_receipt"])
            receipt = strict_json(receipt_raw)
            stages = consumer.validate_distribution_receipt(receipt, source, construction)
            audit.expected(construction / "build.json", case["native_build_report"])
            for stage in stages:
                if stage["executed"]:
                    for field_name in ("stdout", "stderr", "receipt"):
                        field_value = stage[field_name]
                        path = Path(field_value["path"])
                        require(path.is_relative_to(construction), "native stage receipt escaped original construction")
                        audit.expected(path, field_value)
                    require(stage["stderr"]["bytes"] == 0, "original native stage stderr")
            cold = acceptance / "default-distribution/omitted/work-0/cold.json"
            require(selected_distribution["cold_report"] == str(cold), "original native cold path differs")
            inputs = read_cold_build_inputs(cold)
            cold_inputs.append(inputs)
            require(inputs.source_head == SOURCES["hepta"]["commit"]
                    and str(inputs.compiler) == selected_distribution["compiler"], "physical cold/compiler source differs")
            for path, raw in inputs.files:
                require(audit.read(path) == raw, "complete physical cold generation changed")
            audit.expected(cold, case["actual_cold"])
            audit.expected(inputs.compiler, case["actual_compiler"])
            wheel = Path(case["actual_native_adapter_calls"][0]["wheel"])
            audit.expected(wheel, case["actual_native_adapter_calls"][0]["wheel_pin"])
            producer_path = construction / "wheel/build.json"
            audit.expected(producer_path, case["native_wheel_report"])
            producer, dispatch, archive, captured = producer_inputs(source, wheel, producer_path, inputs.compiler, cold)
            require(archive["wheel"] == selected_distribution["wheel"], "native wheel physical bytes differ")
            for name, row in captured.items():
                audit.expected(Path(name), row)
            if type(producer.get("dispatch_qualification")) is dict and "path" in producer["dispatch_qualification"]:
                audit.expected(Path(producer["dispatch_qualification"]["path"]), producer["dispatch_qualification"])
            package_path = construction / "release/store.hiapack"
            require(selected_distribution["package"] == str(package_path)
                    and selected_distribution["package_sha256"] == receipt["package"]["sha256"],
                    "the original native package path or identity changed")
            package = audit.expected(package_path, receipt["package"], single_link=False)
            require(pin(package) == content(producer["package"]), "package and wheel producer differ")
            members, _ = collection_members(package, sha256(package).hexdigest())
            require({name: consumer.content(row) for name, row in members.items()}
                    == selected_distribution["members"], "whole native member domain differs")
            depot = folder / "ordinary-depot" / sha256(package).hexdigest()
            require(str(depot) == selected_distribution["depot"]
                    and audit.names(depot) == set(members), "whole installed depot domain differs")
            for name, row in members.items():
                audit.expected(depot / name, row, mode=row["mode"])
            require(audit.read(construction / "installed-rebuild/store.hiapack", single_link=False) == package,
                    "original installed whole-source rebuild bytes changed")
            inputs.unchanged()

        selected_distribution = physical[0]
        base_path = acceptance / "private/input-runtime-config.json"
        base = strict_json(audit.read(base_path, 1 << 20, mode=0o600))
        installation = acceptance / "private/native-installation"
        _, original_config, installed_manifest, installed = public.installed_binding(installation, base, catalog_raw)
        require(installed == parent["installed_binding"] == rust_report["installed_binding"],
                "actual nineteen-role native installation differs")
        audit.read(installed_manifest, 1 << 20)
        for name in ("runtime-config.json", "worker.json", "hia-agent-worker"):
            audit.read(installation / name, MAX_REPORT)
        for name, row in installed["roles"].items():
            audit.expected(Path(installed["controller_directory"]) / name, row)
        receipt = audit.read(acceptance / "native-worker-install.stdout", MAX_REPORT)
        require(public.install_receipt(receipt, selected_distribution["package_sha256"])
                == parent["worker_install_receipt"], "original ordinary Worker installation receipt changed")
        trace_path = acceptance / "native-worker-install.exec.trace"
        audit.read(trace_path, MAX_REPORT)
        require(public.trace_native_install(trace_path, Path(selected_distribution["depot"]) / "hia-worker-install")
                == parent["worker_install_trace"], "complete original native installation trace changed")
        config_path = campaign / "rust/private/runtime-config.json"
        config_raw = audit.expected(config_path, rust_report["configuration"], mode=0o600)
        config = strict_json(config_raw)
        require(config["state_dir"] == str(campaign / "rust/private/controller-state")
                and {key: value for key, value in config.items() if key != "state_dir"}
                == {key: value for key, value in original_config.items() if key != "state_dir"}
                and original_config["hia_worker"]["timeout_seconds"] == 120,
                "the qualified Rust configuration changed installed authority")
        audit.names(Path(installed["controller_directory"]))
        _retained_images(campaign, native_report, installed, audit)
        life_raw = audit.expected(campaign / "native/lifecycle/report.json", native_report["lifecycle_report"], mode=0o600)
        life = strict_json(life_raw)
        _lifecycle_images(campaign, source, runtime, life, pin(parent_raw), installed, lifecycle, audit)
        lifecycle_config_path = campaign / "native/lifecycle/private/runtime-config.json"
        require(life["private_config"]["path"] == str(lifecycle_config_path)
                and life["private_config"]["only_changed_field"] == "state_dir",
                "original lifecycle configuration identity differs")
        lifecycle_config = strict_json(audit.expected(lifecycle_config_path, life["private_config"], mode=0o600))
        require(lifecycle_config["state_dir"] == str(lifecycle_config_path.parent / "controller-state")
                and {key: value for key, value in lifecycle_config.items() if key != "state_dir"}
                == {key: value for key, value in original_config.items() if key != "state_dir"},
                "original lifecycle configuration changed installed authority")
        audit.allow_new_jobs(Path(config["hosts"][consumer.HOST]["remote_state_dir"]) / "jobs")
        _published_jobs(parent["original_native_jobs"], "native", original_config,
                        installation, public, consumer, audit)
        _published_jobs(rust_report["original_rust_native_jobs"], "rust", config,
                        installation, public, consumer, audit)
        _published_jobs(life["final_jobs"], "lifecycle", lifecycle_config,
                        installation, public, consumer, audit)
        auxiliary = qualified_tools(rust_report, catalog_raw)
        require({row["tool"] for row in rust_report["calls"]} == HIA_TOOLS,
                "original actual Rust scenario omitted a business tool")
        command = _commands(rust_report, acceptance, installed_manifest, installed, config_path, binary)
        _rust_process_receipts(campaign, rust_report, command, binary, audit)
        for inputs in cold_inputs:
            inputs.unchanged()
        require(public.installed_binding(installation, base, catalog_raw)[3] == installed,
                "installed images changed after complete admission")
        audit.terminal()
        require([common.source_import_inventory(root) for root in (source, runtime)] == imports,
                "source import closure changed at terminal readback")
        for root, key in ((runtime, "runtime"), (source, "hepta")):
            require(git(root, "rev-parse", "HEAD").decode().strip() == SOURCES[key]["commit"],
                    "source HEAD changed at the terminal boundary")
        binding = {"schema": SCHEMA, "sources": deepcopy(SOURCES), "campaign": str(campaign),
            "outer_report": pin(outer_raw), "native_report": pin(native_raw),
            "acceptance_report": pin(parent_raw), "lifecycle_report": pin(life_raw),
            "rust_report": pin(rust_raw), "catalog": pin(catalog_raw),
            "private_release_manifest": pin(release_raw), "rust_image": deepcopy(RUST_IMAGE),
            "installed_binding": installed, "runtime_configuration": {"path": str(config_path), **pin(config_raw)},
            "complete_tools_list": pin(encoded(rust_report["tools_list"])),
            "auxiliary_inventory": auxiliary, "physical_inputs": audit.binding(),
            "reader_source": pin(observer_raw), "mutable_state_inventory_is_not_code_identity": True,
            "real_fresh_agent_qualified_by_parent": False,
            "final_loaded_candidate_bytes_qualified_by_parent": False,
            "NDU_advantage_qualified_by_parent": False}
        return {"binding": binding, "command": command, "cwd": str(runtime),
                "environment": deepcopy(ENVIRONMENT),
                "catalog_base64": base64.b64encode(catalog_raw).decode(),
                "measurements": {"elapsed_ns": time.monotonic_ns() - started,
                    "complete_bytes_read": audit.read_bytes, "complete_reads": audit.reads,
                    "fixed_file_count": len(audit.files), "full_revalidation": True}}
    finally:
        sys.meta_path.remove(finder)
        source_loaders.__exit__(None, None, None)


BOOTSTRAP = """import json, sys
packet = json.loads(sys.stdin.buffer.read(2097153))
assert set(packet) == {'source', 'source_path', 'request'}
assert isinstance(packet['source'], str) and len(packet['source'].encode()) <= 1048576
globals().update(__file__=packet['source_path'], _BOUND_REQUEST=packet['request'])
exec(compile(packet['source'], packet['source_path'], 'exec'), globals())
"""


def _observe(request, source_raw, deadline_ns):
    remaining = READ_SECONDS
    if deadline_ns is not None:
        require(type(deadline_ns) is int, "original absolute reader deadline")
        remaining = min(remaining, (deadline_ns - time.monotonic_ns()) / 1e9)
    require(remaining > 0, "original parent-admission deadline expired")
    source_path = Path(__file__).absolute()
    audit = PhysicalInputs((source_path.parent,))
    require(audit.read(source_path, 1 << 20) == source_raw, "parent reader changed before dispatch")
    packet = encoded({"source_path": str(source_path), "source": source_raw.decode(), "request": request})
    process = subprocess.Popen([sys.executable, "-I", "-B", "-c", BOOTSTRAP],
        stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
        cwd="/", env=ENVIRONMENT, start_new_session=True)
    try:
        stdout, stderr = process.communicate(packet, timeout=remaining)
    except BaseException:
        if process.poll() is None:
            os.killpg(process.pid, signal.SIGKILL)
        process.communicate(timeout=3)
        raise
    require(len(stdout) <= MAX_REPORT and len(stderr) <= 1 << 20,
            "parent reader output exceeded its bound")
    require(process.returncode == 0 and not stderr, "physical parent reader refused: "
            + stderr.decode("utf-8", errors="backslashreplace")[-3000:])
    if deadline_ns is not None:
        require(time.monotonic_ns() <= deadline_ns, "original deadline elapsed during parent admission")
    audit.terminal()
    result = strict_json(stdout)
    require(type(result) is dict and set(result) == {
        "binding", "command", "cwd", "environment", "catalog_base64", "measurements"},
        "closed parent-reader result")
    return result


@dataclass
class ParentAdmission:
    binding: dict
    command: list[str]
    cwd: str
    environment: dict
    catalog_raw: bytes
    measurements: list[dict] = field(default_factory=list)
    _request: dict = field(default_factory=dict, repr=False)
    _reader_source: bytes = field(default=b"", repr=False)
    _expected: bytes = field(default=b"", repr=False)
    _deadline_ns: int | None = field(default=None, repr=False)

    def check_parent(self):
        observed = _observe(self._request, self._reader_source, self._deadline_ns)
        self.measurements.append(deepcopy(observed["measurements"]))
        require(encoded(observed["binding"]) == self._expected
                and observed["command"] == self.command and observed["cwd"] == self.cwd
                and observed["environment"] == self.environment
                and base64.b64decode(observed["catalog_base64"], validate=True) == self.catalog_raw,
                "complete physical parent changed since admission")
        return deepcopy(observed["binding"])


def admit_parent(*, runtime_source, hepta_source, campaign, outer_sha256, deadline_ns=None):
    source_raw = PhysicalInputs().read(Path(__file__).absolute(), 1 << 20)
    request = {"runtime_source": str(runtime_source), "hepta_source": str(hepta_source),
               "campaign": str(campaign), "outer_sha256": outer_sha256,
               "observer_sha256": sha256(source_raw).hexdigest()}
    observed = _observe(request, source_raw, deadline_ns)
    catalog_raw = base64.b64decode(observed["catalog_base64"], validate=True)
    require(sha256(catalog_raw).hexdigest() == CATALOG_SHA256
            and observed["binding"].get("schema") == SCHEMA
            and observed["environment"] == ENVIRONMENT, "parent admission output profile changed")
    return ParentAdmission(deepcopy(observed["binding"]), list(observed["command"]),
        observed["cwd"], deepcopy(observed["environment"]), catalog_raw,
        [deepcopy(observed["measurements"])], request, source_raw,
        encoded(observed["binding"]), deadline_ns)


if __name__ == "__main__":
    try:
        require("_BOUND_REQUEST" in globals(), "use the explicit read-only admission API")
        sys.stdout.buffer.write(encoded(_read_parent(_BOUND_REQUEST)) + b"\n")
    except BaseException as error:
        print(type(error).__name__ + ": " + str(error), file=sys.stderr)
        raise SystemExit(1)
