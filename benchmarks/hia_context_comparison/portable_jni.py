"""Build a test-only Android AAR and run the same Core fixtures on a Linux JVM."""
from __future__ import annotations

import argparse
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import re
import shutil
import struct
import subprocess
import sys
import zipfile


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(p):
    return sha256(p.read_bytes()).hexdigest()


def archive(items):
    stream = BytesIO()
    with zipfile.ZipFile(stream, "w", compression=zipfile.ZIP_DEFLATED) as bundle:
        for name, data in sorted(items.items()):
            bundle.writestr(zipfile.ZipInfo(name, date_time=(2026, 1, 1, 0, 0, 0)), data,
                            compress_type=zipfile.ZIP_DEFLATED)
    return stream.getvalue()


def check_image(path, machine, page, bodies, expected_jni):
    raw = path.read_bytes()
    require(raw[:6] == b"\x7fELF\x02\x01" and struct.unpack_from("<HH", raw, 16) == (3, machine), "target")
    ph, sh = struct.unpack_from("<QQ", raw, 32)
    phsize, phn, shsize, shn = struct.unpack_from("<HHHH", raw, 54)
    ranges = []
    for i in range(phn):
        kind, flags, off, addr, _, size, _, align = struct.unpack_from("<IIQQQQQQ", raw, ph + i * phsize)
        if kind == 1:
            require(align >= page and off % page == addr % page and (flags & 3) != 3, "load layout")
            ranges.append([off, addr, size, flags, align])
        if kind == 0x6474e551:
            require(not (flags & 1), "executable stack")
    sections = [struct.unpack_from("<IIQQQQIIQQ", raw, sh + i * shsize) for i in range(shn)]
    jni, seen = set(), set()
    for section in sections:
        if section[1] not in (2, 11):
            continue
        strings = sections[section[6]][4]
        for pos in range(section[4], section[4] + section[5], section[9]):
            key, info, _, index, address, size = struct.unpack_from("<IBBHQQ", raw, pos)
            if not index or (info & 15) != 2:
                continue
            name = raw[strings+key:].split(b"\0", 1)[0].decode()
            if section[1] == 11 and name.startswith("Java_"):
                jni.add(name)
            if section[1] == 2 and name in bodies:
                offsets = [off + address - addr for off, addr, count, flags, a in ranges
                           if (flags & 1) and addr <= address and address + size <= addr + count]
                require(len(offsets) == 1 and name not in seen, "function extent")
                require(raw[offsets[0]:offsets[0] + size] == bodies[name], "Android function differs")
                seen.add(name)
    require(jni == expected_jni and seen == set(bodies), "incomplete shared library")
    return {"sha256": digest(path), "load_alignments": [r[-1] for r in ranges],
            "jni_exports": len(jni), "linked_hia_bodies_checked": len(seen)}


