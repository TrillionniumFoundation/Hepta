"""Prepare one source observer around the admitted R7/D411 native package.

This is an independent Python observer, not a member of the native wheel.
Only tracked public D411 files are copied. The unchanged D411 resource installer
then installs eight products from the already admitted parent package. There
is no compiler, model, policy, solver, network operation, or fallback here.
"""
from __future__ import annotations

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

RUNTIME = "f6bfebbd3d69686d44c6914d5bf6587f66bb1369"
RUNTIME_TREE = "d7609b2323df06536f2a377127a91d26f5180ec3"
HEPTA = "411a4d71180e28af61da57d07e668673f335c651"
HEPTA_TREE = "0d027632a4f016272a422d98f392b1a02e9f54bf"
SOURCE_COUNT = 8995
INSTALLER = "tools/hia_ndu_release_members.py"
INSTALLER_PIN = {"bytes": 11563, "sha256": "b49816360fc99cd1ccd5f6bd6a9230157067773bed74ec7db561242baeaba33b"}
POLICY = "hepta/hia_ndu_native_policy.py"
POLICY_SHA = "5102db32159d6383dee34135a25418dfee0511b84bd480d286e450895f616d2a"
SOURCE_LIMIT = 256 << 20
TOTAL_SOURCE_LIMIT = 2 << 30
SELF = Path(__file__).resolve(strict=True)
SELF_BYTES = SELF.read_bytes()


def require(value, message):
    if not value:
        raise ValueError("production observer: " + message)


def encoded(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False,
                      separators=(",", ":"), allow_nan=False).encode() + b"\n"


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def remaining(deadline_ns):
    require(type(deadline_ns) is int and deadline_ns > time.monotonic_ns(),
            "existing absolute preparation deadline expired")
    return (deadline_ns - time.monotonic_ns()) / 1e9


def _stamp(value, *, access=False):
    fields = ("st_dev", "st_ino", "st_mode", "st_uid", "st_gid", "st_nlink",
              "st_size", "st_mtime_ns", "st_ctime_ns")
    if access:
        fields += ("st_atime_ns",)
    return tuple(getattr(value, name) for name in fields)


def _canonical(path):
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path,
            "canonical existing absolute path required")
    return path


def _read(path, maximum=SOURCE_LIMIT, mode=None):
    path = Path(path)
    require(path.is_absolute() and path.parent.resolve(strict=True) == path.parent,
            "input parent is aliased")
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
            and before.st_uid == os.getuid() and 0 <= before.st_size <= maximum,
            "owned bounded single-link ordinary input required")
    if mode is not None:
        require(stat.S_IMODE(before.st_mode) == mode, "input mode differs")
    descriptor = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_CLOEXEC
                         | os.O_NONBLOCK | os.O_NOATIME)
    try:
        require(_stamp(os.fstat(descriptor), access=True) == _stamp(before, access=True),
                "input changed before descriptor admission")
        chunks, size = [], 0
        while True:
            chunk = os.read(descriptor, min(1 << 20, before.st_size + 1 - size))
            if not chunk:
                break
            chunks.append(chunk)
            size += len(chunk)
            require(size <= before.st_size, "input grew during read")
        require(size == before.st_size and _stamp(before, access=True) ==
                _stamp(os.fstat(descriptor), access=True) == _stamp(path.lstat(), access=True),
                "input bytes, metadata, or named identity changed")
        return b"".join(chunks), _stamp(before)
    finally:
        os.close(descriptor)


def _relative(name):
    require(type(name) is str and name and not name.startswith("/")
            and all(part not in ("", ".", "..", ".git") for part in name.split("/"))
            and "\x00" not in name and str(Path(name)) == name,
            "noncanonical tracked or resource path")
    return name


