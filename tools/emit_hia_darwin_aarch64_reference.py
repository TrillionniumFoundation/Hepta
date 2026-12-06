#!/usr/bin/env python3
"""Fresh source-bound Apple arm64 objects from actual native workspace stdout."""
from __future__ import annotations
import argparse
import builtins
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools import hia_android_aarch64_current as common
from tools import hia_android_workspace_input as workspace

PROFILE = "hepta.hia.darwin-arm64-native-workspace-reference.v1"
EMITTER_PATHS = tuple(sorted(set(common.EMITTER_PATHS) | {
    "hepta/hia_machine_aarch64_macho.py", "hepta/hia_program_aarch64_darwin.py"}))
SOURCE_PATHS = tuple(sorted(set(EMITTER_PATHS) | {
    "tools/hia_android_aarch64_current.py", "tools/hia_android_workspace_input.py",
    "tools/emit_hia_darwin_aarch64_reference.py", "tools/build_hia_darwin_aarch64_reference.py"}))
canonical, pin, read_file, need = common.canonical, common.pin, common.read_file, common.need


def admit_source(manifest_path, digest):
    raw, identity = read_file(manifest_path, 1 << 20)
    need(pin(raw)["sha256"] == digest and re.fullmatch("[0-9a-f]{64}", digest), "Darwin source manifest SHA")
    manifest = workspace.document(raw)
    need(type(manifest) is dict and set(manifest) == {"schema", "source_commit", "source_tree", "files"}
         and manifest["schema"] == PROFILE + ".source"
         and all(type(manifest[k]) is str and re.fullmatch("[0-9a-f]{40}", manifest[k])
                 for k in ("source_commit", "source_tree"))
         and type(manifest["files"]) is dict and set(manifest["files"]) == set(SOURCE_PATHS),
         "closed exact Darwin source inventory")
    need(ROOT.is_absolute() and ROOT.resolve(strict=True) == ROOT
         and stat.S_ISDIR(ROOT.lstat().st_mode), "ordinary independent Darwin source root")
    root_identity = {key: getattr(ROOT.lstat(), key) for key in common.FIELDS}
    files = {}; texts = {}
    for name in SOURCE_PATHS:
        cursor = ROOT
        for part in Path(name).parts[:-1]:
            cursor /= part
            need(stat.S_ISDIR(cursor.lstat().st_mode), "ordinary Darwin source directory")
        data, actual = read_file(ROOT / name, 2 << 20); expected = manifest["files"][name]
        need(type(expected) is dict and set(expected) == {"bytes", "sha256", "git_blob", "mode"}
             and type(expected["bytes"]) is int and type(expected["mode"]) is int
             and {key: actual[key] for key in expected} == expected, "complete Darwin source bytes: " + name)
        files[name] = actual; texts[name] = data
    need(all(getattr(ROOT.lstat(), key) == value for key, value in root_identity.items()), "stable Darwin source root")
    return manifest, {"manifest": identity, "root": root_identity, "files": files}, texts


def input_workspace(path, digest, source_path, source_digest):
    raw, identity = read_file(path, 4 << 20)
    source_raw, source_identity = read_file(source_path, 1 << 20)
    need(pin(source_raw)["sha256"] == source_digest, "exact original native producer source manifest")
    manifest = workspace.document(source_raw)
    result = workspace.admit(raw, archive_sha256=digest, manifest_sha256=source_digest, manifest=manifest)
    return result, {"archive": identity, "producer_source": source_identity}


def abi_document():
    """C caller probes each argument register and every supported scalar width."""
    types = ("i8", "u16", "i32", "u64", "u8", "i16", "i64", "u32")
    functions = []
    for index, typ in enumerate(types):
        params = [{"name": "v" + str(i), "type": t} for i, t in enumerate(types)]
        functions.append({"name": "arg" + str(index), "params": params, "returns": [typ],
            "effects": [], "entry": "entry", "blocks": [{"id": "entry", "params": params,
                "ops": [], "term": {"op": "ret", "values": ["v" + str(index)]}}]})
    for typ in ("i8", "u8", "i16", "u16", "i32", "u32", "i64", "u64", "isize", "usize", "bool"):
        params = [{"name": "v", "type": typ}]
        functions.append({"name": "echo_" + typ, "params": params, "returns": [typ],
            "effects": [], "entry": "entry", "blocks": [{"id": "entry", "params": params,
                "ops": [], "term": {"op": "ret", "values": ["v"]}}]})
    return {"schema": "hepta.hia.program.v9", "module": "apple_scalar_abi_probe",
            "exports": [f["name"] for f in functions], "functions": functions}


