"""Build one arm64-v8a AAR and exercise its Java API on Linux x86-64."""
from __future__ import annotations

import argparse
from hashlib import sha256
from io import BytesIO
import json
import os
from pathlib import Path
import platform
import struct
import subprocess
import sys
import tempfile
import zipfile

import elftools
from elftools.elf.elffile import ELFFile
import unicorn

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(ROOT))

from hepta.artifact_publication import publish_verified
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_arm64_object_format import bind_arm64_scalar_object
from hepta.hia_machine_aarch64_elf import write_elf_object as arm_elf
from hepta.hia_machine_elf import write_elf_object as x86_elf
from hepta.hia_program import execute_program
from tools.build_hia_portable_scalar import ANDROID, LINUX_X86, build
from tools.hia_portable_scalar_emulation import _call, _cases

SOURCE = ROOT / "examples/hia_program/portable_scalar.hepta"
SOURCE_SHA = "3d1b2c288a72805f9fbc926de4d152bb9d01245e3166b6b57e4d86fdf3387f98"
JNI = "Java_org_hepta_scalar_NativeAffine_affine"
LIB = "libhia_affine.so"
SO_PATH = "jni/arm64-v8a/" + LIB
CLASS = "org/hepta/scalar/NativeAffine.class"
# Save FP/LR, establish FP, ignore JNIEnv* and jclass, move W2..W4 to W0..W2,
# BL affine (R_AARCH64_CALL26), restore FP/LR and return W0.
ARM = struct.pack("<8I", 0xa9bf7bfd, 0x910003fd, 0x2a0203e0, 0x2a0303e1,
                  0x2a0403e2, 0x94000000, 0xa8c17bfd, 0xd65f03c0)
# System V control. Save RBP, move EDX/ECX/R8D to EDI/ESI/EDX, call via
# R_X86_64_PLT32, restore RBP and return EAX.
X86 = bytes.fromhex("55 4889e5 89d7 89ce 4489c2 e800000000 5d c3")


def digest(data):
    return sha256(data).hexdigest()


def require(ok, message):
    if not ok:
        raise ValueError(message)


def archive(files):
    data = BytesIO()
    with zipfile.ZipFile(data, "w") as output:
        for path, payload in sorted(files.items()):
            output.writestr(zipfile.ZipInfo(path), payload)
    return data.getvalue()


def run(work, *command):
    return subprocess.run(command, cwd=work, check=True, stdout=subprocess.PIPE,
                          timeout=45).stdout


def adapter(arm):
    code, writer = (ARM, arm_elf) if arm else (X86, x86_elf)
    return writer(code, [{"name": JNI, "offset": 0, "size": len(code), "global": True}],
                  [{"offset": 20 if arm else 12, "symbol": "affine",
                    "type": 283 if arm else 4, "addend": 0 if arm else -4}])


def link(work, lld, android, linux):
    (work / "exports.map").write_text("{ global: " + JNI + "; local: *; };\n", encoding="ascii")
    for name, payload in (("mobile.o", android), ("desktop.o", linux),
                          ("jni-arm.o", adapter(True)), ("jni-x86.o", adapter(False))):
        (work / name).write_bytes(payload)
    run(work, lld, "-flavor", "gnu", "-shared", "-m", "aarch64elf", "--no-undefined",
        "-z", "max-page-size=16384", "-z", "noexecstack", "-z", "now", "-z", "relro",
        "--version-script=exports.map", "-soname", LIB, "-o", "mobile.so",
        "jni-arm.o", "mobile.o")
    run(work, "cc", "-shared", "-Wl,-z,defs,-z,noexecstack,--version-script=exports.map",
        "-o", LIB, "jni-x86.o", "desktop.o")
    return (work / "mobile.so").read_bytes()


def inspect_mobile(raw, body):
    """Bind the dynamic entry to a single executable load containing both functions."""
    elf = ELFFile(BytesIO(raw))
    require((elf["e_type"], elf["e_machine"], elf.elfclass, elf.little_endian)
            == ("ET_DYN", "EM_AARCH64", 64, True), "expected arm64 shared library")
    loads = list(elf.iter_segments(type="PT_LOAD"))
    for load in loads:
        require(load["p_flags"] in (4, 5, 6) and load["p_align"] >= 16384
                and (load["p_offset"] - load["p_vaddr"]) % 16384 == 0, "load flags or pages")
    require([s["p_flags"] for s in elf.iter_segments(type="PT_GNU_STACK")] == [6], "stack")
    dynamic = elf.get_section_by_name(".dynamic")
    require([tag.soname for tag in dynamic.iter_tags("DT_SONAME")] == [LIB], "SONAME")
    require(not any(tag.entry.d_tag in {"DT_NEEDED", "DT_TEXTREL", "DT_REL", "DT_RELA",
                "DT_RELR", "DT_JMPREL", "DT_INIT", "DT_INIT_ARRAY"} for tag in dynamic.iter_tags()),
            "unexpected dynamic dependencies or initialization")
    text = elf.get_section_by_name(".text")
    symbols = list(elf.get_section_by_name(".dynsym").iter_symbols())[1:]
    require(len(symbols) == 1 and symbols[0].name == JNI, "expected just the JNI export")
    entry = symbols[0]
    require(entry["st_info"]["type"] == "STT_FUNC" and entry["st_info"]["bind"] == "STB_GLOBAL"
            and entry["st_other"]["visibility"] == "STV_DEFAULT"
            and entry["st_shndx"] == elf.get_section_index(".text")
            and entry["st_value"] == text["sh_addr"] and entry["st_size"] == len(ARM), "JNI entry")
    rx = [seg for seg in loads if seg["p_flags"] == 5]
    require(len(rx) == 1 and rx[0]["p_vaddr"] == text["sh_addr"]
            and rx[0]["p_offset"] == text["sh_offset"] and rx[0].data() == text.data(),
            "executable mapping differs from .text")
    # With these two objects the call at +20 must reach the first HIA byte at +32.
    expected = ARM[:20] + struct.pack("<I", 0x94000003) + ARM[24:] + body
    require(text.data() == expected, "linked JNI bridge or HIA body differs")
    return text.data()


