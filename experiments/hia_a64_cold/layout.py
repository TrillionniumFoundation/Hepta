"""Independent, comparison-only AArch64 layout and operand checks."""
from struct import pack, pack_into
import observer
from packet import need, pin


def statement(key, d, a, b, pc, labels):
    if key in ("call", "jump"):
        delta = labels[d]-pc
        need(-(1 << 27) <= delta < 1 << 27 and delta % 4 == 0, "label distance")
        return (0x94000000 if key == "call" else 0x14000000) + (delta//4) % (1 << 26)
    if key == "skip":
        need(0 <= d < 14, "condition")
        return 0x54000040+d
    if key in ("svc", "ret", "brk"):
        return {"svc":0xd4000001, "ret":0xd65f03c0, "brk":0xd4200000}[key]
    need(0 <= d <= 31, "register")
    if key == "blr":
        return 0xd63f0000+32*d
    if key in ("movz", "movk"):
        need(0 <= a <= 3 and 0 <= b <= 65535, "wide immediate")
        return (0xd2800000 if key == "movz" else 0xf2800000)+a*2097152+b*32+d
    if key == "cmp_i":
        key, b, a, d = "subs_i", a, d, 31
    if key == "cmp":
        key, b, a, d = "subs", a, d, 31
    need(0 <= a <= 31, "first register")
    bases = {"add":0x8b000000, "sub":0xcb000000, "subs":0xeb000000, "and":0x8a000000, "mul":0x9b007c00}
    if key in bases:
        need(0 <= b <= 31, "second register")
        return bases[key]+b*65536+a*32+d
    base, scale = {"ldr":(0xf9400000, 8), "str":(0xf9000000, 8), "ldr_w":(0xb9400000, 4),
                   "ldrb":(0x39400000, 1), "strb":(0x39000000, 1), "add_i":(0x91000000, 1),
                   "sub_i":(0xd1000000, 1), "subs_i":(0xf1000000, 1)}[key]
    index, remainder = divmod(b, scale)
    need(not remainder and 0 <= index < 4096, "displacement and alignment")
    return base+1024*index+32*a+d


def entry(sparse=False):
    rows = observer.program(sparse)
    labels = {}
    pc = observer.START
    for op, target, _, _ in rows:
        if op == "label":
            need(target not in labels, "unique runtime target")
            labels[target] = pc
        else:
            pc += 4
    need(pc <= observer.TEXT, "startup extent")
    out = bytearray()
    for op, d, a, b in rows:
        if op != "label":
            word = statement(op, d, a, b, observer.START+len(out), labels)
            out.extend(pack("<I", word))
    return bytes(out)


def expected(text, sparse=False):
    caller = entry(sparse)
    end = 8192+len(text)
    total = ((end+65535)//65536)*65536
    need(0 < len(text) <= 786432 and len(text) % 4 == 0 and total <= 1048576, "subject size")
    image = bytearray(total)
    ident = b"\x7fELF\x02\x01\x01"+bytes(9)
    pack_into("<16sHHIQQQIHHHHHH", image, 0, ident, 2, 183, 1, 0x4000f0, 64, 0, 0, 64, 56, 3, 0, 0, 0)
    pack_into("<II6Q", image, 64, 1, 5, 0, 0x400000, 0x400000, end, end, 65536)
    pack_into("<II6Q", image, 120, 1, 6, total, 0x500000, 0x500000, 0, 0x540000, 65536)
    pack_into("<II6Q", image, 176, 0x6474e551, 6, 0, 0, 0, 0, 0, 16)
    image[240:240+len(caller)] = caller
    image[8192:end] = text
    return bytes(image), dict(executable_sha256=pin(image), text_sha256=pin(text), rx_bytes=end,
                              text_offset=8192, file_bytes=total, rw_bytes=0x540000)
