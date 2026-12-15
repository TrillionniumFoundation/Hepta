"""Experimental, explicit lowering choices for one checked v8 byte loop.

No default producer or Agent activation authority. The ABI is private to the
experiment. The caller supplies two readable and one disjoint writable span,
each exactly n bytes, and a valid SysV stack. The inputs may alias each other.
"""
from pathlib import Path
import argparse
import json
import subprocess

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_machine_elf import write_elf_object

SOURCE = Path(__file__).with_suffix(".hepta")
CORE = "0a3461c219621aa11e411c11e27674efaa5250bbdcbc3224778e7db97c589fdd"
CHOICES = ("call", "inline", "sse2", "avx2", "avx2x4", "overlap")


def can_execute(choice):
    """Explicitly guard the optional AVX2 plan in native trials."""
    if choice not in CHOICES:
        return False
    if choice not in ("avx2", "avx2x4", "overlap"):
        return True
    try:
        flags = [set(row.split(":", 1)[1].split())
                 for row in Path("/proc/cpuinfo").read_text().splitlines()
                 if row.startswith("flags") and ":" in row]
    except OSError:
        return False
    return bool(flags) and all("avx2" in row and "avx" in row for row in flags)


def instructions(source, choice):
    """SysV arguments (left, right, out, n), return n. No dispatch in the body."""
    if choice not in CHOICES or assemble_program(source).sha256 != CORE:
        raise ValueError("choice or verified Core outside the add-bytes profile")
    text = bytearray()
    labels, fixes = {}, []

    def put(hexadecimal):
        text.extend(bytes.fromhex(hexadecimal))

    def jump(op, dest, size=1):
        put(op)
        fixes.append((len(text), dest, size))
        text.extend(bytes(size))

    put("31 c0")                     # i = 0
    if choice == "overlap":
        # An equal-length, immutable input pair and disjoint destination let
        # the last vector recompute earlier lanes. It cannot read past n.
        block = "c5 fe 6f 04 07 c5 fd fc 04 06 c5 fe 7f 04 02"
        put("48 83 f9 20")
        jump("72", "under32")
        put("4c 8d 49 e0")  # r9 = n - 32
        labels["group32"] = len(text)
        put("4c 39 c8")
        jump("73", "last32")
        put(block)
        put("48 83 c0 20")
        jump("eb", "group32")
        labels["last32"] = len(text)
        put("4c 89 c8")
        put(block)
        put("48 89 c8 c5 f8 77 c3")
        for width, body in (
            (16, "f3 0f 6f 04 07 f3 0f 6f 0c 06 66 0f fc c1 f3 0f 7f 04 02"),
            (8, "f3 0f 7e 04 07 f3 0f 7e 0c 06 66 0f fc c1 66 0f d6 04 02"),
        ):
            labels[f"under{2 * width}"] = len(text)
            put("48 83 f9")
            text.append(width)
            jump("72", "under16" if width == 16 else "tail")
            put(body)
            put("48 8d 41")
            text.append(256 - width)
            put(body)
            put("48 89 c8 c3")
    if choice == "avx2x4":
        # One checked 128-byte span. Independent lanes let the processor
        # overlap four pairs of reads with the following vector additions.
        labels["group"] = len(text)
        put("49 89 c9 49 29 c1 49 81 f9 80 00 00 00")
        jump("72", "wide")
        for op, base in ((0x6f, 7), (0xfc, 6), (0x7f, 2)):
            for lane in range(4):
                vex = 0xfd - 8 * lane if op == 0xfc else 0xfe
                modrm = 4 + 8 * lane + (0x40 if lane else 0)
                text.extend((0xc5, vex, op, modrm, base))
                if lane:
                    text.append(32 * lane)
        put("48 05 80 00 00 00")
        jump("eb", "group")
    if choice in ("avx2", "avx2x4"):
        labels["wide"] = len(text)
        put("49 89 c9 49 29 c1 49 83 f9 20")
        jump("72", "narrow")
        put("c5 fe 6f 04 07 c5 fd fc 04 06 c5 fe 7f 04 02")
        put("48 83 c0 20")
        jump("eb", "wide")
        labels["narrow"] = len(text)
        put("c5 f8 77")
    if choice in ("sse2", "avx2", "avx2x4"):
        labels["vector"] = len(text)
        put("49 89 c9 49 29 c1 49 83 f9 10")  # r9 = n-i, compare with 16
        jump("72", "tail")
        put("f3 0f 6f 04 07 f3 0f 6f 0c 06")  # two unaligned reads
        put("66 0f fc c1 f3 0f 7f 04 02")    # paddb, unaligned write
        put("48 83 c0 10")
        jump("eb", "vector")
    labels["tail"] = len(text)
    put("48 39 c8")
    jump("73", "exit")
    put("44 8a 04 07")               # r8b = left[i]
    if choice == "call":
        put("48 83 ec 08")           # align before the local call
        jump("e8", "helper", 4)
        put("48 83 c4 08")
    else:
        put("44 02 04 06")
    put("44 88 04 02 48 ff c0")
    jump("eb", "tail")
    labels["exit"] = len(text)
    put("c3")
    if choice == "call":
        labels["helper"] = len(text)
        put("44 02 04 06 c3")
    for pos, target, size in fixes:
        text[pos:pos+size] = (labels[target] - pos - size).to_bytes(size, "little", signed=True)
    return bytes(text)


def emit(source, choice):
    text = instructions(source, choice)
    return write_elf_object(text, [{"name": "add_bytes", "global": True,
                                         "offset": 0, "size": len(text)}], [])


def build(directory):
    from tools.hia_add_kernel_check import check
    directory = Path(directory).absolute()
    directory.mkdir(parents=True, exist_ok=False)
    report = {}
    source = SOURCE.read_bytes()
    for key in CHOICES:
        obj, elf = directory / (key + ".o"), directory / (key + ".so")
        obj.write_bytes(emit(source, key))
        subprocess.run(["ld", "-m", "elf_x86_64", "-shared", "-z", "defs", "-z", "noexecstack",
                        "-z", "relro", "-z", "now", "--hash-style=both", "--build-id=none",
                        "-o", elf, obj], check=True)
        report[key] = check(source, obj.read_bytes(), elf.read_bytes(), key)
    (directory / "checks.json").write_text(json.dumps(report, indent=2) + "\n")
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    print(json.dumps(build(args.output)))
