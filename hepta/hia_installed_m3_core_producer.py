"""Explicit installed M3 object producer with four internally owned helpers.

Source preparation admits the original repository-only M3 selection.  This
module consumes its unmodified retained records and separately binds installed
copies.  It never reconstructs original inode custody, replays a cold build,
imports repository builders, or authorizes execution of a generated object.
"""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
import importlib
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import threading
import time
from uuid import uuid4

from .hia_compiler_producer import SelfhostProducer
from .hia_program_selfhost import (SelfhostBuildRejected, _Selection, _read,
                                   _open_directory, _identity, _Snapshot)
from .hia_producer_scope_state import COMPILER_PRODUCER
from .hia_module_core_observation import OBSERVATION_SCHEMA, matches_core_observation

PROFILE = "installed-module-m3-native-core-object-v1"
SCHEMA = "hepta.hia.installed-m3-native-core.v1"
ADMISSION_SCHEMA = "hepta.hia.installed-m3-source-admission.v1"
PREPARATION_SCHEMA = "hepta.hia.installed-m3-preparation.v1"
MANIFEST_NAME = "installed-m3-manifest.json"
TARGET = "linux-x86_64-lp64"
# Original module records use the compiler target triple, not the installed ABI.
ORIGINAL_MODULE_TARGET = "x86_64-unknown-linux-gnu"
MAX_MANIFEST_BYTES = 1 << 20
MAX_FILE_BYTES = 8 << 20
MAX_PACKAGE_BYTES = 128 << 20
MAX_PACKAGE_FILES = 1024
MAX_PACKAGE_DIRECTORIES = 1024
MAX_SOURCE_FILES = 2048
COLD_CHECKS = frozenset(("export_manifest_matches_qualification", "isolated_python_without_site",
    "nested_full_qualification_pass", "nested_process_exit_zero", "no_ancestor_git_identity",
    "no_bytecode_cache_created", "no_inherited_home_or_python_cache", "no_inherited_seed_or_successor_images",
    "origin_hashes_preserved", "owned_process_tree_cleanup_confirmed", "source_export_hashes_preserved"))
SOURCE_FIELDS = ("NATIVE_SOURCE_FILES", "SOURCE_BUILD_FILES", "COMPILER_BUILD_FILES",
    "SCALAR_LEAF_BUILD_FILES", "PUBLICATION_BUILD_FILES", "BACKEND_BUILD_FILES",
    "EMITTER_BUILD_FILES", "BYTE_WRAPPER_BUILD_FILES", "MACHINE_OBJECT_BUILD_FILES",
    "EXECUTION_OBSERVATION_BUILD_FILES", "CONTINUATION_BUILD_FILES", "OBJECT_VALIDATION_FILES")
COMPONENTS = {
    "identity": ("HEPTA_HIA_AGENT_IDENTITY_MANIFEST", "hia_agent_identity_native",
                 "examples/hia_bootstrap/agent_identity.hepta", "cold-B3"),
    "assembly-core": ("HEPTA_HIA_ASSEMBLY_CORE_MANIFEST", "hia_assembly_core_native",
                      "examples/hia_bootstrap/assembly_core_frontend.hepta", "cold-B3"),
    "assembly-renderer": ("HEPTA_HIA_ASSEMBLY_RENDERER_MANIFEST", "hia_assembly_renderer_native",
                          "examples/hia_bootstrap/assembly_renderer.hepta", "cold-B3"),
    "core": ("HEPTA_HIA_CORE_ADMISSION_MANIFEST", "hia_core_admission_native",
             "examples/hia_bootstrap/core_admission.hepta", "generation-m3-modules"),
}
ORIGINALS = {
    "baseline": "originals/baseline/module-manifest.json",
    "generation": "originals/generation/module-generation-manifest.json",
    "core": "originals/core/module-generation-core-manifest.json",
    "cold": "originals/cold-report.json",
    "b3": "originals/cold-B3.image.bin",
    "admission": "source-admission.json",
}
_OWNER_ROLES = ("graph", "frontend", "object", "linker")
BASELINE_MEMBERS = (
    "compiled.linked", *(f"module-{i:03d}.o" for i in range(4)),
    *(role + "-owner.image.bin" for role in _OWNER_ROLES), "cold-compiler.image.bin",
    "bridge-packer.image.bin", "frontend.image.bin", "cli-packer.image.bin", "adapted-compiler.image.bin",
    "hia-core-json", "source-map.json", "build-observations.json", "cold-report.json",
    *(stage + suffix for stage in ("owners", "compiler", "successor", "installation")
      for suffix in ("-owner.json", "-native.json", "-request.json")))


def generation_members():
    """The existing v1 M3 package roster, not a new generation execution plan."""
    names = {"generation." + name for name in ("inputs.json", "report.json", "result.json",
        "controller-owner.json", "controller-request.json", "source-before.json", "source-after.json",
        "workspace.json", "partition.json")}
    for number in range(4):
        kinds = ("interruption", "slot", "flat-1", "flat-2") if number == 0 else (
            "owners", "modules", "slot", "flat-1", "flat-2")
        for kind in kinds:
            prefix = "generation.m%d-%s." % (number, kind)
            names.update(prefix + name for name in ("request.json", "owner.json", "owner-request.json",
                                                   "admission.json", "native.json"))
            products = ((role + ".image.bin" for role in _OWNER_ROLES) if kind == "owners" else
                ("compiled.linked", "compiled.elf", "compiled.abi", *(f"module-{i:03d}.o" for i in range(4)))
                if kind == "modules" else ("compiler.image.bin",) if kind != "interruption" else ())
            names.update(prefix + name for name in products)
    names.update("generation.seed." + name for name in (
        "compiled.linked", *(f"module-{i:03d}.o" for i in range(4)), "cold-compiler.image.bin"))
    names.update(("bridge-packer.image.bin", "frontend.image.bin", "cli-packer.image.bin",
        "adapted-compiler.image.bin", "hia-core-json", "source-map.json", "installation-build.json",
        "installation-request.json", "installation-native.json", "installation-owner.json",
        "installation-process-request.json"))
    return tuple(sorted(names))


