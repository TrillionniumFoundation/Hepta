"""Build the source-bound CLI control/format companion bundle.

Development compilation is explicit. A qualified bundle still requires the
matching full-source cold report; neither mode expands the native profile.
"""
from __future__ import annotations

import argparse
from contextlib import nullcontext
from hashlib import sha256
import json
from pathlib import Path
import struct

from hepta.hia_optimization import native_optimization_cli_profile

from tools.build_hia_json_preflight import ROOT, admit_cold_build, current_sources
from tools.qualify_hia_selfhost import compile_stage

SOURCES = {
    "control": "examples/hia_bootstrap/cli_control.hepta",
    "format": "examples/hia_bootstrap/cli_format.hepta",
}
CLI_PROFILE = native_optimization_cli_profile()
SCHEMAS = {
    "control": CLI_PROFILE["control_schema"],
    "format": CLI_PROFILE["format_schema"],
}
OWNER_FILES = (
    "hepta/cli.py", "hepta/hia_cli_native.py", "hepta/hia_core_api.py",
    "hepta/hia_optimization.py", "hepta/hia_native_helpers.py",
    "tools/build_hia_cli_native.py",
    "tools/generate_hia_cli_control.py", "tools/hia_cli_control_phases.py",
    "tools/generate_hia_cli_format.py", "tools/hia_cli_unicode_tables.json",
    *SOURCES.values(),
)


def owner_sources():
    return {name: sha256((ROOT / name).read_bytes()).hexdigest() for name in OWNER_FILES}



def _native_selection(manifest_path, manifest_sha256, compiler_raw, cold_raw, sources):
    """Capture an explicitly pinned current-cold native source-builder."""
    from tools.build_hia_source_build import SOURCES as BUILDER_SOURCES, LAYOUT
    from tools.hia_selfhost_contract import PROFILE
    from tools.qualify_hia_selfhost_cli import inspect_executable
    if (type(manifest_sha256) is not str or len(manifest_sha256) != 64
            or any(c not in "0123456789abcdef" for c in manifest_sha256)):
        raise ValueError("native source-builder manifest requires an exact SHA256")
    path = Path(manifest_path).resolve(strict=True)
    raw = path.read_bytes()
    if sha256(raw).hexdigest() != manifest_sha256:
        raise ValueError("native source-builder manifest identity differs")
    def unique_pairs(pairs):
        result = {}
        for key, value in pairs:
            if key in result:
                raise ValueError("duplicate native source-builder manifest key")
            result[key] = value
        return result
    record = json.loads(raw, object_pairs_hook=unique_pairs)
    if (type(record) is not dict
            or record.get("schema") not in ("hepta.hia.source-build-bootstrap.v1",
                                            "hepta.hia.source-build-bootstrap.v2",
                                            "hepta.hia.source-build-bootstrap.v3")
            or record.get("status") != "NATIVE_SOURCE_BUILDER_BUILT"
            or record.get("source_manifest") != sources
            or record.get("source_sha256") != {
                name: sha256((ROOT / name).read_bytes()).hexdigest()
                for name in BUILDER_SOURCES}
            or record.get("compiler_sha256") != sha256(compiler_raw).hexdigest()
            or record.get("cold_report_sha256") != sha256(cold_raw).hexdigest()
            or record.get("executable_path") != "hia-source-build"
            or record.get("native_self_repack_equal") is not True
            or record.get("memory_layout") != LAYOUT
            or type(record.get("input_and_output_limit")) is not int
            or record["input_and_output_limit"] != 64 << 20
            or type(record.get("source_and_image_limit")) is not int
            or record["source_and_image_limit"] != 1 << 20
            or record.get("retained_compiler_profile") != PROFILE
            or record.get("runtime_python_or_libc_or_child_required") is not False
            or record.get("runtime_source_compile_dispatch_owned_by_HIA") is not True):
        raise ValueError("native source-builder lacks the matching current cold binding")
    image_path = path.parent / "hia-source-build"
    if image_path.resolve(strict=True) != image_path or not image_path.is_file():
        raise ValueError("native source-builder image must be an ordinary captured file")
    image = image_path.read_bytes()
    if (record.get("executable_sha256") != sha256(image).hexdigest()
            or record.get("executable") != inspect_executable(image)):
        raise ValueError("native source-builder executable differs from its manifest")
    selection = {"manifest_path": path, "manifest": raw,
                 "image_path": image_path, "image": image}
    if record["schema"] == "hepta.hia.source-build-bootstrap.v3":
        from tools.hia_runtime_manifest import admit
        selection["source_envelope"], selection["runtime_manifest"] = admit(record, sources)
    elif "runtime_manifest" in record:
        raise ValueError("native runtime manifest programs require a v3 builder")
    elif record["schema"] == "hepta.hia.source-build-bootstrap.v2":
        from tools.hia_source_envelope import admit
        selection["source_envelope"] = admit(record, sources)
    elif ("source_envelope" in record
          or (type(record.get("native_bootstrap")) is dict
              and type(record["native_bootstrap"].get("commands")) is list
              and any(type(c) is dict and c.get("label") in
                      ("source-envelope", "runtime-digest", "runtime-manifest")
                      for c in record["native_bootstrap"]["commands"]))):
        raise ValueError("the native source-envelope command requires a v2 builder")
    _recheck_native_selection(selection)
    return selection


