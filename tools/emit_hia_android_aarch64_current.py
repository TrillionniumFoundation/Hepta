#!/usr/bin/env python3
"""Fresh direct A64 emission of the same frozen business Core for Android.

The supplied Core is the input, never an executable fallback. LLVM, x64 code
generation, external compilers and child processes are denied during emission.
This is the hosted direct reference emitter, not a self-hosted Android compiler.
"""
from __future__ import annotations
import argparse
import builtins
from hashlib import sha256
from pathlib import Path
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))
from tools.hia_android_aarch64_current import (
    PROFILE, CapturedEmitter, canonical, load_helpers, need, pin, read_file, source_admission)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--source-manifest", type=Path, required=True)
    ap.add_argument("--source-manifest-sha256", required=True)
    ap.add_argument("--core", type=Path, required=True)
    ap.add_argument("--workspace-archive", type=Path)
    ap.add_argument("--workspace-archive-sha256")
    ap.add_argument("--output", type=Path, required=True)
    args = ap.parse_args(argv)
    need(sys.flags.isolated == 1 and sys.dont_write_bytecode and sys.flags.optimize == 0,
         "isolated -I -B execution")
    manifest, source, texts = source_admission(ROOT, args.source_manifest, args.source_manifest_sha256)
    helpers = load_helpers(ROOT, texts); bridge = helpers["hia_android_aarch64_bridge"]
    raw, core_pin = read_file(args.core, 8 << 20)
    need((args.workspace_archive is None) == (args.workspace_archive_sha256 is None), "complete native workspace selection")
    workspace_binding = None; workspace_identity = None
    if args.workspace_archive is None:
        need(sha256(raw).hexdigest() == bridge.CORE_SHA256, "same exact business Core input")
    else:
        workspace_raw, workspace_identity = read_file(args.workspace_archive, 4 << 20)
        workspace_input = helpers["hia_android_workspace_input"].admit(workspace_raw,
            archive_sha256=args.workspace_archive_sha256, manifest_sha256=args.source_manifest_sha256, manifest=manifest)
        need(raw == workspace_input["core"], "exact actual native three-module output consumed")
        workspace_binding = workspace_input["binding"]
    need(not any(name == "hepta" or name.startswith("hepta.") for name in sys.modules),
         "fresh emitter interpreter without preloaded repository modules")
    args.output.mkdir(mode=0o700, parents=False, exist_ok=False)
    loader = CapturedEmitter(ROOT, texts); sys.meta_path.insert(0, loader)
    original = builtins.__import__
    def admitted(name, *positional, **keywords):
        need(not any(part in name for part in ("llvm", "hia_program_native", "hia_machine_x64")),
             "forbidden business backend import: " + name)
        return original(name, *positional, **keywords)
    builtins.__import__ = admitted
    def no_process(*unused, **keywords):
        raise AssertionError("current direct object emitter launched an external process")
    subprocess.Popen = no_process
    def process_audit(event, arguments):
        if event in {"subprocess.Popen", "os.system", "os.posix_spawn", "os.fork", "os.forkpty", "os.exec"}:
            no_process()
    sys.addaudithook(process_audit)
    from hepta.hia_program import verify_program
    from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct
    image = emit_program_aarch64_direct(verify_program(raw))
    need(not any("llvm" in name for name in sys.modules), "no LLVM module loaded")
    # This strict finite bridge accepts precisely this business object. A future
    # different object needs a reviewed bridge, not a relaxed current gate.
    bridge.object_contract(image.object_bytes)
    (args.output / "business.o").write_bytes(image.object_bytes)
    (args.output / "input-execution.json").write_bytes(image.input_execution_bytes + b"\n")
    record = {"schema": PROFILE + ".emission", "fresh_emission": True,
        "source_manifest_sha256": args.source_manifest_sha256,
        "source_commit": manifest["source_commit"], "source_tree": manifest["source_tree"],
        "direct_backend_reference": manifest["direct_backend_reference"],
        "core": pin(raw), "object": pin(image.object_bytes), "text": pin(image.text_bytes),
        "native_workspace": workspace_binding,
        "emitter_profile": image.profile, "emitter_target": image.target,
        "implementation_sha256": image.implementation_sha256,
        "source_identity_scope": image.source_identity_scope, "exports": image.exports,
        "function_frames": image.function_frames,
        "input_execution": pin(image.input_execution_bytes + b"\n"),
        "loaded_source_paths": sorted(loader.loaded),
        "loaded_sources": {name: manifest["files"][name] for name in sorted(loader.loaded)},
        "llvm_imported": False, "external_object_compiler_or_assembler": False,
        "self_hosted_android_compiler": False}
    need(read_file(args.core, 8 << 20)[1] == core_pin, "terminal Core input binding")
    if workspace_identity is not None:
        need(read_file(args.workspace_archive, 4 << 20)[1] == workspace_identity, "terminal native workspace producer binding")
    need(source_admission(ROOT, args.source_manifest, args.source_manifest_sha256)[1] == source,
         "terminal entire source binding")
    (args.output / "EMISSION.json").write_bytes(canonical(record))
    print(canonical({"status": "PASS_CURRENT_DIRECT_EMISSION", "object": record["object"],
                     "source_commit": record["source_commit"], "source_tree": record["source_tree"]}).decode(), end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
