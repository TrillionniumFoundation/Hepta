"""Evaluate the pinned HIA diamond. Check finite tables and symbolic loop steps."""

import json
import re
import z3 as z

from image import TABLES, require


def block(source, name):
    """Read just this workload's straight-line string or outside arm."""
    _, tail = source.split("block " + name + "(", 1)
    lines = tail.split("\nblock ", 1)[0].splitlines()[1:]
    code = []
    for line in lines[:-1]:
        match = re.fullmatch(r"  (\w+):(\w+) = ([\w.]+)\(([^)]*)\)(?: (.+))?", line)
        require(match, "unsupported HIA arm")
        output, kind, op, args, attrs = match.groups()
        code.append((output, kind, op, args.split(",") if args else [], json.loads(attrs or "{}")))
    match = re.fullmatch(r"  jump put\(\w+,\w+,\w+,(\w+),(\w+)\)", lines[-1])
    require(match, "HIA arm terminator")
    mark, carry = match.groups()

    def evaluate(env):
        for output, kind, op, args, attrs in code:
            values = [env[x] for x in args]
            if op == "const":
                value = attrs["value"]
            elif op == "compare.eq":
                value = values[0] == values[1]
            elif op == "compare.ne":
                value = values[0] != values[1]
            elif op == "bool.and":
                value = values[0] and values[1]
            elif op == "bool.or":
                value = values[0] or values[1]
            elif op == "bit.or":
                value = values[0] | values[1]
            elif op == "select":
                value = values[1] if values[0] else values[2]
            else:
                raise ValueError("unrecognized HIA arm operation")
            if kind == "bool":
                require(type(value) is bool, "boolean arm result")
            else:
                require(kind in ("u8", "u32") and type(value) is int and 0 <= value < 1 << int(kind[1:]),
                        "integer arm result")
            env[output] = value
        return env[mark], env[carry]

    return evaluate


