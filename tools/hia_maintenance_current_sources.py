"""Explicit source prelude for a current F/D/R maintenance parent reader.

This module admits only source identities and the reviewed Runtime execution
scope. It never invokes a campaign, legacy whole-Runtime reader, business tool,
model, installation, or qualification entry point. A complete outer/Rust/native
receipt reader is still required before constructing any ParentAdmission.

All observations consume the caller's existing absolute deadline. The metadata
of a complete Git tree is distinct from reading its physical file contents:
the fixed Runtime SourceScope and one separately declared lifecycle source
profile choose disjoint Runtime physical inputs. Neither permits traversal.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
import time
import types

SCHEMA = "hepta.hia.maintenance-current-source-selection.v1"
BINDING_SCHEMA = "hepta.hia.maintenance-current-source-prelude.v2"
LIFECYCLE_SOURCE_PATH = "src/mcp/runtime/jobs.rs"
LIFECYCLE_SOURCE_PROFILE = "original-lifecycle-jobs-source-v1"
LIFECYCLE_SOURCE_LIMIT = 4 << 20
SCOPE_PATH = "tests/hia_current_runtime_source_scope.py"
SCOPE_PIN = {
    "bytes": 37271,
    "sha256": "2e3fe4b71339a4a4f7be7f6d746fb406015840ff1844f6ae6ded05935a58794d",
    "git_blob": "f3c1e2715558045b45bc7613c114b3c7982327a7",
    "mode": 0o644,
}
SCOPE_SCHEMA = "hepta.runtime.current-runtime-source-scope.v1"
SCOPE_PROFILE = "current-native-workspace-artifact-execution-closure-v1"
READERS = (
    "hia_native_helper_mcp_integration.py",
    "hia_installed_public_jobs_integration.py",
    "hia_current_native_acceptance.py",
    "hia_current_native_campaign.py",
    "hia_current_native_lifecycle.py",
    "hia_current_rust_native_acceptance.py",
    "hia_current_rust_native_campaign.py",
    "hia_current_bootstrap_distribution.py",
)
_SEAL = object()


def require(ok, message):
    if not ok:
        raise ValueError("E_HIA_MAINTENANCE_CURRENT_SOURCES: " + message)


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode()


def strict_json(raw):
    def pairs(rows):
        result = {}
        for key, value in rows:
            require(key not in result, "duplicate source registration field")
            result[key] = value
        return result
    def nonfinite(_):
        raise ValueError("nonfinite source registration")
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=nonfinite)


def digest(value, width):
    require(type(value) is str and re.fullmatch("[0-9a-f]{" + str(width) + "}", value)
            and value != "0" * width, "complete explicit nonzero source digest")
    return value


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def selection(raw, expected_sha256):
    require(type(raw) is bytes and 0 < len(raw) <= 65536
            and sha256(raw).hexdigest() == digest(expected_sha256, 64),
            "complete externally frozen source selection")
    value = strict_json(raw)
    require(type(value) is dict and set(value) ==
            {"schema", "runtime", "frontend", "distribution", "catalog_sha256"},
            "closed explicit F/D/R source selection")
    require(value["schema"] == SCHEMA and encoded(value) == raw,
            "canonical source selection and explicit current profile")
    for name in ("runtime", "frontend", "distribution"):
        row = value[name]
        require(type(row) is dict and set(row) == {"commit", "tree"},
                "complete separate source commit and tree")
        digest(row["commit"], 40)
        digest(row["tree"], 40)
    require(len({value[name]["commit"] for name in ("runtime", "frontend", "distribution")}) == 3,
            "Runtime, normal source and derived distribution require distinct commits")
    digest(value["catalog_sha256"], 64)
    return value


def canonical_directory(value):
    require(type(value) in (str, type(Path())) or isinstance(value, Path),
            "explicit source root path")
    text = str(value)
    path = Path(text)
    require(path.is_absolute() and text == path.as_posix()
            and not text.startswith("//") and "\0" not in text
            and all(part not in ("", ".", "..") for part in text.split("/")[1:]),
            "canonical absolute source root")
    require(path.resolve(strict=True) == path and stat.S_ISDIR(path.lstat().st_mode),
            "physical no-alias source root")
    return path


def clock(interval):
    require(type(interval) is dict and set(interval) == {"origin_ns", "deadline_ns", "boot_id"}
            and type(interval["origin_ns"]) is int and type(interval["deadline_ns"]) is int
            and 0 <= interval["origin_ns"] < interval["deadline_ns"]
            and interval["deadline_ns"] - interval["origin_ns"] == 180_000_000_000
            and type(interval["boot_id"]) is str
            and re.fullmatch("[0-9a-f-]{36}", interval["boot_id"]),
            "original exact 180 second owner interval")
    current_boot = Path("/proc/sys/kernel/random/boot_id").read_text(encoding="ascii").strip()
    now = time.monotonic_ns()
    require(current_boot == interval["boot_id"]
            and interval["origin_ns"] <= now < interval["deadline_ns"],
            "original source-admission clock expired or changed")
    return now


def stamp(info):
    return [info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_gid,
            info.st_nlink, info.st_size, info.st_mtime_ns, info.st_ctime_ns]


def _parent(path):
    descriptor = os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC)
    chain = [stamp(os.fstat(descriptor))[:5]]
    try:
        for component in path.parts[1:-1]:
            child = os.open(component, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW | os.O_CLOEXEC,
                            dir_fd=descriptor)
            os.close(descriptor)
            descriptor = child
            chain.append(stamp(os.fstat(descriptor))[:5])
        return descriptor, chain
    except BaseException:
        os.close(descriptor)
        raise


def _bootstrap_bytes(runtime):
    """The exact independently pinned SourceScope bootstrap."""
    path = runtime / SCOPE_PATH
    parent, ancestry = _parent(path)
    descriptor = None
    try:
        descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                             dir_fd=parent)
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_uid in {0, os.geteuid()}
                and stat.S_IMODE(before.st_mode) == SCOPE_PIN["mode"]
                and before.st_size == SCOPE_PIN["bytes"], "fixed complete scope bootstrap file")
        chunks, size = [], 0
        while size <= before.st_size:
            part = os.read(descriptor, min(65536, before.st_size + 1 - size))
            if not part:
                break
            chunks.append(part)
            size += len(part)
        raw = b"".join(chunks)
        fresh, current_ancestry = _parent(path)
        try:
            current = os.stat(path.name, dir_fd=fresh, follow_symlinks=False)
        finally:
            os.close(fresh)
        require(stamp(before) == stamp(os.fstat(descriptor)) == stamp(current)
                and current_ancestry == ancestry
                and pin(raw) == {key: SCOPE_PIN[key] for key in ("bytes", "sha256", "git_blob")},
                "scope bootstrap bytes or physical identity changed")
        return raw, {"path": str(path), "physical": stamp(before), "ancestors": ancestry,
                     **SCOPE_PIN}
    finally:
        if descriptor is not None:
            os.close(descriptor)
        os.close(parent)


def _lifecycle_source_bytes(runtime, git_leaf, interval):
    """Read only the original lifecycle producer's fixed jobs.rs input."""
    clock(interval)
    require(type(git_leaf) is dict and set(git_leaf) == {"mode", "kind", "blob"}
            and git_leaf["mode"] == "100644" and git_leaf["kind"] == "blob",
            "fixed lifecycle input must be an ordinary committed source file")
    digest(git_leaf["blob"], 40)
    path = runtime / LIFECYCLE_SOURCE_PATH
    parent, ancestry = _parent(path)
    descriptor = None
    try:
        descriptor = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK | os.O_CLOEXEC,
                             dir_fd=parent)
        before = os.fstat(descriptor)
        require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_uid in {0, os.geteuid()}
                and stat.S_IMODE(before.st_mode) == 0o644
                and 0 < before.st_size <= LIFECYCLE_SOURCE_LIMIT,
                "fixed lifecycle source type, mode, links or original size bound differs")
        chunks, size = [], 0
        while size <= before.st_size:
            clock(interval)
            part = os.read(descriptor, min(65536, before.st_size + 1 - size))
            if not part:
                break
            chunks.append(part)
            size += len(part)
        raw = b"".join(chunks)
        fresh, current_ancestry = _parent(path)
        try:
            current = os.stat(path.name, dir_fd=fresh, follow_symlinks=False)
        finally:
            os.close(fresh)
        require(len(raw) == before.st_size
                and stamp(before) == stamp(os.fstat(descriptor)) == stamp(current)
                and current_ancestry == ancestry
                and pin(raw)["git_blob"] == git_leaf["blob"],
                "fixed lifecycle source Git bytes or physical identity changed")
        clock(interval)
        return raw, {"path": str(path), "relative_path": LIFECYCLE_SOURCE_PATH,
                     "mode": 0o644, "physical": stamp(before), "ancestors": ancestry,
                     **pin(raw)}
    finally:
        if descriptor is not None:
            os.close(descriptor)
        os.close(parent)