def _recheck_native_selection(selection):
    if (selection["manifest_path"].read_bytes() != selection["manifest"]
            or selection["image_path"].read_bytes() != selection["image"]):
        raise ValueError("selected native source-builder changed")


def _cli_source_bundle(inputs):
    """Transport the two original assemblies without rewriting either source."""
    if tuple(inputs) != ("control", "format"):
        raise ValueError("the CLI source batch must contain both original companions")
    wire = bytearray(b"HIAREL01" + struct.pack("<2Q", 2, 0))
    for name, raw in inputs.items():
        if type(raw) is not bytes or not 0 < len(raw) <= 1 << 20:
            raise ValueError("CLI source exceeds the original compiler member bound")
        label = ("cli-" + name + ".hepta").encode("ascii")
        wire += struct.pack("<3Q", len(label), 0o400, len(raw)) + label + raw
    if len(wire) > 64 << 20:
        raise ValueError("CLI batch exceeds the original source-builder wire bound")
    return bytes(wire)


def _cli_source_result(raw, inputs):
    """Admit the complete echoed sources and both independently bounded images."""
    if tuple(inputs) != ("control", "format"):
        raise ValueError("native CLI result requires both ordered companion sources")
    if type(raw) is not bytes or not 24 <= len(raw) <= 64 << 20:
        raise ValueError("native CLI source result extent differs")
    if raw[:24] != b"HIAREL01" + struct.pack("<2Q", 4, 0):
        raise ValueError("native CLI source result header differs")
    at = 24
    images = {}
    for name, source in inputs.items():
        label = ("cli-" + name + ".hepta").encode("ascii")
        for expected_name, expected_source in ((label, source), (label + b".bin", None)):
            if len(raw) - at < 24:
                raise ValueError("truncated native CLI source result row")
            n, mode, size = struct.unpack_from("<3Q", raw, at)
            at += 24
            if (n != len(expected_name) or mode != 0o400
                    or not 0 < size <= 1 << 20
                    or n > len(raw) - at or size > len(raw) - at - n
                    or raw[at:at + n] != expected_name):
                raise ValueError("native CLI source result member differs")
            at += n
            value = raw[at:at + size]
            at += size
            if expected_source is not None:
                if value != expected_source:
                    raise ValueError("native CLI source result changed the original assembly")
            else:
                images[name] = value
    if at != len(raw) or tuple(images) != ("control", "format"):
        raise ValueError("native CLI source result has trailing or missing members")
    return images


def _native_cli_images(output, selection, compiler_raw, inputs):
    """One sealed native source batch; retain the original 20 second call limit."""
    import fcntl
    import os
    import platform
    import subprocess
    import traceback
    if platform.system() != "Linux" or platform.machine() != "x86_64":
        raise ValueError("native CLI source builder requires Linux x86-64")
    directory = output / "native-source-builder"
    directory.mkdir(mode=0o700)
    envelope = None
    if 'source_envelope' in selection:
        from tools.hia_source_envelope import form
        wire, envelope = form(selection, directory, 'C', inputs)
    else:
        wire = _cli_source_bundle(inputs)
    for filename, data in (("manifest.json", selection["manifest"]),
                           ("execution.elf", selection["image"]),
                           ("input.hiapack", wire)):
        with (directory / filename).open("xb") as stream:
            stream.write(data)
    receipt = {
        **({'source_envelope': envelope} if envelope is not None else {}),
        "schema": "hepta.hia.cli-native-source-batch.v1", "status": "FAILED",
        "compiler_sha256": sha256(compiler_raw).hexdigest(),
        "selected_manifest_sha256": sha256(selection["manifest"]).hexdigest(),
        "execution_image_sha256": sha256(selection["image"]).hexdigest(),
        "input_sha256": sha256(wire).hexdigest(), "input_bytes": len(wire),
        "member_names": list(inputs), "wall_limit_seconds": 20,
        "transport": "sealed-native-source-cli", "argv_operation": "build",
        "environment": {"PATH": ""}, "python_child_started": False,
        "no_python_compile_fallback": True, "whole_cli_native": False,
    }
    stdout, stderr, images, failure = b"", b"", None, None
    fd = -1
    try:
        fd = os.memfd_create("hia-cli-source-builder", os.MFD_ALLOW_SEALING)
        at = 0
        image = selection["image"]
        while at < len(image):
            count = os.write(fd, image[at:])
            if count <= 0:
                raise OSError("short native CLI source image write")
            at += count
        fcntl.fcntl(fd, getattr(fcntl, "F_ADD_SEALS", 1033), 15)
        if fcntl.fcntl(fd, getattr(fcntl, "F_GET_SEALS", 1034)) & 15 != 15:
            raise ValueError("native CLI source executable was not sealed")
        result = subprocess.run(
            ["/proc/self/fd/" + str(fd), "build"], input=wire,
            capture_output=True, env={"PATH": ""}, cwd=directory,
            timeout=20, pass_fds=(fd,),
        )
        stdout, stderr = result.stdout, result.stderr
        receipt["returncode"] = result.returncode
        if result.returncode != 0 or stderr:
            raise ValueError("native CLI source batch failed")
        images = _cli_source_result(stdout, inputs)
        receipt["status"] = "COMPILED_BOTH_ORIGINAL_CLI_SOURCES"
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
            "schema": "hepta.hia.cli-native-source-member.v1",
            "transport": "sealed-native-source-cli",
            "batch_receipt_sha256": sha256(raw).hexdigest(),
            "compiler_sha256": sha256(compiler_raw).hexdigest(),
            "source_sha256": sha256(inputs[name]).hexdigest(),
            "source_bytes": len(inputs[name]),
            "produced_bytes": len(image), "produced_sha256": sha256(image).hexdigest(),
        } for name, image in images.items()}
    return images, member_receipts