def java_api(work):
    javac = ["java", "--module", "jdk.compiler/com.sun.tools.javac.Main", "-source", "8", "-target", "8", "-Xlint:-options",
             "-g:none", "-proc:none"]
    run(work, *javac, "-d", "classes", HERE / "NativeAffine.java")
    payload = (work / "classes" / CLASS).read_bytes()
    require(payload[:8] == bytes.fromhex("cafebabe00000034"), "Java 8 bytecode required")
    jar = archive({CLASS: payload})
    (work / "classes.jar").write_bytes(jar)
    run(work, *javac, "-cp", "classes.jar", "-d", "host", HERE / "HostCheck.java")
    return jar


def cross_check(work, checked, text):
    cases = _cases(checked.as_dict()["functions"][0]["params"])
    values = [str(n) for args in cases for n in args]
    result = run(work, "java", "-Xcheck:jni", "-Djava.library.path=.", "-cp", "classes.jar:host",
                 "HostCheck", *values)
    actual = [int(line) for line in result.splitlines()]
    require(len(actual) == len(cases) == 41, "JVM result count")
    # Replay the four Java smoke checks as unsigned inputs at the mobile entry.
    smoke = [([7, 6, 1], 42), ([0, 0, 0], 0xffffffff),
             ([0xffffffff, 0xffffffff, 0], 0), ([0x80000000, 2, 1], 0)]
    rows = []
    for args, observed in [*zip(cases, actual), *smoke]:
        x, gain, bias = args
        reference = (x * gain + bias - 1) & 0xffffffff
        vm = execute_program(checked, "affine", args)
        require(vm["status"] == "returned" and vm["result"] == observed == reference,
                "VM, JVM or arithmetic reference differs")
        # Poison unused upper halves and reserved JNI arguments. Neither handle
        # is dereferenced by the adapter or by the finite scalar body.
        regs = [0x1111222233334444, 0x5555666677778888] + [
            value | ((0xfedcba98 + i) << 32) for i, value in enumerate(args)]
        require(_call(text, 0, False, regs) == reference, "arm64 JNI instruction result differs")
        rows.append([*args, reference])
    return {"cases": len(cases), "smoke_cases": len(smoke),
            "vectors_sha256": digest(json.dumps(rows).encode("ascii")),
            "jvm_linux_x86_64": True,
            "unicorn_arm64": unicorn.__version__, "pyelftools": elftools.__version__}


def qualify(output, lld):
    require((platform.system(), platform.machine()) == ("Linux", "x86_64"), "requires Linux x86-64")
    raw = SOURCE.read_bytes()
    require(digest(raw) == SOURCE_SHA, "only the fixed portable scalar source is accepted")
    checked = assemble_program(raw)
    output = Path(output).absolute()
    require(output.suffix == ".aar" and not (output.exists() or output.is_symlink()),
            "a new .aar path is required")
    with tempfile.TemporaryDirectory(dir=output.parent) as temp:
        work = Path(temp).resolve()
        source = work / "source.hepta"
        source.write_bytes(raw)
        bundle = work / "portable.zip"
        report = build(source, bundle)
        require(report["core_sha256"] == checked.sha256, "portable Core mismatch")
        with zipfile.ZipFile(bundle) as objects:
            android = objects.read(ANDROID + ".o")
            linux = objects.read(LINUX_X86 + ".o")
        require(digest(android) == report["objects"][ANDROID]["sha256"]
                and digest(linux) == report["objects"][LINUX_X86]["sha256"], "portable object mismatch")
        body = bind_arm64_scalar_object(android, "affine", ANDROID).text
        mobile = link(work, lld, android, linux)
        jar = java_api(work)
        aar = archive({"AndroidManifest.xml": (HERE / "AndroidManifest.xml").read_bytes(),
                       "classes.jar": jar, SO_PATH: mobile,
                       "proguard.txt": b"-keep class org.hepta.scalar.NativeAffine { *; }\n"})
        with zipfile.ZipFile(BytesIO(aar)) as package:
            require(package.read("classes.jar") == (work / "classes.jar").read_bytes(), "JAR mismatch")
            text = inspect_mobile(package.read(SO_PATH), body)
        checks = cross_check(work, checked, text)
        stage = work / "checked.aar"
        stage.write_bytes(aar)
        return {"schema": "hepta.experiment.android-affine-aar.v1",
                "source_sha256": SOURCE_SHA, "core_sha256": checked.sha256, "checks": checks,
                "android_object_sha256": digest(android), "linux_object_sha256": digest(linux),
                "android_body_sha256": digest(body), "android_elf_sha256": digest(mobile),
                "jar_sha256": digest(jar), "aar": publish_verified(stage, output, aar),
                "android_app_built": False, "android_execution": False, "lan_transport": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--lld", default=os.environ.get("PORTABLE_SCALAR_LLD", "lld"),
                        help="lld or rust-lld GNU flavor, on PATH or absolute")
    args = parser.parse_args()
    print(json.dumps(qualify(args.output, args.lld), indent=2, sort_keys=True))
