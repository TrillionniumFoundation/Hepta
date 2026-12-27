"""Static check of one linked JNI entry, using the pinned HIA A64 machine model."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import struct
import sys
from zipfile import ZipFile

from elftools.elf.elffile import ELFFile
import z3 as z

PINS = {
    "aar": "beabb8b265e4594f5709911156bdcd7850d98096a06e749e12726da57e87b8a4",
    "library": "deb622e21c46c40c54cc5d26c1cec919450d7fa3cbb4314b2063da0021b17bcd",
    "text": "fe844be31d8479be2a088bdd7038a5c197a64657e751da9182b2b178598a3be0",
    "body": "6ecbc9eb960773309a027e11e41cf99c4312cdc20e0f55596ac22814954c78c5",
    "model": "90cf7d22ac77a7d06e57d02b243a4374b71ed20f325a125a50fcfe987374b7e6",
}
JNI = "Java_org_hepta_scalar_NativeAffine_affine"


def require(value, name):
    if not value:
        raise ValueError(name)


def bind(data):
    require(len(data) == 3635 and sha256(data).hexdigest() == PINS["aar"], "archive identity")
    with ZipFile(BytesIO(data)) as package:
        elf = package.read("jni/arm64-v8a/libhia_affine.so")
    require(sha256(elf).hexdigest() == PINS["library"], "library identity")
    lib = ELFFile(BytesIO(elf))
    require((lib.elfclass, lib.little_endian, lib["e_machine"], lib["e_type"]) ==
            (64, True, "EM_AARCH64", "ET_DYN"), "architecture")
    text = lib.get_section_by_name(".text")
    code = text.data()
    require(sha256(code).hexdigest() == PINS["text"] and
            sha256(code[32:]).hexdigest() == PINS["body"], "code identity")
    symbol, = lib.get_section_by_name(".dynsym").get_symbol_by_name(JNI)
    require(symbol["st_value"] == text["sh_addr"] and symbol["st_size"] == 32 and
            symbol["st_shndx"] == lib.get_section_index(".text"), "entry point")
    rx, = [s for s in lib.iter_segments(type="PT_LOAD") if s["p_flags"] & 1]
    require(rx["p_flags"] == 5 and rx["p_vaddr"] == text["sh_addr"] and
            rx["p_offset"] == text["sh_offset"] and rx.data() == code, "RX mapping")
    return code


def bridge(code, regs, sp, base):
    # Exact STP, MOV FP, three zero-extending MOV Wd,Wm, BL, LDP, RET.
    # The private HIA call must stay strictly below the saved FP/LR pair.
    words = struct.unpack_from("<8I", code)
    require(words[:2] == (0xa9bf7bfd, 0x910003fd) and
            words[6:] == (0xa8c17bfd, 0xd65f03c0), "frame or return")
    frame = sp - 16
    inner = list(regs)
    inner[29] = frame
    for word in words[2:5]:
        require(word & 0xffe0ffe0 == 0x2a0003e0, "expected MOV Wd,Wm")
        rd, rm = word & 31, (word >> 16) & 31
        require(rd <= 2 and 2 <= rm <= 4, "register outside JNI moves")
        inner[rd] = z.ZeroExt(32, z.Extract(31, 0, inner[rm]))
    require(words[5] == 0x94000003, "wrong call target")
    inner[30] = base + 24
    return tuple(inner), frame


def verify(path, root):
    require(z.get_version_string() == "4.15.4", "expected z3-solver 4.15.4.0")
    model = root / "hepta/hia_arm64_object_machine.py"
    require(sha256(model.read_bytes()).hexdigest() == PINS["model"], "model pin")
    sys.path.insert(0, str(root))
    from hepta.hia_arm64_object_machine import execute_arm64_scalar
    from hepta.hia_arm64_object_validation import Budget
    code = bind(path.read_bytes())
    context = z.Context()
    regs = [z.BitVec("x"+str(i), 64, ctx=context) for i in range(31)]
    sp, base = [z.BitVec(k, 64, ctx=context) for k in ("sp", "entry")]
    a, b, c = [z.Extract(31, 0, arg) for arg in regs[2:5]]
    reference = z.ZeroExt(32, a*b + c - 1)
    valid = z.And(sp & 15 == 0, z.UGE(sp, 592), regs[30] & 3 == 0,
                  base & 3 == 0, z.ULE(base, 2**64 - len(code)))
    budget = Budget(15000)

    def body(raw):
        inner, frame = bridge(raw, regs, sp, base)
        m = execute_arm64_scalar(raw[32:], z, context, inner, frame, budget.check)
        require(m["instructions_executed"] == 57 and m["stack_bytes"] == 80, "body shape")
        require(all(-80 <= row["offset"] <= -8 for row in m["memory_accesses"]),
                "access to wrapper frame")
        # The exact LDP in bridge restores the caller FP and LR from the two
        # disjoint slots at frame and frame+8 and increments SP by 16.
        return m, z.Or(m["memory_fault"], m["abi_fault"], m["termination_fault"],
                       frame+16 != sp, inner[30] != base+24, m["result"] != reference)

    def solve(term, expected):
        q = z.SolverFor("QF_BV", ctx=context)
        q.add(term)
        smt = (q.sexpr() + "\n(check-sat)\n").encode()
        q.set(timeout=budget.remaining_ms())
        require(q.check() == expected, "unknown or unexpected solver result")
        budget.check()
        return smt

    solve(valid, z.sat)
    m, failure = body(code)
    query = solve(z.And(valid, failure), z.unsat)
    for offset, replacement in [(20, 0x94000002), (24, 0xd503201f)]:
        changed = bytearray(code)
        struct.pack_into("<I", changed, offset, replacement)
        try:
            bridge(bytes(changed), regs, sp, base)
        except ValueError:
            pass
        else:
            raise ValueError("malformed control was accepted")
    changed = bytearray(code)
    struct.pack_into("<I", changed, 8, 0x2a0303e0)  # use gain instead of x
    wrong, differs = body(bytes(changed))
    solve(z.And(valid, differs, a == 7, b == 6, c == 1,
                wrong["result"] == 36, m["result"] == 42), z.sat)
    return dict(pins=PINS, instructions=65, allocated_stack_depth=96,
                assumed_private_stack=592, disagreement="unsat", wrong_argument="sat",
                malformed_controls=2, model="fixed linked JNI code, affine u32 only",
                android_loader_checked=False, android_execution=False,
                query_sha256=sha256(query).hexdigest()), query


if __name__ == "__main__":
    result, smt = verify(Path(sys.argv[2]), Path(sys.argv[1]).resolve(strict=True))
    if len(sys.argv) == 4:
        with Path(sys.argv[3]).open("xb") as stream:
            stream.write(smt)
    print(json.dumps(result, indent=2, sort_keys=True))