def _source_identity(root, expected, interval):
    """Only two exact Git metadata queries; never a worktree/status traversal."""
    observed = {}
    environment = {key: os.environ[key] for key in ("PATH", "LANG", "LC_ALL") if key in os.environ}
    environment.update(GIT_OPTIONAL_LOCKS="0", GIT_NO_LAZY_FETCH="1",
                       GIT_NO_REPLACE_OBJECTS="1", GIT_CONFIG_NOSYSTEM="1",
                       GIT_CONFIG_GLOBAL="/dev/null")
    for label, expression in (("commit", "HEAD"), ("tree", expected["commit"] + "^{tree}")):
        now = clock(interval)
        remaining = min(20.0, (interval["deadline_ns"] - now) / 1e9)
        raw = subprocess.check_output(["git", "--no-replace-objects", "-C", str(root),
                                       "rev-parse", expression], env=environment, timeout=remaining)
        require(re.fullmatch(b"[0-9a-f]{40}\n", raw), "complete source Git metadata")
        observed[label] = raw.decode().strip()
    require(observed == expected, "explicit source HEAD/tree differs")
    clock(interval)
    return observed


def _seal_physical_domains(module, runtime, selected, lifecycle_file):
    """Stat both declared domains after every Git and full-byte auxiliary read."""
    require(type(selected.get("files")) is dict and type(selected.get("directories")) is dict
            and set(selected["files"]) == set(module.SELECTED_PATHS),
            "exact previously captured selected Runtime terminal domain")
    directories = deepcopy(selected["directories"])
    for name in module.SELECTED_PATHS:
        descriptors = module._parent(runtime, name, directories)
        try:
            current = os.stat(name.rsplit("/", 1)[-1], dir_fd=descriptors[-1], follow_symlinks=False)
            require(stamp(current) == selected["files"][name]["physical"],
                    "selected Runtime file changed before supplemental terminal boundary")
        finally:
            for descriptor in reversed(descriptors):
                os.close(descriptor)
    path = runtime / LIFECYCLE_SOURCE_PATH
    descriptor, ancestry = _parent(path)
    try:
        current = os.stat(path.name, dir_fd=descriptor, follow_symlinks=False)
        require(stamp(current) == lifecycle_file["physical"] and ancestry == lifecycle_file["ancestors"],
                "fixed lifecycle source changed before shared terminal boundary")
    finally:
        os.close(descriptor)


