"""Direct HIA object emission, observer-only C compilation and CALL26 replay."""
from pathlib import Path
from struct import pack_into, unpack_from
import subprocess
import sys

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
PART = HERE.parent / "hia_native_partition"
sys.path[:0] = [str(PROJECT), str(PART)]

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_v9_aarch64 import ANDROID, emit_v9_object, publish_v9_object
from hepta.hia_program_aarch64_direct import emit_program_aarch64_direct, HIAProgramAArch64DirectRejected
from native_partition import ASSEMBLY, need, pin


CFLAGS = ["--target=aarch64-linux-gnu", "-ffixed-x18", "-mgeneral-regs-only", "-ffreestanding",
          "-nostdinc", "-fno-builtin", "-fno-stack-protector", "-fno-pie",
          "-fno-asynchronous-unwind-tables", "-fno-unwind-tables", "-O2", "-Wall", "-Wextra",
          "-Werror", "-std=c11"]
FLAGS = ["-m", "aarch64linux", "-static", "-z", "noexecstack", "-z", "max-page-size=65536", "-T", "link.ld"]
COPIES = {"observer.S": "android_arm64_scalar_observer.S", "link.ld": "android_arm64_scalar_link.ld",
          "hia_linux_proc_maps.h": "hia_linux_proc_maps.h"}


def emit(tmp):
    images, records, defines = {}, {}, []
    for name, symbol, path in (("planner", "f0", PART / "partition.hepta"), ("word", "transfer", HERE / "word.hepta")):
        source = path.read_bytes()
        need(name != "planner" or pin(source) == ASSEMBLY, "planner identity")
        program = assemble_program(source)
        exports = ((symbol, 1 << 20),)
        try:
            emit_program_aarch64_direct(program, foreign_buffer_exports=exports)
        except HIAProgramAArch64DirectRejected as exc:
            need("E_HIA_PROGRAM_PROFILE" in str(exc), "existing rejection changed")
        else:
            raise ValueError("default profile unexpectedly admitted v9")
        cfg = dict(program=program, target=ANDROID, foreign_buffer_exports=exports)
        image = emit_v9_object(**cfg)
        receipt = publish_v9_object(image, output=tmp / (name + ".o"), **cfg)
        export, = [r for r in receipt["symbols"] if r["global"]]
        need(export["name"] == symbol and export["offset"] + export["size"] == len(image.text_bytes),
             "single public wrapper")
        defines.extend([f"-D{name.upper()}_OFFSET={export['offset']}",
                        f"-D{name.upper()}_BYTES={len(image.text_bytes)}"])
        images[name] = image
        records[name] = receipt
    return images, records, defines


def addresses(data):
    _, _, _, _, _, _, shoff, _, _, _, _, stride, count, _ = unpack_from("<16sHHIQQQIHHHHHH", data)
    need(stride == 64 and shoff + count*stride <= len(data), "section table")
    sections = [unpack_from("<IIQQQQIIQQ", data, shoff+i*stride) for i in range(count)]
    found = {}
    for section in sections:
        if section[1] != 2:
            continue
        start, size, link = section[4:7]
        strings = sections[link]
        tab = data[strings[4]:strings[4]+strings[5]]
        for at in range(start, start+size, 24):
            pos, info, _, idx, address, length = unpack_from("<IBBHQQ", data, at)
            if info != 0x12 or idx == 0:
                continue
            name = tab[pos:tab.index(0, pos)].decode("ascii")
            segment = sections[idx]
            offset = segment[4] + address - segment[3]
            need(name not in found and length > 0 and 0 <= offset < offset+length <= len(data), "symbol mapping")
            found[name] = address, offset, length
    return found


def relocated(data, image, receipt, extract):
    """Reconstruct every final BL displacement and compare the whole linked text."""
    table = addresses(data)
    wrapper, = [r for r in receipt["symbols"] if r["global"]]
    name, offset = wrapper["name"], wrapper["offset"]
    public, start, length = table[name]
    need(length == wrapper["size"] and extract(image.object_bytes, name, length) ==
         image.text_bytes[offset:offset+length], "object wrapper")
    address = public - offset
    symbols = {r["name"]: address + r["offset"] for r in receipt["symbols"]}
    symbols.update({name: table[name][0] for name in receipt["imports"]})
    expected = bytearray(image.text_bytes)
    for row in receipt["calls"]:
        pos = row["offset"]
        delta = symbols[row["symbol"]] - address - pos
        need(row["type"] == 283 and row["addend"] == 0 and 0 <= pos <= len(expected)-4 and
             expected[pos:pos+4] == b"\0\0\0\x94" and delta % 4 == 0 and
             -(1 << 27) <= delta < (1 << 27), "bounded CALL26")
        pack_into("<I", expected, pos, 0x94000000 | ((delta >> 2) & 0x3ffffff))
    need(start >= offset and data[start-offset:start-offset+len(expected)] == expected and
         extract(data, name, length, executable=True) == expected[offset:offset+length], "exact linked functions")
    return bytes(expected)


def build(root, tmp, tools, extract):
    images, records, defines = emit(tmp)
    for dest, name in COPIES.items():
        (tmp / dest).write_bytes((root / "tools" / name).read_bytes())
    (tmp / "observe.c").write_bytes((HERE / "observe.c").read_bytes())
    commands = [["clang", *CFLAGS, *defines, "-c", "observe.c", "-o", "caller.o"],
                ["clang", "--target=aarch64-linux-gnu", "-c", "observer.S", "-o", "start.o"],
                ["linker", *FLAGS, "caller.o", "start.o", "planner.o", "word.o", "-o", "observer.elf"]]
    for cmd, *args in commands:
        subprocess.run([tools[cmd]["invocation_path"], *args], cwd=tmp, timeout=45, check=True)
    data = (tmp / "observer.elf").read_bytes()
    code = {name: relocated(data, image, records[name], extract) for name, image in images.items()}
    files = {p.name: pin(p.read_bytes()) for p in tmp.iterdir() if p.is_file()}
    return b"".join(code.values()), dict(images=records, files=files, commands=commands,
                                          linked_text={name: pin(raw) for name, raw in code.items()})
