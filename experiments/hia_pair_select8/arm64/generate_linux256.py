"""Generate linux256.hepta source without serializing an ELF."""
import sys


def generate():
    lines = ["hia-asm.v1 hepta.hia.program.v8 selfhost_exec"]
    add = lines.append
    constants = {}

    def block(signature):
        constants.clear()
        add("block " + signature)

    def let(expr, typ="u8", name=None):
        name = name or f"v{len(lines)}"
        add(f"  {name}:{typ} = {expr}")
        return name

    def k(n, typ="u8"):
        key = n, typ
        if key not in constants:
            constants[key] = let('const() {"value":%d}' % n, typ)
        return constants[key]

    def pos(n):
        return k(n, "usize")

    def test(a, b, op="eq"):
        return let(f"compare.{op}({a},{b})", "bool")

    def byte(arg):
        return k(arg) if type(arg) is int else arg

    def choose(cond, a, b):
        return let(f"select({cond},{byte(a)},{byte(b)})")

    def index(a):
        return let('int.cast(%s) {"mode":"wrap"}' % a, "usize")

    def word(at, octets):
        if len(octets) != 4:
            raise ValueError("only 32-bit writes")
        args = ",".join(map(byte, octets))
        return let('call(image,%s,%s) {"function":"f1"}' % (at, args), "usize")

    def little(n):
        return n.to_bytes(4, "little")

    args = "(request:readbuf,out:mutbuf,scratch:mutbuf)"
    add(f"fn f0{args} -> (u32) effects(read,write,trap) entry(start)")
    block("start" + args)
    length = let("buffer.len(request)", "usize")
    exact = test(length, pos(18))
    add(f"  branch {exact} check(request,out) invalid()")
    block("invalid()")
    add("  ret(%s)" % k(0xffffffff, "u32"))
    block("check(packet:readbuf,dest:mutbuf)")
    names = ["relation", "reverse", *(f"t{i}" for i in range(12)),
             "left", "right", "expect", "layout"]
    for i, name in enumerate(names):
        let(f"buffer.load(packet,{pos(i)})", name=name)
    valid = test("relation", k(6), "lt")
    for name in ["reverse", "left", "right", "expect", "layout"]:
        ok = test(name, k(2), "lt")
        valid = let(f"bool.and({valid},{ok})", "bool")
    # eq, ne, lo, ls, hi, hs. CSEL condition occupies bits 15:12.
    cc = k(0x20)
    for rel, cond in enumerate([0, 1, 3, 9, 8]):
        cc = choose(test("relation", k(rel)), cond << 4, cc)
    flip = test("reverse", k(1))
    leaf = [31, 0, 1, 107, choose(flip, 32, 0), cc, choose(flip, 128, 129),
            26, 192, 3, 95, 214]
    for i, value in enumerate(leaf):
        ok = test(f"t{i}", byte(value))
        valid = let(f"bool.and({valid},{ok})", "bool")
    add(f"  branch {valid} capacity(packet,dest,left,right,expect,layout) invalid()")
    block("capacity(input:readbuf,buf:mutbuf,a:u8,b:u8,c:u8,d:u8)")
    size = let("buffer.len(buf)", "usize")
    fits = test(size, pos(256), "ge")
    add(f"  branch {fits} emit(input,buf,a,b,c,d) full()")
    block("full()")
    add("  ret(%s)" % k(0xfffffffe, "u32"))
    block("emit(source:readbuf,image:mutbuf,x:u8,y:u8,z:u8,order:u8)")
    add(f"  _ = buffer.fill_range(image,{pos(0)},{pos(256)},{k(0)})")
    back = test("order", k(1))
    entry = choose(back, 192, 176)
    target = choose(back, 176, 240)
    # Zero-fill has already initialized all unspecified fields and alignment gaps.
    for offset, value in (
        (0, 0x464c457f), (4, 0x010102), (16, 2), (18, 183), (20, 1),
        (24, entry), (26, 0x40), (32, 64), (52, 64), (54, 56), (56, 2),
        (64, 1), (68, 5), (80, 0x400000), (88, 0x400000), (96, 256),
        (104, 256), (112, 65536), (120, 0x6474e551), (124, 6), (168, 16),
    ):
        octets = little(value) if type(value) is int else [value]
        for j, v in enumerate(octets):
            if v:
                add(f"  _ = buffer.store(image,{pos(offset+j)},{byte(v)})")

    # Two MOVs per W-register. BL is relative to its own PC.
    cursor = index(entry)
    for rd, flag in enumerate(("x", "y", "z")):
        if rd == 2:
            bl = [choose(back, b, f) for b, f in
                  zip(little(0x97fffff8), little(0x9400000c))]
            cursor = word(cursor, bl)
        cursor = word(cursor, little(0x528005a0 + rd))
        high = choose(test(flag, k(1)), 0xb0, 0xa0)
        cursor = word(cursor, [rd, 0, high, 0x72])
    for opcode in (0x6b02001f, 0x1a9f17e0, 0x11010000,
                   0x52800ba8, 0xd4000001, 0xd4200000):
        cursor = word(cursor, little(opcode))
    cursor = index(target)
    for base in (2, 6, 10):
        cursor = word(cursor, [let(f"buffer.load(source,{pos(base+i)})")
                               for i in range(4)])
    add("  ret(%s)" % k(256, "u32"))
    add("end")

    args = "(dst:mutbuf,at:usize,b0:u8,b1:u8,b2:u8,b3:u8)"
    add(f"fn f1{args} -> (usize) effects(write,trap) entry(put)")
    block("put" + args)
    p = "at"
    for i in range(4):
        add(f"  _ = buffer.store(dst,{p},b{i})")
        p = let(f"int.add.wrap({p},{pos(1)})", "usize")
    add(f"  ret({p})")
    add("end")
    return ("\n".join(lines) + "\n").encode("ascii")


if __name__ == "__main__":
    sys.stdout.buffer.write(generate())