def _build(output, compiler, *, cold_report=None,
           source_builder_manifest=None, source_builder_manifest_sha256=None):
    if (source_builder_manifest is None) != (source_builder_manifest_sha256 is None):
        raise ValueError("native source-builder manifest and SHA256 must be selected together")
    if source_builder_manifest is not None and cold_report is None:
        raise ValueError("native source-builder selection requires the matching full cold report")
    compiler_raw = compiler.read_bytes()
    cold_raw = cold_report.read_bytes() if cold_report is not None else None
    sources = admit_cold_build(compiler_raw, cold_raw) if cold_raw is not None else None
    before = owner_sources()
    inputs = {name: (ROOT / path).read_bytes() for name, path in SOURCES.items()}
    route_inputs = {name: (ROOT / "hepta" / name).read_bytes()
                    for name in CLI_PROFILE["route_source_files"]}
    if any(before["hepta/" + name] != sha256(raw).hexdigest()
           for name, raw in route_inputs.items()):
        raise ValueError("CLI route inputs changed during capture")
    if sources is not None and any(sources.get(name) != digest for name, digest in before.items()):
        raise ValueError("CLI bundle inputs are outside the matching current cold closure")
    selection = None
    if source_builder_manifest is not None:
        selection = _native_selection(source_builder_manifest, source_builder_manifest_sha256,
                                      compiler_raw, cold_raw, sources)
    output.mkdir(mode=0o700)
    native_images, native_receipts = ({}, {})
    if selection is not None:
        native_images, native_receipts = _native_cli_images(output, selection, compiler_raw, inputs)
    bundle = {"schema": CLI_PROFILE["bundle_schema"], "profile": CLI_PROFILE,
              "route_sources": {name: sha256(raw).hexdigest()
                                for name, raw in route_inputs.items()}}
    receipts, pending = {}, {}
    context = nullcontext()
    if selection is not None and "runtime_manifest" in selection:
        from tools.hia_runtime_manifest import RuntimeManifest
        source_receipt = (output / "native-source-builder/receipt.json").read_bytes()
        context = RuntimeManifest(output, selection)
    with context as runtime:
        if runtime is not None:
            compiler_key = runtime.digest("compiler", compiler_raw)
        for name, raw in inputs.items():
            directory = output / name
            directory.mkdir(mode=0o700)
            if selection is None:
                image, receipt = compile_stage(directory, "cli-" + name, compiler, raw)
                body = image.read_bytes()
            else:
                image = directory / ("cli-" + name + ".image.bin")
                body, receipt = native_images[name], native_receipts[name]
                if runtime is None:
                    with image.open("xb") as stream:
                        stream.write(body)
                    body = image.read_bytes()
                else:
                    pending[name + "/" + image.name] = body
            manifest = {"schema": SCHEMAS[name], "source_sha256": sha256(raw).hexdigest(),
                        "image_path": image.name, "image_sha256": sha256(body).hexdigest(),
                        "compiler_sha256": sha256(compiler_raw).hexdigest()}
            member = name + "/manifest.json"
            if runtime is None:
                target = output / member
                target.write_text(json.dumps(manifest, indent=2, sort_keys=True) + "\n")
                rendered = target.read_bytes()
            else:
                tag = {"control": b"c", "format": b"f"}[name]
                rendered = runtime.member(tag, name, compiler_key, raw, body, manifest)
                pending[member] = rendered
            bundle[name + "_manifest"] = member
            bundle[name + "_manifest_sha256"] = sha256(rendered).hexdigest()
            receipts[name] = {"manifest": manifest, "native_compile_receipt": receipt}
        if runtime is not None:
            wire = runtime.bundle(pending["control/manifest.json"], pending["format/manifest.json"],
                                  bundle, route_sources=route_inputs)

    def recheck():
        after = owner_sources()
        if (before != after or compiler.read_bytes() != compiler_raw
                or any((ROOT / SOURCES[name]).read_bytes() != raw for name, raw in inputs.items())
                or any((ROOT / "hepta" / name).read_bytes() != raw
                       for name, raw in route_inputs.items())
                or (cold_report is not None
                    and (cold_report.read_bytes() != cold_raw or current_sources() != sources))):
            raise ValueError("CLI bundle build inputs changed")
        if selection is not None:
            _recheck_native_selection(selection)
        if runtime is not None:
            runtime.recheck()
            if (output / "native-source-builder/receipt.json").read_bytes() != source_receipt:
                raise ValueError("CLI source builder receipt changed")
        return after

    after = recheck()
    target = output / "manifest.json"
    if runtime is None:
        target.write_text(json.dumps(bundle, indent=2, sort_keys=True) + "\n")
    report = {
        **({"runtime_manifest_receipt": runtime.receipt} if runtime is not None else {}),
        "schema": "hepta.hia.cli-native-build.v1" if selection is None else "hepta.hia.cli-native-build.v2",
        **({"bootstrap_compile_transport": "sealed-native-source-cli",
            "source_builder_manifest_sha256": sha256(selection["manifest"]).hexdigest(),
            "source_builder_image_sha256": sha256(selection["image"]).hexdigest(),
            "source_builder_receipt_sha256": sha256((output / "native-source-builder/receipt.json").read_bytes()).hexdigest(),
            "python_compiler_children_started": 0,
            "host_bootstrap_admission_custody_and_publication": True}
           if selection is not None else {}),
        "scope": "MATCHING_SOURCE_COLD_BUILD" if cold_raw is not None else "DEVELOPMENT_ONLY_NOT_MATCHING_SOURCE_COLD",
        "source_manifest": sources, "owner_sources_before": before, "owner_sources_after": after,
        "compiler_sha256": sha256(compiler_raw).hexdigest(),
        "cold_report_sha256": sha256(cold_raw).hexdigest() if cold_raw is not None else None,
        "children": receipts, "bundle": bundle,
        "optimization_control_profile": CLI_PROFILE,
        "optimization_semantic_checker_owned_by_HIA": False,
        "native_compiler_profile_expanded": False,
        "retained_foreign_owners": ["semantic action bodies", "read_bounded file policy",
                                    "publication bodies", "ordinary successful pretty-JSON presentation"],
        "production_activated": False, "whole_cli_native": False,
        "whole_native_delivery_qualified": False,
    }
    serialized = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if runtime is None:
        (output / "build.json").write_text(serialized)
    else:
        from tools.build_hia_machine_encoding import _publish
        pending["build.json"] = serialized.encode()
        pending["manifest.json"] = wire
        _publish(output, pending, recheck)
    return target


def build(output, compiler, cold_report, *,
          source_builder_manifest=None, source_builder_manifest_sha256=None):
    return _build(Path(output), Path(compiler), cold_report=Path(cold_report),
                  source_builder_manifest=source_builder_manifest,
                  source_builder_manifest_sha256=source_builder_manifest_sha256)


def build_development(output, compiler):
    return _build(Path(output), Path(compiler))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--compiler", type=Path, required=True)
    selection = parser.add_mutually_exclusive_group(required=True)
    selection.add_argument("--cold-report", type=Path)
    selection.add_argument("--development", action="store_true")
    parser.add_argument("--source-builder-manifest", type=Path)
    parser.add_argument("--source-builder-manifest-sha256")
    args = parser.parse_args()
    pair = (args.source_builder_manifest, args.source_builder_manifest_sha256)
    if any(value is not None for value in pair):
        if not all(value is not None for value in pair) or args.cold_report is None:
            parser.error("source-builder manifest and SHA256 require --cold-report together")
    print(build_development(args.output, args.compiler) if args.development
          else build(args.output, args.compiler, args.cold_report,
                     source_builder_manifest=args.source_builder_manifest,
                     source_builder_manifest_sha256=args.source_builder_manifest_sha256))