def _capture_binding(module, scope, roots, registered, bootstrap, interval):
    clock(interval)
    current = scope.verify()
    require(scope.identity == registered["runtime"]
            and current.get("schema") == SCOPE_SCHEMA and current.get("profile") == SCOPE_PROFILE
            and current.get("physical_scope") == "selected_execution_and_release_inputs_only"
            and current.get("whole_runtime_physical_inventory") is False,
            "reviewed exact Runtime execution scope required")
    metadata_identity, runtime_entries, listing = module.metadata(roots["runtime"],
                                                                 registered["runtime"]["commit"])
    require(metadata_identity == registered["runtime"], "Runtime source selection changed")
    require(LIFECYCLE_SOURCE_PATH not in scope.inventory
            and LIFECYCLE_SOURCE_PATH in runtime_entries,
            "separate lifecycle source domain must remain outside the selected Runtime scope")
    lifecycle_leaf = runtime_entries[LIFECYCLE_SOURCE_PATH]
    _lifecycle_raw, lifecycle_file = _lifecycle_source_bytes(roots["runtime"], lifecycle_leaf, interval)
    boundary = module.source_root_boundary(roots["runtime"],
        (roots["frontend"], roots["distribution"]), runtime_entries)
    hepta = {}
    for name in ("frontend", "distribution"):
        # This proves the domain is distinct before any later full Hepta reader.
        boundary_row = scope.admit_hepta(roots[name], registered[name]["commit"])
        hepta[name] = {"identity": _source_identity(roots[name], registered[name], interval),
                      "root_admission": boundary_row}
    raw, observed = _bootstrap_bytes(roots["runtime"])
    require(observed == bootstrap, "same bootstrap physical file required at terminal boundary")
    require(module.metadata(roots["runtime"], registered["runtime"]["commit"])
            == (metadata_identity, runtime_entries, listing),
            "Runtime HEAD/tree or lifecycle Git leaf changed during source capture")
    terminal_raw, terminal_file = _lifecycle_source_bytes(roots["runtime"], lifecycle_leaf, interval)
    require(terminal_raw == _lifecycle_raw and terminal_file == lifecycle_file,
            "fixed lifecycle source changed before capture terminal boundary")
    _seal_physical_domains(module, roots["runtime"], current, lifecycle_file)
    clock(interval)
    return {
        "schema": BINDING_SCHEMA, "selection": deepcopy(registered), "scope_bootstrap": observed,
        "runtime_scope": current, "source_roots": boundary, "hepta": hepta,
        "lifecycle_source": {"profile": LIFECYCLE_SOURCE_PROFILE,
            "runtime": deepcopy(registered["runtime"]), "git_leaf": deepcopy(lifecycle_leaf),
            "file": lifecycle_file, "covered_by_selected_runtime_scope": False,
            "source_executed_by_this_reader": False, "complete_bytes_read": True},
        "full_hepta_bytes_authenticated_here": False,
        "whole_runtime_physical_inventory": False, "parent_qualified": False,
        "both_declared_domains_physically_sealed_after_last_metadata": True,
        "outer_rust_native_receipt_readback_still_required": True,
    }