GENERATION_MEMBERS = generation_members()
CORE_MEMBERS = ("core-source-map.json", "core-helpers.json", "core-admission.manifest.json",
    "core-admission.image.bin", "core-admission.input.bin", "core-build.json", "core-request.json",
    "core-native.json", "core-owner.json", "core-process-request.json",
    "owned-cfg-m3-compile-core-admission-output.bin", "owned-cfg-m3-compile-core-admission-workspace.bin")
_MANIFEST_FIELDS = {"schema", "profile", "target", "qualification", "scope", "source",
    "compiler", "native_helpers", "components", "originals", "package_sources", "files"}


def require(condition, message):
    if not condition:
        raise SelfhostBuildRejected("E_HIA_INSTALLED_M3", message)


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def same(left, right):
    try:
        return type(left) is type(right) and canonical(left) == canonical(right)
    except (TypeError, ValueError, RecursionError):
        return False


def digest(raw):
    return sha256(raw).hexdigest()


def decode(raw):
    def pairs(items):
        value = {}
        for key, item in items:
            require(key not in value, "duplicate installed M3 field")
            value[key] = item
        return value
    def constant(value):
        require(False, "nonfinite installed M3 value")
    return json.loads(raw, object_pairs_hook=pairs, parse_constant=constant)


def hash_value(value, size=64):
    return type(value) is str and re.fullmatch("[0-9a-f]{%d}" % size, value) is not None


def relative(value):
    require(type(value) is str and value and "\\" not in value
        and all(ord(c) >= 32 for c in value), "explicit relative payload path required")
    path = PurePosixPath(value)
    require(bool(path.parts) and not path.is_absolute() and str(path) == value
        and all(part not in ("", ".", "..") for part in path.parts),
        "canonical relative payload path required")
    return value


def scope():
    return {"default_selected": False, "release_qualified": False,
        "installed_MCP_verified": False, "installation_kind": "operator-pinned-installed-copies",
        "primitive_schemas": ["hepta.hia.program.v8", "hepta.hia.program.v9"],
        "output_kinds": ["object"], "codegen_kinds": ["canonical"], "machine_plan_schemas": [],
        "native_helpers": 4, "helper_compiler_origins": {key: spec[3] for key, spec in COMPONENTS.items()},
        "hosted_boundaries": ["strict decode", "bounded snapshots", "normalization",
            "VerifiedProgram custody", "scratch allocation", "process ownership", "publication",
            "worker journal", "portable installation binding"],
        "original_records_rewritten": False, "original_physical_custody_restored": False,
        "retained_source_admission_is_correctness_proof": False,
        "cold_qualification_replayed_by_installed_selector": False,
        "target_execution_authority": False, "whole_worker_native": False,
        "universal_refinement_proved": False, "production_activated": False}


def contract():
    """Static public selection API; it does not inspect or map a payload."""
    return {"schema": SCHEMA, "profile": PROFILE, "target": TARGET,
        "manifest_name": MANIFEST_NAME, "scope": scope(),
        "compiler_argument": "selfhost_compiler_manifest",
        "internal_helpers_pin_argument": "selfhost_module_native_helpers_sha256",
        "external_helpers_allowed": False,
        "prepare_api": "tools.prepare_hia_installed_m3_core.prepare",
        "inspection_api": "hepta.hia_installed_m3_core_producer.inspect_installation",
        "worker_scope_api": "hepta.hia_installed_m3_core_producer.installed_m3_core_scope"}


def _pin(raw, mode):
    return {"bytes": len(raw), "sha256": digest(raw), "mode": format(mode, "04o")}


def _valid_pin(value):
    return (type(value) is dict and set(value) == {"bytes", "sha256", "mode"}
        and type(value["bytes"]) is int and 0 <= value["bytes"] <= MAX_FILE_BYTES
        and hash_value(value["sha256"]) and type(value["mode"]) is str
        and value["mode"] in {"0400", "0444", "0500", "0544", "0555", "0600", "0644", "0700", "0744", "0755"})


def capture_file(path, maximum=MAX_FILE_BYTES):
    """Retain ordinary payload files, including actual empty diagnostic logs."""
    path = Path(path)
    require(path.is_absolute() and path.resolve(strict=True) == path,
            "canonical original or installed file required")
    directory = _open_directory(path.parent)
    try:
        descriptor = os.open(path.name, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK,
                             dir_fd=directory)
        with os.fdopen(descriptor, "rb") as stream:
            before = os.fstat(stream.fileno())
            require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1
                and before.st_uid in (0, os.getuid()) and not before.st_mode & 0o022
                and 0 <= before.st_size <= maximum, "bounded owned ordinary payload file required")
            raw = stream.read(maximum + 1)
            after = os.fstat(stream.fileno())
        observed = os.stat(path.name, dir_fd=directory, follow_symlinks=False)
        require(len(raw) == before.st_size and _identity(before) == _identity(after) == _identity(observed),
                "payload path or file changed during capture")
        return _Snapshot(path, raw, _identity(before))
    finally:
        os.close(directory)


