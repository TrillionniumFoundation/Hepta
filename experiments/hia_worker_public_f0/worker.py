"""One-request, object-only worker. All paths and authority are operator options."""
import argparse
import os
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from f0_contract import (BASE, CLI, CORE, HEAD, OBJECT, PROFILE, SOURCE, TOOL, TREE, admit, checkout,
                         describe, digest, fixture, identity, object_evidence, require)


def check_owner(owner):
    cleanup = owner["cleanup"]
    require(owner["status"] == "OWNED_PROCESS_COMPLETED" and type(owner["returncode"]) is int
            and owner["returncode"] == 0 and owner["supervisor_returncode"] == 0
            and owner["qualification_seconds"] == 45 and owner["cleanup_seconds"] == 3
            and owner["event_overflow"] is False and cleanup["deadline_exceeded"] is False
            and owner["timed_out"] is False and owner["exit_observed_before_deadline"] is True
            and cleanup["leader_reaped"] is cleanup["observed_echild"] is cleanup["complete"] is True
            and cleanup["errors"] == cleanup["remaining_direct_children"] == [], "owned producer failed")


def check_receipt(receipt, request, selected, data):
    from hepta.hia_module_compiler_v9_core_producer import validate_observation
    from hepta.hia_module_core_json_intake import validate_intake
    from hepta.hia_program_selfhost import _read
    module = selected.module_selection
    flat = _read(module.base_path.parent / "generation.m3-slot.compiler.image.bin", 1 << 20)
    inventory = object_evidence(data, flat.raw)
    require(receipt["inventory"] == inventory and receipt["compiler_sha256"] ==
            digest(module.base.executable) == CLI and receipt["seals"] == 15, "compiler identity")
    for field in ("request_sha256", "catalog_sha256", "profile_sha256"):
        require(receipt[field] == request[field], "wrong receipt binding")
    program = fixture()
    ref, intake = receipt["core_artifact"], receipt["intake"]
    validate_intake(intake, program.canonical_bytes, program.canonical_bytes, ref, selected.owner_identities())
    require(intake["caller_kind"] == "agent_program" and ref["sha256"] == CORE, "native intake")
    validate_observation(receipt["admission"], program, selected.core_selection.identity())
    capture = receipt["capture"]
    require(type(capture["returncode"]) is int and capture["returncode"] == 0
            and capture["execution"] == "sealed-memfd-exec" and capture["runtime_executable_dependencies"] == []
            and capture["leader_reaped"] is capture["stdout_complete"] is capture["stderr_complete"] is True
            and capture["stdin_sha256"] == CORE and capture["stdout_sha256"] == OBJECT
            and capture["stderr_sha256"] == digest(b"") and capture["stderr_bytes"] == 0
            and capture["stdout_bytes"] == len(data)
            and capture["stdin_written_bytes"] == capture["stdin_bytes"] == len(program.canonical_bytes)
            and 0 < capture["wall_seconds"] < 10, "native capture")
    selected.check()
    return inventory


def publish(stage, target, data, recheck):
    from hepta.artifact_publication import publish_verified, verify_published, withdraw_own_link
    from hepta.hia_program_selfhost import _OutputDirectory
    directory = _OutputDirectory(target.parent)
    try:
        directory.check()
        anchored = directory.anchor / target.name
        recheck()
        publication = publish_verified(stage, anchored, data)
        try:
            recheck()
            directory.check()
            verify_published(stage, target, data)
            require(stage.stat().st_nlink == 2, "unexpected publication link count")
            directory.check()
            stage.unlink()
            return publication
        except BaseException:
            withdraw_own_link(stage, anchored)
            raise
    finally:
        directory.close()


