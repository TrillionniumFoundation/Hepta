"""Closed inputs for the current direct emitter's separate Android reference.

The old bridge remains a strict compatibility checker for one business Core.
Its original Linux artifact is an input/reference, never the object producer of
this route. Device execution and whole Android backend refinement are separate.
"""
from __future__ import annotations

from hashlib import sha1, sha256
import importlib.abc
import importlib.util
import io
import json
import os
from pathlib import Path, PurePosixPath
import re
import stat
import sys
import types
import zipfile

PACKAGE = "org.hepta.directarm64.currentvisible"
WORKSPACE_PACKAGE = "org.hepta.directarm64.nativeworkspace"
PACKAGE_SUFFIX = re.compile(r"[a-z][a-z0-9]{0,31}\Z")
PROFILE = "hepta.hia.android-current-direct-aarch64.v1"
BACKEND_REFERENCE = "aa50d1a6509e8ae0169b93913b84c7bd0818dd60"
FIELDS = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_uid", "st_gid", "st_size", "st_mtime_ns", "st_ctime_ns")
EMITTER_PATHS = tuple("hepta/" + name + ".py" for name in (
    "__init__ elf_shared_abi hia_capability_flow hia_capability_renaming_native hia_cnf_native "
    "hia_core_admission_native hia_core_diagnostic_protocol hia_core_proof_wire_native "
    "hia_default_native hia_default_native_pin hia_function_shape_native hia_instruction_policy_native "
    "hia_json_canonical_native hia_json_decode hia_json_decode_native hia_json_preflight "
    "hia_json_preflight_native hia_loaded_source hia_machine_aarch64_direct hia_machine_aarch64_elf "
    "hia_native_admission_io hia_native_helpers hia_opcodes hia_program hia_program_aarch64_direct "
    "hia_program_shape_native hia_safe_core_elf hia_safe_core_elf_inventory_native hia_safe_core_x64 "
    "hia_safe_core_x64_decode_native hia_schema hia_sha256_native hia_sha256_stream_native "
    "hia_verified_input_identity hia_worker_bundle hia_worker_scheduling_bundle object_structure object_symbols"
).split())
HELPERS = ("build_hia_android_aarch64_app", "hia_android_aarch64_bridge", "hia_android_aarch64_sources",
           "hia_android_app_file_observation", "hia_android_lan_client", "hia_android_aarch64_device_receipts",
           "qualify_hia_android_aarch64_device", "hia_android_visible_session", "hia_android_workspace_input")
SOURCE_PATHS = tuple(sorted(set(EMITTER_PATHS) | {
    "tools/" + name + ".py" for name in HELPERS + (
        "hia_android_aarch64_current", "emit_hia_android_aarch64_current",
        "build_hia_android_aarch64_current", "qualify_hia_android_aarch64_current", "prepare_hia_android_workspace")
} | {"examples/hia_android_aarch64/current/HiaVisibleSession.java",
     "examples/hia_android_aarch64/current/sha256-workspace.json",
     "tests/fixtures/hia_android_aarch64/VisibleSessionControl.java"}
  | {"examples/hia_android_aarch64/retained/" + name
     for name in ("caller.c", "MainActivity.java", "AndroidManifest.xml")}))


def need(condition, message):
    if not condition:
        raise ValueError("current Android direct reference: " + message)


def selected_package(*, native_workspace, suffix=None):
    """A new observation may only extend one of the two project namespaces."""
    need(type(native_workspace) is bool, "explicit package source scope")
    base = WORKSPACE_PACKAGE if native_workspace else PACKAGE
    if suffix is None or suffix == "":
        return base
    need(type(suffix) is str and PACKAGE_SUFFIX.fullmatch(suffix) is not None,
         "canonical lowercase ASCII package suffix, first letter and at most 32 characters")
    return base + "." + suffix


