"""Prepare unchanged source-admitted M3 products for a separate installation.

Consumes completed public builders; does not build, map or execute an image.
All work consumes the caller's existing absolute deadline.
"""
from __future__ import annotations
import argparse
from copy import deepcopy
import math
import os
from pathlib import Path
import stat
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta import hia_installed_m3_core_producer as portable
from hepta.hia_program_selfhost import _OutputDirectory, _identity


def _remaining(deadline):
    portable.require(type(deadline) in (float, int) and math.isfinite(deadline)
        and time.monotonic() < deadline, "installed M3 preparation exhausted its original deadline")


def _capture(path, deadline):
    _remaining(deadline)
    item = portable.capture_file(Path(path))
    _remaining(deadline)
    return item


def _write(path, raw, mode, deadline):
    """Create-only through a captured parent, with fsync and full readback."""
    _remaining(deadline)
    path = Path(path)
    parent = _OutputDirectory(path.parent)
    descriptor = None
    try:
        parent.check()
        descriptor = os.open(path.name, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC,
                             0o600, dir_fd=parent.fd)
        position = 0
        while position < len(raw):
            _remaining(deadline)
            written = os.write(descriptor, raw[position:position + 65536])
            portable.require(type(written) is int and written > 0, "incomplete installed M3 publication")
            position += written
        os.fchmod(descriptor, mode)
        os.fsync(descriptor)
        before = os.fstat(descriptor)
        _remaining(deadline)
        parent.check()
        copied = portable.capture_file(path)
        portable.require(copied.raw == raw and copied.identity == _identity(before),
                         "installed copy differs after complete readback")
        os.fsync(parent.fd)
        parent.check()
        _remaining(deadline)
        return copied
    finally:
        if descriptor is not None:
            os.close(descriptor)
        parent.close()


def _parents(root, name):
    target = root / portable.relative(name)
    current = root
    for part in Path(name).parts[:-1]:
        current = current / part
        try:
            current.mkdir(mode=0o700)
        except FileExistsError:
            info = current.lstat()
            portable.require(stat.S_ISDIR(info.st_mode) and info.st_uid in (0, os.getuid())
                and not info.st_mode & 0o022 and current.resolve(strict=True) == current,
                "payload parent is not its original private directory")
    return target


def _copy_pin(item):
    return {"path": str(item.path),
        "identity_fields": ["dev", "ino", "mode", "uid", "nlink", "size", "mtime_ns", "ctime_ns"],
        "identity": list(item.identity), "bytes": len(item.raw), "sha256": portable.digest(item.raw)}


