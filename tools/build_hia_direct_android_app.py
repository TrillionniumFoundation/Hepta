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


def physical_tool_pin(path):
    resolved = path.resolve(strict=True)
    before = resolved.stat()
    need(before.st_mode & 0o170000 == 0o100000, "native tool is not a regular file")
    raw = resolved.read_bytes()
    after = resolved.stat()
    fields = ("st_dev", "st_ino", "st_mode", "st_size", "st_mtime_ns", "st_ctime_ns")
    need(all(getattr(before, key) == getattr(after, key) for key in fields)
         and path.resolve(strict=True) == resolved, "native tool changed while captured")
    return {"path": str(path), "resolved": str(resolved),
            "mode": before.st_mode & 0o7777, **pin(raw)}


def need(ok, why):
    if not ok:
        raise ValueError(why)



def validate_freestanding_caller(binary):
    """Require a self-starting PIE with no ignored loader work or runtime imports."""
    from hepta.hia_program_aarch64_android import _elf
    header, sections, _, symbols, programs = _elf(binary, 3)
    need(not any(p[0] == 3 for p in programs), "caller must not use PT_INTERP")
    need(not any(s[1] in (4, 9, 19) and s[5] for s in sections),
         "caller must not contain runtime relocation sections")
    need(not any(name and section == 0 for name, _, _, section, _, _ in symbols),
         "caller must not contain undefined symbols")
    entries = [s for s in symbols if s[0] == "_start" and 0 < s[3] < len(sections)]
    need(len(entries) == 1 and entries[0][1] & 15 == 2 and header[4] == entries[0][4],
         "caller ELF entry must be the bound freestanding startup")
    need(any(p[0] == 1 and p[1] == 5 and p[3] <= header[4] < p[3] + p[5] for p in programs),
         "caller startup must be file-backed RX")
    dynamic = [p for p in programs if p[0] == 2]
    dynamic_sections = [s for s in sections if s[1] == 6]
    need(len(dynamic) == len(dynamic_sections) <= 1, "caller dynamic metadata inventory")
    if dynamic:
        p, s = dynamic[0], dynamic_sections[0]
        need(p[2] == s[4] and p[5] == s[5] and 0 < p[5] <= 4096 * 16
             and p[5] % 16 == 0 and p[2] <= len(binary) and p[5] <= len(binary) - p[2],
             "caller complete dynamic metadata")
        # Hash/symbol tables and link flags need no startup processing.
        # DT_NEEDED, initialization callbacks and REL/RELA/RELR/JMPREL are rejected.
        allowed = {0, 4, 5, 6, 10, 11, 16, 21, 30, 0x6ffffef5, 0x6ffffffb}
        ended = False
        for at in range(p[2], p[2] + p[5], 16):
            tag, value = struct.unpack_from("<QQ", binary, at)
            need(tag in allowed and (not ended or (tag, value) == (0, 0)),
                 "caller has a library dependency or unhandled runtime work")
            if tag == 0:
                need(value == 0, "caller null dynamic entry")
                ended = True
            if tag == 21:
                need(value == 0, "caller dynamic debugger pointer")
            if tag == 30:
                need(not value & 4, "caller text relocations")
        need(ended, "caller dynamic terminator")
    return {"runtime": "freestanding-linux-aarch64-syscalls",
            "no_dynamic_linker": True, "no_needed_libraries": True,
            "no_runtime_relocations": True, "startup_vaddr": header[4]}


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
        native_tools = {"driver": clang, "compiler": ndk / "clang",
                        "linker": ndk / "ld.lld", "elf_reader": ndk / "llvm-readelf"}
        report["native_tool_inputs"] = {name: physical_tool_pin(path)
                                       for name, path in native_tools.items()}
        caller_flags = ["-std=c11", "-O2", "-fPIE", "-ffreestanding", "-fno-builtin",
                        "-fno-stack-protector", "-fvisibility=hidden",
                        "-fno-unwind-tables", "-fno-asynchronous-unwind-tables"]
        # The actual linker input is compiled from this retained, complete
        # preprocessor output, so SDK header changes cannot be hidden by a version string.
        preprocessed = run("preprocess-caller", [clang, *caller_flags, "-E", "-P",
                                               ROOT / "tools/hia_direct_android_harness.c"])
        need(0 < len(preprocessed) <= 4 << 20, "bounded complete caller preprocessing")
        caller_input = output / "hia-direct-android-caller.i"
        caller_input.write_bytes(preprocessed)
        report["caller_input"] = {"path": str(caller_input), **pin(preprocessed)}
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
            run("link-v" + str(version), [clang, *caller_flags, "-pie", "-nostdlib",
                "-Wl,--no-dynamic-linker", "-Wl,-e,_start", "-Wl,--no-undefined", "-Wl,-Bsymbolic",
                "-Wl,-z,max-page-size=16384", "-Wl,-z,common-page-size=16384", "-Wl,-z,noexecstack",
                caller_input, obj, "-o", final])
            binary = final.read_bytes()
            valid = validate_final_payload(binary, emitted.object_bytes)
            caller = validate_freestanding_caller(binary)
            run("readelf-v" + str(version), [ndk / "llvm-readelf", "-h", "-l", "-s", final], 30)
            report["images"][str(version)] = {"version": version, "core_sha256": core.sha256,
                "input_sha256": core.input_sha256, "object_bytes": len(emitted.object_bytes),
                "final_bytes": len(binary), "implementation_sha256": emitted.implementation_sha256,
                "caller_container": caller, **valid}
            def refuse(label, changed_elf, changed_object):
                try:
                    validate_final_payload(changed_elf, changed_object)
                    validate_freestanding_caller(changed_elf)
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
            phdrs = [header[5] + 56*n for n in range(header[10])
                     if struct.unpack_from("<I", binary, header[5] + 56*n)[0] == 6]
            need(len(phdrs) == 1, "one caller program-header mapping")
            changed = bytearray(binary); struct.pack_into("<I", changed, phdrs[0], 3)
            refuse("dynamic-interpreter", bytes(changed), emitted.object_bytes)
            dynamic = [header[5] + 56*n for n in range(header[10])
                       if struct.unpack_from("<I", binary, header[5] + 56*n)[0] == 2]
            need(len(dynamic) == 1, "one linked caller dynamic table")
            dynamic_at = struct.unpack_from("<Q", binary, dynamic[0] + 8)[0]
            changed = bytearray(binary); struct.pack_into("<Q", changed, dynamic_at, 1)
            refuse("needed-shared-library", bytes(changed), emitted.object_bytes)
            changed = bytearray(binary); struct.pack_into("<QQ", changed, dynamic_at, 7, 8)
            refuse("unhandled-runtime-relocation", bytes(changed), emitted.object_bytes)
            hash_sections = [header[6] + 64*n for n in range(header[12])
                             if struct.unpack_from("<I", binary, header[6] + 64*n + 4)[0] == 0x6ffffff6]
            need(len(hash_sections) == 1, "one linked caller GNU hash section")
            changed = bytearray(binary); struct.pack_into("<I", changed, hash_sections[0] + 4, 4)
            refuse("runtime-relocation-section", bytes(changed), emitted.object_bytes)
            changed = bytearray(binary); struct.pack_into("<Q", changed, 24, header[4] + 4)
            refuse("unbound-process-startup", bytes(changed), emitted.object_bytes)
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
                validate_freestanding_caller(raw)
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
        need(caller_input.read_bytes() == preprocessed, "actual preprocessed caller changed")
        need({name: physical_tool_pin(path) for name, path in native_tools.items()}
             == report["native_tool_inputs"], "native toolchain changed during APK construction")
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
