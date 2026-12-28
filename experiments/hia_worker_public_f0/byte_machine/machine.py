"""Finite semantics for the actual x86-64 byte-map functions, from CALL to RET."""
from hashlib import sha256
import operator

ENTRY = 0x651
PREFIX = "8292817e73875fabe684f009e0637b030d62ddcd8df2c3c1c4c9ace498ee7bf9"
MASK = (1 << 64) - 1
# The entry probe reads a stack slot but never supplies a live value.
PROLOGUE = bytes.fromhex("55 4889e5 4881ec")
SAVE = bytes.fromhex("488b0424 4889b5f8ffffff")
RETURN = bytes.fromhex("488b95f8ffffff 48898200000000 c9 c3")
SUMMARY = {"add": operator.add, "sub": operator.sub, "mul": operator.mul,
           "and": operator.and_, "or": operator.or_, "xor": operator.xor}
REL = [operator.lt, operator.ge, operator.eq, operator.ne, operator.le, operator.gt]


def need(condition, message):
    if not condition:
        raise ValueError(message)


def number(data, offset, width, signed=True):
    need(0 <= offset and offset + width <= len(data), "short field")
    return int.from_bytes(data[offset:offset+width], "little", signed=signed)


def patterns():
    # Operands are fixed by the complete ModR/M and SIB fields.
    table = {}
    def put(opcode, name, size=0, count=1):
        table[bytes.fromhex(opcode)] = (name, size, count)
    for code, name in (
        ("488b85", "read_a"), ("488b8d", "read_c"), ("488b95", "read_d"),
        ("488985", "write"), ("488dbd", "args"), ("488db5", "dest"),
        ("e8", "call"), ("e9", "jump"), ("0f84", "je"), ("4825", "mask")
    ):
        put(code, name, 4)
    put("48b8", "imm_a", 8)
    put("48b9", "imm_c", 8)
    put("4883e0", "mask", 1)
    put("4883f0", "flip", 1)
    for code, name in (
        ("4801c8", "add"), ("4829c8", "sub"), ("480fafc1", "mul"),
        ("4821c8", "and"), ("4809c8", "or"), ("4831c8", "xor"), ("48f7d0", "not"),
        ("4885c0", "test"), ("4885d2480f45c1", "select")
    ):
        put(code, name, count=2 if name == "select" else 1)
    for j in range(6):
        # cmp rax,rcx followed by SETcc AL and MOVZX EAX,AL.
        put(f"4839c8 0f{0x92+j:02x}c0 0fb6c0", "cmp" + str(j), count=3)
    table[RETURN] = ("return", 0, 4)
    return table


PATTERNS = patterns()


def decode(image):
    """Parse the exact envelope and all functions, including unused blocks."""
    need(ENTRY < len(image) < 65536, "length")
    need(image[96:112] == len(image).to_bytes(8, "little") * 2, "ELF segment sizes")
    need(sha256(image[:96] + bytes(16) + image[112:ENTRY]).hexdigest() == PREFIX, "ELF or caller")
    pc = ENTRY
    functions = {}
    while pc < len(image):
        start = pc
        need(image.startswith(PROLOGUE, pc), "function prologue")
        size = number(image, pc + 7, 4)
        need(0 < size <= 4096 and size % 16 == 0, "frame size")
        need(image.startswith(SAVE, pc + 11), "frame probe or result pointer")
        pc += 11 + len(SAVE)
        nargs = 0
        while image.startswith(bytes.fromhex("488b87"), pc):
            need(nargs < 3 and number(image, pc + 3, 4) == 16 * nargs, "argument offset")
            pc += 7
            need(image.startswith(bytes.fromhex("488985"), pc), "parameter store")
            need(number(image, pc + 3, 4) == -32 - 16*nargs, "parameter slot")
            pc += 7
            nargs += 1
        need(0 < nargs <= 3 and size >= 16 * (nargs + 1), "arity")
        ops = {}
        while pc < len(image) and not image.startswith(PROLOGUE, pc):
            addr = pc
            matches = [pair for pair in PATTERNS.items() if image.startswith(pair[0], pc)]
            if image.startswith(RETURN, pc):
                matches = [(RETURN, PATTERNS[RETURN])]
            need(len(matches) == 1, f"opcode at {addr:x}")
            raw, (name, width, count) = matches[0]
            pc += len(raw)
            value = number(image, pc, width) if width else 0
            pc += width
            if name in ("args", "dest", "read_a", "read_c", "read_d", "write"):
                need(-size <= value <= -16 and value % 8 == 0, "local displacement")
            if name in ("call", "jump", "je"):
                value += pc
                need(pc <= value < len(image), "non-forward edge")
            ops[addr] = name, value, pc, count
        need(ops and len(functions) < 4, "function count")
        functions[start] = size, nargs, ops
    need(functions[ENTRY][1] == 1, "entry arity")
    for addr, (_, _, ops) in functions.items():
        for pc, (name, value, after, _) in ops.items():
            if name != "return" and name != "jump":
                need(after in ops, "invalid fallthrough")
            if name in ("jump", "je"):
                need(value in ops, "nonlocal or misaligned branch")
            if name == "call":
                need(value in functions and value > addr, "bad call")
    return functions

