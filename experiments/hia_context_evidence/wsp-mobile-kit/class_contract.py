"""Read the JNI Java 8 class in the reviewed AAR. No class loading or bytecode execution."""

from io import BytesIO

from common import ARITY

CLASS = "org/hepta/wsp/HiaWsp"
METHODS = ("qualityGate", "clockSelect", "localFosdSelect", "weighted", "mergeBits")
NATIVE = tuple(
    (method, "(" + "J" * n + ")J") for method, n in zip(METHODS, ARITY, strict=True)
)
LIBRARY = "hia_wsp"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


class Stream(BytesIO):
    def take(self, n):
        data = self.read(n)
        require(len(data) == n, "truncated class")
        return data

    def num(self, n, signed=False):
        return int.from_bytes(self.take(n), "big", signed=signed)

    def op(self, value):
        require(self.num(1) == value, "unexpected opcode")

    def end(self):
        require(self.read(1) == b"", "trailing class data")


def pool(f):
    limit = f.num(2)
    items = [None]
    while len(items) < limit:
        t = f.num(1)
        if t == 1:  # ASCII subset of CONSTANT_Utf8
            s = f.take(f.num(2)).decode("ascii")
            require("\0" not in s, "unexpected UTF8")
            items.append((t, s))
        elif t == 5:  # CONSTANT_Long takes two indices
            items.extend([(t, f.num(8, signed=True)), None])
        elif t in (7, 8):
            items.append((t, f.num(2)))
        elif t in (10, 12):
            items.append((t, (f.num(2), f.num(2))))
        else:
            raise ValueError("unsupported pool tag")
    require(len(items) == limit, "constant pool count")

    def get(index, tag):
        require(
            0 < index < limit and items[index] and items[index][0] == tag, "pool type"
        )
        return items[index][1]

    return get


def parse(raw):
    f = Stream(raw)
    require(f.take(8) == bytes.fromhex("cafebabe00000034"), "requires Java 8")
    get = pool(f)

    def utf(i):
        return get(i, 1)

    def name(i):
        return utf(get(i, 7))

    def ref(s):
        owner, sig = get(s.num(2), 10)
        n, d = get(sig, 12)
        return name(owner), utf(n), utf(d)

    def literal(s):
        s.op(0x12)  # ldc String
        return utf(get(s.num(1), 8))

    def attrs(s):
        result = {}
        for _ in range(s.num(2)):
            n = utf(s.num(2))
            require(n not in result, "duplicate attribute")
            result[n] = s.take(s.num(4))
        return result

    require(f.num(2) == 0x31, "class flags")
    owner, parent = name(f.num(2)), name(f.num(2))
    require(
        (owner, parent) == (CLASS, "java/lang/Object") and f.take(4) == bytes(4),
        "class, parent, interfaces or fields",
    )
    methods = {}
    for _ in range(f.num(2)):
        flags = f.num(2)
        sig = utf(f.num(2)), utf(f.num(2))
        require(sig not in methods, "duplicate method")
        methods[sig] = flags, attrs(f)
    require(attrs(f) == {}, "class attributes")
    f.end()
    require(
        set(methods) == {*NATIVE, ("<init>", "()V"), ("<clinit>", "()V")},
        "unexpected method or descriptor",
    )
    require(
        all(methods[m] == (0x109, {}) for m in NATIVE),
        "public static native without Code required",
    )

    def code(sig, flags, stack, local, subattrs):
        access, a = methods[sig]
        require(access == flags and set(a) == {"Code"}, "method flags or Code")
        b = Stream(a["Code"])
        require((b.num(2), b.num(2)) == (stack, local), "stack or local slots")
        insns = Stream(b.take(b.num(4)))
        require(
            b.num(2) == 0 and attrs(b) == subattrs, "exception table or subattributes"
        )
        b.end()
        return insns

    init = code(("<init>", "()V"), 2, 1, 1, {})
    init.op(0x2A)  # aload_0
    init.op(0xB7)  # invokespecial
    require(ref(init) == (parent, "<init>", "()V"), "constructor")
    init.op(0xB1)
    init.end()
    cl = code(("<clinit>", "()V"), 8, 1, 0, {})
    lib = literal(cl)
    cl.op(0xB8)  # invokestatic
    require(
        lib == LIBRARY
        and ref(cl) == ("java/lang/System", "loadLibrary", "(Ljava/lang/String;)V"),
        "wrong library load",
    )
    cl.op(0xB1)
    cl.end()

    return dict(owner=owner, library=lib, signatures=dict(NATIVE))
