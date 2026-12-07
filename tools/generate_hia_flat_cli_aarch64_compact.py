"""Author the separate one-MiB compact A64 adapter and native HIA packer.

The retained host4 template algorithm is reproduced without changing its
syscalls, W^X mapping, checked resource setup, ABI, or return-status handling.
Only the explicit profile constants and generated module/path names differ.
The four-field wire header has a declared 32-byte extent outside the retained
one-MiB image, output, source and workspace ceilings. This is a development
transport, not a complete cold or installed-service qualification.
"""
from __future__ import annotations

import ast
from pathlib import Path
import struct

from hepta.hia_agent_assembly import render_assembly
from tools.generate_hia_selfhost import Builder, compact_authoring_cfg, total_scalar_functions

from tools.hia_aarch64_compact_profile import (PACK_MAGIC, SOURCE_BYTES, WORKSPACE_BYTES,
                                          IMAGE_BYTES, PACK_BYTES, profile_value, execution_profile)

MAGIC = int.from_bytes(PACK_MAGIC, "little")
WIRE_LIMIT = PACK_BYTES
OUTPUT_OFFSET = WIRE_LIMIT + 4096
OUTPUT_BYTES = IMAGE_BYTES
ARENA_OFFSET = OUTPUT_OFFSET + OUTPUT_BYTES
ARENA_BYTES = WORKSPACE_BYTES
MAPPING_BYTES = ARENA_OFFSET + ARENA_BYTES


