"""Build a source-bound HIA native release installer from a qualified compiler.

This remains the explicit hosted bootstrap/custody driver. The produced ELF
installs and verifies packages without Python, libc or another executable.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ''}:
    sys.path.insert(0, str(ROOT))

from tools.build_hia_json_preflight import admit_cold_build, current_sources
from tools.generate_hia_release_install import MAGIC
from tools.qualify_hia_selfhost import compile_stage, invoke
from tools.qualify_hia_selfhost_cli import inspect_executable

SOURCES = (
    'examples/hia_bootstrap/release_install_policy.hepta',
    'examples/hia_bootstrap/release_install_packer.hepta',
    'examples/hia_bootstrap/sha256_stream.hepta',
    'tools/generate_hia_release_install.py',
    'tools/hia_release_install_syscalls.S',
    'tools/build_hia_release_install.py',
)


def _release_source_bundle(inputs):
    """Transport the three original assemblies without rewriting any source."""
    if tuple(inputs) != ("policy", "packer", "sha256"):
        raise ValueError("the release installer source batch must contain all three original installer members")
    wire = bytearray(b"HIAREL01" + struct.pack("<2Q", 3, 0))
    for name, raw in inputs.items():
        if type(raw) is not bytes or not 0 < len(raw) <= 1 << 20:
            raise ValueError("release installer source exceeds the original compiler member bound")
        label = ("release-" + name + ".hepta").encode("ascii")
        wire += struct.pack("<3Q", len(label), 0o400, len(raw)) + label + raw
    if len(wire) > 64 << 20:
        raise ValueError("release installer batch exceeds the original source-builder wire bound")
    return bytes(wire)


def _release_source_result(raw, inputs):
    """Admit the complete echoed sources and all three independently bounded images."""
    if tuple(inputs) != ("policy", "packer", "sha256"):
        raise ValueError("native release installer result requires all three ordered installer sources")
    if type(raw) is not bytes or not 24 <= len(raw) <= 64 << 20:
        raise ValueError("native release installer source result extent differs")
    if raw[:24] != b"HIAREL01" + struct.pack("<2Q", 6, 0):
        raise ValueError("native release installer source result header differs")
    at = 24
    images = {}
    for name, source in inputs.items():
        label = ("release-" + name + ".hepta").encode("ascii")
        for expected_name, expected_source in ((label, source), (label + b".bin", None)):
            if len(raw) - at < 24:
                raise ValueError("truncated native release installer source result row")
            n, mode, size = struct.unpack_from("<3Q", raw, at)
            at += 24
            if (n != len(expected_name) or mode != 0o400
                    or not 0 < size <= 1 << 20
                    or n > len(raw) - at or size > len(raw) - at - n
                    or raw[at:at + n] != expected_name):
                raise ValueError("native release installer source result member differs")
            at += n
            value = raw[at:at + size]
            at += size
            if expected_source is not None:
                if value != expected_source:
                    raise ValueError("native release installer source result changed the original assembly")
            else:
                images[name] = value
    if at != len(raw) or tuple(images) != ("policy", "packer", "sha256"):
        raise ValueError("native release installer source result has trailing or missing members")
    return images


def _native_release_images(output, selection, compiler_raw, inputs):
    """One sealed native source batch; retain the original 20 second call limit."""
    from tools.build_hia_cli_native import _recheck_native_selection
    import fcntl
    import os
    import platform
    import subprocess
    import traceback
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise ValueError("native release installer source builder requires Linux x86-64")
    directory = output / "native-source-builder"
    directory.mkdir(mode=0o700)
    envelope = None
    if 'source_envelope' in selection:
        from tools.hia_source_envelope import form
        wire, envelope = form(selection, directory, 'I', inputs)
    else:
        wire = _release_source_bundle(inputs)
    for filename, data in (("manifest.json", selection["manifest"]),
                           ("execution.elf", selection["image"]),
                           ("input.hiapack", wire)):
        with (directory / filename).open("xb") as stream:
            stream.write(data)
    receipt = {
        **({'source_envelope': envelope} if envelope is not None else {}),
        "schema": "hepta.hia.release-install-native-source-batch.v1", "status": "FAILED",
        "compiler_sha256": sha256(compiler_raw).hexdigest(),
        "selected_manifest_sha256": sha256(selection["manifest"]).hexdigest(),
        "execution_image_sha256": sha256(selection["image"]).hexdigest(),
        "input_sha256": sha256(wire).hexdigest(), "input_bytes": len(wire),
        "member_names": list(inputs), "wall_limit_seconds": 20,
        "transport": "sealed-native-source-cli", "argv_operation": "build",
        "environment": {"PATH": ""}, "python_child_started": False,
        "no_python_compile_fallback": True, "whole_release_build_native": False,
    }
    stdout, stderr, images, failure = b"", b"", None, None
    fd = -1
    try:
        fd = os.memfd_create("hia-release-source-builder", os.MFD_ALLOW_SEALING)
        at = 0
        image = selection["image"]
        while at < len(image):
            count = os.write(fd, image[at:])
            if count <= 0:
                raise OSError("short native release installer source image write")
            at += count
        fcntl.fcntl(fd, getattr(fcntl, "F_ADD_SEALS", 1033), 15)
        receipt["kernel_seals"] = fcntl.fcntl(fd, getattr(fcntl, "F_GET_SEALS", 1034))
        if receipt["kernel_seals"] & 15 != 15:
            raise ValueError("native release installer source executable was not sealed")
        result = subprocess.run(
            ["/proc/self/fd/" + str(fd), "build"], input=wire,
            capture_output=True, env={"PATH": ""}, cwd=directory,
            timeout=20, pass_fds=(fd,),
        )
        stdout, stderr = result.stdout, result.stderr
        receipt["returncode"] = result.returncode
        if result.returncode != 0 or stderr:
            raise ValueError("native release installer source batch failed")
        images = _release_source_result(stdout, inputs)
        receipt["status"] = "COMPILED_THREE_ORIGINAL_RELEASE_SOURCES"
        receipt["images"] = {
            name: {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
            for name, raw in images.items()}

    except BaseException as error:
        failure = error
        if isinstance(error, subprocess.TimeoutExpired):
            stdout, stderr = error.stdout or b"", error.stderr or b""
            receipt["timed_out"] = True
        receipt["error"] = traceback.format_exc()
    finally:
        if fd >= 0:
            os.close(fd)
    try:
        _recheck_native_selection(selection)
        receipt["selected_inputs_unchanged"] = True
    except BaseException as error:
        receipt["readback_error"] = traceback.format_exc()
        receipt["status"] = "FAILED"
        if failure is None:
            failure = error
    for filename, data in (("stdout.hiapack", stdout), ("stderr.bin", stderr)):
        with (directory / filename).open("xb") as stream:
            stream.write(data)
    receipt["stdout"] = {"bytes": len(stdout), "sha256": sha256(stdout).hexdigest()}
    receipt["stderr"] = {"bytes": len(stderr), "sha256": sha256(stderr).hexdigest()}
    if failure is not None:
        receipt["status"] = "FAILED"
    raw = (json.dumps(receipt, indent=2, sort_keys=True) + "\n").encode()
    with (directory / "receipt.json").open("xb") as stream:
        stream.write(raw)
    if failure is not None:
        raise failure
    member_receipts = {
        name: {
            "schema": "hepta.hia.release-install-native-source-member.v1",
            "transport": "sealed-native-source-cli",
            "batch_receipt_sha256": sha256(raw).hexdigest(),
            "compiler_sha256": sha256(compiler_raw).hexdigest(),
            "source_sha256": sha256(inputs[name]).hexdigest(),
            "source_bytes": len(inputs[name]),
            "produced_bytes": len(image), "produced_sha256": sha256(image).hexdigest(),
        } for name, image in images.items()}
    return images, member_receipts



def build(output: Path, compiler: Path, cold_report: Path, *,
          source_builder_manifest=None, source_builder_manifest_sha256=None, native_pack=False):
    if type(native_pack) is not bool or (native_pack and source_builder_manifest is None):
        raise ValueError('native packing requires the pinned source builder')
    if (source_builder_manifest is None) != (source_builder_manifest_sha256 is None):
        raise ValueError("native source-builder manifest and SHA256 must be selected together")
    compiler_bytes, cold_bytes = compiler.read_bytes(), cold_report.read_bytes()
    source_bytes = {name: (ROOT/name).read_bytes() for name in SOURCES}
    admitted = admit_cold_build(compiler_bytes, cold_bytes)
    if any(admitted.get(name) != sha256(raw).hexdigest() for name, raw in source_bytes.items()):
        raise ValueError('release installer source missing from matching cold contract')
    selection = None
    if source_builder_manifest is not None:
        from tools.build_hia_cli_native import _native_selection
        selection = _native_selection(source_builder_manifest, source_builder_manifest_sha256,
                                      compiler_bytes, cold_bytes, admitted)
    packing = None
    if native_pack:
        from tools.hia_release_native_pack import ReleasePack
        packing = ReleasePack('install', selection, admitted)
    output.mkdir(mode=0o700)
    native_images, native_receipts = ({}, {})
    if selection is not None:
        inputs = {label: source_bytes[name]
                  for label, name in zip(("policy", "packer", "sha256"), SOURCES[:3])}
        native_images, native_receipts = _native_release_images(
            output, selection, compiler_bytes, inputs)
    images, receipts = {}, {}
    for label, name in zip(('policy', 'packer', 'sha256'), SOURCES[:3]):
        if selection is None:
            image, receipts[label] = compile_stage(output, label, compiler, source_bytes[name])
        else:
            image = output / (label + ".image.bin")
            with image.open("xb") as stream:
                stream.write(native_images[label])
            receipts[label] = native_receipts[label]
        images[label] = (image, image.read_bytes())
    policy, sha = images['policy'][1], images['sha256'][1]
    if packing is None:
        frame = struct.pack('<3Q', MAGIC, len(policy), len(sha)) + policy + sha
        result, packed = invoke(output, 'release-pack', images['packer'][0], frame)
        size = result.get('core_u32')
        if result.get('status') != 'returned' or type(size) is not int or not 0 < size <= len(packed):
            raise ValueError('native HIA release packer refused image frame')
        raw = packed[:size]
    else:
        result, raw = packing.pack(output, source_bytes[SOURCES[1]], (policy, sha))
    inspection = inspect_executable(raw)
    if (compiler.read_bytes() != compiler_bytes or cold_report.read_bytes() != cold_bytes
            or any((ROOT/name).read_bytes() != data for name, data in source_bytes.items())
            or any(path.read_bytes() != data for path, data in images.values())
            or current_sources() != admitted):
        raise ValueError('release installer inputs changed before publication')
    if selection is not None:
        from tools.build_hia_cli_native import _recheck_native_selection
        _recheck_native_selection(selection)
    if packing is not None:
        packing.check()
    executable = output/'hia-release'
    with executable.open('xb') as stream:
        stream.write(raw)
    executable.chmod(0o700)
    report = {
        'schema': ('hepta.hia.release-install-build.v1' if selection is None
                   else 'hepta.hia.release-install-build.v3' if native_pack
                   else 'hepta.hia.release-install-build.v2'),
        **({"bootstrap_compile_transport": "sealed-native-source-cli",
            "source_builder_manifest_sha256": sha256(selection["manifest"]).hexdigest(),
            "source_builder_image_sha256": sha256(selection["image"]).hexdigest(),
            "source_builder_receipt_sha256": sha256((output / "native-source-builder/receipt.json").read_bytes()).hexdigest(),
            "python_compiler_children_started": 0,
            "host_pack_child_retained": not native_pack,
            "host_bootstrap_admission_custody_and_publication": True}
           if selection is not None else {}),
        'status': 'NATIVE_RELEASE_INSTALLER_BUILT',
        'source_manifest': admitted,
        'source_sha256': {name: sha256(data).hexdigest() for name, data in source_bytes.items()},
        'compiler_sha256': sha256(compiler_bytes).hexdigest(),
        'cold_report_sha256': sha256(cold_bytes).hexdigest(),
        'image_sha256': {name: sha256(data).hexdigest() for name, (_, data) in images.items()},
        'executable_path': executable.name, 'executable_sha256': sha256(raw).hexdigest(),
        'executable': inspection, 'compile_receipts': receipts, 'pack_receipt': result,
        'runtime_python_or_libc_or_child_required': False,
        'host_build_and_code_custody': True,
        'explicit_linux_x86_64_syscall_adapter': True,
        'operator_expected_package_sha256_required': True,
        'release_publication_no_replace': True,
        'failed_stages_retained': True,
        'default_activation_or_worker_migration': False,
        'complete_native_build_or_release_lifecycle': False,
        'whole_native_delivery_qualified': False,
    }
    with (output/'build.json').open('x') as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write('\n')
    return executable


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ('compiler', 'cold-report', 'output'):
        parser.add_argument('--'+name, type=Path, required=True)
    parser.add_argument("--source-builder-manifest", type=Path)
    parser.add_argument("--source-builder-manifest-sha256")
    parser.add_argument("--native-pack", action="store_true")
    args = parser.parse_args()
    if (args.source_builder_manifest is None) != (args.source_builder_manifest_sha256 is None):
        parser.error("source-builder manifest and SHA256 must be selected together")
    if args.native_pack and args.source_builder_manifest is None:
        parser.error("--native-pack requires a pinned source builder")
    print(build(args.output.resolve(), args.compiler.resolve(), args.cold_report.resolve(),
                native_pack=args.native_pack,
                source_builder_manifest=args.source_builder_manifest,
                source_builder_manifest_sha256=args.source_builder_manifest_sha256))


if __name__ == '__main__':
    main()
