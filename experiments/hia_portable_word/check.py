# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Independent decoder for the experimental straight-line A64 word profile."""
import hashlib
import struct

from hepta.hia_arm64_object_format import bind_arm64_scalar_object
from hepta.hia_program import verify_program
from hepta.object_symbols import inspect_object_symbols


def require(ok, why):
    if not ok:
        raise ValueError(why)


def extract(data, target, name):
    if target in ("arm64-apple-macos13", "aarch64-linux-android"):
        return bind_arm64_scalar_object(data, name, target).text
    platform = {"arm64-apple-ios16.0": 2, "arm64-apple-ios16.0-simulator": 7}
    require(target in platform, "unsupported platform")
    inventory = inspect_object_symbols(data, "MACHO64", 0x100000c)
    require(inventory["defined"] == frozenset({name}) and not inventory["undefined"], "iOS symbol")
    require(struct.unpack_from("<8I", data) == (0xfeedfacf, 0x100000c, 0, 1, 4, 280, 0, 0),
            "iOS header")
    require(struct.unpack_from("<6I", data, 184) == (0x32, 24, platform[target], 16 << 16, 0, 0),
            "iOS version")
    section = struct.unpack_from("<16s16sQQIIIIIIII", data, 104)
    size, offset = section[3:5]
    require(0 < size <= 4096 and offset == 320 and section[0].rstrip(b"\0") == b"__text" and
            section[1].rstrip(b"\0") == b"__TEXT" and section[2] == 0 and section[7] == 0 and
            section[8] == 0x80000400 and len(data) >= offset + size, "iOS code section")
    command, length, symbols, count, strings, _ = struct.unpack_from("<6I", data, 208)
    require((command, length, count) == (2, 24, 1) and symbols >= offset+size and
            strings == symbols+16 and struct.unpack_from("<BBHQ", data, symbols+4) == (15, 1, 0, 0),
            "iOS entry point")
    return data[offset:offset+size]


def expected(z, fn, initial):
    """Unsigned Core evaluation with explicit trap obligations."""
    def width(typ):
        return {"u8": 8, "u32": 32, "u64": 64}[typ]

    def norm(value, typ):
        return value & ((1 << width(typ))-1)

    block, = fn["blocks"]
    env = {p["name"]: norm(reg, p["type"]) for p, reg in zip(block["params"], initial, strict=True)}
    faults = []
    for row in block["ops"]:
        result, = row["out"]
        t, op = result["type"], row["op"]
        args = [env[k] for k in row["args"]]
        if op == "const":
            value = z.BitVecVal(row["attrs"]["value"], 64)
        elif op == "int.cast":
            value, = args
            if row["attrs"]["mode"] == "checked":
                faults.append(z.UGT(value, (1 << width(t))-1))
        elif op == "select":
            value = z.If(*args)
        elif op == "bit.not":
            value = ~args[0]
        else:
            a, b = args
            if op.startswith("compare."):
                conditions = {"eq": a == b, "ne": a != b, "lt": z.ULT(a,b), "le": z.ULE(a,b),
                              "gt": z.UGT(a,b), "ge": z.UGE(a,b)}
                value = conditions[op.split(".")[1]]
            elif op == "int.div.checked":
                faults.append(b == 0)
                value = z.UDiv(a,b)
            elif op in ("int.shl.checked", "int.shr.checked"):
                faults.append(z.UGE(b, width(t)))
                value = a << b if op == "int.shl.checked" else z.LShR(a,b)
            else:
                value = {"int.add.wrap": a+b, "int.sub.wrap": a-b, "int.mul.wrap": a*b,
                         "bit.and": a & b, "bit.or": a | b, "bit.xor": a ^ b}[op]
        env[result["name"]] = value if t == "bool" else norm(value, t)
    name, = block["term"]["values"]
    return env[name], faults


