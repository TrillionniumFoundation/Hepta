#!/usr/bin/env python3
"""Compile the iOS shell and execute the strengthened caller on a physical Mac.

The immutable original Apple business objects remain unchanged. macOS execution
and unsigned iPhoneOS compilation are separate components; neither grants iOS
installation/execution, LAN, or hard iOS CPU/wall/address-space qualification.
"""
from __future__ import annotations

import argparse
import copy
from hashlib import sha256
import json
from pathlib import Path
import platform
import struct
import subprocess
import types


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def complete_receipt(module, binary, original, metadata, observed, stat, request):
    check = module.validate_loaded_payload(binary, original, metadata, observed)
    numeric = ("pid", "inode", "device", "file_bytes", "byte", "size")
    if (any(type(observed.get(field)) is not int for field in numeric) or
            observed.get("readback_after_entry") is not True or
            observed.get("file_identity_unchanged") is not True or
            observed.get("payload_before_hex") != observed.get("payload_hex") or
            observed.get("payload_after_hex") != observed.get("payload_hex") or
            type(observed.get("pid")) is not int or observed["pid"] <= 0 or
            observed.get("inode") != stat.st_ino or observed.get("device") != stat.st_dev or
            observed.get("file_bytes") != stat.st_size or
            observed.get("byte") != request["byte"] or observed.get("size") != request["size"] or
            observed.get("digest") != sha256(bytes([request["byte"]]) * request["size"]).hexdigest()):
        raise ValueError("complete before/after native request receipt differs")
    return {**check, "complete_before_after_bytes": True, "same_actual_file_identity": True}



def portable_receipt(module, binary, original, metadata, observed, request):
    """Check complete remote payload bytes without claiming independent stat.

    The exported final file and original object are required. The remote inode
    and device are typed observations from the captured caller; no local file's
    inode is substituted for them. The original same-machine complete_receipt
    gate remains separate and continues to require an actual supplied stat.
    """
    for field, maximum in (("byte", 255), ("size", 1024)):
        if type(request.get(field)) is not int or not 0 <= request[field] <= maximum:
            raise ValueError("finite original request identity required")
    check = module.validate_loaded_payload(binary, original, metadata, observed)
    positive = ("pid", "device", "inode", "file_bytes")
    if (any(type(observed.get(field)) is not int or observed[field] <= 0 for field in positive) or
            any(type(observed.get(field)) is not int for field in ("byte", "size")) or
            observed.get("readback_before_entry") is not True or
            observed.get("readback_after_entry") is not True or
            observed.get("file_identity_unchanged") is not True or
            observed.get("payload_before_hex") != observed.get("payload_hex") or
            observed.get("payload_after_hex") != observed.get("payload_hex") or
            observed["file_bytes"] != len(binary) or
            observed["byte"] != request["byte"] or observed["size"] != request["size"] or
            observed.get("digest") != sha256(bytes([request["byte"]]) * request["size"]).hexdigest()):
        raise ValueError("complete remote before/after request receipt differs")
    return {**check, "complete_before_after_bytes": True,
            "caller_file_identity_unchanged": True,
            "remote_stat_independently_verified": False,
            "remote_file_observation": {field: observed[field] for field in positive}}


