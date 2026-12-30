# Copyright 2026 TrillionniumFoundation
# SPDX-License-Identifier: Apache-2.0
"""Link a fixed caller. Check its entire runtime image before any QEMU call."""
from hashlib import sha256
from pathlib import Path
import re
import resource
from struct import pack, unpack_from
import subprocess

HERE = Path(__file__).resolve().parent
ENV = {"PATH": "/usr/bin:/bin", "LC_ALL": "C"}
BITS = {"u8": 8, "u32": 32}
MASK = (1 << 64) - 1


def need(p, msg):
    if not p:
        raise ValueError(msg)


def digest(data):
    return sha256(data).hexdigest()


def pin(path, wanted):
    data = path.read_bytes()
    need(digest(data) == wanted, path)
    return data


def stimulus(types, result, rows):
    """Repeat each vector with three upper-bit patterns and unspecified unused registers."""
    result_mask = (1 << BITS[result]) - 1
    need(len(types) <= 2 and 0 < len(rows) < 300, "bounded stimulus")
    out = bytearray(pack("<QQ", 3*len(rows), result_mask))
    for args, expected in rows:
        need(0 <= expected <= result_mask and len(args) == len(types), "vector")
        for junk in (0, 0xa5a5a5a5a5a5a5a5, MASK):
            regs = [junk, junk ^ MASK]
            for i, (kind, arg) in enumerate(zip(types, args, strict=True)):
                mask = (1 << BITS[kind])-1
                need(0 <= arg <= mask, "ABI argument")
                regs[i] = (regs[i] & ~mask) | arg
            out.extend(pack("<QQQ", *regs, expected))
    return bytes(out)


def driver_code(delta):
    need(delta % 4 == 0 and 0 <= delta <= 4096-128, "target")
    words = [
        0x10080013, 0x910003f4, 0xa8c15a75, 0xa8c10660, 0xf8408677,
        0x94000000 | ((128+delta-20)//4), 0xeb3463ff, 0x54000101,
        0x8a160000, 0xeb17001f, 0x540000a1, 0xf10006b5, 0x54fffee1,
        0x52800000, 0x14000002, 0x52800020, 0xd2800ba8, 0xd4000001,
    ] + [0xd503201f]*14
    return pack("<32I", *words)


def symbols(data):
    table, = unpack_from("<Q", data, 40)
    step, count = unpack_from("<HH", data, 58)
    need(step == 64, "sections")
    sections = [unpack_from("<IIQQQQIIQQ", data, table + 64*i) for i in range(count)]
    syms, = [s for s in sections if s[1] == 2]
    need(syms[9] == 24 and syms[5] % 24 == 0, "symbol table")
    strings = sections[syms[6]]
    pool = data[strings[4]:strings[4]+strings[5]]
    for at in range(syms[4], syms[4]+syms[5], 24):
        pos, info, vis, index, address, size = unpack_from("<IBBHQQ", data, at)
        if info & 15 == 2:
            yield (pool[pos:pool.index(0, pos)].decode(), info, vis, index, address, size)


def mapped(image, text, table, delta):
    need(image[:7] == b"\x7fELF\x02\x01\x01", "ELF64 little endian")
    need(unpack_from("<HHIQQ", image, 16) == (2, 183, 1, 0x400000, 64), "AArch64 static entry")
    need(unpack_from("<IHHH", image, 48) == (0, 64, 56, 3), "program headers")
    head = driver_code(delta)
    need(len(head)+len(text) <= 4096, "single code page")
    for i, (flags, off, va, data) in enumerate([
            (5, 4096, 0x400000, head + text), (4, 8192, 0x410000, table)]):
        phdr = unpack_from("<IIQQQQQQ", image, 64 + 56*i)
        need(phdr == (1, flags, off, va, va, len(data), len(data), 4096), "segment bounds")
        need(image[off:off+len(data)] == data, "segment bytes")
    need(unpack_from("<IIQQQQQQ", image, 176) == (0x6474e551, 6, 0, 0, 0, 0, 0, 0), "stack")


def link(folder, obj, text, name, local, table):
    need(re.fullmatch("[a-zA-Z_][a-zA-Z_0-9]*", name), "entry")
    need(obj[64:64+len(text)] == text and unpack_from("<HH", obj, 16) == (1,183), "subject bytes")
    original = list(symbols(obj))
    target, = [s for s in original if s[0] == name]
    _, info, vis, section, delta, extent = target
    need(info == (2 if local else 18) and (vis,section) == (0,1), "binding")
    need(0 <= delta < delta+extent <= len(text), "entry extent")
    folder.mkdir(mode=0o700)
    (folder/"subject.o").write_bytes(obj)
    (folder/"samples.bin").write_bytes(table)

    def tool(*args, ok=True):
        receipt = subprocess.run(args, timeout=10, env=ENV, cwd=folder, stdin=subprocess.DEVNULL,
                                 capture_output=True)
        if ok:
            need(receipt.returncode == 0 and not receipt.stderr, (args, receipt.stderr[:256]))
        else:
            need(receipt.returncode == 1 and (b"undefined symbol: "+name.encode()) in receipt.stderr,
                 "private symbol externally visible")

    def compile_driver(label):
        tool("clang-21", "-target", "aarch64-linux-gnu", "-c", HERE/"caller.S",
             "-DSUBJECT=" + label, "-o", "caller.o")

    def static_link(*flags, ok=True):
        tool("ld.lld-21", "-static", "--no-relax", "--threads=1", "-z", "max-page-size=4096",
             "-T", HERE/"layout.ld", *flags, "caller.o", "subject.o", "-o", "linked", ok=ok)

    compile_driver(name)
    if local:
        static_link(ok=False)
        compile_driver("localtest")
        static_link(f"--defsym=localtest={0x400080+delta}")
    else:
        static_link()
    image = (folder/"linked").read_bytes()
    mapped(image, text, table, delta)
    after = set(symbols(image))
    for n,b,v,idx,pos,size in original:
        need(idx == 1 and (n,b,v,2,pos+0x400080,size) in after, ("changed binding", n))
    # The negative control changes only the last expected value in immutable data.
    changed = bytearray(table)
    changed[-8] ^= 1
    other = bytearray(image)
    other[8192:8192+len(table)] = changed
    mapped(other, text, changed, delta)
    (folder/"negative").write_bytes(other)
    return dict(entry_offset=delta, object=digest(obj), text=digest(text), samples=digest(table),
                linked=digest(image), negative=digest(other), vectors=unpack_from("<Q", table)[0])


def limits():
    for category, budget in ((resource.RLIMIT_CPU, 2), (resource.RLIMIT_AS, 2 << 30),
                             (resource.RLIMIT_STACK, 8 << 20), (resource.RLIMIT_CORE, 0)):
        resource.setrlimit(category, (budget,budget))


def measure(folder, row):
    for file, code in (("linked", 0), ("negative", 1)):
        exe = folder/file
        pin(exe, row[file])
        exe.chmod(0o500)
        p = subprocess.run(["qemu-aarch64", exe], cwd=folder, env=ENV, timeout=5,
                           stdin=subprocess.DEVNULL, capture_output=True, preexec_fn=limits)
        need(p.returncode == code and not p.stdout and not p.stderr, (file, p.returncode, p.stderr[:96]))
    return dict(calls=row["vectors"], last_mismatch_rejected=True)