def _directory_tree(root):
    """Capture the closed installed namespace; every file is separately FD-read."""
    root = Path(root)
    require(root.is_absolute() and root.resolve(strict=True) == root,
            "installed M3 directory must be canonical and absolute")
    files, directories = [], {}
    pending = [root]
    while pending:
        require(len(directories) + len(pending) <= MAX_PACKAGE_DIRECTORIES,
                "installed M3 directory inventory exceeds its bound")
        directory = pending.pop()
        info = directory.lstat()
        require(stat.S_ISDIR(info.st_mode) and info.st_uid in (0, os.getuid())
            and not info.st_mode & 0o022, "unsafe installed M3 directory")
        name = directory.relative_to(root).as_posix()
        directories[name] = (info.st_dev, info.st_ino, info.st_mode, info.st_uid)
        with os.scandir(directory) as entries:
            for entry in entries:
                path = directory / entry.name
                kind = entry.stat(follow_symlinks=False)
                if stat.S_ISDIR(kind.st_mode):
                    require(len(directories) + len(pending) < MAX_PACKAGE_DIRECTORIES,
                            "installed M3 directory inventory exceeds its bound")
                    pending.append(path)
                else:
                    require(stat.S_ISREG(kind.st_mode) and kind.st_nlink == 1,
                            "installed M3 payload contains a link or special file")
                    files.append(relative(path.relative_to(root).as_posix()))
                    require(len(files) <= MAX_PACKAGE_FILES + 1,
                            "installed M3 file inventory exceeds its bound")
    parents = {"."}
    for name in files:
        parents.update(str(parent) for parent in PurePosixPath(name).parents)
    require(set(directories) == parents,
            "installed M3 directory inventory contains an unlisted empty directory")
    return tuple(sorted(files)), directories


def package_source_paths(*, installed):
    """Use the actual package plus its explicit resources; never search cwd."""
    from . import hia_agent_contract as agent
    from .hia_json_preflight_native import _source_resource_path
    package = Path(__file__).resolve(strict=True).parent
    root = package.parent
    if installed:
        require(not (root / "pyproject.toml").exists() and (package / "_data").is_dir()
            and (package / "_data").resolve(strict=True) == package / "_data",
            "installed M3 requires package-owned resources, not a source checkout")
    else:
        require((root / "pyproject.toml").is_file(), "source preparation requires its original checkout")
    modules = {"hepta/" + path.relative_to(package).as_posix(): path
        for path in package.rglob("*.py") if path.relative_to(package).parts[0] != "_data"}
    resources = {"docs/" + name for name in agent.DISCOVERY_FILES}
    for field in SOURCE_FIELDS:
        resources.update(getattr(agent, field))
    require(not set(modules) & resources and 0 < len(modules) + len(resources) <= MAX_SOURCE_FILES,
            "installed M3 package source inventory is ambiguous or too large")
    result = {**modules, **{name: _source_resource_path(name) for name in resources}}
    for name, path in result.items():
        relative(name)
        expected = root / name if name in modules or not installed else package / "_data" / name
        require(path == expected and path.resolve(strict=True) == path,
                "installed source resolved outside its package-owned location")
    return result


def capture_package_sources(*, installed):
    paths = package_source_paths(installed=installed)
    snapshots = {name: capture_file(path) for name, path in sorted(paths.items())}
    require(package_source_paths(installed=installed) == paths, "package source member set changed")
    return {name: {"bytes": len(item.raw), "sha256": digest(item.raw)}
            for name, item in snapshots.items()}, snapshots


def capability_domains(source_snapshots):
    """Project actual pinned registry/support limits, separately for each layer."""
    registry_raw = source_snapshots["docs/HIA_LANGUAGE_REGISTRY.json"].raw
    support_raw = source_snapshots["docs/HIA_SELFHOST_CORE_SUPPORT.json"].raw
    registry, support = decode(registry_raw), decode(support_raw)
    grammar, build = registry["grammar"], registry["build_profiles"]["selfhost"]
    frontend = registry["capability_layers"]["frontend"]
    public, native = frontend["assembly"], frontend["native_assembly_core"]
    core, limits = support["core_admission_application"], support["limits"]
    schemas = ["hepta.hia.program.v8", "hepta.hia.program.v9"]
    source_formats = [name for name in native["source_formats"]
                      if name in public["source_formats"] and name in grammar["accepted_headers"]]
    require(set(schemas) <= set(build["core_schemas"])
        and set(schemas) <= set(frontend["native_assembly_core"]["core_schemas"])
        and set(schemas) <= set(frontend["native_assembly_renderer"]["core_schemas"])
        and source_formats and native["syntax_owner"] == "hia-native"
        and native["all_input_refinement_proved"] is False,
        "installed M3 selected schemas are outside its pinned public source declaration")
    result = {"registry_sha256": registry["registry_sha256"], "registry_file_sha256": digest(registry_raw),
        "support_file_sha256": digest(support_raw), "source_formats": ["core-json", *source_formats],
        "public_frontend": {"api": public["api"], "default_parser_owner": public["parser_owner"],
            "source_formats": deepcopy(public["source_formats"]),
            "compiler_text_contract": public["native_compiler_text_contract"]},
        "assembly_frontend": {"core_schemas": schemas, "syntax_limits": deepcopy(grammar["syntax_limits"]),
            "source_formats": source_formats, "syntax_owner": native["syntax_owner"],
            "source_positions_owner": native["source_positions_owner"],
            "host_position_presentation": native["host_position_presentation"],
            "all_input_refinement_proved": native["all_input_refinement_proved"],
            "source_bytes": frontend["native_assembly_core"]["source_byte_limit"],
            "core_output_bytes": frontend["native_assembly_core"]["core_output_byte_limit"]},
        "assembly_renderer": {"core_schemas": schemas,
            "core_input_bytes": frontend["native_assembly_renderer"]["core_input_byte_limit"],
            "assembly_output_bytes": frontend["native_assembly_renderer"]["assembly_output_byte_limit"],
            "output_format": frontend["native_assembly_renderer"]["output_format"]},
        "core_admission": {"primitive_schemas": schemas, **{name: core[name] for name in
            ("maximum_bytes", "maximum_nodes", "maximum_depth", "maximum_functions", "maximum_blocks_per_function")}},
        "backend": {"core_schemas": schemas, "output_kinds": ["object"], "codegen_kinds": ["canonical"],
            "machine_plan_schemas": [], "target": build["target"],
            **{name: build[name] for name in ("max_core_wire_bytes", "max_source_bytes", "max_artifact_bytes")},
            "limits": {name: limits[name] for name in ("functions", "blocks_total", "blocks_per_function",
                "instructions", "parameters_or_arguments", "function_results", "explicit_exports",
                "workspace_required_bytes")}}}
    require(hash_value(result["registry_sha256"]), "pinned language registry identity is invalid")
    return result