def _parse_tree(raw, expected_count):
    require(type(raw) is bytes and raw.endswith(b"\0"), "complete NUL-terminated Git tree required")
    result = {}
    for record in raw[:-1].split(b"\0"):
        metadata, separator, name = record.partition(b"\t")
        require(separator == b"\t", "malformed Git tree record")
        fields = metadata.decode("ascii").split(" ")
        require(len(fields) == 3, "malformed Git tree metadata")
        mode, kind, blob = fields
        name = _relative(name.decode("utf-8"))
        require(name not in result and kind == "blob" and mode in ("100644", "100755")
                and re.fullmatch("[0-9a-f]{40}", blob), "unsupported or duplicate Git member")
        result[name] = {"git_mode": mode, "git_blob": blob}
    require(len(result) == expected_count, "complete tracked source denominator differs")
    return result


def _git_tree(source, deadline_ns):
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "GIT_CONFIG_NOSYSTEM": "1",
           "GIT_CONFIG_GLOBAL": "/dev/null", "GIT_OPTIONAL_LOCKS": "0",
           "GIT_NO_REPLACE_OBJECTS": "1", "GIT_NO_LAZY_FETCH": "1",
           "GIT_TERMINAL_PROMPT": "0"}
    prefix = ["/usr/bin/git", "--no-replace-objects", "-c", "core.fsmonitor=false",
              "-c", "core.hooksPath=/dev/null", "-C", str(source)]
    actual = subprocess.check_output(prefix + ["rev-parse", "HEAD", "HEAD^{tree}"],
                                     env=env, timeout=remaining(deadline_ns)).decode().splitlines()
    require(actual == [HEPTA, HEPTA_TREE], "physical source is not the exact D411 commit/tree")
    raw = subprocess.check_output(prefix + ["ls-tree", "-r", "-z", "--full-tree", HEPTA],
                                  env=env, timeout=remaining(deadline_ns))
    return _parse_tree(raw, SOURCE_COUNT)


def _write(path, raw, mode):
    path = Path(path)
    path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
    require(path.parent.resolve(strict=True) == path.parent, "output parent is aliased")
    with path.open("xb") as stream:
        stream.write(raw)
        stream.flush()
        os.fchmod(stream.fileno(), mode)
        os.fsync(stream.fileno())
    actual, identity = _read(path, max(1, len(raw)), mode)
    require(actual == raw, "new complete output differs")
    return identity


def _copy_tracked(source, destination, entries, deadline_ns):
    destination.mkdir(mode=0o700, exist_ok=False)
    result, total = {}, 0
    for name, expected in sorted(entries.items()):
        remaining(deadline_ns)
        _relative(name)
        require(set(expected) == {"git_mode", "git_blob"}
                and expected["git_mode"] in ("100644", "100755"), "source entry shape differs")
        mode = int(expected["git_mode"], 8) & 0o777
        raw, original = _read(source / name, SOURCE_LIMIT, mode)
        blob = sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        require(blob == expected["git_blob"], "physical source differs from the complete Git blob")
        total += len(raw)
        require(total <= TOTAL_SOURCE_LIMIT, "complete source exceeds its preparation bound")
        copied = _write(destination / name, raw, mode)
        require(original[:2] != copied[:2], "source copy borrowed its original inode")
        again, identity = _read(source / name, SOURCE_LIMIT, mode)
        require(again == raw and identity == original, "source changed while copied")
        result[name] = {**expected, **pin(raw), "mode": mode,
                        "source_identity": list(original), "observer_identity": list(copied)}
    return result


def _read_manifest_member(root, name, row, identity_key=None):
    raw, identity = _read(root / name, max(1, row["bytes"]), row["mode"])
    require(pin(raw) == {key: row[key] for key in ("bytes", "sha256")},
            "complete manifest member changed")
    if identity_key is not None:
        require(list(identity) == row[identity_key], "manifest member physical identity changed")
    if "git_blob" in row:
        require(sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["git_blob"],
                "manifest member Git identity changed")
    return raw


