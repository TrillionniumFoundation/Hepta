"""Offline Android build. No key, signing, installer, device or service is used."""
from __future__ import annotations

import argparse
import json
from pathlib import Path
import platform
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import image
from image import digest, require


def call(args, cwd):
    subprocess.run(list(map(str,args)), cwd=cwd, timeout=120, check=True)


def link(work, subjects, *, ndk=None, llvm=None, lld=None):
    asm = image.glue().encode()
    (work / "bridge.s").write_bytes(asm)
    objects = []
    for key, subject in subjects.items():
        (work / f"{key}.original.o").write_bytes(subject["original"])
        obj = f"{key}.o"
        (work / obj).write_bytes(subject["renamed"])
        objects.append(obj)
    if ndk is not None:
        host = {"Darwin":"darwin-x86_64", "Linux":"linux-x86_64"}[platform.system()]
        tools = ndk.resolve() / "toolchains/llvm/prebuilt" / host / "bin"
        call([tools/"clang", "--target=aarch64-linux-android26", "-c", "bridge.s", "-o", "bridge.o"],work)
        linker = [tools/"ld.lld"]
    else:
        from cross import assemble
        assemble(llvm,asm,work/"bridge.o")
        linker = [lld.resolve(), "-flavor", "gnu"]
    call([*linker, "-m", "aarch64linux", "-shared", "--no-undefined", "--hash-style=both",
          "-z", "noexecstack", "-z", "max-page-size=16384", "-soname", image.LIB,
          "-o", image.LIB, "bridge.o", *objects],work)
    return image.inspect((work/image.LIB).read_bytes(),subjects)


def declarations(header):
    import re
    matches = re.findall(r"JNIEXPORT jlong JNICALL (Java_\w+)\s+\(JNIEnv \*, jclass, jlong, jlong\);",header)
    require(len(matches) == header.count("JNIEXPORT") == 12
            and set(matches) == {image.PREFIX+k for k in image.KEYS}, "JNI signature mismatch")


def packaged(apk, so):
    """Check the actual library bytes in the single-ABI package, including signed copies."""
    name = "lib/arm64-v8a/" + image.LIB
    with zipfile.ZipFile(apk) as archive:
        names = archive.namelist()
        require(len(names) == len(set(names)) and "AndroidManifest.xml" in names and "classes.dex" in names
                and [n for n in names if n.startswith("lib/") and not n.endswith("/")] == [name],
                "wrong APK inventory")
        record = archive.getinfo(name)
        require(record.compress_type == zipfile.ZIP_STORED and record.file_size == record.compress_size == len(so)
                and archive.read(record) == so, "different library in APK")
        with apk.open("rb") as f:
            f.seek(record.header_offset)
            head = f.read(30)
            require(len(head) == 30 and head[:4] == b"PK\x03\x04", "wrong ZIP entry")
            nl, extra = struct.unpack_from("<HH",head,26)
            require(f.read(nl) == name.encode(), "wrong ZIP name")
            f.seek(extra,1)
            offset = f.tell()
            require(offset % 16384 == 0 and f.read(len(so)) == so, "unaligned or different ELF data")
    return {"sha256":digest(apk.read_bytes()), "library_offset":offset, "library_sha256":digest(so)}


def package(work, sdk, tools_version, jdk):
    tools = sdk.resolve() / "build-tools" / tools_version
    jar = sdk.resolve() / "platforms/android-35/android.jar"
    javac = jdk.resolve()/"bin/javac" if jdk else "javac"
    require(jar.is_file(), "Android SDK Platform 35 required")
    classes, dex = work/"classes", work/"dex"
    classes.mkdir()
    dex.mkdir()
    call([javac, "-encoding", "UTF-8", "-source", "8", "-target", "8", "-Xlint:-options",
          "-bootclasspath", jar, "-h", classes, "-d", classes, HERE/"PairSmoke.java", HERE/"Acceptance.java"], work)
    declarations((classes/"org_hepta_pair_PairSmoke.h").read_text())
    call([tools/"d8", "--release", "--min-api", "26", "--lib", jar, "--output", dex,
          *sorted(classes.rglob("*.class"))],work)
    call([tools/"aapt2", "link", "-I", jar, "--manifest", HERE/"AndroidManifest.xml", "-o", "raw.apk"],work)
    with zipfile.ZipFile(work/"raw.apk","a") as apk:
        apk.write(dex/"classes.dex","classes.dex",compress_type=zipfile.ZIP_DEFLATED)
        apk.write(work/image.LIB, "lib/arm64-v8a/"+image.LIB, compress_type=zipfile.ZIP_STORED)
    apk = work/"pair-unsigned.apk"
    call([tools/"zipalign", "-P", "16", "4", "raw.apk", apk],work)
    call([tools/"zipalign", "-c", "-P", "16", "4", apk],work)
    return packaged(apk,(work/image.LIB).read_bytes())


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--ndk", required=True, type=Path, help="unpacked Android NDK r28+ root")
    parser.add_argument("--sdk", type=Path, help="also build an unsigned APK with SDK Platform 35")
    parser.add_argument("--build-tools", default="35.0.0")
    parser.add_argument("--jdk", type=Path, help="JDK home for javac, otherwise use PATH")
    parser.add_argument("--output", required=True, type=Path, help="new output directory")
    args = parser.parse_args()
    out = args.output.resolve()
    require(not out.exists() and not args.output.is_symlink() and out.parent.is_dir(), "need a fresh path")
    subjects = image.subjects()
    with tempfile.TemporaryDirectory(dir=out.parent) as temp:
        work = Path(temp)
        linked = link(work,subjects,ndk=args.ndk)
        report = {"schema":"hia.pair12.android.ndk.v1","status":"LINKED",
                  "ndk":(args.ndk/"source.properties").read_text().splitlines(),
                  "elf":linked, "matrix_sha256":image.MATRIX, "cold_record_sha256":image.NATIVE,
                  "original_sha256":{key:digest(v["original"]) for key,v in subjects.items()},
                  "device_execution":False,"signed":False,"deployment_authority":False}
        if args.sdk:
            report["package"] = package(work,args.sdk,args.build_tools,args.jdk)
            report["status"] = "UNSIGNED_APK_CHECKED"
        out.mkdir()
        for name in ("bridge.s", image.LIB, "pair-unsigned.apk"):
            if (work/name).exists():
                shutil.copyfile(work/name,out/name)
        require(image.inspect((out/image.LIB).read_bytes(),subjects) == linked, "copied ELF changed")
        if args.sdk:
            require(packaged(out/"pair-unsigned.apk",(out/image.LIB).read_bytes()) == report["package"],
                    "copied APK changed")
        raw = json.dumps(report,sort_keys=True,indent=2)
        (out/"build.json").write_text(raw+"\n")
        print(raw)


if __name__ == "__main__":
    main()
