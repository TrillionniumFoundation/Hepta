"""Build the native installation owner with a same-source cold compiler.

This constructs an executable, not an installation receipt or a Worker
subject. Its three policies, complete packed output, and mechanical syscall
adapter remain separately captured. The original native compile and invoke
limits are supplied by tools.qualify_hia_selfhost without overrides.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.build_hia_installed_worker_entry import _check_pack_output
from tools.generate_hia_current_worker_capsule_recipes import Capture
from tools.generate_hia_worker_install_owner import worker_template
from tools.qualify_hia_selfhost import compile_stage
from tools.hia_selfhost_process_owner import run_owned


SOURCE = "examples/hia_bootstrap/worker_install_owner.hepta"
STAGE = "examples/hia_bootstrap/worker_install_dag.hepta"
SHA = "examples/hia_bootstrap/sha256_stream.hepta"
PACKER = "examples/hia_bootstrap/worker_install_owner_packer.hepta"
ADAPTER = "tools/hia_worker_install_owner_syscalls.S"
SOURCE_INPUTS = (
    SOURCE, STAGE, SHA, PACKER, ADAPTER,
    "tools/hia_worker_installation_declarations.py",
    "tools/generate_hia_release_owner.py",
    "tools/generate_hia_worker_install_owner.py",
    "tools/build_hia_worker_install_owner.py",
    "tools/hia_worker_install_owner_pack_child.py",
    "tools/hia_selfhost_process_owner.py",
    "tools/build_hia_installed_worker_entry.py",
    "tools/generate_hia_elf_linker.py",
    "tools/build_hia_agent_batch_commit.py",
    "tools/generate_hia_current_worker_capsule_recipes.py",
)
PACK_MAGIC = b"HIAWIPK1"
IMAGE_CAPACITY = 1 << 20
# The original HIAWIPK1 policy permits three individual 1 MiB images and
# rejects a composed ELF larger than 2 MiB. This is not a compiler limit.
OUTPUT_CAPACITY = 2 << 20


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def _write(path, raw, mode=0o600):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, mode)
    try:
        with os.fdopen(fd, "wb", closefd=False) as stream:
            stream.write(raw)
            stream.flush()
        os.fsync(fd)
        os.fchmod(fd, mode)
    finally:
        os.close(fd)
    return {"path": str(path), **pin(raw)}


def _wire(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def compare_complete_executable(actual, parts, prefix, holes):
    """Independently bind every ELF byte and all three relative calls."""
    if (type(actual) is not bytes or type(parts) is not tuple or len(parts) != 3
            or any(type(raw) is not bytes or not 0 < len(raw) <= IMAGE_CAPACITY for raw in parts)
            or type(prefix) is not bytes or len(prefix) < 176
            or set(holes) != {"policy_hole", "stage_hole", "sha_hole"}):
        raise ValueError("native installation owner layout differs")
    expected = bytearray(prefix + b"".join(parts))
    if len(expected) > OUTPUT_CAPACITY:
        raise ValueError("native installation owner exceeds the original image bound")
    struct.pack_into("<2Q", expected, 96, len(expected), len(expected))
    sites = set()
    for index, name in enumerate(("policy_hole", "stage_hole", "sha_hole")):
        site = holes[name]
        if (type(site) is not int or not 177 <= site <= len(prefix) - 4
                or prefix[site - 1] != 0xE8 or any(abs(site - old) < 4 for old in sites)):
            raise ValueError("native installation owner call hole differs")
        sites.add(site)
        target = len(prefix) + sum(len(raw) for raw in parts[:index])
        struct.pack_into("<i", expected, site, target - site - 4)
    if actual != expected:
        raise ValueError("complete native installation owner ELF differs")
    return actual


def invoke_owner_packer(output, image_path, image, request, capture):
    """Use the fixed pack protocol without changing the compiler-source loader."""
    if (type(image) is not bytes or not 0 < len(image) <= IMAGE_CAPACITY
            or type(request) is not bytes or not 35 <= len(request) <= OUTPUT_CAPACITY
            or request[:8] != PACK_MAGIC):
        raise ValueError("bounded installation pack request required")
    lengths = struct.unpack_from("<3Q", request, 8)
    if not all(0 < n <= IMAGE_CAPACITY for n in lengths) or 32 + sum(lengths) != len(request):
        raise ValueError("complete three-part installation pack request required")
    child = ROOT / "tools/hia_worker_install_owner_pack_child.py"
    child_raw = capture.read(child)
    if capture.read(image_path, maximum=IMAGE_CAPACITY) != image:
        raise ValueError("actual installation packer image changed")
    stage = output / "pack-owner"
    stage.mkdir(mode=0o700)
    input_ref = _write(stage / "input.bin", request)
    request_ref = _write(stage / "REQUEST.json", _wire(dict(
        schema="hepta.hia.worker-install-owner-pack-request.v1",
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
    """Construct from an already captured, exact four-source map.

    The ordinary entry below supplies same-source cold admission. This helper
    returns construction evidence only and cannot publish an installation or
    a release subject.
    """
    if (type(sources) is not dict or set(sources) != {SOURCE, STAGE, SHA, PACKER}
            or any(type(raw) is not bytes or not raw for raw in sources.values())):
        raise ValueError("complete native installation owner source set required")
    images, compilations = {}, {}
    for name, path in (("policy", SOURCE), ("stage", STAGE), ("sha", SHA), ("packer", PACKER)):
        image, receipt = compile_stage(output, name, compiler, sources[path])
        raw = capture.read(image, maximum=IMAGE_CAPACITY)
        if (receipt.get("source_sha256") != sha256(sources[path]).hexdigest()
                or receipt.get("produced_bytes") != len(raw)
                or receipt.get("produced_sha256") != sha256(raw).hexdigest()):
            raise ValueError("actual native compile does not bind its complete source and image")
        images[name] = raw
        compilations[name] = {"source": pin(sources[path]), "image": {"path": str(image), **pin(raw)},
                              "native_receipt": receipt}
    parts = (images["policy"], images["stage"], images["sha"])
    request = PACK_MAGIC + struct.pack("<3Q", *map(len, parts)) + b"".join(parts)
    packer_path = Path(compilations["packer"]["image"]["path"])
    receipt, full_output = invoke_owner_packer(output, packer_path, images["packer"], request, capture)
    actual = _check_pack_output(receipt, full_output, artifact=images["packer"],
                                source=request, capacity=OUTPUT_CAPACITY)
    prefix, holes = worker_template()
    compare_complete_executable(actual, parts, prefix, holes)
    capture.close()
    return actual, {
        "compilations": compilations,
        "pack_request": _write(output / "pack-owner.request.bin", request),
        "pack_output": _write(output / "pack-owner.complete-output.bin", full_output),
        "pack_receipt": receipt,
        "adapter_prefix": _write(output / "owner.adapter-prefix.bin", prefix),
        "adapter_call_holes": holes,
        "complete_executable_comparison": True,
    }


def build(output, compiler, cold_report):
    output, compiler, cold_report = map(Path, (output, compiler, cold_report))
    if (not output.is_absolute() or output.exists()
            or output.parent.resolve(strict=True) != output.parent):
        raise ValueError("fresh canonical installation owner output required")
    capture = Capture()
    report = {"schema": "hepta.hia.native-worker-install-owner-build.v1", "built": False,
              "whole_worker_qualified": False, "installation_qualified": False,
              "subject_publication_authorized": False, "production_activated": False}
    closed = False
    try:
        compiler_raw = capture.read(compiler, maximum=IMAGE_CAPACITY)
        cold_raw = capture.read(cold_report)
        admitted = admit_cold_build(compiler_raw, cold_raw)
        sources = {name: capture.read(ROOT / name) for name in SOURCE_INPUTS}
        if (any(admitted.get(name) != sha256(raw).hexdigest() for name, raw in sources.items())
                or current_sources() != admitted):
            raise ValueError("installation owner sources differ from same-source cold replay")
        report.update(compiler={"path": str(compiler), **pin(compiler_raw)},
                      cold_report={"path": str(cold_report), **pin(cold_raw)},
                      sources={name: pin(raw) for name, raw in sources.items()})
        output.mkdir(mode=0o700)
        executable, evidence = assemble(output, compiler,
                                        {name: sources[name] for name in (SOURCE, STAGE, SHA, PACKER)},
                                        capture)
        report.update(evidence)
        if current_sources() != admitted:
            raise ValueError("complete cold source authority changed before publication")
        capture.close()
        report["executable"] = _write(output / "hia-worker-install-owner", executable, 0o500)
        if capture.read(output / "hia-worker-install-owner", maximum=OUTPUT_CAPACITY) != executable:
            raise ValueError("published installation owner bytes differ")
        capture.close()
        if current_sources() != admitted:
            raise ValueError("complete cold source authority changed at publication")
        closed = True
        report["built"] = True
        _write(output / "BUILD.json", _wire(report))
        fd = os.open(output, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
        try:
            os.fsync(fd)
        finally:
            os.close(fd)
        return report
    finally:
        if not closed:
            capture.close()


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    parser.add_argument("--cold-report", type=Path, required=True)
    args = parser.parse_args(argv)
    print(json.dumps(build(args.output, args.compiler, args.cold_report), sort_keys=True))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