def _check_tree(root, expected_files):
    wanted_files = set(expected_files)
    wanted_dirs = {"."}
    for name in wanted_files:
        _relative(name)
        wanted_dirs.update(parent.as_posix() for parent in Path(name).parents)
    actual_files, actual_dirs = set(), set()
    for current, directories, files in os.walk(root, followlinks=False):
        base = Path(current)
        identity = base.lstat()
        require(stat.S_ISDIR(identity.st_mode) and not stat.S_ISLNK(identity.st_mode)
                and identity.st_uid == os.getuid(), "observer directory is not owned ordinary storage")
        actual_dirs.add("." if base == root else base.relative_to(root).as_posix())
        for name in directories:
            require(not (base / name).is_symlink(), "observer directory is a symlink")
        for name in files:
            path = base / name
            identity = path.lstat()
            require(stat.S_ISREG(identity.st_mode) and identity.st_nlink == 1
                    and identity.st_uid == os.getuid(), "observer member is not owned single-link storage")
            actual_files.add(path.relative_to(root).as_posix())
    require(actual_files == wanted_files and actual_dirs == wanted_dirs,
            "observer contains missing or additional files/directories")


def _load_installer(root, inventory):
    raw = _read_manifest_member(root, INSTALLER, inventory[INSTALLER], "observer_identity")
    require(pin(raw) == INSTALLER_PIN, "unchanged D411 NDU installer required")
    module = types.ModuleType("hia_production_original_d411_ndu_installer")
    module.__file__ = str(root / INSTALLER)
    exec(compile(raw, module.__file__, "exec", dont_inherit=True), module.__dict__)
    require(module.SELF_BYTES == raw and module.SELF == root / INSTALLER,
            "executed resource installer does not belong to the source copy")
    return module


def _resource_plan(installer, root, inventory):
    leaf = _read_manifest_member(root, installer.LEAF_CONTRACT,
                                 inventory[installer.LEAF_CONTRACT], "observer_identity")
    rank = _read_manifest_member(root, installer.RANK_CONTRACT,
                                 inventory[installer.RANK_CONTRACT], "observer_identity")
    products = installer.expected_members(leaf, rank)
    require(len(products) == 8, "all eight original NDU products required")
    source_pins = {}
    for contract in (json.loads(leaf), json.loads(rank)):
        for name, digest in contract["source_files"].items():
            _relative(name)
            require(name not in source_pins or source_pins[name] == digest,
                    "original NDU source contracts disagree")
            source_pins[name] = digest
    require(len(source_pins) == 89 and POLICY not in source_pins,
            "original 89-source native domain differs")
    resources = {**source_pins, installer.LEAF_CONTRACT: sha256(leaf).hexdigest(),
                 installer.RANK_CONTRACT: sha256(rank).hexdigest(), POLICY: POLICY_SHA}
    require(len(resources) == 92, "91 original data resources plus executed native policy required")
    for name, digest in resources.items():
        require(name in inventory and inventory[name]["sha256"] == digest,
                "D411 physical source does not satisfy the original NDU contract")
    return resources, products


def _validate_parent(parent, adapter_module, expected_adapter_sha256):
    require(isinstance(adapter_module, types.ModuleType)
            and type(parent) is getattr(adapter_module, "ParentBinding", None),
            "an actual original adapter ParentBinding is required")
    require(type(expected_adapter_sha256) is str and re.fullmatch("[0-9a-f]{64}", expected_adapter_sha256),
            "complete frozen adapter SHA256 is required")
    raw, identity = _read(_canonical(adapter_module.__file__), 2 << 20)
    require(sha256(raw).hexdigest() == expected_adapter_sha256, "executed adapter source pin differs")
    expected = {"runtime": {"commit": RUNTIME, "tree": RUNTIME_TREE},
                "hepta": {"commit": HEPTA, "tree": HEPTA_TREE}}
    require(parent.report.get("status") == "ADMITTED_ORIGINAL_INSTALLATION"
            and parent.report.get("sources") == expected, "complete original common installation is not admitted")
    require(parent.source == _canonical(parent.source) and parent.runtime == _canonical(parent.runtime)
            and parent.depot == _canonical(parent.depot), "original parent path is aliased")
    package = parent.admission["package"]
    require(type(package) is dict and set(package) == {"path", "bytes", "sha256"}
            and re.fullmatch("[0-9a-f]{64}", package["sha256"])
            and type(package["bytes"]) is int and package["bytes"] > 0,
            "original mode-8 package authority is incomplete")
    require(parent.depot.name == package["sha256"]
            and parent.package_digests.get(Path(package["path"])) == package["sha256"],
            "observer must use the actual selected parent package and depot")
    parent.unchanged()
    return package, raw, identity


