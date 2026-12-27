"""One audited HIA SSA register schedule for the short u64 selector."""
from hashlib import sha256
import struct

SOURCE = "365aa02edf042df0aa938bc95fd3d6f552c9cc7b3639169aa4cf706361713c61"
CORE = "f07b576ec75c7a264dc3fca029b2441c73412c456d8fafa9938335e088ef3d6c"
PARAMS = ("direct", "planned", "leaf", "planned_charge", "leaf_charge", "min_gain")
# Reuse the parameter registers after their last use. Keep uses architectural
# XZR. The literal one is encoded by CSET. Predicates occupy only NZCV.
LOCATIONS = dict(zip(PARAMS, range(6)), keep=31, unknown=6, remaining=7, limit=7,
                 p_total=1, p_score=1, l_total=2, l_score=2, fallback=0,
                 use_leaf=3, action=0)
ORDER = ("unknown", "remaining", "limit", "p_total", "p_score", "l_total",
         "l_score", "fallback", "use_leaf", "action")
COND = {"compare.lt": "lo", "compare.le": "ls", "compare.gt": "hi"}


def digest(data):
    return sha256(data).hexdigest()


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def lower(program):
    """Schedule the checked Core DAG. Every Core op must be consumed once."""
    fn, = program.as_dict()["functions"]
    block, = fn["blocks"]
    require(program.sha256 == CORE and fn["name"] == "choose" and not fn["effects"]
            and tuple(p["name"] for p in fn["params"]) == PARAMS
            and [p["type"] for p in fn["params"]] == ["u64"] * 6
            and fn["returns"] == ["u64"] and block["term"] == {"op":"ret","values":["action"]},
            "source-specific selector profile")
    ops = {op["out"][0]["name"]: op for op in block["ops"]}
    require(len(ops) == len(block["ops"]) == 23, "operation count")
    live = dict(enumerate(PARAMS))
    origins, plan = set(), []

    def use(name):
        require(name not in origins, "duplicate schedule")
        origins.add(name)
        return ops[name]

    def reg(name):
        index = LOCATIONS[name]
        require(live.get(index) == name, "unavailable or overwritten operand " + name)
        return index

    def issue(origin, *instruction):
        plan.append((origin, instruction))

    def compare(name, prior=None):
        op = use(name)
        a, b = map(reg, op["args"])
        cond = COND[op["op"]]
        if prior is None:
            issue(name, "cmp", a, b)
        else:
            # NZCV=0010 means no borrow and nonzero. Both LO and LS are
            # false when the first half of the conjunction was false.
            require(cond in ("lo", "ls"), "unsupported conditional comparison")
            issue(name, "ccmp", a, b, 2, prior)
        return cond

    def predicate(name):
        if ops[name]["op"] != "bool.and":
            return compare(name)
        left, right = use(name)["args"]
        return compare(right, compare(left))

    zero = use("keep")
    require(zero["op"] == "const" and zero["attrs"]["value"] == 0, "XZR constant")
    live[31] = "keep"
    for name in ORDER:
        op, out = use(name), LOCATIONS[name]
        kind, args = op["op"], op["args"]
        require(0 <= out < 8, "register outside the reviewed call-clobbered set")
        if kind == "const":
            issue(name, "mov", out, op["attrs"]["value"])
        elif kind in ("int.add.wrap", "int.sub.wrap"):
            issue(name, "add" if kind == "int.add.wrap" else "sub", out, *map(reg, args))
        else:
            require(kind == "select", "unsupported value instruction")
            condition, yes, no = args
            flags = predicate(condition)
            if yes == "use_planned" and no == "keep":
                one = use(yes)
                require(one["op"] == "const" and one["attrs"]["value"] == 1, "CSET literal")
                issue(name, "cset", out, flags)
            else:
                issue(name, "csel", out, reg(yes), reg(no), flags)
        live[out] = name
    require(origins == set(ops) and reg("action") == 0, "incomplete schedule or wrong return")
    issue("return", "ret")
    return tuple(plan)


def encode(plan):
    """Encode the closed instruction subset with A64 unsigned condition codes."""
    cc = {"lo": 3, "hi": 8, "ls": 9}
    words = []
    for _, instruction in plan:
        opcode, *args = instruction
        if opcode == "mov":
            dest, value = args
            require(value in (2, (1 << 64)-1), "literal out of plan")
            word = (0x92800000 if value == (1 << 64)-1 else 0xd2800040) | dest
        elif opcode in ("add", "sub"):
            dest, left, right = args
            word = (0x8b000000 if opcode == "add" else 0xcb000000) | right<<16 | left<<5 | dest
        elif opcode == "cmp":
            left, right = args
            word = 0xeb00001f | right<<16 | left<<5
        elif opcode == "ccmp":
            left, right, fallback, condition = args
            word = 0xfa400000 | right<<16 | cc[condition]<<12 | left<<5 | fallback
        elif opcode == "csel":
            dest, yes, no, condition = args
            word = 0x9a800000 | no<<16 | cc[condition]<<12 | yes<<5 | dest
        elif opcode == "cset":
            dest, condition = args
            # Alias of CSINC with both operands XZR and inverted condition.
            word = 0x9a9f07e0 | (cc[condition] ^ 1)<<12 | dest
        else:
            require(instruction == ("ret",), "unexpected operation")
            word = 0xd65f03c0
        words.append(word)
    return struct.pack(f"<{len(words)}I", *words)