def tables(source, text):
    """Check accessed words against two sequential source steps, including high padding."""
    fn = source.decode("ascii").split("fn json_marks(", 1)[1]
    require("branch inside string(src,buf,pos,byte,mode) outside(src,buf,pos,byte)" in fn
            and "inside:bool = compare.ne(mode,plain)" in fn and 'plain:u32 = const() {"value":0}' in fn,
            "HIA branch")
    inside, outside = block(fn, "string"), block(fn, "outside")
    scalar, keys, rows = [text[a:b] for a, b in TABLES]
    require((len(scalar), len(keys), len(rows)) == (2048, 65536, 2592), "table extents")
    steps = []
    for byte in range(256):
        for state in range(4):
            mark, carry = (inside({"b": byte, "st": state}) if state else outside({"value": byte}))
            require(0 <= carry < 4, "open source state")
            at = byte * 8 + state * 2
            require(scalar[at:at + 2] == bytes((mark, carry)), f"scalar byte {byte}, state {state}")
            steps.append((mark, carry))
    require(set(keys) == set(range(81)), "pair key range and coverage")
    for word, group in enumerate(keys):
        for state in range(4):
            first, mid = steps[(word & 255) * 4 + state]
            second, carry = steps[(word >> 8) * 4 + mid]
            at = group * 32 + state * 8
            observed = int.from_bytes(rows[at:at + 8], "little")
            expected = first | (second << 8) | (carry << 16)
            require(observed == expected, f"pair word {word}, state {state}, slot {at // 8}")
    return {"single_transitions": len(steps), "pair_transitions": 4 * len(keys),
            "reachable_pair_classes": len(set(keys)), "packed_words": len(rows) // 8}


def prove(loop, queries=None):
    """Check the local invariant at the header, bulk backedge and scalar tail."""
    checks = []

    def obligation(label, assumptions, conclusion):
        solver = z.Solver()
        solver.set(timeout=15000)
        solver.add(assumptions)
        context = solver.sexpr()
        require(solver.check() == z.sat, label + " assumptions")
        solver.add(z.Not(conclusion))
        if queries is not None:
            queries.append("; " + label + "\n" + context + "\n(check-sat)\n(reset)\n"
                           + solver.sexpr() + "\n(check-sat)\n")
        result = solver.check()
        if result == z.sat:
            raise ValueError(label + " counterexample " + str(solver.model()))
        require(result == z.unsat, label + " inconclusive")
        checks.append({"claim": label, "premise": "sat", "negation": "unsat"})

    i, n, cap, state = z.BitVecs("index length capacity state", 64)
    u = z.ULT
    le = z.ULE
    bound = n - loop.bias
    guard = z.And(u(i, n), u(state, loop.states), n == cap, le(loop.minimum, n), u(i, bound))
    safe = z.And(u(state, 4), n == cap, le(i, n), le(8, n - i))
    obligation("exact unsigned bulk guard", z.BoolVal(True), guard == safe)

    next_i = i + loop.stride
    obligations = [next_i == i + 8, u(i, next_i), le(next_i, n),
                   u(next_i, bound) == le(8, n - next_i)]
    reads, writes = [], []
    for lane in loop.lanes:
        reads.extend((lane.read, lane.read + 1))
        writes.extend((lane.low, lane.high))
    require(reads == list(range(8)) and sorted(writes) == list(range(8)), "exact eight-byte footprint")
    # One arbitrary byte offset covers the complete read and write footprints.
    k = z.BitVec("k", 64)
    obligations.extend((le(i, i + k), u(i + k, n), u(i + k, cap)))
    obligation("bulk progress and backedge", z.And(guard, u(k, 8)), z.And(*obligations))

    byte, word, group = z.BitVecs("byte word group", 64)
    row_index = group * 32 + state * 8
    addresses = [le(byte * 8 + state * 2 + 2, 2048), le(word + 1, 65536), le(row_index + 8, 2592)]
    for lane in loop.lanes:
        addresses.append(((group << lane.shift) + state * 8) == row_index)
    obligation("single and pair table addressing",
               z.And(u(state, 4), u(byte, 256), u(word, 65536), u(group, 81)), z.And(*addresses))

    # Every 2-bit state and byte has the checked scalar transition. Model the
    # whole family of such closed transitions, preserving a shared step function.
    step = z.Function("step", z.BitVecSort(2), z.BitVecSort(8), z.BitVecSort(10))
    data = [z.BitVec(f"b{k}", 8) for k in range(8)]
    src = z.Extract(1, 0, state)
    marks = []
    for b in data:
        value = step(src, b)
        marks.append(z.Extract(7, 0, value))
        src = z.Extract(9, 8, value)
    machine = state
    same = []
    for lane in loop.lanes:
        # The complete concrete table check supplies this 64-bit little-endian
        # row relation for every key and state. Retain full-width successor bits.
        low = step(z.Extract(1, 0, machine), data[lane.read])
        high = step(z.Extract(9, 8, low), data[lane.read + 1])
        packed = z.ZeroExt(46, z.Concat(high, z.Extract(7, 0, low)))
        same.extend((z.Extract(7, 0, packed) == marks[lane.low],
                     z.Extract(7, 0, z.LShR(packed, lane.high_shift)) == marks[lane.high]))
        machine = z.LShR(packed, lane.carry_shift)
        same.append(u(machine, 4))
    same.append(machine == z.ZeroExt(62, src))
    obligation("four linked pair steps equal eight scalar steps", u(state, 4), z.And(*same))

    tail = z.And(u(i, n), n == cap, u(state, 4), z.Not(guard))
    single = i + loop.scalar_stride
    result = step(z.Extract(1, 0, state), data[0])
    packed = z.ZeroExt(54, result)
    obligation("tail load store progress and carry", tail,
               z.And(u(n - i, 8), u(i, cap), single == i + 1, u(i, single), le(single, n),
                     u(n - single, 8), (packed & 255) == z.ZeroExt(56, marks[0]),
                     z.LShR(packed, 8) == z.ZeroExt(62, z.Extract(9, 8, result)),
                     u(z.LShR(packed, 8), 4), u(single, n) == (single != n)))
    return checks
