"""Capture observer imports and the eight NDU members of the qualified parent.

This is a private source/resource adapter, not a Python API from the native
command wheel. It neither builds nor executes a native image. The independent
CurrentParentAdmission must re-read the actual complete Rust/native qualification.
All Python imports, native authority resources, fixed NDU sources and installed
members are then captured from that very source/depot into a fresh directory.
No source checkout, release, installation or package default pin is modified.

stage_support is preparation whose real cost belongs in the study ledger.
read_support is read-only and belongs inside each original cell deadline.
The caller must combine check_files with the original check_parent callback.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha1, sha256
import os
from pathlib import Path
import stat

from tools.hia_maintenance_evidence import write_new
from tools.hia_maintenance_parent import (
    PhysicalInputs, content, encoded, git, pin, strict_json,
)

from tools.hia_maintenance_current_parent import CurrentParentAdmission

SCHEMA = "hepta.hia.maintenance-current-observer-support.v1"
AUTHORITY = "docs/HIA_NATIVE_SOURCE_AUTHORITY.json"
CORE_CONTRACT = "docs/HIA_SELFHOST_CORE_SUPPORT.json"
INSTALLER = "tools/hia_ndu_release_members.py"
LEAF_CONTRACT = "docs/HIA_NATIVE_NDU_EVALUATOR_BUILD.json"
RANK_CONTRACT = "docs/HIA_NATIVE_NDU_RANK_BUILD.json"
NDU_NAMES = (
    ("evaluator", "hia-ndu-evaluator.elf", "_hia_ndu_evaluator.elf", 0o500),
    ("evaluator-contract", "hia-ndu-evaluator-native-build.json", "_hia_ndu_evaluator_build.json", 0o400),
    ("engine", "hia-ndu-rank-engine.bin", "_hia_ndu_rank_engine.bin", 0o400),
    ("context", "hia-ndu-rank-context.bin", "_hia_ndu_rank_context.bin", 0o400),
    ("normalizer", "hia-ndu-normalizer.elf", "_hia_ndu_normalizer.elf", 0o500),
    ("proof", "hia-ndu-public-proof.elf", "_hia_ndu_public_proof.elf", 0o500),
    ("threshold", "hia-ndu-threshold.hiadat", "_hia_ndu_threshold.hiadat", 0o400),
    ("rank-contract", "hia-ndu-rank-build.json", "_hia_ndu_rank_build.json", 0o400),
)


def require(condition, message):
    if not condition:
        raise ValueError("E_HIA_MAINTENANCE_SUPPORT: " + message)


def absolute(value):
    path = Path(value)
    require(path.is_absolute() and ".." not in path.parts, "canonical absolute path")
    return path


def relative(value):
    require(type(value) is str and value and not value.startswith("/")
            and all(part not in ("", ".", "..") for part in value.split("/"))
            and "\\" not in value and "\x00" not in value, "canonical source member")
    return value


def parent_binding(admission):
    require(type(admission) is CurrentParentAdmission, "real complete current ParentAdmission required")
    expected = encoded(admission.binding)
    observed = admission.check_parent()
    require(encoded(observed) == expected == encoded(admission.binding),
            "complete qualified parent changed during observation")
    return deepcopy(observed)


def tree(source, expected):
    require(git(source, "rev-parse", "HEAD").decode().strip() == expected["commit"]
            and git(source, "rev-parse", "HEAD^{tree}").decode().strip() == expected["tree"],
            "observer source is not the qualified parent source")
    raw = git(source, "ls-tree", "-r", "-z", expected["commit"])
    rows = {}
    for entry in raw.split(b"\0"):
        if not entry:
            continue
        metadata, name = entry.split(b"\t", 1)
        mode, kind, blob = metadata.split()
        name = relative(name.decode("utf-8"))
        require(name not in rows and kind == b"blob" and mode in (b"100644", b"100755"),
                "complete ordinary Git source inventory")
        rows[name] = {"git_blob": blob.decode(), "mode": 0o755 if mode == b"100755" else 0o644}
    require(rows, "empty qualified source inventory")
    return raw, rows


class _Inputs:
    def __init__(self, admission, source, output):
        self.admission = admission
        self.parent = parent_binding(admission)
        self.source, self.output = absolute(source), absolute(output)
        require(self.source == absolute(admission._request["hepta_source"]),
                "support must use the actual parent's physical source directory")
        self.campaign = absolute(self.parent["campaign"])
        for protected in (self.source, self.campaign, absolute(admission.cwd)):
            require(not self.output.is_relative_to(protected) and not protected.is_relative_to(self.output),
                    "private support must be disjoint from qualified source and installation")
        self.audit = PhysicalInputs((self.source,))
        self.tree_raw, self.git_rows = tree(self.source, self.parent["sources"]["hepta"])
        self.source_rows = {}
        self.report_path = self.campaign / "native/acceptance/report.json"
        self.report_raw = self.audit.expected(self.report_path, self.parent["acceptance_report"], mode=0o600)
        report = strict_json(self.report_raw)
        physical = report.get("distribution_inputs")
        require(type(physical) is list and len(physical) == 2, "both original native distributions required")
        self.selected = deepcopy(physical[0])
        self.depot = absolute(self.selected["depot"])
        require(self.depot.is_relative_to(self.campaign / "native/acceptance/default-distribution")
                and self.depot.name == self.selected["package_sha256"],
                "NDU inputs must come from the original same-parent ordinary depot")
        self.audit.fixed_roots = (self.source, self.depot)
        installer_raw = self.take(INSTALLER)
        namespace = {"__file__": str(self.source / INSTALLER),
                     "__name__": "_hia_maintenance_bound_ndu_resource_installer"}
        exec(compile(installer_raw, str(self.source / INSTALLER), "exec"), namespace)
        require(namespace["MEMBERS"] == NDU_NAMES, "original eight-member installer inventory changed")
        self.installer = namespace
        leaf, rank = self.take(LEAF_CONTRACT), self.take(RANK_CONTRACT)
        self.members = namespace["expected_members"](leaf, rank)
        require(set(self.members) == {row[1] for row in NDU_NAMES}, "complete eight-member NDU domain")
        for role, public, resource, mode in NDU_NAMES:
            row = self.members[public]
            require(row["role"] == role and row["resource"] == resource and type(row["mode"]) is int
                    and row["mode"] == mode
                    and encoded(content(self.selected["members"][public])) == encoded(content(row)),
                    "NDU contract differs from the actual parent package member")
            self.audit.expected(self.depot / public, row, mode=mode)
        authority = strict_json(self.take(AUTHORITY))
        require(type(authority) is dict and set(authority) == {"schema", "paths"}
                and authority["schema"] == "hepta.hia.native-source-authority.v1"
                and type(authority["paths"]) is list and authority["paths"]
                and authority["paths"] == sorted(set(authority["paths"])),
                "complete original native source authority")
        package_names = {name for name in self.git_rows if name.startswith("hepta/")}
        require("hepta/__init__.py" in package_names and not any(
            "__pycache__" in Path(name).parts or name.endswith((".pyc", ".pyo")) for name in package_names),
            "complete source-owned Python package without bytecode caches")
        resources = set(map(relative, authority["paths"])) | package_names | {
            AUTHORITY, CORE_CONTRACT, LEAF_CONTRACT, RANK_CONTRACT,
            "hepta/hia_ndu_native_policy.py"}
        for contract in (strict_json(leaf), strict_json(rank)):
            require(type(contract["source_files"]) is dict, "complete NDU source contract")
            for name, expected in contract["source_files"].items():
                name = relative(name)
                require(sha256(self.take(name)).hexdigest() == expected, "original NDU source pin differs")
                resources.add(name)
        self.targets = {}
        for name in sorted(package_names):
            self._target(name, name)
        for name in sorted(resources):
            self._target("hepta/_data/" + name, name)
        for role, public, resource, mode in NDU_NAMES:
            name = "hepta/" + resource
            require(name not in self.targets, "source package occupies a selected native resource")
            self.targets[name] = {**content(self.members[public]), "mode": mode,
                                  "origin": {"kind": "same-parent-ndu-member", "public": public, "role": role}}
        self.resource_names = sorted(resources)

    def take(self, name):
        name = relative(name)
        require(name in self.git_rows, "required resource is absent from the qualified Git tree: " + name)
        row = self.git_rows[name]
        raw = self.audit.read(self.source / name, mode=row["mode"])
        require(sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest() == row["git_blob"],
                "complete source bytes differ from the qualified Git blob: " + name)
        self.source_rows[name] = {**pin(raw), **row}
        return raw

    def _target(self, target, source):
        raw = self.take(source)
        row = {**pin(raw), "mode": 0o400, "origin": {"kind": "qualified-source", "path": source}}
        require(target not in self.targets or self.targets[target] == row, "conflicting package source/resource")
        self.targets[target] = row

    def payload(self, row):
        origin = row["origin"]
        if origin["kind"] == "qualified-source":
            return self.take(origin["path"])
        return self.audit.expected(self.depot / origin["public"], row, mode=row["mode"])

    def unchanged(self):
        require(tree(self.source, self.parent["sources"]["hepta"])[0] == self.tree_raw,
                "qualified source Git identity changed")
        self.audit.terminal()
        require(encoded(self.admission.binding) == encoded(self.parent), "parent binding was mutated")


def package_inventory(inputs):
    root = inputs.output / "package"
    audit = PhysicalInputs((root,))
    expected_dirs = {"."}
    for name in inputs.targets:
        expected_dirs.update(str(parent) for parent in Path(name).parents if str(parent) != ".")
    for name in sorted(expected_dirs):
        relative_root = Path(name)
        wanted = {Path(n).relative_to(relative_root).parts[0] for n in inputs.targets
                  if Path(n).is_relative_to(relative_root)}
        require(audit.names(root / name) == wanted, "complete private package name inventory differs: " + name)
    rows = {}
    for name, row in sorted(inputs.targets.items()):
        raw = audit.expected(root / name, row, mode=row["mode"])
        require(raw == inputs.payload(row), "complete private package differs from its actual origin")
        rows[name] = {**row, "physical": audit.files[str(root / name)]["physical"]}
    audit.terminal()
    return audit, rows


def make_binding(inputs, rows, target_audit):
    return {"schema": SCHEMA, "source": deepcopy(inputs.parent["sources"]["hepta"]),
        "source_root": str(inputs.source), "source_tree_inventory": pin(inputs.tree_raw),
        "parent_binding_sha256": sha256(encoded(inputs.parent)).hexdigest(),
        "acceptance_report": {"path": str(inputs.report_path), **pin(inputs.report_raw), "mode": 0o600},
        "selected_distribution": deepcopy(inputs.selected), "package_root": str(inputs.output / "package"),
        "source_inventory": deepcopy(inputs.source_rows), "resource_names": inputs.resource_names,
        "package_inventory": rows, "native_members": deepcopy(inputs.members),
        "original_installer": deepcopy(inputs.source_rows[INSTALLER]),
        "input_physical_inventory": inputs.audit.binding(),
        "package_physical_inventory": target_audit.binding(),
        "source_files_unchanged": True, "complete_physical_readback": True,
        "same_parent_native_resources": True, "native_code_executed_by_this_adapter": False,
        "default_native_pin_modified": False, "whole_cell_qualified": False,
        "independent_audit_qualified": False, "native_ndu_advantage_established": False}


class SupportedPackage:
    def __init__(self, inputs, target_audit, binding, raw):
        self._inputs, self._target_audit = inputs, target_audit
        self._binding, self._raw = deepcopy(binding), raw
        self._manifest_audit = PhysicalInputs()
        self._manifest_audit.expected(inputs.output / "SUPPORT.json", pin(raw), mode=0o400)
        require(self._manifest_audit.names(inputs.output) == {"package", "SUPPORT.json"},
                "private support has unexpected siblings")

    @property
    def package_root(self):
        return self._inputs.output / "package"

    @property
    def ndu_bridge(self):
        return {"binary": str(self.package_root / "hepta/_hia_ndu_evaluator.elf"),
                "build_receipt": str(self.package_root / "hepta/_hia_ndu_evaluator_build.json")}

    @property
    def binding(self):
        return deepcopy(self._binding)

    def check_files(self):
        self._inputs.unchanged()
        self._target_audit.terminal()
        self._manifest_audit.terminal()
        require(make_binding(self._inputs, self._binding["package_inventory"], self._target_audit) == self._binding,
                "complete support binding changed")
        return self.binding


def stage_support(admission, hepta_source, output):
    """Publish one fresh private observer package; never execute its contents."""
    inputs = _Inputs(admission, hepta_source, output)
    parent, unused = inputs.audit._parent(inputs.output)
    try:
        os.mkdir(inputs.output.name, mode=0o700, dir_fd=parent)
    finally:
        os.close(parent)
    package_root = inputs.output / "package"
    package_root.mkdir(mode=0o700)
    for name, row in sorted(inputs.targets.items()):
        if row["origin"]["kind"] != "qualified-source":
            continue
        target = package_root / name
        target.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        write_new(target, inputs.payload(row), mode=row["mode"])
    receipt = inputs.installer["install"](inputs.depot, package_root / "hepta")
    require(receipt["component_installation"] is True
            and receipt["whole_native_delivery_qualified"] is False
            and encoded(receipt["products"]) == encoded(inputs.members),
            "original native resource installer did not complete")
    target_audit, rows = package_inventory(inputs)
    inputs.unchanged()
    require(encoded(parent_binding(admission)) == encoded(inputs.parent), "parent changed after staging")
    binding = make_binding(inputs, rows, target_audit)
    raw = encoded(binding)
    write_new(inputs.output / "SUPPORT.json", raw)
    result = SupportedPackage(inputs, target_audit, binding, raw)
    result.check_files()
    return result


def read_support(admission, hepta_source, output):
    """Re-read every source/member/package byte of existing support, without writes."""
    inputs = _Inputs(admission, hepta_source, output)
    manifest = PhysicalInputs().read(inputs.output / "SUPPORT.json", 64 << 20, mode=0o400)
    declared = strict_json(manifest)
    require(encoded(declared) == manifest, "support manifest must be complete canonical bytes")
    target_audit, rows = package_inventory(inputs)
    inputs.unchanged()
    require(encoded(parent_binding(admission)) == encoded(inputs.parent), "parent changed during support readback")
    binding = make_binding(inputs, rows, target_audit)
    require(encoded(binding) == manifest, "declared support does not equal complete physical reconstruction")
    result = SupportedPackage(inputs, target_audit, binding, manifest)
    result.check_files()
    return result