def emit(args, raw):
    from hepta.hia_agent_store import decode_data
    from hepta.hia_module_compiler_v9_generation_json_producer import ModuleV9GenerationJsonSelection
    from hepta.hia_program_selfhost import _read
    from tools.hia_selfhost_process_owner import run_owned
    request = admit(raw, args.manifest_sha256)
    root, work, target, manifest = args.checkout, args.work, args.output, args.manifest
    require(args.allow_public_f0_object and all((work, target, manifest)), "explicit object approval required")
    require(manifest.resolve(strict=True) == manifest, "canonical operator-selected manifest")
    for path in (work, target):
        require(path.resolve() == path and not path.exists() and not path.is_symlink()
                and not path.is_relative_to(root) and not path.is_relative_to(manifest.parent),
                "expected fresh external locations")
    require(work != target and work.parent == target.parent and target.suffix == ".o",
            "new sibling evidence directory and object path required")
    parent = target.parent.stat()
    require(parent.st_uid == os.geteuid() and not parent.st_mode & 0o022, "private output parent required")
    selected = ModuleV9GenerationJsonSelection(manifest, args.manifest_sha256)
    work.mkdir(mode=0o700)
    with (work / "request.json").open("xb") as request_file:
        request_file.write(raw)
    owner = run_owned([sys.executable, "-I", "-B", str(BASE / "emit_child.py"), str(root),
                       str(manifest), args.manifest_sha256, request["request_sha256"]],
        cwd=str(work), env={"PATH": "/usr/bin:/bin", "LC_ALL": "C.UTF-8", "TZ": "UTC"},
        stdout_path=work / "observation.json", stderr_path=work / "stderr.log",
        receipt_path=work / "owner.json", qualification_seconds=45, cleanup_seconds=3)
    check_owner(owner)
    require((work / "stderr.log").read_bytes() == b"", "unexpected child diagnostics")
    receipt = decode_data(_read(work / "observation.json", 2 << 20).raw)
    stage = work / "pending-stage.bin"
    data = _read(stage, 1 << 20).raw
    inventory = check_receipt(receipt, request, selected, data)

    def recheck():
        checkout(root)
        selected.check()
        # publish_verified and verify_published own the exact two-link window.
        require(admit(_read(work / "request.json", 4096).raw, args.manifest_sha256) == request,
                "publication inputs changed")
        now = target.parent.stat()
        require((now.st_dev, now.st_ino) == (parent.st_dev, parent.st_ino), "output directory changed")

    result = {"schema": "hia-public-f0-worker-report-v1", "tool": TOOL, "status": "emitted",
              "head": HEAD, "tree": TREE, "profile": PROFILE, **identity(args.manifest_sha256),
              "manifest_sha256": args.manifest_sha256, "request_sha256": request["request_sha256"],
              "compiler_sha256": CLI, "source_sha256": SOURCE, "core_sha256": CORE,
              "inventory": inventory, "native_intake": receipt["intake"]["completed_owner_calls_by_role"],
              "worker_target_invocations": 0, "execution_authority": False, "release_qualified": False}
    stage.chmod(0o400)
    result["publication"] = publish(stage, target, data, recheck)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group(required=True)
    modes.add_argument("--describe", action="store_true")
    modes.add_argument("--request-json-stdin", action="store_true")
    parser.add_argument("--allow-public-f0-object", action="store_true")
    parser.add_argument("--checkout", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    for name in ("manifest", "work", "output"):
        parser.add_argument("--" + name, type=Path)
    args = parser.parse_args()
    os.umask(0o077)
    checkout(args.checkout)
    sys.path.insert(0, str(args.checkout))
    from hepta.hia_agent_store import wire
    if args.describe:
        require(not any((args.allow_public_f0_object, args.manifest, args.work, args.output)),
                "describe and execution are separate modes")
        result = describe(args.manifest_sha256)
    else:
        result = emit(args, sys.stdin.buffer.read(4097))
    sys.stdout.buffer.write(wire(result) + b"\n")


if __name__ == "__main__":
    try:
        main()
    except (ValueError, OSError, RuntimeError, TypeError, KeyError) as error:
        sys.stderr.write("E_HIA_PUBLIC_F0_HOLD " + str(error)[:1024] + "\n")
        sys.exit(2)
