"""Cross-link and emulate an independent C caller of the eleven iOS scalar objects."""
from argparse import ArgumentParser
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
import tempfile

import lief
import unicorn as uc
from unicorn import arm64_const as arm

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from hepta.hia_ios_arm64_scalar import TARGET, emit_ios_arm64_scalar_object
from hepta.hia_program import verify_program
from tools.qualify_hia_macos_arm64_scalar import canonical, fixtures

TYPES = {"u8": "unsigned char", "u32": "unsigned int", "u64": "unsigned long long"}
REG = [getattr(arm, "UC_ARM64_REG_X" + str(i)) for i in range(31)]
BASE, STACK, RETURN = 0x100000, 0x300000, 0x500000


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def caller(row):
    scalar, name = TYPES[row["type"]], row["name"]
    params = row["document"]["functions"][0]["params"]
    require(all(p["type"] == row["type"] for p in params), "fixture type")
    args = ["a" + str(i) for i in range(len(params))]
    declaration = ", ".join([scalar] * len(args)) or "void"
    signature = ", ".join("unsigned long long " + a for a in args) or "void"
    return (f"extern {scalar} {name}({declaration});\n"
            f"unsigned long long probe_{name}({signature}) {{ return {name}({', '.join(args)}); }}\n")


def read_image(path, kind):
    obj = lief.parse(path)
    require(isinstance(obj, lief.MachO.Binary) and obj.header.file_type.name == kind
            and obj.header.cpu_type.name == "ARM64" and obj.header.cpu_subtype == 0
            and obj.build_version.platform.name == "IOS"
            and obj.build_version.minos == [16, 0, 0], f"{kind} iOS 16 arm64")
    return obj


def emulate(linked, rows, images):
    section = linked.get_section("__text")
    code = bytes(section.content)
    require(section.segment_name == "__TEXT" and 0 < len(code) <= 65536, "bounded linked text")
    exports = {s.name: s.value - section.virtual_address for s in linked.symbols if s.raw_type == 15}
    require(set(exports) == {p + row["name"] for row in rows for p in ("_", "_probe_")}
            and not list(linked.imported_symbols) and not linked.has_code_signature,
            "exactly 22 exports, no imports, no signature")
    engine = uc.Uc(uc.UC_ARCH_ARM64, uc.UC_MODE_ARM)
    rw = uc.UC_PROT_READ | uc.UC_PROT_WRITE
    engine.mem_map(BASE, 65536, rw)
    engine.mem_write(BASE, code)
    engine.mem_protect(BASE, 65536, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
    engine.mem_map(STACK - 4096, 4096, rw)
    markers = {REG[i]: 0x1122334400000000 + i for i in range(18, 30)}
    markers[arm.UC_ARM64_REG_SP] = STACK
    hits = []

    def entered(machine, address, size, data):
        hits.append((address, machine.reg_read(arm.UC_ARM64_REG_SP)))

    for row in rows:
        at = exports["_" + row["name"]]
        body = images[row["name"]].text_bytes
        require(0 <= at and code[at:at + len(body)] == body, "whole linked function")
        engine.hook_add(uc.UC_HOOK_CODE, entered, begin=BASE + at, end=BASE + at)
    calls = 0
    for row in rows:
        name = row["name"]
        start = exports["_probe_" + name]
        require(0 <= start < len(code), "C caller address")
        for case in row["cases"]:
            hits.clear()
            for reg, value in markers.items():
                engine.reg_write(reg, value)
            engine.reg_write(REG[30], RETURN)
            for reg, value in zip(REG, case["arguments"]):
                engine.reg_write(reg, value)
            engine.emu_start(BASE + start, RETURN, count=2048)
            require(len(hits) == 1 and hits[0][0] == BASE + exports["_" + name]
                    and hits[0][1] % 16 == 0, "expected HIA entry and stack alignment")
            require(engine.reg_read(arm.UC_ARM64_REG_PC) == RETURN
                    and engine.reg_read(REG[0]) == case["expected"], "return or result " + name)
            require(all(engine.reg_read(reg) == value for reg, value in markers.items()),
                    "preserve x18-x29 and SP")
            calls += 1
    require(calls == 868, "complete fixture count")
    return {"calls": calls, "linked_text_sha256": sha256(code).hexdigest()}


def run(directory, compiler, linker, use_zig):
    def invoke(*args):
        return subprocess.run(args, cwd=directory, check=True, capture_output=True,
                              timeout=90, text=True).stdout.splitlines()

    rows = fixtures()
    images = {}
    objects = []
    for row in rows:
        name = row["name"]
        image = emit_ios_arm64_scalar_object(verify_program(canonical(row["document"])))
        path = directory / (name + ".o")
        path.write_bytes(image.object_bytes)
        obj = read_image(path, "OBJECT")
        require(bytes(obj.get_section("__text").content) == image.text_bytes
                and [(s.name, s.value, s.raw_type) for s in obj.symbols] == [("_" + name, 0, 15)],
                "object text and export")
        objects.append(path.name)
        images[name] = image
    require(len(images) == len(rows) == 11, "portable workload")
    (directory / "caller.c").write_text("".join(map(caller, rows)), encoding="ascii")
    cc = [compiler, "cc"] if use_zig else [compiler]
    triple = "aarch64-ios.16.0" if use_zig else TARGET
    invoke(*cc, "-target", triple, "-O2", "-g0", "-ffreestanding",
           "-fno-optimize-sibling-calls", "-fno-stack-protector", "-fno-sanitize=all",
           "-fno-asynchronous-unwind-tables", "-fno-unwind-tables", "-nostdinc",
           "-c", "caller.c", "-o", "caller.o")
    read_image(directory / "caller.o", "OBJECT")
    ld = [linker, "-flavor", "darwin"] if linker.name == "rust-lld" else [linker]
    invoke(*ld, "-arch", "arm64", "-dylib", "-platform_version", "ios", "16.0", "16.0",
           "-no_adhoc_codesign", "-o", "ScalarProbe.dylib", "caller.o", *objects)
    linked = read_image(directory / "ScalarProbe.dylib", "DYLIB")
    return {"target": TARGET, "status": "linked_text_emulated", "objects": len(images),
            **({"zig": invoke(compiler, "version")[0]} if use_zig else {}),
            "clang": invoke(*cc, "--version")[0],
            "linker": invoke(*ld, "--version")[0], "lief": lief.__version__,
            "unicorn": uc.__version__, "iphoneos_sdk_used": False, "device_execution": False,
            "signed": False, "installed": False, **emulate(linked, rows, images)}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    choice = parser.add_mutually_exclusive_group(required=True)
    choice.add_argument("--zig", type=Path)
    choice.add_argument("--clang", type=Path)
    parser.add_argument("--linker", type=Path, required=True)
    args = parser.parse_args()
    with tempfile.TemporaryDirectory() as td:
        print(json.dumps(run(Path(td), (args.zig or args.clang).absolute(),
                             args.linker.absolute(), args.zig is not None),
                         indent=2, sort_keys=True))
