"""Build one checked HIA scalar source for five targets, optionally iOS Simulator and Windows x64."""
from __future__ import annotations

import argparse
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import struct
import sys
import tempfile
import zipfile

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from hepta.artifact_publication import publish_verified
from hepta.hia_agent_assembly import MAX_SOURCE_BYTES, assemble_program
from hepta.hia_arm64_object_format import bind_arm64_scalar_object
from hepta.hia_arm64_object_validation import Budget, capture_regular
from hepta.hia_arm64_scalar import _source_snapshot
from hepta.hia_core_api import build_core, build_profiles
from hepta.hia_machine_aarch64_macho import CPU_TYPE_ARM64, write_macho_object
from hepta.hia_native_helpers import native_helpers_scope_active
from hepta.object_symbols import inspect_object_symbols

MAC = "arm64-apple-macos13"
ANDROID = "aarch64-linux-android"
IOS = "arm64-apple-ios16"
IOS_SIM = "arm64-apple-ios16-simulator"
LINUX_X86 = "x86_64-unknown-linux-gnu"
LINUX_ARM = "aarch64-unknown-linux-gnu"
WINDOWS = "x86_64-pc-windows-msvc"
# Admit the narrowest domains first. Never infer the backend from the host.
BACKENDS = {
    MAC: "macos-arm64-scalar-object-hosted",
    ANDROID: "android-arm64-scalar-object-hosted",
    LINUX_X86: "native",
    LINUX_ARM: "aarch64-direct",
}


def _digest(raw):
    return sha256(raw).hexdigest()


def _snapshot():
    if native_helpers_scope_active():
        raise ValueError("portable hosted build refuses active native helper scopes")
    return {
        "package_sha256": _source_snapshot(),
        "builder_sha256": _digest(Path(__file__).read_bytes()),
        "emulator_driver_sha256": _digest(
            Path(__file__).with_name("hia_portable_scalar_emulation.py").read_bytes()),
    }


def _apple_phone(text, symbol, mac, *, target=IOS):
    """Emit a separate Mach-O per platform from the same checked A64 text."""
    if target not in (IOS, IOS_SIM):
        raise ValueError("expected an explicit iOS device or simulator target")
    platform, ident = ("ios", 2) if target == IOS else ("ios-simulator", 7)
    obj = write_macho_object(text, [
        {"name": symbol, "offset": 0, "size": len(text), "global": True},
    ], [], platform=platform)
    # The independent macOS binder has already checked the full sibling object.
    # Only LC_BUILD_VERSION may differ. Verify the whole iOS command including
    # the target-specific platform, minOS=16.0, SDK=0 and ntools=0.
    command = struct.pack("<6I", 0x32, 24, ident, 16 << 16, 0, 0)
    if obj != mac[:184] + command + mac[208:]:
        raise ValueError("iOS object differs outside the exact platform command")
    return obj


def _inventory(obj, target, symbol):
    fmt = "MACHO64" if target in (MAC, IOS, IOS_SIM) else "ELF64"
    machine = CPU_TYPE_ARM64 if fmt == "MACHO64" else (62 if target == LINUX_X86 else 183)
    expected = {"abort"} if target in (LINUX_X86, LINUX_ARM) else set()
    if inspect_object_symbols(obj, fmt, machine) != {"defined": {symbol}, "undefined": expected}:
        raise ValueError("unexpected scalar export or import on " + target)
    return {"format": fmt, "imports": sorted(expected), "bytes": len(obj),
            "sha256": _digest(obj), "path": target + ".o"}


def _objects(checked, symbol, work):
    profiles, objects, records = build_profiles(), {}, {}
    for target, backend in BACKENDS.items():
        path = work / (target + ".o")
        receipt = build_core(checked, path, backend=backend, target=target, kind="object")
        obj = path.read_bytes()
        required = {"ok": True, "target": target, "kind": "object",
                    "core_sha256": checked.sha256, "input_sha256": checked.input_sha256,
                    "profile": profiles[backend]["profile"], "exports": [symbol],
                    "artifact_bytes": len(obj), "artifact_sha256": _digest(obj)}
        if any(receipt.get(k) != v for k, v in required.items()):
            raise ValueError("inconsistent object receipt on " + target)
        objects[target] = obj
        records[target] = {**_inventory(obj, target, symbol), "backend": backend,
                           "profile": receipt["profile"]}
    text = bind_arm64_scalar_object(objects[MAC], symbol, MAC).text
    if text != bind_arm64_scalar_object(objects[ANDROID], symbol, ANDROID).text:
        raise ValueError("macOS and Android scalar text differs")
    objects[IOS] = _apple_phone(text, symbol, objects[MAC])
    records[IOS] = {**_inventory(objects[IOS], IOS, symbol),
                    "backend": "experimental-ios-scalar", "registered_backend": False}
    return objects, records, text


