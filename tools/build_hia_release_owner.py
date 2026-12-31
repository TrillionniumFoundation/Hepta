"""Construct a native release owner from four captured current source roles.

The caller admits the complete current source view, ordered source plan, and
same-source cold compiler before calling assemble. This module constructs the
release owner only. It does not run release installation, authorize a Worker,
or publish a release subject. HIAOWPK1 has its own fixed byte carrier; the
existing HIAWIPK1 Worker carrier remains unchanged.
"""
from __future__ import annotations

from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]

from tools.build_hia_installed_worker_entry import _check_pack_output
from tools.build_hia_worker_install_owner import (
    IMAGE_CAPACITY, OUTPUT_CAPACITY, _wire, _write, compare_complete_executable, pin,
)
from tools.generate_hia_release_owner import template
from tools.hia_selfhost_process_owner import run_owned
from tools.qualify_hia_selfhost import compile_stage

# These are explicit role keys. The caller supplies admitted dynamic source
# bytes under these keys; assemble never reads a tracked default owner instead.
SOURCE = "examples/hia_bootstrap/release_owner.hepta"
STAGE = "examples/hia_bootstrap/release_dag.hepta"
SHA = "examples/hia_bootstrap/sha256_stream.hepta"
PACKER = "examples/hia_bootstrap/release_owner_packer.hepta"
ADAPTER = "tools/hia_release_owner_syscalls.S"
PACK_MAGIC = b"HIAOWPK1"
SOURCE_ROLES = (SOURCE, STAGE, SHA, PACKER)
AUXILIARY_SOURCES = (
    ADAPTER,
    "tools/build_hia_release_owner.py",
    "tools/hia_release_owner_pack_child.py",
    "tools/build_hia_worker_install_owner.py",
    "tools/build_hia_installed_worker_entry.py",
    "tools/generate_hia_release_owner.py",
    "tools/hia_release_source_plan.py",
    "tools/hia_selfhost_process_owner.py",
    "tools/qualify_hia_selfhost.py",
)

def invoke_release_packer(output, image_path, image, request, capture):
    """Use the fixed pack protocol without changing the compiler-source loader."""
    if (type(image) is not bytes or not 0 < len(image) <= IMAGE_CAPACITY
            or type(request) is not bytes or not 35 <= len(request) <= OUTPUT_CAPACITY
            or request[:8] != PACK_MAGIC):
        raise ValueError("bounded release pack request required")
    lengths = struct.unpack_from("<3Q", request, 8)
    if not all(0 < n <= IMAGE_CAPACITY for n in lengths) or 32 + sum(lengths) != len(request):
        raise ValueError("complete three-part release pack request required")
    child = ROOT / "tools/hia_release_owner_pack_child.py"
    child_raw = capture.read(child)
    if capture.read(image_path, maximum=IMAGE_CAPACITY) != image:
        raise ValueError("actual release packer image changed")
    stage = output / "pack-owner"
    stage.mkdir(mode=0o700)
    input_ref = _write(stage / "input.bin", request)
    request_ref = _write(stage / "REQUEST.json", _wire(dict(
        schema="hepta.hia.release-owner-pack-request.v1",
        image={"path": str(image_path), **pin(image)}, input=input_ref,
        output=str(stage / "output.bin"), workspace=str(stage / "workspace.bin"),
        capacity=OUTPUT_CAPACITY, workspace_bytes=4096)))
    command = [sys.executable, "-I", "-B", str(child), request_ref["path"], request_ref["sha256"]]
    environment = {"PATH": "", "LANG": "C", "LC_ALL": "C", "GIT_OPTIONAL_LOCKS": "0"}
    owner = run_owned(command, cwd=stage, env=environment,
        stdout_path=stage / "stdout.bin", stderr_path=stage / "stderr.bin",
        receipt_path=stage / "owner.json", qualification_seconds=20, cleanup_seconds=3)
    cleanup = owner["cleanup"]
    if (owner["status"] != "OWNED_PROCESS_COMPLETED" or type(owner["returncode"]) is not int
            or owner["returncode"] != 0 or owner["supervisor_returncode"] != 0
            or owner["qualification_seconds"] != 20 or owner["cleanup_seconds"] != 3
            or owner["timed_out"] or not owner["exit_observed_before_deadline"]
            or not owner["qualification_started"] or not owner["subreaper_enabled"]
            or owner["interrupted_signals"] or owner["event_overflow"]
            or not cleanup["complete"] or not cleanup["leader_reaped"]
            or not cleanup["observed_echild"] or cleanup["remaining_direct_children"]
            or cleanup["errors"] or cleanup["deadline_exceeded"]):
        raise ValueError("original20/+3 native pack owner did not close")
    receipt_raw = capture.read(stage / "owner.json")
    receipt = json.loads(receipt_raw)
    native_request_raw = capture.read(stage / "owner.json.request.json")
    native_request = json.loads(native_request_raw)
    if (owner != dict(receipt, supervisor_returncode=0, receipt_sha256=sha256(receipt_raw).hexdigest())
            or receipt["request_sha256"] != sha256(native_request_raw).hexdigest()
            or native_request["command"] != command or native_request["env"] != environment
            or native_request["cwd"] != str(stage)
            or native_request["qualification_seconds"] != 20 or native_request["cleanup_seconds"] != 3
            or native_request["deadline_ns"] - native_request["started_ns"] != 20 * 10**9
            or native_request["parent_pid"] != receipt["parent_pid"]):
        raise ValueError("actual pack owner/request binding differs")
    for name in ("stderr.bin", "owner.json.stdout.log", "owner.json.stderr.log"):
        if capture.read(stage / name) != b"":
            raise ValueError("native pack owner emitted diagnostics")
    result = json.loads(capture.read(stage / "stdout.bin"))
    full_output = capture.read(stage / "output.bin", maximum=OUTPUT_CAPACITY)
    workspace = capture.read(stage / "workspace.bin", maximum=4096)
    if (len(full_output) != OUTPUT_CAPACITY or len(workspace) != 4096
            or result.get("workspace_sha256") != sha256(workspace).hexdigest()
            or result.get("request_sha256") != request_ref["sha256"]
            or result.get("source_and_image_closed") is not True
            or result.get("limits") != dict(cpu_seconds=10, address_bytes=256 << 20,
                core_dumpable=False, stack_bytes=8 << 20, output_capacity=OUTPUT_CAPACITY, workspace_bytes=4096)):
        raise ValueError("complete native pack transport or original limits differ")
    capture.close()
    result.update(owner=owner, native_request=request_ref,
                  child={"path": str(child), **pin(child_raw)},
                  owner_request={"path": str(stage / "owner.json.request.json"), **pin(native_request_raw)})
    return result, full_output