def evaluate(functions, x, traced=None):
    """Relative stack peak includes the return word and saved RBP at every level."""
    trace = set() if traced is None else traced
    stats = dict(steps=0, calls=0, depth=0, stack=0)

    def invoke(start, inputs, stack, depth):
        frame, arity, code = functions[start]
        need(arity == len(inputs) and depth <= 4, "missing parameter")
        stats["calls"] += 1
        stats["depth"] = max(stats["depth"], depth)
        stack += frame + 16
        stats["stack"] = max(stats["stack"], stack)
        stats["steps"] += 5 + arity * 2
        local = {-32 - 16*i: arg for i, arg in enumerate(inputs)}
        reg = {"a": inputs[-1]}
        # Reading argument memory is allowed only in the prologue. The
        # saved output pointer and result store occur at fixed positions.
        pointers = {}
        pc = next(iter(code))
        zero = None
        while True:
            trace.add(pc)
            name, value, after, count = code[pc]
            stats["steps"] += count
            need(stats["steps"] <= 65536, "instruction budget")
            pc = after
            flag, zero = zero, None
            if name.startswith("imm_"):
                reg[name[-1]] = value & MASK
            elif name.startswith("read_"):
                need(value in local, "uninitialized local")
                reg[name[-1]] = local[value]
            elif name == "write":
                local[value] = reg["a"]
            elif name in ("args", "dest"):
                pointers[name] = value
            elif name == "call":
                size = functions[value][1]
                slots = [pointers["args"] + 16*i for i in range(size)]
                need(all(off in local for off in slots), "undefined call input")
                dest = pointers["dest"]
                need(dest not in slots, "call slots overlap")
                local[dest] = invoke(value, [local[off] for off in slots], stack, depth + 1)
                reg.clear()
                pointers.clear()
            elif name == "return":
                return reg["a"]
            elif name == "jump":
                pc = value
            elif name == "test":
                zero = reg["a"] == 0
            elif name == "je":
                need(flag is not None, "undefined flag")
                if flag:
                    pc = value
            elif name == "select":
                a, c, d = reg["a"], reg["c"], reg["d"]
                reg["a"] = c if d != 0 else a
            elif name.startswith("cmp"):
                reg["a"] = int(REL[int(name[-1])](reg["a"], reg["c"]))
            elif name in SUMMARY:
                reg["a"] = SUMMARY[name](reg["a"], reg["c"]) & MASK
            elif name == "not":
                reg["a"] ^= MASK
            elif name == "mask":
                reg["a"] &= value & MASK
            elif name == "flip":
                reg["a"] ^= value & MASK
            else:
                raise ValueError("instruction")
    try:
        result = invoke(ENTRY, [x], 0, 1)
    except KeyError as e:
        raise ValueError("undefined machine operand") from e
    need(0 <= result <= 255, "noncanonical result")
    return result, stats


def check(functions, oracle=None, mirror=None):
    trace = set()
    rows = []
    answers = bytearray()
    for x in range(256):
        result, metrics = evaluate(functions, x, trace)
        if oracle is not None:
            need(oracle[x] == result, f"wrong result at input {x}")
        if mirror is not None:
            mirror(x, result, metrics)
        answers.append(result)
        rows.append(metrics)
    total = sum(len(ops) for _, _, ops in functions.values())
    return bytes(answers), dict(functions=len(functions), groups=total, visited=len(trace),
                                maxima={k: max(row[k] for row in rows) for k in rows[0]})
