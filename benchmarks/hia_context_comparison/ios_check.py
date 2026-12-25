"""Validate actual XCFramework members and run the two linked C vector harnesses.

This runs ARM64 instructions without booting iOS. It is a smoke test for a
known local qualification binary, not an operating system loader.
"""
from collections import Counter
import gzip
from hashlib import sha256
import json
from pathlib import Path
import plistlib
import struct
import sys
import zipfile

import unicorn as uc
from unicorn import arm64_const as reg


def digest(data):
    return sha256(data).hexdigest()


def require(condition, label):
    if not condition:
        raise ValueError(label)


def compare_archive(data, members):
    require(data.startswith(b"!<arch>\n"), "BSD archive")
    pos, names = 8, set()
    while pos < len(data):
        header = data[pos:pos+60]
        require(header[58:] == b"`\n" and header.startswith(b"#1/"), "ar long name")
        size, length = int(header[48:58]), int(header[3:16])
        pos += 60
        require(0 < length < size and pos + size <= len(data), "member bounds")
        name = data[pos:pos+length].rstrip(b"\0").decode()
        payload = data[pos+length:pos+size]
        require(name not in names, "duplicate archive member")
        names.add(name)
        if name != "__.SYMDEF SORTED":
            body = members[name]
            require(payload.startswith(body) and payload[len(body):] in [b"\n"*n for n in range(8)],
                    "member bytes " + name)
        pos += size + (size % 2)
    require(pos == len(data) and names == set(members) | {"__.SYMDEF SORTED"}, "archive members")


def run_vectors(binary, platform, rows):
    magic, cpu, sub, kind, ncmd, span = struct.unpack_from("<6I", binary)
    require((magic, cpu, sub, kind) == (0xfeedfacf, 0x100000c, 0, 2), "arm64 executable")
    pos = 32
    programs, build, tables = [], [], []
    for _ in range(ncmd):
        op, n = struct.unpack_from("<2I", binary, pos)
        require(n >= 8 and n % 8 == 0 and pos + n <= 32 + span, "load command")
        if op == 25:
            name, va, sz, file_at, length, maxp, prot = struct.unpack_from("<16s4Q2I", binary, pos+8)
            if name.rstrip(b"\0") == b"__TEXT":
                require(sz == length and prot == maxp == 5 and length <= 1 << 20
                        and file_at + length <= len(binary), "text mapping")
                programs.append((va, binary[file_at:file_at+length]))
        if op == 50:
            build.append(struct.unpack_from("<3I", binary, pos+8))
        if op == 2:
            tables.append(struct.unpack_from("<4I", binary, pos+8))
        pos += n
    require(pos == 32 + span and len(build) == 1 and build[0][:2] == (platform, 16 << 16),
            "platform or minimum version")
    (base, code), = programs
    (start, count, strings, end), = tables
    symbols = {}
    for i in range(count):
        index, typ, section, desc, value = struct.unpack_from("<IBBHQ", binary, start+16*i)
        if typ & 0xe != 0xe or not section:
            continue
        name = binary[strings+index:strings+end].split(b"\0", 1)[0].decode()
        if name.startswith("_hia_"):
            require(name not in symbols and base <= value < base + len(code), name)
            symbols[name] = value
    targets = {}
    for row in rows:
        pc = symbols["_" + row["name"]]
        offset = pc - base
        require(digest(code[offset:offset+row["text_bytes"]]) == row["text_sha256"],
                "linked function " + row["name"])
        targets[pc] = row["name"]
    require(len(targets) == 11, "linked function count")
    machine = uc.Uc(uc.UC_ARCH_ARM64, uc.UC_MODE_ARM)
    machine.mem_map(base, len(code), uc.UC_PROT_READ | uc.UC_PROT_EXEC)
    machine.mem_write(base, code)
    top = 0x70000000
    exit_pc = 0x71000000
    machine.mem_map(top - 65536, 65536, uc.UC_PROT_READ | uc.UC_PROT_WRITE)
    machine.reg_write(reg.UC_ARM64_REG_SP, top)
    machine.reg_write(reg.UC_ARM64_REG_LR, exit_pc)
    sentinels = {getattr(reg, "UC_ARM64_REG_X" + str(i)): i * 0x101010101010101 for i in range(18, 30)}
    for register, value in sentinels.items():
        machine.reg_write(register, value)
    seen = Counter()

    def entered(machine, address, size, extra):
        seen[targets[address]] += 1

    for address in targets:
        machine.hook_add(uc.UC_HOOK_CODE, entered, begin=address, end=address)
    machine.emu_start(symbols["_hia_test_vectors"], exit_pc, count=2000000)
    require(machine.reg_read(reg.UC_ARM64_REG_PC) == exit_pc and machine.reg_read(reg.UC_ARM64_REG_W0) == 868,
            "vector return")
    require(seen == {r["name"]: r["cases"] for r in rows}, "entry counts")
    require(all(machine.reg_read(k) == v for k, v in sentinels.items())
            and machine.reg_read(reg.UC_ARM64_REG_SP) == top and machine.mem_read(base, len(code)) == code,
            "caller state")
    return {"platform": platform, "minimum": build[0][1], "sdk": build[0][2], "entries": dict(seen),
            "returns_checked": sum(seen.values()), "linked_bytes": len(binary), "linked_sha256": digest(binary)}


def main(source, package, linked):
    here = Path(__file__).resolve().parent
    index = (source / "index.json").read_bytes()
    info = json.loads(index)
    require(info["driver_sha256"] == digest((here / "ios_objects.py").read_bytes()), "object driver")
    for path, pin in info["files"].items():
        require(digest((source / path).read_bytes()) == pin, path)
    facts = {}
    with zipfile.ZipFile(package) as archive:
        folder = "HIAScalars.xcframework/"
        plist = plistlib.loads(archive.read(folder + "Info.plist"))
        require(len(plist["AvailableLibraries"]) == 2, "expected exactly two slices")
        for lib in plist["AvailableLibraries"]:
            variant = lib.get("SupportedPlatformVariant", "device")
            require(variant in ("device", "simulator") and variant not in facts
                    and lib["SupportedArchitectures"] == ["arm64"] and lib["SupportedPlatform"] == "ios",
                    "slice identity")
            prefix = folder + lib["LibraryIdentifier"] + "/"
            members = {p.name: p.read_bytes() for p in (source / variant).glob("*.o")}
            require(len(members) == 11, variant)
            ar = archive.read(prefix + lib["LibraryPath"])
            compare_archive(ar, members)
            for path in (source / "include").iterdir():
                require(archive.read(prefix + lib["HeadersPath"] + "/" + path.name) == path.read_bytes(),
                        "header " + path.name)
            data = (linked / (variant + ".bin.gz")).read_bytes()
            result = run_vectors(gzip.decompress(data), 2 if variant == "device" else 7, info["rows"])
            facts[variant] = {**result, "library_sha256": digest(ar), "gzip_sha256": digest(data)}
    report = {"hepta": info["hepta"], "index_sha256": digest(index), "subjects": info["rows"],
              "unicorn": uc.__version__, "os_loader_exercised": False, "simulator_booted": False,
              "physical_device": False, "xcframework_sha256": digest(package.read_bytes()), "slices": facts,
              "drivers": {f: digest((here / f).read_bytes()) for f in
                          ("ios_objects.py", "ios_package.sh", "ios_check.py")}}
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__ == "__main__":
    main(*map(Path, sys.argv[1:]))