def package_scope(package):
    need(type(package) is str, "ordinary selected package string")
    for base, scope in ((PACKAGE, "current"), (WORKSPACE_PACKAGE, "workspace")):
        if package == base:
            return scope
        if package.startswith(base + "."):
            suffix = package[len(base) + 1:]
            need(PACKAGE_SUFFIX.fullmatch(suffix) is not None, "canonical exact selected package suffix")
            return scope
    need(False, "one reviewed independent package prefix")


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def read_file(path, limit, *, retain=True):
    path = Path(path)
    fd = os.open(path, os.O_RDONLY | os.O_CLOEXEC | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        before = os.fstat(fd)
        need(stat.S_ISREG(before.st_mode) and 0 <= before.st_size <= limit, "bounded ordinary input")
        digest = sha256(); blob = sha1(b"blob " + str(before.st_size).encode() + b"\0")
        parts = []; size = 0
        while True:
            block = os.read(fd, min(65536, limit + 1 - size))
            if not block:
                break
            size += len(block); need(size <= limit, "input limit")
            digest.update(block); blob.update(block)
            if retain:
                parts.append(block)
        after = os.fstat(fd); final = path.lstat()
        physical = {key: getattr(before, key) for key in FIELDS}
        need(size == before.st_size and all(value == getattr(after, key) == getattr(final, key)
             for key, value in physical.items()), "complete descriptor/path identity")
        return b"".join(parts) if retain else None, {
            "bytes": size, "sha256": digest.hexdigest(), "git_blob": blob.hexdigest(),
            "mode": stat.S_IMODE(before.st_mode), "physical": physical}
    finally:
        os.close(fd)


def source_admission(root, manifest_path, expected_sha256):
    root = Path(root)
    need(root.is_absolute() and root.resolve(strict=True) == root and stat.S_ISDIR(root.lstat().st_mode),
         "ordinary absolute source root")
    before = {key: getattr(root.lstat(), key) for key in FIELDS}
    raw, manifest_pin = read_file(manifest_path, 1 << 20)
    need(re.fullmatch("[0-9a-f]{64}", expected_sha256) and sha256(raw).hexdigest() == expected_sha256,
         "source manifest full SHA256")
    manifest = json.loads(raw)
    need(set(manifest) == {"schema", "source_commit", "source_tree", "direct_backend_reference", "files"}
         and manifest["schema"] == PROFILE + ".source"
         and manifest["direct_backend_reference"] == BACKEND_REFERENCE
         and all(type(manifest[key]) is str and re.fullmatch("[0-9a-f]{40}", manifest[key])
                 for key in ("source_commit", "source_tree"))
         and type(manifest["files"]) is dict and set(manifest["files"]) == set(SOURCE_PATHS),
         "closed exact source manifest")
    files = {}; texts = {}
    for name in SOURCE_PATHS:
        relative = PurePosixPath(name); cursor = root
        need(not relative.is_absolute() and ".." not in relative.parts, "ordinary source path")
        for component in relative.parts[:-1]:
            cursor /= component
            need(stat.S_ISDIR(cursor.lstat().st_mode), "ordinary source directory")
        data, row = read_file(root / name, 2 << 20)
        wanted = manifest["files"][name]
        need(type(wanted) is dict and set(wanted) == {"bytes", "sha256", "git_blob", "mode"}
             and type(wanted["bytes"]) is int and type(wanted["mode"]) is int
             and {key: row[key] for key in wanted} == wanted, "complete source bytes/blob/mode: " + name)
        files[name] = row; texts[name] = data
    need(all(getattr(root.lstat(), key) == value for key, value in before.items()), "stable source root")
    return manifest, {"manifest": manifest_pin, "root_physical": before, "files": files}, texts


def load_helpers(root, texts):
    """Execute only captured admitted helper bytes in a separate package."""
    package = types.ModuleType("hia_android_current_admitted"); package.__path__ = []
    sys.modules[package.__name__] = package
    result = {}
    for stem in HELPERS:
        name = package.__name__ + "." + stem
        module = types.ModuleType(name); module.__file__ = str(Path(root) / "tools" / (stem + ".py"))
        module.__package__ = package.__name__; sys.modules[name] = module
        setattr(package, stem, module)
        exec(compile(texts["tools/" + stem + ".py"], module.__file__, "exec", dont_inherit=True), module.__dict__)
        result[stem] = module
    return result


class CapturedEmitter(importlib.abc.MetaPathFinder, importlib.abc.Loader):
    """No repository import outside the already captured Python closure."""
    def __init__(self, root, texts):
        self.root = Path(root); self.texts = texts; self.loaded = []

    def find_spec(self, fullname, path=None, target=None):
        if fullname == "hepta":
            relative = "hepta/__init__.py"
        elif fullname.startswith("hepta."):
            relative = fullname.replace(".", "/") + ".py"
        else:
            return None
        need(relative in EMITTER_PATHS and relative in self.texts, "unadmitted emitter import: " + fullname)
        return importlib.util.spec_from_loader(fullname, self, is_package=fullname == "hepta")

    def create_module(self, spec):
        return None

    def exec_module(self, module):
        relative = "hepta/__init__.py" if module.__name__ == "hepta" else module.__name__.replace(".", "/") + ".py"
        module.__file__ = str(self.root / relative)
        self.loaded.append(relative)
        exec(compile(self.texts[relative], module.__file__, "exec", dont_inherit=True), module.__dict__)


def current_sources(generated, *, visibility, lease_java, package=PACKAGE):
    """Independent package and finite Activity visibility; exact native bytes."""
    result = dict(generated)
    package_scope(package)
    old = b"org.hepta.directarm64.v9"; new = package.encode()
    for name in ("MainActivity.java", "AndroidManifest.xml"):
        raw = result[name]
        need(old in raw and new not in raw, "one original package namespace")
        result[name] = raw.replace(old, new)
        need(result[name].replace(new, old) == raw, "reversible namespace substitution")
    result["MainActivity.java"] = visibility.java_source(result["MainActivity.java"])
    need(type(lease_java) is bytes and lease_java.startswith(b"package " + PACKAGE.encode() + b";\n"),
         "same independently packaged visibility owner")
    need(lease_java.count(PACKAGE.encode()) == 1, "one exact lease package declaration")
    result["HiaVisibleSession.java"] = lease_java.replace(PACKAGE.encode(), new)
    return result


def installed_package_paths(raw, *, package=PACKAGE):
    package_scope(package)
    need(type(raw) is bytes and 1 <= len(raw) <= 512, "bounded installed package path")
    match = re.fullmatch(rb"package:(/data/app/~~[A-Za-z0-9_-]+={0,2}/" + re.escape(package.encode())
                         + rb"-[A-Za-z0-9_-]+={0,2}/base\.apk)\n", raw)
    need(match is not None, "exact current package path")
    apk = match[1].decode("ascii")
    return apk, str(PurePosixPath(apk).parent / "lib/arm64/libhia_sha_v9.so")


def build_inputs(raw, linux_raw, *, archive_sha256, manifest_sha256, manifest, bridge, reader,
                 workspace_helper=None, package=PACKAGE):
    """Admit the whole newly built archive, never an old APK receipt."""
    scope = package_scope(package)
    need(type(raw) is bytes and 0 < len(raw) <= 8 << 20 and
         sha256(raw).hexdigest() == archive_sha256, "frozen complete current build archive")
    with zipfile.ZipFile(io.BytesIO(raw)) as archive:
        names = archive.namelist(); infos = archive.infolist()
        need(len(names) == len(set(names)) and 1 <= len(names) <= 160
             and sum(row.file_size for row in infos) <= 24 << 20
             and all(not row.is_dir() and row.file_size <= 4 << 20 and not (row.flag_bits & 1)
                     for row in infos), "bounded whole build archive")
        need(all(not PurePosixPath(name).is_absolute() and ".." not in PurePosixPath(name).parts
                 and "keystore" not in name and "\\" not in name for name in names), "public build members only")
        files = {name: archive.read(name) for name in names}
    collection = reader.document(files["COLLECTION.json"])
    need(set(collection) == {"schema", "files"} and collection["schema"] == PROFILE + ".collection"
         and collection["files"] == {name: pin(data) for name, data in files.items() if name != "COLLECTION.json"},
         "complete collection member identity")
    report = reader.document(files["REPORT.json"])
    need(report["schema"] == PROFILE + ".build" and report["status"] == "PASS_BUILD"
         and report["passed"] is True and report["built"] is True and report["debug_signed"] is True
         and report["sources_unchanged"] is True and report["tools_unchanged"] is True
         and report["package"] == package and report["source_manifest"] == manifest
         and report["source"]["manifest"]["sha256"] == manifest_sha256,
         "successful same-source current APK build")
    labels = ("emit-current-business-object", "preprocess-observer", "compile-observer", "preprocess-runtime",
              "compile-runtime", "link", "readelf", "javac", "d8", "aapt2", "zipalign", "keytool",
              "apksigner", "verify-apk")
    need(len(report["commands"]) == len(labels), "all current build commands")
    for index, (label, row) in enumerate(zip(labels, report["commands"])):
        prefix = f"commands/{index:03}-{label}/"
        need(reader.document(files[prefix + "RESULT.json"]) == row, "original complete build command result")
        intent = reader.document(files[prefix + "INTENT.json"])
        need(all(row[key] == value for key, value in intent.items()), "original build command intent")
        need(type(row["returncode"]) is int and row["returncode"] == 0 and row["terminal_echild"] is True
             and row["timed_out"] is False and row["cleanup_error"] is None
             and type(row["seconds"]) is int and row["seconds"] == (30 if index == 0 else 120)
             and row["cleanup_seconds"] == 3, "unchanged build command budget and terminal ownership")
        for stream in ("stdout", "stderr"):
            need(pin(files[prefix + stream]) == row[stream], "complete original build stream")
    selected, parent = bridge.original_inputs(linux_raw)
    business_core = selected["core.json"]; workspace_binding = None
    if scope == "workspace":
        need(workspace_helper is not None and "native-workspace-input.zip" in files,
             "native workspace package requires its whole producer input")
        workspace_raw = files["native-workspace-input.zip"]
        workspace_input = workspace_helper.admit(workspace_raw,
            archive_sha256=pin(workspace_raw)["sha256"], manifest_sha256=manifest_sha256, manifest=manifest)
        business_core = workspace_input["core"]; workspace_binding = workspace_input["binding"]
        need(report["native_workspace"] == workspace_binding
             and report["claims"]["native_workspace_linked"] is True,
             "successful same-candidate real native three-module producer")
    else:
        need("native-workspace-input.zip" not in files and "native_workspace" not in report,
             "original monolithic input scope remains separate")
    fresh = files["current-emission/business.o"]
    need(fresh == files["business.o"] == selected["core.o"] and
         files["business-core.json"] == business_core, "fresh linked object and exact producer input Core")
    emission_raw = files["current-emission/EMISSION.json"]; emission = reader.document(emission_raw)
    need(emission == report["emission"] and pin(emission_raw) == report["emission_receipt"]
         and emission["schema"] == PROFILE + ".emission" and emission["fresh_emission"] is True
         and emission["core"] == pin(business_core) and emission["object"] == pin(fresh)
         and emission.get("native_workspace") == workspace_binding
         and emission["source_manifest_sha256"] == manifest_sha256
         and emission["source_commit"] == manifest["source_commit"]
         and emission["source_tree"] == manifest["source_tree"]
         and emission["direct_backend_reference"] == BACKEND_REFERENCE
         and emission["llvm_imported"] is False and emission["external_object_compiler_or_assembler"] is False
         and emission["self_hosted_android_compiler"] is False
         and emission["loaded_sources"] == {name: manifest["files"][name] for name in emission["loaded_source_paths"]},
         "exact current emission closure and provenance")
    binary = files["libhia_sha_v9.so"]; image = bridge.inspect_android(binary, fresh)
    apk = files["hia-android-current.apk"]
    need(pin(apk) == {key: report["apk"][key] for key in ("bytes", "sha256")}, "same newly signed APK")
    with zipfile.ZipFile(io.BytesIO(apk)) as archive:
        names = archive.namelist(); infos = archive.infolist()
        need(len(names) == len(set(names)) and len(names) <= 16
             and sum(row.file_size for row in infos) <= 8 << 20, "bounded complete APK members")
        members = {name: archive.read(name) for name in names}
    need(report["apk_members"] == {name: pin(data) for name, data in members.items()}
         and [name for name in members if name.startswith("lib/")] == ["lib/arm64-v8a/libhia_sha_v9.so"]
         and members["lib/arm64-v8a/libhia_sha_v9.so"] == binary, "complete packaged current image")
    app_raw = members["assets/android-manifest.json"]; app = reader.document(app_raw)
    need(pin(app_raw) == report["application"] and app["package"] == package
         and app["schema"] == "hepta.hia.android-aarch64-v9-apk-input.v1" and app["profile"] == bridge.PROFILE
         and app["source_manifest_sha256"] == manifest_sha256 and app["current_direct_emission"] == emission
         and app["linked_current_object"] == pin(fresh) and app["images"] == {"9": image}
         and report["image"] == image and app["original_linux_artifact"] == pin(linux_raw)
         and app.get("native_workspace") == workspace_binding
         and app["compiled_core"] == pin(business_core)
         and report["claims"]["current_direct_object_emitted"] is True,
         "application binds actual current producer, object and whole final ELF")
    return {"apk": apk, "elf": binary, "app_raw": app_raw, "image": image, "package": package,
            "binding": {"archive": pin(raw), "source_manifest_sha256": manifest_sha256,
                        "emission": pin(emission_raw), "object": pin(fresh), "core": pin(business_core),
                        "native_workspace": workspace_binding,
                        "apk": pin(apk), "elf": pin(binary), "application": pin(app_raw)}}