def _source_header(value):
    require(type(value) is dict and set(value) == {"commit", "tree", "support_sha256"}
        and hash_value(value["commit"], 40) and hash_value(value["tree"], 40)
        and hash_value(value["support_sha256"]), "complete source commit/tree/support identity required")


def _record_files(raw, prefix, files, required):
    """Join an original manifest without rewriting any original relative path."""
    record = decode(raw)
    require(type(record) is dict and type(record.get("files")) is dict
        and set(record["files"]) == set(required),
            "original source selection lacks its closed file inventory")
    for name, pin in record["files"].items():
        relative(name)
        require("/" not in name and type(pin) is dict and set(pin) == {"bytes", "sha256"},
                "original source member pin differs")
        copied = prefix + "/" + name
        require(copied in files and same(pin, {k: files[copied][k] for k in ("bytes", "sha256")}),
                "original M3 member differs from its installed copy: " + copied)
    return record


class _Payload:
    """Internal copy validation; source preparation has a separate entry."""
    def __init__(self, path, expected_sha256, *, installed):
        self.owner = (os.getpid(), threading.get_ident())
        self.installed = installed
        path = Path(path)
        require(path.is_absolute() and path.resolve(strict=True) == path and path.name == MANIFEST_NAME,
                "exact installed M3 manifest location required")
        require(hash_value(expected_sha256), "exact installed M3 manifest SHA256 required")
        self.manifest_path, self.root = path, path.parent
        manifest = _read(path, MAX_MANIFEST_BYTES)
        require(digest(manifest.raw) == expected_sha256, "installed M3 manifest differs from operator pin")
        value = decode(manifest.raw)
        require(type(value) is dict and set(value) == _MANIFEST_FIELDS
            and value["schema"] == SCHEMA and value["profile"] == PROFILE and value["target"] == TARGET
            and value["qualification"] == "source-prepared-not-installed-qualified"
            and same(value["scope"], scope()) and same(value["originals"], ORIGINALS),
            "closed explicit installed M3 development manifest required")
        _source_header(value["source"])
        files = value["files"]
        require(type(files) is dict and 0 < len(files) <= MAX_PACKAGE_FILES
            and all(_valid_pin(pin) for pin in files.values()), "bounded closed installed payload inventory required")
        for name in files:
            relative(name)
            require(name != MANIFEST_NAME, "manifest cannot inventory itself")
        require(sum(pin["bytes"] for pin in files.values()) <= MAX_PACKAGE_BYTES,
                "installed M3 payload exceeds its custody bound")
        names, self.directories = _directory_tree(self.root)
        require(set(names) == {*files, MANIFEST_NAME}, "unlisted or missing installed M3 payload")
        self.snapshots = {MANIFEST_NAME: manifest}
        for name, pin in sorted(files.items()):
            item = capture_file(self.root / name)
            require(same(pin, _pin(item.raw, stat.S_IMODE(item.identity[2]))),
                    "installed M3 file differs: " + name)
            self.snapshots[name] = item
        require(_directory_tree(self.root) == (names, self.directories), "installed directories changed during capture")
        self.value, self.sha256 = value, expected_sha256
        self._metadata = canonical(value)
        package, self.source_snapshots = capture_package_sources(installed=installed)
        require(same(value["package_sources"], package)
            and package.get("docs/HIA_SELFHOST_CORE_SUPPORT.json", {}).get("sha256") == value["source"]["support_sha256"],
            "installed code or explicit source resources differ from the prepared package")
        self._check_provenance()
        self.domains = capability_domains(self.source_snapshots)
        self.check()

    def raw(self, name):
        require(name in self.snapshots, "unlisted installed provenance member")
        return self.snapshots[name].raw

    def _check_provenance(self):
        value, files = self.value, self.value["files"]
        for field in ("compiler", "native_helpers"):
            entry = value[field]
            require(type(entry) is dict and set(entry) == {"path", "sha256"}
                and relative(entry["path"]) in files and hash_value(entry["sha256"])
                and files[entry["path"]]["sha256"] == entry["sha256"],
                "compiler/helper pointer differs from the installed inventory")
        require(value["compiler"]["path"] == "originals/generation/compiler-manifest.json"
            and value["native_helpers"]["path"] == "native-helpers.json", "closed installed component locations required")
        self.compiler_manifest_path = self.root / value["compiler"]["path"]
        self.helper_path = self.root / value["native_helpers"]["path"]
        self.helper_sha256 = value["native_helpers"]["sha256"]
        baseline = _record_files(self.raw(ORIGINALS["baseline"]), "originals/baseline", files, BASELINE_MEMBERS)
        generation = _record_files(self.raw(ORIGINALS["generation"]), "originals/generation", files, GENERATION_MEMBERS)
        core = _record_files(self.raw(ORIGINALS["core"]), "originals/core", files, CORE_MEMBERS)
        require(baseline.get("schema") == "hepta.audit.current-v9-module-worker-installation.v1"
            and generation.get("schema") == "hepta.audit.current-v9-generation-worker-installation.v1"
            and core.get("schema") == "hepta.audit.current-v9-generation-native-core-installation.v1"
            and all(record.get("target") == ORIGINAL_MODULE_TARGET and record.get("qualification") == "development"
                    for record in (baseline, generation, core)), "wrong original M0/M3/Core source profile")
        require(generation.get("baseline_module_manifest_sha256") == files[ORIGINALS["baseline"]]["sha256"]
            and generation.get("compiler_manifest_sha256") == value["compiler"]["sha256"]
            and type(core.get("module_manifest_pin")) is dict
            and core["module_manifest_pin"].get("sha256") == files[ORIGINALS["generation"]]["sha256"],
            "original baseline, M3 and Core manifest lineage differs")
        checkout = core.get("checkout")
        require(type(checkout) is dict and set(checkout) == {"root", "head", "tree", "status"}
            and type(checkout["root"]) is str and Path(checkout["root"]).is_absolute()
            and checkout["status"] == "" and checkout["head"] == value["source"]["commit"]
            and checkout["tree"] == value["source"]["tree"],
            "retained original checkout and new source identity differ")
        admission = decode(self.raw(ORIGINALS["admission"]))
        fields = {"schema", "status", "source", "original_selection", "original_files",
            "helper_builds", "package_sources_sha256", "cold_sources_sha256", "scope"}
        require(type(admission) is dict and set(admission) == fields
            and admission["schema"] == ADMISSION_SCHEMA and admission["status"] == "SOURCE_SELECTION_ADMITTED"
            and same(admission["source"], value["source"]) and same(admission["scope"], scope())
            and admission["package_sources_sha256"] == digest(canonical(value["package_sources"]))
            and hash_value(admission["cold_sources_sha256"]), "source preparation declaration differs")
        original = admission["original_selection"]
        require(type(original) is dict and original.get("schema") == core["schema"]
            and original.get("manifest_sha256") == files[ORIGINALS["core"]]["sha256"]
            and original.get("source_map_sha256") == core.get("source_map_sha256")
            and type(original.get("module_installation")) is dict
            and original["module_installation"].get("manifest_sha256") == files[ORIGINALS["generation"]]["sha256"],
            "original source admission does not name these retained M3 records")
        generation_identity = original["module_installation"].get("generation")
        require(type(generation_identity) is dict and set(generation_identity) == {
                "head", "tree", "generation", "native_calls", "inputs_sha256", "result_sha256",
                "report_sha256", "m3_admission_sha256"}
            and generation_identity["head"] == value["source"]["commit"]
            and generation_identity["tree"] == value["source"]["tree"]
            and type(generation_identity["generation"]) is int and generation_identity["generation"] == 3
            and type(generation_identity["native_calls"]) is int and generation_identity["native_calls"] == 175
            and all(generation_identity[key] == digest(self.raw("originals/generation/" + name)) for key, name in (
                ("inputs_sha256", "generation.inputs.json"), ("result_sha256", "generation.result.json"),
                ("report_sha256", "generation.report.json"), ("m3_admission_sha256", "generation.m3-modules.admission.json"))),
            "the actual retained M3 generation record differs")
        physical = admission["original_files"]
        expected_originals = {name for name in files if name.startswith("originals/")}
        require(type(physical) is dict and set(physical) == expected_originals,
                "complete original copy-source inventory required")
        for name, pin in physical.items():
            require(type(pin) is dict and set(pin) == {"path", "identity_fields", "identity", "bytes", "sha256"}
                and type(pin["path"]) is str and Path(pin["path"]).is_absolute()
                and pin["identity_fields"] == ["dev", "ino", "mode", "uid", "nlink", "size", "mtime_ns", "ctime_ns"]
                and type(pin["identity"]) is list and len(pin["identity"]) == 8
                and all(type(n) is int for n in pin["identity"])
                and type(pin["bytes"]) is int and pin["bytes"] == files[name]["bytes"]
                and pin["sha256"] == files[name]["sha256"] and pin["identity"][5] == pin["bytes"],
                "original copy identity is incomplete or changed")
        self.original_selection = deepcopy(original)
        self.admission = admission
        cold = decode(self.raw(ORIGINALS["cold"]))
        b3_sha = digest(self.raw(ORIGINALS["b3"]))
        require(cold.get("schema") == "hepta.hia.selfhost-cold-replay.v1"
            and cold.get("status") == "COLD_SELFHOST_REPLAY_PASS"
            and type(cold.get("returncode")) is int and cold["returncode"] == 0
            and type(cold.get("checks")) is dict and set(cold["checks"]) == COLD_CHECKS
            and all(flag is True for flag in cold["checks"].values())
            and same(cold.get("generation_sha256"), [b3_sha] * 3)
            and type(cold.get("source_manifest")) is dict
            and digest(canonical(cold["source_manifest"])) == admission["cold_sources_sha256"],
            "retained B3 cold source identity differs")
        require(self.raw("originals/baseline/cold-report.json") == self.raw(ORIGINALS["cold"]),
                "public helpers and M0 do not share the same original cold report")
        m3 = decode(self.raw("originals/generation/generation.m3-modules.admission.json"))
        require(m3.get("stage") == "m3-modules" and m3.get("status") == "ADMITTED"
            and type(m3.get("artifacts")) is dict
            and original["module_installation"].get("generation", {}).get("m3_admission_sha256")
                == digest(self.raw("originals/generation/generation.m3-modules.admission.json")),
            "exact M3 admission required even when another generation has equal machine bytes")
        for name in ("compiled.elf", "compiled.abi", "compiled.linked"):
            raw = self.raw("originals/generation/generation.m3-modules." + name)
            pin = m3["artifacts"].get(name)
            require(type(pin) is dict and type(pin.get("bytes")) is int
                and pin["bytes"] == len(raw) and pin.get("sha256") == digest(raw),
                "actual M3 candidate product differs")
        m3_image = self.raw("originals/generation/generation.m3-modules.compiled.elf")
        require(self.raw("originals/generation/generation.m3-modules.compiled.linked") == m3_image +
                self.raw("originals/generation/generation.m3-modules.compiled.abi"),
                "M3 linked image and descriptor differ")
        self._check_components(b3_sha, digest(m3_image), cold)
        self.compiler_selection = _Selection(self.compiler_manifest_path, value["compiler"]["sha256"])
        compiler = self.compiler_selection.value
        require(self.compiler_selection.executable == self.raw("originals/generation/" + compiler["executable_path"])
            and compiler["cold_report_sha256"] is None
            and compiler["compiler_sha256"] == digest(self.raw("originals/generation/adapted-compiler.image.bin"))
            and compiler["frontend_sha256"] == digest(self.raw("originals/generation/frontend.image.bin"))
            and compiler["packer_sha256"] == digest(self.raw("originals/generation/cli-packer.image.bin")),
            "installed compiler is not the retained M3 CLI product")
        installation = decode(self.raw("originals/generation/installation-build.json"))
        installation_native = decode(self.raw("originals/generation/installation-native.json"))
        require(installation.get("schema") == "hepta.audit.current-v9-generation-installation-build.v1"
            and installation.get("status") == "CURRENT_V9_GENERATION_INSTALLATION_PASS"
            and installation.get("source_unchanged") is True
            and installation.get("original_guarded_storage_reconciled_after_ECHILD") is True
            and installation.get("physical_custody_restored_by_publication") is False
            and same(installation.get("generation"), original["module_installation"]["generation"])
            and installation.get("installation_request_sha256") == digest(self.raw("originals/generation/installation-request.json"))
            and installation.get("installation_native_sha256") == digest(self.raw("originals/generation/installation-native.json"))
            and installation_native.get("stage") == "generation-installation"
            and installation_native.get("source_unchanged") is True
            and type(installation_native.get("completed_native_calls")) is int
            and installation_native["completed_native_calls"] == 16
            and type(installation_native.get("observations")) is list
            and len(installation_native["observations"]) == 16,
            "retained M3 CLI installation lacks its original completed declaration")
        self.b3_sha256, self.m3_image_sha256 = b3_sha, digest(m3_image)

    def _check_components(self, b3_sha, m3_sha, cold):
        from . import hia_native_helpers as helpers
        components = self.value["components"]
        require(type(components) is dict and set(components) == set(COMPONENTS),
                "the installed M3 profile owns exactly four helpers")
        require(type(self.admission["helper_builds"]) is dict
            and set(self.admission["helper_builds"]) == set(COMPONENTS) - {"core"},
            "three original cold-built helper records required")
        entries, records = [], {}
        for role, (selector, module_name, source_name, origin) in COMPONENTS.items():
            entry = components[role]
            require(type(entry) is dict and set(entry) == {"selector", "manifest_path", "compiler_origin"}
                and entry["selector"] == selector and entry["compiler_origin"] == origin,
                "helper role or actual compiler origin differs")
            name = relative(entry["manifest_path"])
            expected = "originals/core/core-admission.manifest.json" if role == "core" else (
                "originals/helpers/" + role + "/manifest.json")
            require(name == expected and name in self.value["files"], "helper has the wrong closed location")
            record = decode(self.raw(name))
            module = importlib.import_module("." + module_name, __package__)
            require(type(record) is dict and set(record) == {"schema", "source_sha256", "image_path",
                    "image_sha256", "compiler_sha256"}
                and record["schema"] == module.SCHEMA
                and type(record["image_path"]) is str and "/" not in relative(record["image_path"])
                and record["source_sha256"] == self.value["package_sources"][source_name]["sha256"]
                and record["compiler_sha256"] == (m3_sha if role == "core" else b3_sha),
                "helper source, image format or separate B3/M3 compiler identity differs")
            image = str(PurePosixPath(name).parent / record["image_path"])
            require(image in self.value["files"] and 0 < len(self.raw(image)) <= helpers.MAX_IMAGE_BYTES
                and digest(self.raw(image)) == record["image_sha256"], "helper image differs from its original manifest")
            require(module.SOURCE == self.source_snapshots[source_name].path,
                    "helper adapter source resolved outside the installed package")
            if role != "core":
                build_path = self.admission["helper_builds"][role]
                require(build_path == "originals/helpers/" + role + "/build.json",
                        "helper build record changed namespace")
                build = decode(self.raw(build_path))
                receipt = build.get("native_compile_receipt")
                build_schema = "hepta.hia." + ("agent-identity" if role == "identity" else role) + "-build.v1"
                require(build.get("schema") == build_schema and build.get("status") == "NATIVE_CANDIDATE_BUILT"
                    and same(build.get("manifest"), record)
                    and same(build.get("source_manifest"), cold["source_manifest"])
                    and build.get("cold_report_sha256") == digest(self.raw(ORIGINALS["cold"]))
                    and build.get("production_activated") is False
                    and build.get("all_input_equivalence_proved") is False
                    and build.get("whole_stack_rewritten_in_hia") is False
                    and type(receipt) is dict and receipt.get("status") == "returned"
                    and type(receipt.get("abi_status")) is int and receipt["abi_status"] == 0
                    and type(receipt.get("core_u32")) is int and receipt["core_u32"] == len(self.raw(image))
                    and receipt.get("artifact_sha256") == b3_sha and receipt.get("format") == "flat-x86-64"
                    and receipt.get("input_sha256") == record["source_sha256"]
                    and type(receipt.get("input_bytes")) is int
                    and receipt["input_bytes"] == self.value["package_sources"][source_name]["bytes"]
                    and receipt.get("produced_sha256") == record["image_sha256"]
                    and type(receipt.get("produced_bytes")) is int and receipt["produced_bytes"] == len(self.raw(image))
                    and receipt.get("source_unchanged") is True
                    and same(receipt.get("forbidden_compiler_modules_loaded"), []),
                    "original helper build receipt does not join its source/B3/image")
                image_name = record["image_path"]
                require(image_name.endswith(".image.bin"), "original public helper image basename differs")
                receipt_path = str(PurePosixPath(name).parent / (image_name[:-10] + ".receipt.json"))
                require(receipt_path in self.snapshots and same(decode(self.raw(receipt_path)), receipt),
                        "original public helper receipt was not retained byte-for-byte")
            entries.append({"selector": selector, "manifest_path": name,
                            "manifest_sha256": self.value["files"][name]["sha256"]})
            records[role] = record
        require(same(decode(self.raw("native-helpers.json")), {"schema": helpers.SCHEMA,
            "target": helpers.TARGET, "abi": helpers.ABI, "helpers": entries}),
            "installed helper bundle is not the exact internal four-role composition")
        original_bundle = decode(self.raw("originals/core/core-helpers.json"))
        require(same(original_bundle, {"schema": helpers.SCHEMA, "target": helpers.TARGET, "abi": helpers.ABI,
            "helpers": [{"selector": COMPONENTS["core"][0], "manifest_path": "core-admission.manifest.json",
                "manifest_sha256": self.value["files"][components["core"]["manifest_path"]]["sha256"]}]}),
            "the original single-Core bundle must remain unmodified")
        require(same(self.original_selection.get("core_admission"), {
            "schema": records["core"]["schema"],
            "manifest_sha256": self.value["files"][components["core"]["manifest_path"]]["sha256"],
            "source_sha256": records["core"]["source_sha256"], "image_sha256": records["core"]["image_sha256"],
            "compiler_sha256": m3_sha}), "original M3 Core selection differs from the installed Core component")
        self.component_records = records

    def check(self):
        require(self.owner == (os.getpid(), threading.get_ident()),
                "installed M3 selection belongs to its original process and thread")
        require(canonical(self.value) == self._metadata, "installed M3 metadata changed")
        require(_directory_tree(self.root) == (tuple(sorted(self.snapshots)), self.directories),
                "installed M3 directory or member set changed")
        for name, old in self.snapshots.items():
            readback = (_read(old.path, MAX_MANIFEST_BYTES) if name == MANIFEST_NAME else capture_file(old.path))
            require(readback == old,
                    "installed M3 payload changed: " + name)
        paths = package_source_paths(installed=self.installed)
        require(paths == {name: item.path for name, item in self.source_snapshots.items()},
                "installed package source member set changed")
        for name, old in self.source_snapshots.items():
            require(capture_file(old.path) == old, "installed package source changed: " + name)
        self.compiler_selection.check()

    def identity(self):
        self.check()
        return deepcopy({"schema": SCHEMA, "profile": PROFILE, "target": TARGET,
            "manifest_sha256": self.sha256, "source": self.value["source"],
            "package_sources_sha256": digest(canonical(self.value["package_sources"])),
            "original_source_admission_sha256": self.value["files"][ORIGINALS["admission"]]["sha256"],
            "original_M3_selection_sha256": self.value["files"][ORIGINALS["core"]]["sha256"],
            "compiler_manifest_sha256": self.value["compiler"]["sha256"],
            "compiler_executable_sha256": self.compiler_selection.value["executable_sha256"],
            "native_helpers_sha256": self.helper_sha256,
            "component_compilers": {"cold_B3_sha256": self.b3_sha256, "M3_modules_sha256": self.m3_image_sha256},
            "domains": capability_domains(self.source_snapshots),
            "qualification": "operator-pinned-source-preparation-not-independent-replay", "scope": scope()})