def assemble(output, compiler, sources, capture):
    """Compile and pack the exact supplied release policy, DAG, SHA and packer.

    capture uses the existing capsule Capture.read(maximum=...) and close()
    interface. Its full originals and physical identities remain owned by the
    caller. No source-view admission or installation result is inferred here.
    """
    if (type(sources) is not dict or set(sources) != set(SOURCE_ROLES)
            or any(type(raw) is not bytes or not 0 < len(raw) <= IMAGE_CAPACITY
                   for raw in sources.values())):
        raise ValueError("complete bounded native release owner source set required")
    output, compiler = Path(output), Path(compiler)
    if (not output.is_absolute() or output.resolve(strict=True) != output
            or not output.is_dir() or any(output.iterdir())):
        raise ValueError("fresh canonical release construction directory required")
    compiler_raw = capture.read(compiler, maximum=IMAGE_CAPACITY)
    auxiliary = {name: capture.read(ROOT / name) for name in AUXILIARY_SOURCES}
    images, compilations = {}, {}
    for name, path in (("policy", SOURCE), ("stage", STAGE), ("sha", SHA), ("packer", PACKER)):
        image, receipt = compile_stage(output, name, compiler, sources[path])
        raw = capture.read(image, maximum=IMAGE_CAPACITY)
        if (receipt.get("input_sha256") != sha256(sources[path]).hexdigest()
                or receipt.get("source_sha256") != sha256(sources[path]).hexdigest()
                or receipt.get("artifact_sha256") != sha256(compiler_raw).hexdigest()
                or receipt.get("produced_bytes") != len(raw)
                or receipt.get("produced_sha256") != sha256(raw).hexdigest()):
            raise ValueError("actual native release compile source or image differs")
        images[name] = raw
        compilations[name] = {
            "source": pin(sources[path]), "image": {"path": str(image), **pin(raw)},
            "native_receipt": receipt,
        }
    parts = (images["policy"], images["stage"], images["sha"])
    request = PACK_MAGIC + struct.pack("<3Q", *map(len, parts)) + b"".join(parts)
    packer_path = Path(compilations["packer"]["image"]["path"])
    receipt, full_output = invoke_release_packer(
        output, packer_path, images["packer"], request, capture)
    actual = _check_pack_output(receipt, full_output, artifact=images["packer"],
                                source=request, capacity=OUTPUT_CAPACITY)
    prefix, holes = template()
    compare_complete_executable(actual, parts, prefix, holes)
    if capture.read(compiler, maximum=IMAGE_CAPACITY) != compiler_raw:
        raise ValueError("native release compiler changed before complete comparison")
    capture.close()
    pack_request_ref = _write(output / "pack-owner.request.bin", request)
    pack_output_ref = _write(output / "pack-owner.complete-output.bin", full_output)
    prefix_ref = _write(output / "owner.adapter-prefix.bin", prefix)
    for reference, expected in ((pack_request_ref, request), (pack_output_ref, full_output),
                                (prefix_ref, prefix)):
        if capture.read(Path(reference["path"]), maximum=OUTPUT_CAPACITY) != expected:
            raise ValueError("complete release construction evidence changed")
    capture.close()
    return actual, {
        "schema": "hepta.hia.native-release-owner-construction.v1",
        "compiler": {"path": str(compiler), **pin(compiler_raw)},
        "source_roles": list(SOURCE_ROLES),
        "auxiliary_sources": {name: pin(raw) for name, raw in auxiliary.items()},
        "compilations": compilations,
        "pack_request": pack_request_ref,
        "pack_output": pack_output_ref,
        "pack_receipt": receipt,
        "adapter_prefix": prefix_ref,
        "adapter_call_holes": holes,
        "complete_executable_comparison": True,
        "release_installation_executed": False,
        "worker_installation_qualified": False,
        "subject_publication_authorized": False,
    }
