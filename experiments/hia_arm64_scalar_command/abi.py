#!/usr/bin/env python3
"""Freestanding cross-link and emulation of C calls to the four native object routes."""
from argparse import ArgumentParser
import json
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory

import lief
import unicorn as uc
from unicorn import arm64_const as arm

from audit import TAGS, LINUX, android, macos, ios, bind, canonical, check_build, digest, fixtures, invoke, require
from experiments.hia_ios_scalar_abi.check import BASE, REG, RETURN, STACK, caller

APPLE = {macos.TARGET: ("macos", 13), ios.TARGET: ("ios", 16)}
TRIPLES = {LINUX: LINUX, android.TARGET: android.TARGET + "28",
           macos.TARGET: macos.TARGET, ios.TARGET: ios.TARGET}


def read(path, target, linked=False):
    image = lief.parse(path)
    if target in APPLE:
        platform, major = APPLE[target]
        require(isinstance(image, lief.MachO.Binary) and image.header.cpu_type.name == "ARM64"
                and image.header.cpu_subtype == 0
                and image.header.file_type.name == ("DYLIB" if linked else "OBJECT")
                and image.build_version.platform.name == platform.upper()
                and image.build_version.minos == [major, 0, 0], (target, path.name))
        require(not image.has_code_signature, "unexpected signature")
        section = image.get_section("__text")
        require(section.segment_name == "__TEXT", "Mach-O segment")
        names = [(s.name, s.value) for s in image.symbols if s.raw_type == 15]
    else:
        require(isinstance(image, lief.ELF.Binary) and image.header.machine_type.name == "AARCH64"
                and image.header.file_type.name == ("DYN" if linked else "REL"), (target, path.name))
        section = image.get_section(".text")
        symbols = image.dynamic_symbols if linked else image.symbols
        names = [(s.name, s.value) for s in symbols if s.type.name == "FUNC" and s.binding.name == "GLOBAL"]
        require(not list(image.relocations), "unexpected ELF relocation")
    require(not list(image.imported_symbols), "unexpected imports")
    exports = {name: value - section.virtual_address for name, value in names}
    require(len(exports) == len(names), "duplicate symbols")
    return bytes(section.content), exports


def emulate(code, exports, rows, prefix, bodies):
    expected = {prefix + p + row["name"] for row in rows for p in ("", "probe_")}
    require(0 < len(code) <= 65536 and set(exports) == expected, "linked text or exports")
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

    for name, body in bodies.items():
        at = exports[prefix + name]
        require(0 <= at and code[at:at + len(body)] == body, "linked body")
        engine.hook_add(uc.UC_HOOK_CODE, entered, begin=BASE + at, end=BASE + at)
    count = 0
    for row in rows:
        name = row["name"]
        start = exports[prefix + "probe_" + name]
        require(0 <= start < len(code), "caller address")
        for case in row["cases"]:
            hits.clear()
            for reg, value in markers.items():
                engine.reg_write(reg, value)
            engine.reg_write(REG[30], RETURN)
            for reg, value in zip(REG, case["arguments"]):
                engine.reg_write(reg, value)
            engine.emu_start(BASE + start, RETURN, count=2048)
            require(len(hits) == 1 and hits[0][0] == BASE + exports[prefix + name]
                    and hits[0][1] % 16 == 0, "HIA entry and stack alignment")
            require(engine.reg_read(arm.UC_ARM64_REG_PC) == RETURN and
                    engine.reg_read(REG[0]) == case["expected"], "return or result " + name)
            require(all(engine.reg_read(reg) == value for reg, value in markers.items()), "x18-x29 and SP")
            count += 1
    require(count == 868, "complete fixture set")
    return count


def tool(directory, *args):
    return subprocess.run(args, cwd=directory, capture_output=True, timeout=90,
                          check=True, text=True).stdout.splitlines()


def probe(work, directory, target, tools):
    objects = {row["name"]: invoke(work, TAGS[target] + canonical(row["document"]))
               for row in fixtures()}
    return probe_objects(directory, target, tools, objects)


def probe_objects(directory, target, tools, supplied):
    """Link and call each object, including objects supplied by a text frontend."""
    rows = fixtures()
    require(set(supplied) == {row["name"] for row in rows}, "object set")
    require(len(rows) == 11, "fixture count")
    prefix = "_" if target in APPLE else ""
    bodies = {}
    objects = []
    for row in rows:
        name = row["name"]
        obj = supplied[name]
        path = directory / (name + ".o")
        path.write_bytes(obj)
        text, exports = read(path, target)
        require(exports == {prefix + name: 0} and text == bind(obj, name, target), "object body or symbol")
        bodies[name] = text
        objects.append(path.name)
    (directory / "caller.c").write_text("".join(map(caller, rows)), encoding="ascii")
    tool(directory, tools / "clang", "-target", TRIPLES[target], "-O2", "-g0", "-ffreestanding",
         "-fPIC", "-fno-optimize-sibling-calls", "-fno-stack-protector", "-fno-sanitize=all",
         "-fno-asynchronous-unwind-tables", "-fno-unwind-tables", "-nostdinc",
         "-c", "caller.c", "-o", "caller.o")
    if target in APPLE:
        platform, major = APPLE[target]
        version = str(major) + ".0"
        linker = tools / "ld64.lld"
        tool(directory, linker, "-arch", "arm64", "-dylib", "-platform_version", platform,
             version, version, "-no_adhoc_codesign", "-o", "probe.dylib", "caller.o", *objects)
        path = directory / "probe.dylib"
    else:
        linker = tools / "ld.lld"
        tool(directory, linker, "-m", "aarch64elf", "-shared", "--no-undefined", "-Bsymbolic",
             "-z", "noexecstack", "-o", "probe.so", "caller.o", *objects)
        path = directory / "probe.so"
    code, exports = read(path, target, True)
    return {"target": target, "caller_triple": TRIPLES[target], "objects": len(objects),
            "clang": tool(directory, tools / "clang", "--version")[0],
            "linker": tool(directory, linker, "--version")[0],
            "linked_text_sha256": digest(code), "calls": emulate(code, exports, rows, prefix, bodies)}


def run(work, tools):
    check_build(work)
    reports = []
    for target in TAGS:
        with TemporaryDirectory() as td:
            reports.append(probe(work, Path(td), target, tools))
    check_build(work)
    return {"schema": "hepta.hia.experiment.arm64-scalar-abi.v1",
            "command_sha256": digest((work / "command").read_bytes()),
            "status": "linked_text_emulated", "targets": reports,
            "lief": lief.__version__, "unicorn": uc.__version__, "sdk_used": False,
            "device_execution": False, "signed": False, "installed": False}


if __name__ == "__main__":
    parser = ArgumentParser(description=__doc__)
    parser.add_argument("work", type=Path)
    parser.add_argument("llvm_bin", type=Path)
    args = parser.parse_args()
    print(json.dumps(run(args.work.resolve(strict=True), args.llvm_bin.resolve(strict=True)),
                     indent=2, sort_keys=True))