def _windows_leaf(checked, symbol, snapshot):
    """Emit directly from the same canonical Core. Require an independent COFF check."""
    from hepta.hia_windows_x64_scalar import PROFILE, emit_windows_x64_scalar_object
    from hepta.hia_windows_x64_scalar_validation import validate_windows_x64_scalar_object

    core = checked.canonical_bytes
    image = emit_windows_x64_scalar_object(core, target=WINDOWS)
    obj = image.object_bytes
    proof = validate_windows_x64_scalar_object(core, obj, target=WINDOWS)
    if proof.get("ok") is not True or proof.get("status") != "smt_validated_not_executed":
        raise ValueError("Windows x64 object validation failed (requires z3-solver 4.15.4.0): "
                         + str(proof.get("status")))
    rows = proof["obligations"]
    binding = proof["object_binding"]
    if not (checked.sha256 == image.core_sha256 == image.source_sha256
            == proof["input_sha256"] == proof["core_sha256"] == _digest(core)
            and snapshot["package_sha256"] == image.source_snapshot_sha256
            and _digest(obj) == proof["object_sha256"] == binding["object_sha256"]
            and binding["target"] == WINDOWS and image.export == symbol
            and binding["exports"][symbol]["text_sha256"] == _digest(image.text_bytes)
            and not binding["imports"] and not binding["relocations"]
            and proof["scope"]["execution_authorized"] is False
            and [row["name"] for row in rows] == ["full_rax_equals_core_u64_result",
                "nonvolatile_gprs_and_rsp_unchanged_before_ret"]
            and all(row["result"] == row["expected"] == "unsat"
                    and row["smt2_sha256"] == _digest(row["smt2"].encode()) for row in rows)):
        raise ValueError("inconsistent Windows x64 object proof")
    return obj, {
        "path": WINDOWS + ".obj", "format": "COFF", "imports": [], "profile": PROFILE,
        "backend": "experimental-windows-x64-scalar", "registered_backend": False,
        "sha256": _digest(obj), "bytes": len(obj), "text_sha256": _digest(image.text_bytes),
        "text_bytes": len(image.text_bytes), "native_execution": False,
        "validation": {"profile": proof["profile"], "status": proof["status"],
                       "z3": proof["solver_before"]["version"], "core_sha256": checked.sha256,
                       "unsat": {r["name"]: r["smt2_sha256"] for r in rows}},
    }


def _archive(files, report):
    buffer = io.BytesIO()
    with zipfile.ZipFile(buffer, "w") as archive:
        for name, data in sorted(files.items()):
            archive.writestr(zipfile.ZipInfo(name), data)
        archive.writestr(zipfile.ZipInfo("manifest.json"),
                         json.dumps(report, indent=2, sort_keys=True) + "\n")
    return buffer.getvalue()


def build(source, output, *, emulate=False, ios_simulator=False, windows_x64=False):
    """Capture one source, check all objects, then publish a new ZIP or nothing."""
    if type(ios_simulator) is not bool:
        raise ValueError("ios_simulator must be a boolean")
    if type(windows_x64) is not bool:
        raise ValueError("windows_x64 must be a boolean")
    source, output = Path(source), Path(output).absolute()
    if source.suffix != ".hepta" or source.is_symlink():
        raise ValueError("a regular .hepta assembly source is required")
    if (output.exists() or output.is_symlink()
            or output.parent.resolve() != Path(os.path.abspath(output.parent))):
        raise ValueError("a new output path in an ordinary directory is required")
    output = Path(os.path.abspath(output))
    snapshot = _snapshot()
    raw, identity = capture_regular(source, MAX_SOURCE_BYTES, Budget(), retain=True)
    checked = assemble_program(raw)
    symbol = checked.as_dict()["functions"][0]["name"]
    with tempfile.TemporaryDirectory(prefix=".hia-portable-", dir=output.parent) as temp:
        work = Path(temp)
        objects, records, text = _objects(checked, symbol, work)
        report = {
            "schema": "hepta.hia.portable-scalar-object-set.v1",
            "source": identity, "core_sha256": checked.sha256,
            "hosted_source": snapshot, "export": symbol, "objects": records,
            "common_text": {"targets": [MAC, ANDROID, IOS], "sha256": _digest(text)},
            "emulation": None, "device_execution": False, "application_delivery": False,
            "lan_transport": False, "backend_refinement_proved": False,
        }
        if ios_simulator:
            sim = _apple_phone(text, symbol, objects[MAC], target=IOS_SIM)
            objects[IOS_SIM] = sim
            records[IOS_SIM] = {**_inventory(sim, IOS_SIM, symbol),
                                "backend": "experimental-ios-simulator-scalar",
                                "registered_backend": False}
            report["schema"] = "hepta.hia.portable-scalar-object-set.v2"
            report["common_text"]["targets"].append(IOS_SIM)
            report["simulator_execution"] = False
        if windows_x64:
            objects[WINDOWS], records[WINDOWS] = _windows_leaf(checked, symbol, snapshot)
            report["schema"] = "hepta.hia.portable-scalar-object-set.v3"
        if emulate:
            from tools.hia_portable_scalar_emulation import compare
            report["emulation"] = compare(checked, text, objects[LINUX_X86], objects[LINUX_ARM],
                                          windows=objects.get(WINDOWS))
        files = {"source.hepta": raw, "program.core.hepta": checked.canonical_bytes}
        files.update({records[target]["path"]: data for target, data in objects.items()})
        payload = _archive(files, report)
        stage = work / "bundle.zip"
        with stage.open("xb") as stream:
            stream.write(payload)
            stream.flush()
            os.fsync(stream.fileno())
        if snapshot != _snapshot():
            raise ValueError("hosted source changed during the portable build")
        publication = publish_verified(stage, output, payload)
    return {"bundle": publication, **report}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("--output", type=Path, required=True, help="new ZIP in an existing directory")
    parser.add_argument("--emulate", action="store_true",
                        help="compare all distinct instruction images with the Core VM")
    parser.add_argument("--ios-simulator", action="store_true",
                        help="also emit a separate arm64 iOS Simulator object")
    parser.add_argument("--windows-x64", action="store_true",
                        help="also emit a checked u64 Microsoft x64 COFF leaf (v3, Z3 4.15.4)")
    args = parser.parse_args()
    try:
        report = build(args.source, args.output, emulate=args.emulate,
                       ios_simulator=args.ios_simulator, windows_x64=args.windows_x64)
    except (ValueError, OSError, ImportError, RuntimeError, TimeoutError) as exc:
        parser.error(str(exc))
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