class CurrentParentSources:
    """Live source-only observation; intentionally no MCP command or parent grant."""
    def __init__(self, seal, module, scope, roots, registered, bootstrap, interval, binding):
        require(seal is _SEAL, "source prelude must come from actual complete capture")
        self._module, self._scope, self._roots = module, scope, roots
        self._selection, self._bootstrap = deepcopy(registered), deepcopy(bootstrap)
        self._interval, self._binding = deepcopy(interval), deepcopy(binding)
        self._failed = False
        self.measurements = []

    @property
    def binding(self):
        require(not self._failed, "source observation was invalidated")
        return deepcopy(self._binding)

    @property
    def runtime_inventory(self):
        """The actual captured selected files, never a whole Runtime inventory."""
        require(not self._failed, "source observation was invalidated")
        return deepcopy(self._scope.inventory)

    def lifecycle_source_bytes(self):
        """Separate fixed-file read, with original metadata and terminal custody."""
        self.check_files()
        try:
            expected = self._binding["lifecycle_source"]
            raw, observed = _lifecycle_source_bytes(self._roots["runtime"], expected["git_leaf"], self._interval)
            require(observed == expected["file"], "fixed lifecycle input changed after capture")
            self.check_files()
            return raw
        except BaseException:
            self._failed = True
            raise

    def check_files(self):
        require(not self._failed, "source observation was invalidated")
        started = clock(self._interval)
        try:
            observed = _capture_binding(self._module, self._scope, self._roots, self._selection,
                                        self._bootstrap, self._interval)
            require(observed == self._binding, "source prelude changed since first capture")
            return deepcopy(observed)
        except BaseException:
            self._failed = True
            raise
        finally:
            self.measurements.append({"started_ns": started, "ended_ns": time.monotonic_ns(),
                                      "scope": "source-only-no-parent-qualification"})

    def load_reader(self, name):
        require(type(name) is str and name in READERS, "only explicit captured pure-reader module")
        self.check_files()
        try:
            module = self._scope.load(name)
            self.check_files()
            return module
        except BaseException:
            self._failed = True
            raise


def capture_current_sources(*, registration_raw, registration_sha256, runtime_source,
                            frontend_source, distribution_source, owner_interval):
    """Capture only the safe source prelude under the original cell owner."""
    started = clock(owner_interval)
    registered = selection(registration_raw, registration_sha256)
    roots = {name: canonical_directory(value) for name, value in (
        ("runtime", runtime_source), ("frontend", frontend_source),
        ("distribution", distribution_source))}
    require(sys.flags.isolated and sys.dont_write_bytecode and not sys.flags.optimize
            and sys.platform == "linux" and os.uname().machine == "x86_64",
            "original isolated Linux source observation required")
    raw, bootstrap = _bootstrap_bytes(roots["runtime"])
    module = types.ModuleType("_hia_maintenance_explicit_runtime_source_scope")
    module.__file__ = str(roots["runtime"] / SCOPE_PATH)
    module.__package__ = ""
    exec(compile(raw, module.__file__, "exec"), module.__dict__)
    clock(owner_interval)
    scope = module.SourceScope.capture(roots["runtime"], registered["runtime"]["commit"])
    binding = _capture_binding(module, scope, roots, registered, bootstrap, owner_interval)
    result = CurrentParentSources(_SEAL, module, scope, roots, registered, bootstrap, owner_interval, binding)
    result.measurements.append({"started_ns": started, "ended_ns": time.monotonic_ns(),
                                "scope": "source-only-no-parent-qualification"})
    return result