def build(source, out, sdk, ndk, tools_version, api):
    require(sys.platform == "linux", "Linux x86-64 host required")
    require(not subprocess.check_output(["git", "-C", source, "status", "--porcelain"]), "source drift")
    head = subprocess.check_output(["git", "-C", source, "rev-parse", "HEAD"], text=True).strip()
    require(head == "cb9167f7ccb31016b0b93e3b73fe09821dc56a27", "wrong Hepta source")
    out.mkdir(mode=0o700, exist_ok=False)
    sys.path.insert(0, str(source))
    from hepta.hia_program import verify_program
    from hepta.hia_program_native import emit_program_machine
    from hepta.hia_android_arm64_scalar import emit_android_arm64_scalar_object
    from tools.qualify_hia_macos_arm64_scalar import fixtures, fixture_files
    def run(*args):
        return subprocess.check_output([str(a) for a in args], cwd=out, timeout=90, text=True)
    javac = Path(shutil.which("javac")).resolve()
    jdk = javac.parents[1]
    clang = sdk / "ndk" / ndk / "toolchains/llvm/prebuilt/linux-x86_64/bin/clang"
    d8 = sdk / "build-tools" / tools_version / "d8"
    android = sdk / "platforms" / ("android-" + str(api)) / "android.jar"
    require(android.is_file(), "platform SDK missing")
    c = ['#include "org_trillionnium_hia_ScalarDemo.h"', '#include <stdint.h>', '#include <string.h>']
    methods, tests, objects, bodies, jni, entries = [], [], {"host": [], "arm": []}, {}, set(), []
    for i, f in enumerate(fixtures()):
        name = f["name"]
        require(re.fullmatch("hia_portable_[a-z0-9_]+", name), "unexpected fixture")
        fn, = f["document"]["functions"]
        args = len(fn["params"])
        require(all(p["type"] == f["type"] for p in fn["params"]), "homogeneous inputs required")
        ty = {"u8": "uint8_t", "u32": "uint32_t", "u64": "uint64_t"}[f["type"]]
        program = verify_program(f["document"])
        for target, emit in (("host", emit_program_machine), ("arm", emit_android_arm64_scalar_object)):
            image = emit(program)
            require(image.core_sha256 == program.sha256, "Core binding")
            obj = target + str(i) + ".o"
            (out / obj).write_bytes(image.object_bytes)
            objects[target].append(obj)
            if target == "arm":
                bodies[name] = image.text_bytes
        method = "f" + str(i)
        symbol = "Java_org_trillionnium_hia_ScalarDemo_" + method
        jni.add(symbol)
        native_parameters = ", ".join(["JNIEnv *env", "jclass type"] + [f"jlong a{j}" for j in range(args)])
        call = ", ".join(f"({ty})a{j}" for j in range(args))
        c += [f'extern {ty} {name}({", ".join([ty] * args) or "void"});',
              f'JNIEXPORT jlong JNICALL {symbol}({native_parameters}) {{',
              '  (void)env; (void)type;',
              f'  uint64_t value = (uint64_t){name}({call});',
              '  jlong bits; memcpy(&bits, &value, sizeof(bits)); return bits;', '}']
        methods += [f'  public static native long {method}(' + ', '.join(f'long a{j}' for j in range(args)) + ');']
        entries.append({"method": method, "symbol": name, "width": f["type"], "core": program.sha256,
                        "arm_text": sha256(bodies[name]).hexdigest(), "inputs": args})
        for case in f["cases"]:
            actual = method + "(" + ", ".join(hex(v) + "L" for v in case["arguments"]) + ")"
            tests.append('    if (' + actual + ' != ' + hex(case["expected"]) + 'L) throw new AssertionError('
                         + str(len(tests)) + ');')
    require(len(entries) == 11 and len(tests) == 868, "fixture drift")
    java = ["package org.trillionnium.hia;", "public final class ScalarDemo {",
            "  private ScalarDemo() {}", '  static { System.loadLibrary("hia_scalars"); }',
            *methods, "  public static int selfCheck() {", *tests, "    return 868;", "  }",
            "  public static void main(String[] args) { System.out.println(selfCheck()); }", "}"]
    (out / "ScalarDemo.java").write_text("\n".join(java) + "\n")
    (out / "bridge.c").write_text("\n".join(c) + "\n")
    run(javac, "-g:none", "--release", "8", "-d", ".", "-h", ".", "ScalarDemo.java")
    class_file = "org/trillionnium/hia/ScalarDemo.class"
    jar = archive({class_file: (out / class_file).read_bytes()})
    (out / "classes.jar").write_bytes(jar)
    (out / "dex").mkdir()
    run(d8, "--min-api", "24", "--lib", android, "--output", "dex", "classes.jar")
    require((out / "dex/classes.dex").read_bytes().startswith(b"dex\n"), "DEX conversion failed")
    (out / "exports.map").write_text("{ global: Java_org_trillionnium_hia_ScalarDemo_*; local: *; };\n")
    common = ["-O2", "-fPIC", "-shared", "-Wl,-z,relro,-z,now,-z,noexecstack,--no-undefined",
              "-Wl,--version-script=exports.map", "bridge.c"]
    run("cc", "-I", jdk / "include", "-I", jdk / "include/linux", *common,
        *objects["host"], "-o", "libhia_scalars.so")
    host = check_image(out / "libhia_scalars.so", 62, 4096, {}, jni)
    require(run(jdk / "bin/java", "-Xcheck:jni", "-Djava.library.path=.", "-cp", "classes.jar",
                "org.trillionnium.hia.ScalarDemo").strip() == "868", "JVM result")
    run(clang, "--target=aarch64-linux-android24", "-ffixed-x18", "-Wl,-z,max-page-size=16384", *common,
        *objects["arm"], "-o", "arm.so")
    arm = check_image(out / "arm.so", 183, 16384, bodies, jni)
    manifest = ('<manifest xmlns:android="http://schemas.android.com/apk/res/android" '
                'package="org.trillionnium.hia"><uses-sdk android:minSdkVersion="24"/></manifest>')
    bundle = {"AndroidManifest.xml": manifest.encode(), "classes.jar": jar, "R.txt": b"",
              "jni/arm64-v8a/libhia_scalars.so": (out / "arm.so").read_bytes(),
              "proguard.txt": b"-keep class org.trillionnium.hia.ScalarDemo { *; }\n"}
    aar = archive(bundle)
    (out / "hia-scalars-arm64.aar").write_bytes(aar)
    fixture_map = {n: sha256(x).hexdigest() for n, x in fixture_files().items()}
    report = {"hepta": head, "ndk": ndk, "build_tools": tools_version, "android_api": api, "min_api": 24,
              "fixture_map_sha256": sha256(json.dumps(fixture_map, sort_keys=True).encode()).hexdigest(),
              "linux_jvm_cases": 868, "android_device_tested": False, "android_emulator_tested": False,
              "dex_sha256": digest(out / "dex/classes.dex"), "aar_sha256": sha256(aar).hexdigest(),
              "driver_sha256": digest(Path(__file__)), "linux_x64": host, "android_arm64": arm, "entries": entries}
    (out / "report.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({k: v for k, v in report.items() if k != "entries"}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    parser.add_argument("out", type=Path)
    parser.add_argument("--sdk", type=Path, required=True)
    parser.add_argument("--ndk", default="28.2.13676358")
    parser.add_argument("--build-tools", default="36.1.0")
    parser.add_argument("--api", default=35, type=int)
    args = parser.parse_args()
    build(args.source.resolve(), args.out.resolve(), args.sdk.resolve(), args.ndk, args.build_tools, args.api)