def prepare(output, *, module_manifest, module_manifest_sha256, helper_manifests,
            compiler, cold_report, deadline):
    """Admit original source selection, then copy; never accept injected owners.

    helper_manifests maps exactly identity/assembly-core/assembly-renderer to
    each original public builder's manifest.json. The Core helper comes only
    from the completed original M3 Core composition.
    """
    _remaining(deadline)
    from hepta.hia_native_helpers import native_helpers_scope_active
    portable.require(not native_helpers_scope_active(), "source preparation cannot borrow a selected helper scope")
    portable.require(type(helper_manifests) is dict
        and set(helper_manifests) == set(portable.COMPONENTS) - {"core"},
        "the three original public helper manifests are required")
    output = Path(output)
    portable.require(output.is_absolute() and output.resolve(strict=False) == output and not output.exists(),
                     "source preparation requires a fresh canonical output directory")
    from hepta.hia_module_compiler_v9_generation_core_producer import ModuleV9GenerationCoreSelection
    from tools.build_hia_json_preflight import admit_cold_build, current_sources
    selected = ModuleV9GenerationCoreSelection(module_manifest, module_manifest_sha256)
    _remaining(deadline)
    b3 = _capture(compiler, deadline)
    cold = _capture(cold_report, deadline)
    cold_sources = admit_cold_build(b3.raw, cold.raw)
    _remaining(deadline)
    generation, baseline = selected.module_selection, selected.module_selection.baseline
    checkout = deepcopy(generation.checkout)
    portable.require(checkout.get("root") == str(ROOT) and checkout.get("status") == "",
                     "source preparation must use the original clean M3 checkout")
    package_sources, package_captures = portable.capture_package_sources(installed=False)
    _remaining(deadline)
    source = {"commit": checkout["head"], "tree": checkout["tree"],
              "support_sha256": package_sources["docs/HIA_SELFHOST_CORE_SUPPORT.json"]["sha256"]}
    portable._source_header(source)
    originals = {}

    def retain(name, path):
        portable.relative(name)
        portable.require(name not in originals, "duplicate installed M3 original member")
        originals[name] = _capture(path, deadline)
        portable.require(len(originals) <= portable.MAX_PACKAGE_FILES,
                         "source preparation inventory exceeds its bound")

    def group(prefix, selection, manifest_path, manifest_name):
        retain(prefix + "/" + manifest_name, manifest_path)
        folder = Path(manifest_path).parent
        for name in selection.value["files"]:
            portable.require("/" not in portable.relative(name), "original source package must be manifest-local")
            retain(prefix + "/" + name, folder / name)
        if "compiler-manifest.json" not in selection.value["files"]:
            retain(prefix + "/compiler-manifest.json", selection.base_path)

    group("originals/baseline", baseline, baseline.snapshots[0][0].path, "module-manifest.json")
    group("originals/generation", generation, generation.snapshots[0][0].path, "module-generation-manifest.json")
    retain(portable.ORIGINALS["core"], selected.snapshots[0][0].path)
    for name in selected.value["files"]:
        portable.require("/" not in portable.relative(name), "Core source member must be manifest-local")
        retain("originals/core/" + name, selected.root / name)
    originals[portable.ORIGINALS["b3"]] = b3
    originals[portable.ORIGINALS["cold"]] = cold
    portable.require(originals["originals/baseline/cold-report.json"].raw == cold.raw,
                     "public helpers and M0 require the same original cold report")
    components, helper_builds, helper_directories = {}, {}, {}
    for role, (selector, module_name, source_name, origin) in portable.COMPONENTS.items():
        if role == "core":
            name = "originals/core/core-admission.manifest.json"
        else:
            path = Path(helper_manifests[role])
            portable.require(path.is_absolute() and path.resolve(strict=True) == path and path.name == "manifest.json",
                             "an original public helper manifest.json is required")
            names, dirs = portable._directory_tree(path.parent)
            portable.require("manifest.json" in names and "build.json" in names,
                             "original helper build and manifest records are required")
            helper_directories[role] = (path.parent, names, dirs)
            for original_name in names:
                retain("originals/helpers/" + role + "/" + original_name, path.parent / original_name)
            name = "originals/helpers/" + role + "/manifest.json"
            helper_builds[role] = "originals/helpers/" + role + "/build.json"
        components[role] = {"selector": selector, "manifest_path": name, "compiler_origin": origin}
    portable.require(sum(len(item.raw) for item in originals.values()) <= portable.MAX_PACKAGE_BYTES,
                     "retained package exceeds its custody bound")
    selected.check()
    original_identity = selected.identity()
    _remaining(deadline)
    source_admission = {"schema": portable.ADMISSION_SCHEMA, "status": "SOURCE_SELECTION_ADMITTED",
        "source": source, "original_selection": original_identity,
        "original_files": {name: _copy_pin(item) for name, item in sorted(originals.items())},
        "helper_builds": helper_builds, "package_sources_sha256": portable.digest(portable.canonical(package_sources)),
        "cold_sources_sha256": portable.digest(portable.canonical(cold_sources)), "scope": portable.scope()}
    from hepta import hia_native_helpers as helpers
    bundle = {"schema": helpers.SCHEMA, "target": helpers.TARGET, "abi": helpers.ABI,
        "helpers": [{"selector": spec["selector"], "manifest_path": spec["manifest_path"],
                     "manifest_sha256": portable.digest(originals[spec["manifest_path"]].raw)}
                    for spec in components.values()]}
    _remaining(deadline)
    output.mkdir(mode=0o700)
    native = output / "native"
    native.mkdir(mode=0o700)
    captures = {}
    for name, original in sorted(originals.items()):
        _remaining(deadline)
        captures[name] = _write(_parents(native, name), original.raw, stat.S_IMODE(original.identity[2]), deadline)
    for name, value in ((portable.ORIGINALS["admission"], source_admission), ("native-helpers.json", bundle)):
        captures[name] = _write(native / name, portable.canonical(value), 0o600, deadline)
    selected.check()
    portable.require(portable.same(selected.identity(), original_identity), "original M3 selection changed while copying")
    portable.require(current_sources() == cold_sources, "cold source closure changed while copying")
    for name, original in originals.items():
        portable.require(_capture(original.path, deadline) == original, "original input changed while copying: " + name)
    for role, (folder, names, dirs) in helper_directories.items():
        portable.require(portable._directory_tree(folder) == (names, dirs), "original helper directory changed: " + role)
    for name, original in package_captures.items():
        portable.require(_capture(original.path, deadline) == original, "package source changed: " + name)
    portable.require(portable.package_source_paths(installed=False) ==
        {name: item.path for name, item in package_captures.items()}, "package source member set changed")
    files = {name: portable._pin(item.raw, stat.S_IMODE(item.identity[2])) for name, item in sorted(captures.items())}
    manifest = {"schema": portable.SCHEMA, "profile": portable.PROFILE, "target": portable.TARGET,
        "qualification": "source-prepared-not-installed-qualified", "scope": portable.scope(), "source": source,
        "compiler": {"path": "originals/generation/compiler-manifest.json",
                     "sha256": files["originals/generation/compiler-manifest.json"]["sha256"]},
        "native_helpers": {"path": "native-helpers.json", "sha256": files["native-helpers.json"]["sha256"]},
        "components": components, "originals": portable.ORIGINALS,
        "package_sources": package_sources, "files": files}
    raw = portable.canonical(manifest)
    portable.require(len(raw) <= portable.MAX_MANIFEST_BYTES, "prepared manifest exceeds its closed bound")
    manifest_path = native / portable.MANIFEST_NAME
    _write(manifest_path, raw, 0o600, deadline)
    copied = portable._Payload(manifest_path, portable.digest(raw), installed=False)
    _remaining(deadline)
    report = {"schema": portable.PREPARATION_SCHEMA, "status": "PREPARED_NOT_QUALIFIED",
        "profile": portable.PROFILE, "manifest_path": str(manifest_path), "manifest_sha256": portable.digest(raw),
        "native_helpers_path": str(copied.helper_path), "native_helpers_sha256": copied.helper_sha256,
        "compiler_manifest_path": str(copied.compiler_manifest_path),
        "compiler_manifest_sha256": copied.value["compiler"]["sha256"], "identity": copied.identity(),
        "native_files": files, "source": source, "original_source_records_rewritten": False,
        "original_physical_custody_restored": False, "default_selected": False,
        "installed_MCP_verified": False, "target_program_executed": False,
        "whole_worker_native": False, "production_activated": False}
    _write(output / "preparation.json", portable.canonical(report), 0o600, deadline)
    _remaining(deadline)
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("output", "module-manifest", "identity-manifest", "assembly-core-manifest",
                 "assembly-renderer-manifest", "compiler", "cold-report"):
        parser.add_argument("--" + name, required=True, type=Path)
    parser.add_argument("--module-manifest-sha256", required=True)
    parser.add_argument("--deadline-monotonic", required=True, type=float)
    args = parser.parse_args(argv)
    report = prepare(args.output, module_manifest=args.module_manifest,
        module_manifest_sha256=args.module_manifest_sha256,
        helper_manifests={"identity": args.identity_manifest, "assembly-core": args.assembly_core_manifest,
                          "assembly-renderer": args.assembly_renderer_manifest},
        compiler=args.compiler, cold_report=args.cold_report, deadline=args.deadline_monotonic)
    print(portable.canonical({key: report[key] for key in ("schema", "status", "profile", "manifest_path",
        "manifest_sha256", "native_helpers_sha256", "default_selected", "installed_MCP_verified")}).decode(), end="")


if __name__ == "__main__":
    main()