def template():
    """Fixed AAPCS64 adapter; x19..x23 are preserved across HIA calls.

    x18 is never used. Linux entry SP is retained at its 16-byte alignment.
    prlimit64/prctl precede mmap/read/write/exit. The single image segment is
    RX; writable compiler data resides in a separate anonymous RW mapping.
    """
    code, labels, branches, holes = bytearray(), {}, [], {}
    assembly = []

    def word(value, text):
        assert type(value) is int and 0 <= value < 1 << 32
        code.extend(struct.pack("<I", value))
        assembly.append(text)

    def label(name):
        assert name not in labels
        labels[name] = len(code)
        assembly.append(name + ":")

    def constant(rd, value, *, width=64):
        assert 0 <= rd <= 30 and width in (32, 64) and 0 <= value < 1 << width
        prefix = "x" if width == 64 else "w"
        word((0xd2800000 if width == 64 else 0x52800000) | ((value & 65535) << 5) | rd,
             f"movz {prefix}{rd}, #{value & 65535}")
        for part in range(1, width // 16):
            item = (value >> (16 * part)) & 65535
            if item:
                word((0xf2800000 if width == 64 else 0x72800000)
                     | (part << 21) | (item << 5) | rd,
                     f"movk {prefix}{rd}, #{item}, lsl #{16 * part}")

    def move(rd, rn):
        word(0xaa0003e0 | (rn << 16) | rd, f"mov x{rd}, x{rn}")

    def add(rd, rn, rm):
        word(0x8b000000 | (rm << 16) | (rn << 5) | rd, f"add x{rd}, x{rn}, x{rm}")

    def sub(rd, rn, rm):
        word(0xcb000000 | (rm << 16) | (rn << 5) | rd, f"sub x{rd}, x{rn}, x{rm}")

    def immediate(rd, rn, value, *, subtract=False, flags=False):
        assert 0 <= value <= 4095
        base = (0xd1000000 if subtract else 0x91000000) | (0x20000000 if flags else 0)
        mnemonic = ("sub" if subtract else "add") + ("s" if flags else "")
        word(base | (value << 10) | (rn << 5) | rd, f"{mnemonic} x{rd}, x{rn}, #{value}")

    def compare(rn, rm):
        word(0xeb00001f | (rm << 16) | (rn << 5), f"cmp x{rn}, x{rm}")

    def compare_constant(rn, value):
        constant(9, value)
        compare(rn, 9)

    def load(rt, rn, offset=0, *, width=64):
        scale, opcode, prefix = {64: (8, 0xf9400000, "x"),
                                 32: (4, 0xb9400000, "w"),
                                 16: (2, 0x79400000, "w")}[width]
        assert offset % scale == 0 and 0 <= offset // scale <= 4095
        base = "sp" if rn == 31 else f"x{rn}"
        mnemonic = "ldrh" if width == 16 else "ldr"
        word(opcode | ((offset // scale) << 10) | (rn << 5) | rt,
             f"{mnemonic} {prefix}{rt}, [{base}, #{offset}]")

    def store(rt, rn, offset=0, *, width=64):
        scale, opcode, prefix = {64: (8, 0xf9000000, "x"), 32: (4, 0xb9000000, "w")}[width]
        assert offset % scale == 0 and 0 <= offset // scale <= 4095
        register = prefix + "zr" if rt == 31 else prefix + str(rt)
        word(opcode | ((offset // scale) << 10) | (rn << 5) | rt,
             f"str {register}, [x{rn}, #{offset}]")

    def branch(target, condition=None):
        conditions = {"eq": 0, "ne": 1, "hs": 2, "hi": 8, "lt": 11, "le": 13}
        at = len(code)
        if condition is None:
            word(0x14000000, "b " + target)
            branches.append((at, target, None))
        else:
            word(0x54000000 | conditions[condition], "b." + condition + " " + target)
            branches.append((at, target, conditions[condition]))

    def syscall(number):
        constant(8, number)
        word(0xd4000001, "svc #0")

    def address(rd, offset):
        constant(9, offset)
        add(rd, 19, 9)

    def call_hole(name):
        holes[name] = len(code)
        # These local labels encode BL #0 in the independent assembler oracle.
        assembly.append("hole_" + name + ":")
        word(0x94000000, "bl hole_" + name)

    def core_result():
        # The flat borrowed-buffer entry returns ABI status in the high word.
        # A bad wrapper status is never interpreted as a successful Core value.
        word(0xd360fc06, "lsr x6, x0, #32")
        compare_constant(6, 0)
        branch("invalid", "ne")

    load(6, 31)
    compare_constant(6, 1)
    branch("usage", "ne")

    # The Android dynamic timeout utility must start before the address-space
    # bound; the freestanding HIA image has no Bionic allocator. Set and read
    # back every original bound here, before mmap or accepting compiler input.
    # Linux AArch64 uses asm-generic prlimit64=261 and prctl=167.
    limits = execution_profile()
    for resource, value in ((0, limits["cpu_seconds"]), (1, limits["file_bytes"]),
                            (3, limits["stack_bytes"]), (4, 0),
                            (7, limits["descriptor_count"]), (9, limits["address_bytes"])):
        word(0xd10043ff, "sub sp, sp, #16")
        constant(6, value)
        word(0xf90003e6, "str x6, [sp]")
        word(0xf90007e6, "str x6, [sp, #8]")
        constant(0, 0)
        constant(1, resource)
        word(0x910003e2, "mov x2, sp")
        constant(3, 0)
        syscall(261)
        compare_constant(0, 0)
        branch("io", "ne")
        constant(0, 0)
        constant(1, resource)
        constant(2, 0)
        word(0x910003e3, "mov x3, sp")
        syscall(261)
        compare_constant(0, 0)
        branch("io", "ne")
        load(6, 31)
        compare_constant(6, value)
        branch("io", "ne")
        load(6, 31, 8)
        compare_constant(6, value)
        branch("io", "ne")
        word(0x910043ff, "add sp, sp, #16")
    constant(0, 4)  # PR_SET_DUMPABLE
    for register in range(1, 6):
        constant(register, 0)
    syscall(167)
    compare_constant(0, 0)
    branch("io", "ne")
    constant(0, 3)  # PR_GET_DUMPABLE
    syscall(167)
    compare_constant(0, 0)
    branch("io", "ne")
    constant(0, 0)
    constant(1, MAPPING_BYTES)
    constant(2, 3)
    constant(3, 0x22)
    constant(4, (1 << 64) - 1)
    constant(5, 0)
    syscall(222)
    compare_constant(0, (1 << 64) - 4095)
    branch("io", "hs")
    move(19, 0)
    constant(20, 0)

    label("read")
    constant(0, 0)
    add(1, 19, 20)
    constant(2, WIRE_LIMIT + 1)
    sub(2, 2, 20)
    syscall(63)
    compare_constant(0, (1 << 64) - 4)
    branch("read", "eq")
    compare_constant(0, 0)
    branch("io", "lt")
    branch("invoke", "eq")
    add(20, 20, 0)
    compare_constant(20, WIRE_LIMIT)
    branch("space", "hi")
    branch("read")

    label("invoke")
    move(0, 19)
    move(1, 20)
    address(2, OUTPUT_OFFSET)
    constant(3, IMAGE_BYTES)
    address(4, ARENA_OFFSET)
    constant(5, WORKSPACE_BYTES)
    call_hole("image")
    core_result()
    compare_constant(0, 0xfffffffe)
    branch("space", "eq")
    compare_constant(0, 0xfffffffa)
    branch("space", "eq")
    compare_constant(0, 0xfffffffd)
    branch("io", "eq")
    compare_constant(0, 0)
    branch("invalid", "eq")
    compare_constant(0, IMAGE_BYTES)
    branch("invalid", "hi")
    move(23, 0)
    address(22, OUTPUT_OFFSET)

    label("write")
    compare_constant(23, 0)
    branch("success", "eq")
    constant(0, 1)
    move(1, 22)
    move(2, 23)
    syscall(64)
    compare_constant(0, (1 << 64) - 4)
    branch("write", "eq")
    compare_constant(0, 0)
    branch("io", "le")
    compare(0, 23)
    branch("io", "hi")
    add(22, 22, 0)
    sub(23, 23, 0)
    branch("write")
    for name, status in (("success", 0), ("invalid", 2), ("space", 3), ("io", 4), ("usage", 64)):
        label(name)
        constant(0, status)
        branch("exit")
    label("exit")
    syscall(93)
    word(0xd4200000, "brk #0")

    for offset, target, condition in branches:
        delta = labels[target] - offset
        assert delta % 4 == 0
        if condition is None:
            assert -(1 << 27) <= delta < 1 << 27
            encoded = 0x14000000 | ((delta // 4) & 0x3ffffff)
        else:
            assert -(1 << 20) <= delta < 1 << 20
            encoded = 0x54000000 | (((delta // 4) & 0x7ffff) << 5) | condition
        struct.pack_into("<I", code, offset, encoded)
    header = (b"\x7fELF\x02\x01\x01" + bytes(9)
        + struct.pack("<HHIQQQIHHHHHH", 2, 183, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
        + struct.pack("<IIQQQQQQ", 1, 5, 0, 0x400000, 0x400000, 0, 0, 4096)
        + struct.pack("<IIQQQQQQ", 0x6474e551, 6, 0, 0, 0, 0, 0, 16))
    assert len(header) == 176 and len(code) % 4 == 0
    return header + code, {key: 176 + value for key, value in holes.items()}, "\n".join(assembly) + "\n"


def frame(image: bytes) -> bytes:
    """Transport header only; this function does not generate executable bytes."""
    if type(image) is not bytes or not image or len(image) > IMAGE_BYTES or len(image) % 4:
        raise ValueError("bounded aligned AArch64 image required")
    return struct.pack("<4Q", MAGIC, len(image), 0, 2) + image


def inspect_executable(raw: bytes, image: bytes):
    """Independently reconstruct the exact fixed envelope and dynamic image."""
    prefix, holes, _ = template()
    size = len(prefix) + len(image)
    if not image or len(image) % 4 or size > IMAGE_BYTES or len(raw) != size:
        raise ValueError("invalid flat AArch64 executable extent")
    expected = bytearray(prefix)
    struct.pack_into("<Q", expected, 96, size)
    struct.pack_into("<Q", expected, 104, size)
    delta = len(prefix) - holes["image"]
    if delta % 4 or not -(1 << 27) <= delta < 1 << 27:
        raise ValueError("native image branch is out of range")
    struct.pack_into("<I", expected, holes["image"], 0x94000000 | ((delta // 4) & 0x3ffffff))
    expected.extend(image)
    if raw != expected:
        raise ValueError("HIA-written executable differs from fixed RX envelope and actual image")
    return {"elf_machine": 183, "elf_type": 2, "image_offset": len(prefix),
            "image_bytes": len(image), "executable_bytes": size,
            "writable_executable_segments": 0, "executable_stack": False,
            "independent_full_byte_equality": True}


def source_program():
    prefix, holes, _ = template()
    source = f'''def pack(s:readbuf, o:mutbuf, w:mutbuf) -> u32:
    if length(s) < 32 or length(s) > {PACK_BYTES}:
        return 4294967295
    if read_word(s, 0) != {MAGIC}:
        return 4294967295
    image = read_word(s, 8)
    reserved = read_word(s, 16)
    profile = read_word(s, 24)
    if image == 0 or image > {IMAGE_BYTES} or reserved != 0 or profile != 2:
        return 4294967295
    if (image & 3) != 0 or length(s) != 32 + image:
        return 4294967295
    size = {len(prefix)} + image
    if size > {IMAGE_BYTES} or length(o) < size or length(o) > {IMAGE_BYTES}:
        return 4294967294
'''
    for offset in range(0, len(prefix), 8):
        chunk = prefix[offset:offset + 8]
        if len(chunk) == 8:
            source += f'    put_word(o, {offset}, {int.from_bytes(chunk, "little")})\n'
        else:
            for index, value in enumerate(chunk):
                source += f'    store(o, {offset + index}, {value})\n'
    source += f'''    put_word(o, 96, size)
    put_word(o, 104, size)
    put_four(o, {holes['image']}, 2483027968 | (({len(prefix)} - {holes['image']}) >> 2))
    i = 32
    while i < length(s):
        store(o, {len(prefix)} + i - 32, byte(s, i))
        i = i + 1
    return size

def read_word(s:readbuf, at:u64) -> u64:
    value = 0
    i = 0
    while i < 8:
        value = value | (byte(s, at + i) << (i * 8))
        i = i + 1
    return value

def put_word(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 8:
        store(o, at + i, value & 255)
        value = value >> 8
        i = i + 1
    return 0

def put_four(o:mutbuf, at:u64, value:u64) -> u64:
    i = 0
    while i < 4:
        store(o, at + i, value & 255)
        value = value >> 8
        i = i + 1
    return 0
'''
    return source


def document():
    nodes = ast.parse(source_program()).body
    names = {node.name: "f" + str(i) for i, node in enumerate(nodes)}
    signatures = {node.name: ([a.annotation.id for a in node.args.args], node.returns.id) for node in nodes}
    total = total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        builder = Builder(node, names, signatures, total)
        builder.statements(node.body)
        functions.append({"name": names[node.name], "params": [builder.param(v) for v in builder.params],
                          "returns": [builder.returns], "effects": ["read", "write", "trap"],
                          "entry": "b0", "blocks": builder.blocks})
    return compact_authoring_cfg({"schema": "hepta.hia.program.v8",
                                  "module": "flat_cli_aarch64_compact_packer", "functions": functions})


def main():
    path = Path(__file__).resolve().parents[1] / "examples/hia_bootstrap/flat_cli_aarch64_compact_packer.hepta"
    path.write_text(render_assembly(document()))
    print(path.name, path.stat().st_size)


if __name__ == "__main__":
    main()