def qualify(source, bundle, expected, output):
    source, bundle, output = map(lambda p: Path(p).resolve(), (source, bundle, output))
    if platform.system() != "Darwin" or platform.machine() != "arm64":
        raise ValueError("a physical arm64 macOS execution host is required")
    manifest_raw = (bundle / "manifest.json").read_bytes()
    if len(expected) != 64 or sha256(manifest_raw).hexdigest() != expected:
        raise ValueError("immutable original Apple manifest pin differs")
    manifest = json.loads(manifest_raw)
    helper = (bundle / "run_darwin.py").read_bytes()
    helper_pin = manifest["files"]["run_darwin.py"]
    if len(helper) != helper_pin["bytes"] or sha256(helper).hexdigest() != helper_pin["sha256"]:
        raise ValueError("independent reader pin differs before import")
    module = types.ModuleType("hia_original_apple_reader")
    module.__file__ = str(bundle / "run_darwin.py")
    exec(compile(helper, module.__file__, "exec"), module.__dict__)
    _, files = module.read_bundle(bundle, expected)
    names = ("tools/build_hia_direct_ios_app.py", "tools/hia_direct_apple_harness.c",
             "tools/qualify_hia_direct_ios_caller.py",
             "tools/hia_apple_lan_transport.h", "tools/hia_apple_lan_transport.m")
    captured = {name: (source / name).read_bytes() for name in names}
    builder = types.ModuleType("hia_current_ios_builder")
    builder.__file__ = str(source / names[0])
    exec(compile(captured[names[0]], builder.__file__, "exec"), builder.__dict__)
    output.mkdir(parents=True, exist_ok=False)
    report = {"schema": "hepta.hia.apple-before-after-caller-component.v1", "status": "FAIL",
              "original_prepared_manifest_sha256": expected, "original_business_source": manifest["source"],
              "component_source_files": {name: {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}
                                         for name, raw in captured.items()},
              "commands": [], "mac_receipts": [], "ios_file_checks": [], "legacy_compatibility": [], "refusals": [],
              "claims": {"macos_executed": False, "ios_compiled": False, "ios_signed": False,
                         "ios_installed": False, "ios_executed": False, "network_recovery_qualified": False,
                         "hard_ios_resource_limits_qualified": False, "whole_native_delivery_qualified": False}}

    def command(label, argv):
        result = subprocess.run(argv, cwd=output, capture_output=True, timeout=60)
        (output / (label + ".stdout")).write_bytes(result.stdout)
        (output / (label + ".stderr")).write_bytes(result.stderr)
        report["commands"].append({"label": label, "argv": argv, "returncode": result.returncode,
                                   "stdout_sha256": sha256(result.stdout).hexdigest(),
                                   "stderr_sha256": sha256(result.stderr).hexdigest()})
        if result.returncode:
            raise ValueError(label + ": " + result.stderr.decode(errors="replace")[:2000])
        return result.stdout

    try:
        (output / "caller.c").write_bytes(captured[names[1]])
        (output / "app.m").write_text(builder.APP_SOURCE)
        for name in ("hia_apple_lan_transport.h", "hia_apple_lan_transport.m"):
            (output / name).write_bytes(captured["tools/" + name])
        ios_sdk = command("ios-sdk", ["/usr/bin/xcrun", "--sdk", "iphoneos", "--show-sdk-path"]).decode().strip()
        report["ios_sdk"] = ios_sdk
        report["compiler"] = command("compiler", ["/usr/bin/xcrun", "--sdk", "iphoneos", "clang", "--version"]).decode()
        ios_clang = ["/usr/bin/xcrun", "--sdk", "iphoneos", "clang", "-target", "arm64-apple-ios16.0",
                     "-isysroot", ios_sdk, "-O2", "-D_DARWIN_C_SOURCE"]
        command("ios-caller", ios_clang + ["-std=c11", "-Dmain=hia_apple_cli_main", "-c", str(output / "caller.c"),
                                          "-o", str(output / "ios-caller.o")])
        command("ios-app", ios_clang + ["-fobjc-arc", "-c", str(output / "app.m"), "-o", str(output / "ios-app.o")])
        command("ios-lan", ios_clang + ["-fobjc-arc", "-c", str(output / "hia_apple_lan_transport.m"),
                                      "-o", str(output / "ios-lan.o")])
        mac_clang = ["/usr/bin/xcrun", "--sdk", "macosx", "clang", "-target", "arm64-apple-macos13.0",
                     "-O2", "-D_DARWIN_C_SOURCE"]
        command("mac-caller", mac_clang + ["-std=c11", "-c", str(output / "caller.c"), "-o", str(output / "mac-caller.o")])
        first = None
        requests = json.loads(files["requests.json"])
        for metadata in manifest["objects"]:
            version, name = metadata["version"], metadata["name"]
            obj = output / name; obj.write_bytes(files[name])
            if metadata["target"] == "arm64-apple-ios16.0":
                image = output / ("ios-v" + str(version))
                command("link-ios-v" + str(version), ios_clang + [str(output / "ios-caller.o"),
                    str(output / "ios-app.o"), str(output / "ios-lan.o"), str(obj), "-framework", "UIKit", "-framework", "Foundation",
                    "-framework", "CoreGraphics", "-Wl,-no_adhoc_codesign", "-o", str(image)])
                binary = image.read_bytes()
                cursor, signatures, platforms = 32, 0, []
                for _ in range(struct.unpack_from("<I", binary, 16)[0]):
                    kind, size = struct.unpack_from("<II", binary, cursor)
                    if kind == 0x1D: signatures += 1
                    if kind == 0x32: platforms.append(struct.unpack_from("<I", binary, cursor + 8)[0])
                    cursor += size
                if signatures or platforms != [2]:
                    raise ValueError("unsigned device-only boundary differs")
                check = module.validate_loaded_payload(binary, files[name], metadata)
                report["ios_file_checks"].append({"version": version, "path": str(image),
                    "bytes": len(binary), "sha256": sha256(binary).hexdigest(),
                    "original_object_sha256": metadata["object_sha256"], "check": check})
            elif metadata["target"] == "arm64-apple-macos13.0":
                image = output / ("mac-v" + str(version))
                command("link-mac-v" + str(version), mac_clang + [str(output / "mac-caller.o"), str(obj), "-o", str(image)])
                binary, stat = image.read_bytes(), image.stat()
                for request in requests:
                    label = "mac-v" + str(version) + "-" + request["id"]
                    raw, metrics = module._target(output, label, [str(image), "--receipt", str(request["byte"]), str(request["size"])])
                    observed = json.loads(raw)
                    check = complete_receipt(module, binary, files[name], metadata, observed, stat, request)
                    report["mac_receipts"].append({"label": label, "request": request, "bytes": len(raw),
                        "receipt_sha256": sha256(raw).hexdigest(), "final_sha256": sha256(binary).hexdigest(),
                        "original_object_sha256": metadata["object_sha256"], "metrics": metrics, "check": check})
                    if first is None:
                        first = (binary, files[name], metadata, observed, stat, request)
                for mode, argv in (("inspect", ["--inspect"]), ("raw", ["97", "3"])):
                    label = "legacy-v" + str(version) + "-" + mode
                    raw, metrics = module._target(output, label, [str(image), *argv])
                    if mode == "inspect":
                        observed = json.loads(raw)
                        complete_receipt(module, binary, files[name], metadata, observed, stat, {"byte": 97, "size": 3})
                    elif raw != sha256(b"aaa").digest():
                        raise ValueError("original raw digest protocol differs")
                    report["legacy_compatibility"].append({"label": label, "metrics": metrics, "passed": True})
                after = image.stat()
                if (image.read_bytes() != binary or (after.st_dev, after.st_ino, after.st_size, after.st_mtime_ns) !=
                        (stat.st_dev, stat.st_ino, stat.st_size, stat.st_mtime_ns)):
                    raise ValueError("actual linked image changed across execution")
            else:
                raise ValueError("unexpected original Apple target")
        if len(report["mac_receipts"]) != 22 or len(report["ios_file_checks"]) != 2 or len(report["legacy_compatibility"]) != 4:
            raise ValueError("complete two-version caller inventory required")
        for field, value in (("readback_before_entry", False), ("readback_after_entry", False),
                             ("file_identity_unchanged", False), ("payload_before_hex", "00"),
                             ("payload_after_hex", "00"), ("inode", first[4].st_ino + 1),
                             ("device", first[4].st_dev + 1), ("file_bytes", first[4].st_size + 1),
                             ("byte", (first[5]["byte"] + 1) & 255), ("size", first[5]["size"] + 1), ("size", False)):
            changed = copy.deepcopy(first[3]); changed[field] = value
            try:
                complete_receipt(module, first[0], first[1], first[2], changed, first[4], first[5])
            except ValueError:
                report["refusals"].append({"field": field, "rejected": True})
            else:
                raise AssertionError("changed native receipt was accepted: " + field)
        for name, raw in captured.items():
            if (source / name).read_bytes() != raw:
                raise ValueError("current component source changed during execution")
        module.read_bundle(bundle, expected)
        report["claims"]["macos_executed"] = True
        report["claims"]["ios_compiled"] = True
        report["status"] = "PASS_MAC_CALLER_AND_UNSIGNED_IOS_COMPILE_COMPONENT"
    except Exception as error:
        report["error"] = type(error).__name__ + ": " + str(error)
    (output / "REPORT.json").write_bytes(canonical(report))
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--bundle", type=Path, required=True)
    parser.add_argument("--manifest-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    report = qualify(args.source, args.bundle, args.manifest_sha256, args.output)
    print(json.dumps({"status": report["status"], "mac_receipts": len(report["mac_receipts"]),
                      "ios_file_checks": len(report["ios_file_checks"]), "legacy_compatibility": len(report["legacy_compatibility"]), "refusals": len(report["refusals"]),
                      "error": report.get("error")}, sort_keys=True))
    return 0 if report["status"] == "PASS_MAC_CALLER_AND_UNSIGNED_IOS_COMPILE_COMPONENT" else 1


if __name__ == "__main__":
    raise SystemExit(main())
