#!/usr/bin/env python3
"""Build a debug Android APK from the exact previously prepared business Core.

This command emits the business A64 instructions itself, mechanically links two
Android PIE callers, inspects every payload byte and function after linking, and
packages/signs a debug APK. It never reports device execution or LAN recovery.
The private disposable debug signing key stays in the local build directory.
"""
from __future__ import annotations
import argparse
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import signal
import struct
import subprocess
import sys
import time
import traceback
import zipfile

ROOT = Path(__file__).resolve().parents[1]


def digest(raw):
    return sha256(raw).hexdigest()


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def pin(raw):
    return {"bytes": len(raw), "sha256": digest(raw)}


def need(ok, why):
    if not ok:
        raise ValueError(why)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--business-bundle", required=True, type=Path)
    parser.add_argument("--business-manifest-sha256", required=True)
    parser.add_argument("--sdk", required=True, type=Path)
    parser.add_argument("--java-home", required=True, type=Path)
    parser.add_argument("--ndk", default="28.2.13676358")
    parser.add_argument("--build-tools", default="34.0.0")
    parser.add_argument("--expected-head", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args(argv)
    output = args.output.resolve()
    need(output != ROOT and ROOT not in output.parents, "output must be outside the source checkout")
    need(sys.flags.isolated == 1 and sys.dont_write_bytecode and sys.flags.optimize == 0,
         "run the exact source with isolated Python -I -B and no optimization")
    output.mkdir(mode=0o700, parents=True, exist_ok=False)
    cache = output / "empty-python-cache"
    cache.mkdir(mode=0o700)
    sys.pycache_prefix = str(cache)
    report = {"schema": "hepta.hia.direct-android-apk-build.v1", "status": "FAIL",
              "expected_head": args.expected_head, "records": [], "negative_controls": [],
              "claims": {"llvm_business_codegen": False, "android_installed": False,
                         "physical_android_executed": False, "network_recovery_qualified": False,
                         "whole_native_delivery_qualified": False}}
    env = os.environ.copy()
    env["JAVA_HOME"] = str(args.java_home.resolve())
    env["PATH"] = str(args.java_home.resolve() / "bin") + os.pathsep + env.get("PATH", "")
    def run(label, command, limit=120):
        started = time.monotonic_ns()
        process = subprocess.Popen([str(x) for x in command], cwd=ROOT, env=env,
            stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE, start_new_session=True)
        expired = False
        try:
            out, err = process.communicate(timeout=limit)
        except subprocess.TimeoutExpired:
            expired = True
            os.killpg(process.pid, signal.SIGKILL)
            out, err = process.communicate(timeout=3)
        (output / (label + ".stdout")).write_bytes(out)
        (output / (label + ".stderr")).write_bytes(err)
        report["records"].append({"label": label, "argv": [str(x) for x in command],
            "returncode": process.returncode, "timed_out": expired,
            "wall_ns": time.monotonic_ns() - started, "stdout": pin(out), "stderr": pin(err)})
        need(not expired and process.returncode == 0,
             label + " failed: " + err.decode(errors="replace")[-3000:])
        return out
    try:
        source_head = run("source-head", ["/usr/bin/git", "rev-parse", "HEAD"], 15).decode().strip()
        need(source_head == args.expected_head, "exact source commit differs")
        need(not run("source-clean-before", ["/usr/bin/git", "status", "--porcelain", "--untracked-files=all"], 30),
             "source checkout is dirty")
        manifest_raw = (args.business_bundle / "manifest.json").read_bytes()
        need(digest(manifest_raw) == args.business_manifest_sha256, "pinned common business manifest differs")
        business = json.loads(manifest_raw)
        need(business["schema"] == "hepta.hia.direct-apple-prepared.v1", "unreviewed business bundle")
        report["same_business_bundle"] = {"manifest": pin(manifest_raw), "source": business["source"]}
        sys.path.insert(0, str(ROOT))
        from hepta.hia_program import verify_program
        from hepta.hia_program_aarch64_android import (
            emit_aarch64_android_object, inspect_object, validate_final_payload)
        ndk = args.sdk / "ndk" / args.ndk / "toolchains/llvm/prebuilt/darwin-x86_64/bin"
        clang = ndk / "aarch64-linux-android26-clang"
        build_tools = args.sdk / "build-tools" / args.build_tools
        platform_jar = args.sdk / "platforms/android-34/android.jar"
        report["toolchains"] = {
            "ndk_version": args.ndk, "build_tools_version": args.build_tools,
            "clang": run("clang-version", [clang, "--version"], 30).decode(),
            "java": run("java-version", [args.java_home / "bin/java", "--version"], 30).decode(),
        }
        report["images"] = {}
        for version in (8, 9):
            name = "core-v" + str(version) + ".json"
            raw = (args.business_bundle / name).read_bytes()
            need(pin(raw) == business["files"][name], "complete common Core input changed")
            (output / name).write_bytes(raw)
            core = verify_program(raw)
            fn = next(f for f in core.as_dict()["functions"] if f["name"] == "digest")
            need([p["type"] for p in fn["params"]] == ["u8", "usize", "usize"]
                 and fn["returns"] == ["u64"], "closed caller ABI differs")
            emitted = emit_aarch64_android_object(core)
            obj = output / ("sha-v" + str(version) + ".o"); obj.write_bytes(emitted.object_bytes)
            final = output / ("libhia_sha_v" + str(version) + ".so")
            run("link-v" + str(version), [clang, "-std=c11", "-O2", "-fPIE", "-pie",
                "-Wl,-z,max-page-size=16384", "-Wl,-z,common-page-size=16384", "-Wl,-z,noexecstack",
                ROOT / "tools/hia_direct_android_harness.c", obj, "-o", final])
            binary = final.read_bytes()
            valid = validate_final_payload(binary, emitted.object_bytes)
            run("readelf-v" + str(version), [ndk / "llvm-readelf", "-h", "-l", "-s", final], 30)
            report["images"][str(version)] = {"version": version, "core_sha256": core.sha256,
                "input_sha256": core.input_sha256, "object_bytes": len(emitted.object_bytes),
                "final_bytes": len(binary), "implementation_sha256": emitted.implementation_sha256, **valid}
            def refuse(label, changed_elf, changed_object):
                try:
                    validate_final_payload(changed_elf, changed_object)
                except (ValueError, UnicodeError, struct.error):
                    report["negative_controls"].append({"version": version, "name": label, "status": "REFUSED"})
                    return
                raise AssertionError("negative accepted: " + label)
            changed = bytearray(binary); changed[valid["payload_file_offset"]] ^= 1
            refuse("changed-final-business-byte", bytes(changed), emitted.object_bytes)
            changed = bytearray(emitted.object_bytes)
            changed[inspect_object(emitted.object_bytes)["text_offset"]] ^= 1
            refuse("different-original-object", binary, bytes(changed))
            changed = bytearray(binary); struct.pack_into("<H", changed, 18, 62)
            refuse("wrong-machine", bytes(changed), emitted.object_bytes)
            header = struct.unpack_from("<16sHHIQQQIHHHHHH", binary)
            rx = [header[5] + 56*n for n in range(header[10])
                  if struct.unpack_from("<II", binary, header[5] + 56*n) == (1, 5)]
            need(len(rx) == 1, "unique linked RX segment")
            changed = bytearray(binary); struct.pack_into("<I", changed, rx[0] + 4, 7)
            refuse("writable-executable-load", bytes(changed), emitted.object_bytes)
            changed = bytearray(binary); struct.pack_into("<Q", changed, rx[0] + 48, 4096)
            refuse("four-kib-only-load-alignment", bytes(changed), emitted.object_bytes)
            refuse("truncated-final-file", binary[:100], emitted.object_bytes)
        assets = output / "assets"; assets.mkdir()
        apk_input = {"schema": "hepta.hia.direct-android-apk-input.v1", "source_commit": source_head,
                     "business_manifest_sha256": args.business_manifest_sha256, "images": report["images"]}
        (assets / "android-manifest.json").write_bytes(canonical(apk_input))
        report["apk_input"] = pin((assets / "android-manifest.json").read_bytes())
        classes = output / "classes"; classes.mkdir()
        java_source = ROOT / "examples/hia_direct_android/MainActivity.java"
        manifest_source = ROOT / "examples/hia_direct_android/AndroidManifest.xml"
        run("javac", [args.java_home / "bin/javac", "-source", "8", "-target", "8", "-encoding", "UTF-8",
                      "-classpath", platform_jar, "-d", classes, java_source])
        dex = output / "dex"; dex.mkdir()
        class_files = sorted(classes.rglob("*.class"))
        need(bool(class_files), "no Android caller class")
        run("d8", [build_tools / "d8", "--min-api", "26", "--lib", platform_jar, "--output", dex, *class_files])
        need([p.name for p in dex.iterdir()] == ["classes.dex"], "unexpected dex output")
        unsigned = output / "unsigned.apk"
        run("aapt2", [build_tools / "aapt2", "link", "-I", platform_jar, "--manifest", manifest_source,
                      "--min-sdk-version", "26", "--target-sdk-version", "34", "-A", assets, "-o", unsigned])
        with zipfile.ZipFile(unsigned, "a", compression=zipfile.ZIP_DEFLATED) as archive:
            archive.write(dex / "classes.dex", "classes.dex")
            for version in (8, 9):
                name = "libhia_sha_v" + str(version) + ".so"
                archive.write(output / name, "lib/arm64-v8a/" + name)
        aligned = output / "aligned.apk"
        run("zipalign", [build_tools / "zipalign", "-f", "4", unsigned, aligned])
        key = output / "private-debug-signing.p12"
        run("create-disposable-debug-key", [args.java_home / "bin/keytool", "-genkeypair", "-storetype", "PKCS12",
            "-keystore", key, "-storepass", "android", "-keypass", "android", "-alias", "androiddebugkey",
            "-dname", "CN=HIA Direct Android Test", "-keyalg", "RSA", "-keysize", "2048", "-validity", "3650", "-noprompt"])
        apk = output / "hia-direct-arm64-debug.apk"
        run("sign-debug-apk", [build_tools / "apksigner", "sign", "--ks", key, "--ks-key-alias", "androiddebugkey",
            "--ks-pass", "pass:android", "--key-pass", "pass:android", "--out", apk, aligned])
        run("verify-debug-signature", [build_tools / "apksigner", "verify", "--verbose", "--print-certs", apk])
        run("verify-zip-alignment", [build_tools / "zipalign", "-c", "4", apk])
        with zipfile.ZipFile(apk) as archive:
            need(archive.testzip() is None, "APK CRC")
            names = archive.namelist(); need(len(names) == len(set(names)), "duplicate APK members")
            native = {n for n in names if n.startswith("lib/")}
            need(native == {"lib/arm64-v8a/libhia_sha_v8.so", "lib/arm64-v8a/libhia_sha_v9.so"},
                 "exact native APK inventory")
            for version in (8, 9):
                name = "lib/arm64-v8a/libhia_sha_v" + str(version) + ".so"
                need(archive.getinfo(name).compress_type == zipfile.ZIP_DEFLATED, "native extraction requires compressed APK members")
                raw = archive.read(name)
                need(pin(raw) == {"bytes": report["images"][str(version)]["final_bytes"],
                                 "sha256": report["images"][str(version)]["final_elf_sha256"]}, "APK native image changed")
                validate_final_payload(raw, (output / ("sha-v" + str(version) + ".o")).read_bytes())
            need(archive.read("assets/android-manifest.json") == (assets / "android-manifest.json").read_bytes(),
                 "APK input manifest changed")
            report["apk_members"] = names
        report["source_files"] = {}
        files = {ROOT / "tools/hia_direct_android_harness.c", java_source, manifest_source, Path(__file__).resolve()}
        for module in tuple(sys.modules.values()):
            name = getattr(module, "__file__", None)
            if name and Path(name).is_relative_to(ROOT):
                files.add(Path(name))
        for path in sorted(files):
            raw = path.read_bytes(); name = path.relative_to(ROOT).as_posix()
            blob = sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
            expected = run("source-blob-" + str(len(report["source_files"])),
                           ["/usr/bin/git", "rev-parse", source_head + ":" + name], 15).decode().strip()
            need(blob == expected, "actual source differs from Git: " + name)
            report["source_files"][name] = {**pin(raw), "git_blob": blob}
        need(not run("source-clean-after", ["/usr/bin/git", "status", "--porcelain", "--untracked-files=all"], 30),
             "source changed during APK construction")
        need(sys.pycache_prefix == str(cache) and not any(cache.iterdir()), "private source import cache changed")
        report["apk"] = {"path": str(apk), **pin(apk.read_bytes()), "signing": "disposable local debug key"}
        report["status"] = "PASS_DEBUG_APK_BUILD_COMPONENT_NOT_DEVICE_QUALIFICATION"
    except Exception as error:
        report["error"] = type(error).__name__ + ": " + str(error)
        report["traceback"] = traceback.format_exc()
    finally:
        (output / "report.json").write_bytes(canonical(report))
    print(json.dumps({"status": report["status"], "report": str(output / "report.json"),
                      "report_sha256": digest((output / "report.json").read_bytes()),
                      "apk": report.get("apk"), "error": report.get("error")}, sort_keys=True))
    return 0 if report["status"].startswith("PASS_") else 1


if __name__ == "__main__":
    raise SystemExit(main())