class ObserverBinding:
    """A complete source copy and eight products from one admitted package."""

    def __init__(self, parent, root, inventory, resources, native_members,
                 package_pin, report, report_path, captured, adapter_module):
        self.parent, self.root = parent, root
        self.package = root / "hepta"
        self.inventory, self.resources, self.native_members = inventory, resources, native_members
        self.package_sha256 = package_pin["sha256"]
        self.source_identity = {"commit": HEPTA, "tree": HEPTA_TREE}
        self.report, self.report_path = report, report_path
        self._captured, self._adapter = captured, adapter_module
        self._expected_files = set(inventory) | set(resources) | set(native_members)

    def unchanged(self):
        self.parent.unchanged()
        require(self.parent.report.get("status") == "ADMITTED_ORIGINAL_INSTALLATION",
                "parent installation admission changed")
        manifest_path = self.report_path.parent / "source-inventory.json"
        require(encoded(self.inventory) == self._captured[manifest_path][0],
                "in-memory source inventory differs from its complete frozen document")
        if self.report_path in self._captured:
            require(encoded(self.report) == self._captured[self.report_path][0],
                    "in-memory observer receipt differs from its complete frozen document")
        for path, (raw, identity) in self._captured.items():
            actual, now = _read(path, max(1, len(raw)))
            require(actual == raw and now == identity, "observer preparation or authority input changed")
        for name, row in self.inventory.items():
            _read_manifest_member(self.parent.source, name, row, "source_identity")
            _read_manifest_member(self.root, name, row, "observer_identity")
        for name, row in {**self.resources, **self.native_members}.items():
            _read_manifest_member(self.root, name, row, "observer_identity")
        _check_tree(self.root, self._expected_files)


def _publish_report(report_path, report, binding=None):
    report_raw = encoded(report)
    report_identity = _write(report_path, report_raw, 0o600)
    if binding is not None:
        binding._captured[report_path] = (report_raw, report_identity)