class InstalledM3Selection(_Payload):
    """Public read-only installed admission; does not map or enter machine code."""
    def __init__(self, path, expected_sha256):
        super().__init__(path, expected_sha256, installed=True)


def inspect_installation(path, expected_sha256):
    selected = InstalledM3Selection(path, expected_sha256)
    return {"schema": PREPARATION_SCHEMA, "status": "INSTALLED_BYTES_ADMITTED_NOT_QUALIFIED",
        "profile": PROFILE, "manifest_path": str(selected.manifest_path), "manifest_sha256": selected.sha256,
        "compiler_manifest_path": str(selected.compiler_manifest_path),
        "compiler_manifest_sha256": selected.value["compiler"]["sha256"],
        "native_helpers_path": str(selected.helper_path), "native_helpers_sha256": selected.helper_sha256,
        "identity": selected.identity(), "files": deepcopy(selected.value["files"]),
        "default_selected": False, "installed_MCP_verified": False, "production_activated": False}


class InstalledM3CoreProducer(SelfhostProducer):
    core_schemas = ("hepta.hia.program.v8", "hepta.hia.program.v9")
    object_only_runtime = True
    native_core_admission = True

    def __init__(self, manifest, manifest_sha256):
        self.composition = InstalledM3Selection(manifest, manifest_sha256)
        super().__init__(self.composition.compiler_manifest_path,
                         self.composition.value["compiler"]["sha256"])
        self.owner = (os.getpid(), threading.get_ident())
        self.binding = self.core_image = None
        self.observation_scope, self.sequence = uuid4().hex, 0

    @staticmethod
    def require_core(program):
        from .hia_program import VerifiedProgram, verify_program
        checked = program if type(program) is VerifiedProgram else verify_program(program)
        require(checked.structured_bytes is None and checked.as_dict().get("schema") in
                {"hepta.hia.program.v8", "hepta.hia.program.v9"},
                "installed M3 requires explicit primitive Core v8 or v9")
        return checked

    def bind(self, binding):
        from . import hia_native_helpers as helpers, hia_core_admission_native as core
        require(self.binding is None and type(binding) is helpers.NativeHelpersBinding
            and binding.sha256 == self.composition.helper_sha256, "exact internal four-helper scope required")
        self.binding = binding
        path = self.composition.root / self.composition.value["components"]["core"]["manifest_path"]
        self.core_image = core.installed_core_admission(str(path))
        self.check_selection()

    def check_selection(self):
        import ctypes
        from . import hia_core_admission_native as core
        require(self.owner == (os.getpid(), threading.get_ident()) and self.binding is not None,
                "installed M3 producer belongs to its original process and thread")
        self.composition.check()
        self.selection.check()
        self.binding.check()
        expected = {COMPONENTS[role][0]: str(self.composition.root / record["manifest_path"])
                    for role, record in self.composition.value["components"].items()}
        record = self.composition.component_records["core"]
        require(same(self.binding.selections, expected)
            and core.installed_core_admission(expected[core.SELECTOR]) is self.core_image
            and type(self.core_image) is core.NativeCoreAdmission
            and isinstance(self.core_image._entry, ctypes._CFuncPtr)
            and same(self.core_image._observation_identity(), {
                "manifest_sha256": self.composition.value["files"][
                    self.composition.value["components"]["core"]["manifest_path"]]["sha256"],
                "source_sha256": record["source_sha256"], "image_sha256": record["image_sha256"]}),
            "mapped installed M3 Core or its four-helper scope changed")

    def description(self):
        self.check_selection()
        identity = self.composition.identity()
        # The ordinary Agent consumes this established Core-discovery member.
        # Its contents identify this new installed profile, not the old source
        # selector or its original physical files.
        return {**super().description(), "native_core_installation": identity,
                "installed_m3_native_core": deepcopy(identity)}

    def core_admission_evidence(self, program):
        self.check_selection()
        program = self.require_core(program)
        self.sequence += 1
        require(self.sequence <= 0xffffffffffffffff, "native Core observation sequence exhausted")
        self.core_image.admit(program.canonical_bytes)
        self.check_selection()
        identity = self.composition.identity()
        observation = {"schema": OBSERVATION_SCHEMA, "observation_scope": self.observation_scope,
            "invocation": self.sequence, "canonical_core_sha256": program.sha256,
            "canonical_bytes": len(program.canonical_bytes), "native_entry_completed": True,
            "return_status": 0, "owner_binding": identity,
            "hosted_declaration_or_body_policy_used": False, "receipt_authorizes_execution": False}
        require(matches_core_observation(observation, program, identity), "invalid current Core observation")
        return observation

    def check_core_admission_evidence(self, evidence, program):
        from .hia_agent_store import reject
        self.check_selection()
        if not (type(evidence) is dict and evidence.get("checker") == "hepta.hia_program.verify_program"
                and evidence.get("core_sha256") == program.sha256
                and evidence.get("input_sha256") == program.input_sha256
                and evidence.get("canonical_bytes") == str(len(program.canonical_bytes))
                and evidence.get("core_admission_owner") == "HIA"
                and matches_core_observation(evidence.get("module_native_core_admission"), program,
                                             self.composition.identity())):
            reject("E_HIA_RECEIPT_BINDING", "retained Core evidence differs from installed M3 selection", "verification")

    def build(self, program, output, **kwargs):
        deadline = time.monotonic() + kwargs["timeout_seconds"]
        require(kwargs.get("kind") == "object" and kwargs.get("machine_plan") is None
            and not kwargs.get("foreign_buffer_exports", ()),
            "installed M3 produces only canonical objects without foreign exports")
        program = self.require_core(program)
        observation = self.core_admission_evidence(program)
        kwargs["timeout_seconds"] = deadline - time.monotonic()
        require(kwargs["timeout_seconds"] > 0, "Core admission exhausted the original compilation budget")
        result = super().build(program, output, **kwargs)
        self.check_selection()
        result["installed_m3_native_core"] = self.composition.identity()
        result["native_core_admission"] = observation
        require(time.monotonic() < deadline, "installed M3 exhausted the original compilation budget")
        return result

    def check_receipt(self, receipt, program, data):
        super().check_receipt(receipt, program, data)
        self.check_selection()
        identity = self.composition.identity()
        require(same(receipt.get("installed_m3_native_core"), identity)
            and matches_core_observation(receipt.get("native_core_admission"), program, identity),
            "retained object belongs to another installed M3 selection")


@contextmanager
def installed_m3_core_scope(manifest, manifest_sha256):
    from . import hia_native_helpers as helpers
    require(COMPILER_PRODUCER.get() is None and not helpers.native_helpers_scope_active(),
            "installed M3 requires an exclusive compiler and internal helper scope")
    producer = InstalledM3CoreProducer(manifest, manifest_sha256)
    with helpers.native_helpers_scope(str(producer.composition.helper_path), producer.composition.helper_sha256) as binding:
        producer.bind(binding)
        token = COMPILER_PRODUCER.set(producer)
        try:
            yield producer
            producer.check_selection()
        finally:
            COMPILER_PRODUCER.reset(token)