class Captured(common.CapturedEmitter):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == "hepta":
            name = "hepta/__init__.py"
        elif fullname.startswith("hepta."):
            name = fullname.replace(".", "/") + ".py"
        else:
            return None
        need(name in EMITTER_PATHS and name in self.texts, "unadmitted Apple emitter import: " + fullname)
        return importlib.util.spec_from_loader(fullname, self, is_package=fullname == "hepta")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-manifest", type=Path, required=True)
    parser.add_argument("--source-manifest-sha256", required=True)
    parser.add_argument("--workspace-archive", type=Path, required=True)
    parser.add_argument("--workspace-archive-sha256", required=True)
    parser.add_argument("--producer-source-manifest", type=Path, required=True)
    parser.add_argument("--producer-source-manifest-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    need(sys.flags.isolated == 1 and sys.dont_write_bytecode and not sys.flags.optimize,
         "fresh isolated -I -B Apple emitter")
    manifest, source, texts = admit_source(args.source_manifest, args.source_manifest_sha256)
    linked, input_identity = input_workspace(args.workspace_archive, args.workspace_archive_sha256,
        args.producer_source_manifest, args.producer_source_manifest_sha256)
    output = args.output.resolve(); need(output != ROOT and ROOT not in output.parents, "independent fresh emission output")
    os.umask(0o077); output.mkdir(mode=0o700, parents=False)
    need(not any(name == "hepta" or name.startswith("hepta.") for name in sys.modules), "fresh emitter module state")
    captured = Captured(ROOT, texts); sys.meta_path.insert(0, captured)
    original_import = builtins.__import__
    def checked_import(name, *arguments, **keywords):
        need(not any(part in name for part in ("llvm", "hia_program_native", "hia_machine_x64")),
             "forbidden alternate compiler import")
        return original_import(name, *arguments, **keywords)
    builtins.__import__ = checked_import
    def audit(event, values):
        need(event not in {"subprocess.Popen", "os.system", "os.fork", "os.forkpty", "os.posix_spawn", "os.exec"},
             "no external compiler, assembler, or execution during object emission")
    sys.addaudithook(audit)
    from hepta.hia_program import verify_program
    from hepta.hia_program_aarch64_darwin import emit_program_aarch64_darwin
    business = verify_program(linked["core"]); abi_raw = canonical(abi_document()); abi = verify_program(abi_raw)
    objects = {}
    for name, checked, target in (("business-macos", business, "arm64-apple-macos13"),
                                 ("business-ios", business, "arm64-apple-ios16"),
                                 ("abi-macos", abi, "arm64-apple-macos13")):
        artifact = emit_program_aarch64_darwin(checked, target=target)
        for suffix, raw in ((".o", artifact.object_bytes), (".text", artifact.text_bytes),
                            (".input.json", artifact.input_execution_bytes)):
            with (output / (name + suffix)).open("xb") as stream:
                stream.write(raw)
        objects[name] = {"object": pin(artifact.object_bytes), "text": pin(artifact.text_bytes),
            "core_sha256": artifact.core_sha256, "input_sha256": artifact.input_sha256,
            "implementation_sha256": artifact.implementation_sha256, "exports": list(artifact.exports),
            "profile": artifact.profile, "target": artifact.target,
            "input_execution": pin(artifact.input_execution_bytes),
            "source_identity_scope": artifact.source_identity_scope,
            "function_frames": [list(row) for row in artifact.function_frames]}
    for name, raw in (("business.core.json", linked["core"]), ("abi.core.json", abi_raw)):
        with (output / name).open("xb") as stream:
            stream.write(raw)
    need(admit_source(args.source_manifest, args.source_manifest_sha256)[1] == source,
         "unchanged exact Apple producer source")
    need(input_workspace(args.workspace_archive, args.workspace_archive_sha256,
        args.producer_source_manifest, args.producer_source_manifest_sha256)[1] == input_identity,
        "unchanged native workspace producer inputs")
    report = {"schema": PROFILE + ".emission", "status": "PASS_FRESH_MACHO_EMISSION",
        "source_manifest": manifest, "source_manifest_sha256": args.source_manifest_sha256,
        "source": source, "input_identity": input_identity, "native_workspace": linked["binding"],
        "business_core": pin(linked["core"]), "objects": objects,
        "loaded_sources": {name: manifest["files"][name] for name in captured.loaded},
        "external_object_compiler_or_assembler": False, "elf_object_converted": False,
        "llvm_imported": any("llvm" in name for name in sys.modules),
        "macos_execution_qualified": False, "ios_execution_qualified": False,
        "self_hosted_apple_compiler": False, "whole_common_installation_qualified": False}
    with (output / "EMISSION.json").open("xb") as stream:
        stream.write(canonical(report))
    print(json.dumps({"status": report["status"], "objects": objects,
        "source_commit": manifest["source_commit"], "business_core": report["business_core"]}, sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