def decoded(z, text, initial):
    """Decode only modeled words. All writes are restricted to caller-saved registers."""
    require(0 < len(text) <= 4096 and len(text) % 4 == 0, "text shape")
    words = struct.unpack("<" + "I"*(len(text)//4), text)
    require(words[-1] == 0xd65f03c0, "normal return via x30")
    regs = dict(enumerate(initial))
    flags = None
    for w in words[:-1]:
        d, n, m = w & 31, (w >> 5) & 31, (w >> 16) & 31
        op = w & 0xffe0fc00
        prior, flags = flags, None
        if w & 0xffe0fc1f == 0xeb00001f:
            flags = regs[n], regs[m]
            continue
        if w & 0xffe0fc1f == 0xea00001f:
            require(n in regs and m in regs, "test operands")
            continue
        require(d in {0, 1, 2, 3, 4, 5, 6, 7, 9, 10, 11, 12, 13, 14}, "write register")
        if w & 0xffe0ffe0 == 0xaa0003e0:
            result = regs[m]
        elif w & 0xffe00000 == 0xd2800000:
            result = z.BitVecVal((w >> 5) & 65535, 64)
        elif w & 0xff800000 == 0xf2800000:
            shift = ((w >> 21) & 3)*16
            result = (regs[d] & ~(65535 << shift)) | (((w >> 5) & 65535) << shift)
        elif w & 0xffc00000 == 0xd3400000:
            rotate, stop = (w >> 16) & 63, (w >> 10) & 63
            require(stop == 63 or rotate == stop+1, "non-shift bitfield")
            result = z.LShR(regs[n], rotate) if stop == 63 else regs[n] << (64-rotate)
        elif w & 0xffff0fe0 == 0x9a9f07e0:
            require(prior is not None, "condition flags")
            a, b = prior
            cond = (w >> 12) & 15
            # CSINC Xd, XZR, XZR, cond yields 0 when cond holds and 1 otherwise.
            cond_value = {0: a == b, 1: a != b, 2: z.UGE(a,b), 3: z.ULT(a,b),
                          8: z.UGT(a,b), 9: z.ULE(a,b)}[cond]
            result = z.If(cond_value, z.BitVecVal(0,64), z.BitVecVal(1,64))
        elif w & 0xffe0ffe0 == 0xeb0003e0:
            result = -regs[m]
        elif w & 0xffe0ffe0 == 0xaa2003e0:
            result = ~regs[m]
        elif w in (0x9bca7d22, 0x9b0aa5c2):
            # UMULH or MSUB to scratch x2. Forget its value, making any
            # subsequent use without redefinition an unsupported instruction.
            regs.pop(2, None)
            continue
        elif op == 0x9ac00800:
            result = z.If(regs[m] == 0, z.BitVecVal(0, 64), z.UDiv(regs[n],regs[m]))
        else:
            a, b = regs[n], regs[m]
            result = {0xab000000: a+b, 0xeb000000: a-b, 0x9b007c00: a*b,
                      0xea000000: a & b, 0xaa000000: a | b, 0xca000000: a ^ b}[op]
        regs[d] = result
    return regs[0]


def validate(core, target, data):
    import z3 as z
    require(z.get_version_string() == "4.15.4", "pinned Z3")
    program = verify_program(core.canonical_bytes)
    fn, = program.as_dict()["functions"]
    initial = [z.BitVec("x" + str(i), 64) for i in range(len(fn["params"]))]
    text = extract(data, target, fn["name"])
    reference, faults = expected(z, fn, initial)
    machine = decoded(z, text, initial)
    solver = z.Solver()
    solver.add(z.Or(machine != reference, *faults))
    query = solver.to_smt2().encode()
    solver.set(timeout=15000)
    result = str(solver.check())
    return {"result": result, "query_sha256": hashlib.sha256(query).hexdigest(),
            "object_sha256": hashlib.sha256(data).hexdigest(),
            "text_sha256": hashlib.sha256(text).hexdigest(), "core_sha256": program.sha256,
            "instruction_count": len(text)//4, "trap_conditions": len(faults)}