def prepare_observer(parent_binding, output, *, adapter_module,
                     expected_adapter_sha256, deadline_ns):
    started = time.monotonic_ns()
    remaining(deadline_ns)
    require(sys.platform == "linux" and os.uname().machine == "x86_64"
            and os.geteuid() != 0 and sys.flags.isolated == 1
            and sys.dont_write_bytecode and not sys.flags.optimize,
            "non-root Linux x86-64 Python -I -B observer preparation required")
    package_pin, adapter_raw, adapter_identity = _validate_parent(
        parent_binding, adapter_module, expected_adapter_sha256)
    parent = parent_binding
    own, own_identity = _read(SELF, 2 << 20)
    require(own == SELF_BYTES, "executed observer preparer changed")
    output = Path(output)
    excluded = (parent.source, parent.runtime, parent.parent_path.parent,
                parent.output, parent.depot, parent.installation)
    require(output.is_absolute() and output.parent.resolve(strict=True) == output.parent
            and not os.path.lexists(output) and all(
                output != old and old not in output.parents and output not in old.parents for old in excluded),
            "fresh observer output must be outside all original input roots")
    remaining(deadline_ns)
    output.mkdir(mode=0o700, exist_ok=False)
    root = output / "observer"
    report_path = output / "PREPARATION.json"
    report = {"schema": "hepta.hia.production-native-policy-observer.v1", "status": "HOLD",
              "sources": parent.report["sources"], "parent": parent.report["parent"],
              "package": package_pin, "observer_root": str(root), "preparer": pin(own),
              "adapter": pin(adapter_raw), "started_monotonic_ns": started,
              "absolute_deadline_ns": deadline_ns, "source_git_directory_copied": False,
              "claims": {"observer_is_native_wheel_member": False, "model_calls": 0,
                         "MCP_calls": 0, "native_rebuilds": 0, "policy_executions": 0,
                         "comparison_qualified": False, "parent_execution_reused_as_new_execution": False}}
    binding = None
    try:
        entries = _git_tree(parent.source, deadline_ns)
        inventory = _copy_tracked(parent.source, root, entries, deadline_ns)
        installer = _load_installer(root, inventory)
        resource_names, products = _resource_plan(installer, root, inventory)
        resources = {}
        for name, digest in sorted(resource_names.items()):
            remaining(deadline_ns)
            raw = _read_manifest_member(root, name, inventory[name], "observer_identity")
            require(sha256(raw).hexdigest() == digest, "complete data resource differs")
            target = "hepta/_data/" + name
            mode = inventory[name]["mode"]
            identity = _write(root / target, raw, mode)
            resources[target] = {**pin(raw), "mode": mode, "source": name,
                                 "observer_identity": list(identity)}
        for public, row in products.items():
            remaining(deadline_ns)
            raw = parent.keep(parent.depot / public, 16 << 20, row["mode"])
            require(pin(raw) == {key: row[key] for key in ("bytes", "sha256")},
                    "same-package native product differs from its original contract")
        parent.unchanged()
        remaining(deadline_ns)
        installation = installer.install(parent.depot, root / "hepta")
        require(installation == {"schema": "hepta.hia.ndu-resource-install.v1",
                "products": products, "source_count": 89, "whole_native_delivery_qualified": False,
                "component_installation": True}, "original resource installer returned another scope")
        native_members = {}
        for public, row in products.items():
            remaining(deadline_ns)
            target = "hepta/" + row["resource"]
            raw, identity = _read(root / target, 16 << 20, row["mode"])
            require(pin(raw) == {key: row[key] for key in ("bytes", "sha256")},
                    "installed observer native member changed")
            native_members[target] = {**row, "public": public, "source": str(parent.depot / public),
                                      "package_sha256": package_pin["sha256"],
                                      "observer_identity": list(identity)}
        manifest = encoded(inventory)
        manifest_identity = _write(output / "source-inventory.json", manifest, 0o600)
        captured = {SELF: (own, own_identity), Path(adapter_module.__file__): (adapter_raw, adapter_identity),
                    output / "source-inventory.json": (manifest, manifest_identity)}
        report.update(source_identity={"commit": HEPTA, "tree": HEPTA_TREE},
            source_inventory={"path": str(output / "source-inventory.json"), **pin(manifest),
                              "files": len(inventory), "bytes_copied": sum(r["bytes"] for r in inventory.values())},
            original_ndu_source_count=89, data_resource_count=92, data_resources=resources,
            native_members=native_members, resource_installation=installation)
        binding = ObserverBinding(parent, root, inventory, resources, native_members,
                                  package_pin, report, report_path, captured, adapter_module)
        binding.unchanged()
        remaining(deadline_ns)
        report["status"] = "ADMITTED_SAME_PACKAGE_OBSERVER"
        return binding
    except BaseException as exc:
        report.update(status="FAIL", error={"type": type(exc).__name__, "message": str(exc)})
        raise
    finally:
        report["elapsed_ns"] = time.monotonic_ns() - started
        report["cost_scope"] = "entire preparation wall time; count once outside both arm cells"
        _publish_report(report_path, report, binding)
