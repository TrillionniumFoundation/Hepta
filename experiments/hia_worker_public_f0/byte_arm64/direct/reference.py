"""Reference v9 byte-graph normalizer and direct Linux AArch64 image encoder.

The wire has no identity or verification authority. Its labels are record
indices, and its local slots are one-based. Only encode() checks a Core.
"""
from struct import pack

WIDTH, MAX_ROWS = 12, 144
U8, BOOL = 1, 2
TYPES = {"u8": U8, "bool": BOOL}
OPS = {name: i for i, name in enumerate((
    "const", "int.add.wrap", "int.sub.wrap", "int.mul.wrap", "bit.not",
    "bit.xor", "bit.and", "bit.or", "compare.eq", "compare.ne", "compare.lt",
    "compare.le", "compare.gt", "compare.ge", "bool.and", "bool.or", "bool.not",
    "select", "call", "ret", "jump", "branch"), 3)}


def _need(ok, reason):
    if not ok:
        raise ValueError(reason)


def encode(program) -> bytes:
    """Recheck the original primitive v9 Core and flatten it in source order."""
    from hepta.hia_program import verify_program
    from experiments.hia_worker_public_f0.byte_graphs.graph_model import bounds

    checked = verify_program(program)
    raw = checked.as_dict()
    _need(checked.structured_bytes is None and set(raw) == {"schema", "module", "functions"}
          and raw["schema"] == "hepta.hia.program.v9", "expected primitive v9")
    bounds(checked)
    functions = raw["functions"]
    labels = {}
    index = 0
    for fn in functions:
        labels[fn["name"]] = blocks = {}
        for block in fn["blocks"]:
            blocks[block["id"]] = index
            index += 2 + len(block["ops"])

    data = bytearray()

    def put(*fields):
        data.extend(bytes(fields).ljust(WIDTH, b"\0"))

    def edge(target):
        values = [ids[arg] for arg in target["args"]]
        return [blocks[target["target"]], *values, *([0] * (3 - len(values)))]

    for fn in functions:
        blocks = labels[fn["name"]]
        for j, block in enumerate(fn["blocks"]):
            params = block["params"]
            ids = {p["name"]: i for i, p in enumerate(params, 1)}
            put(2 if j else 1, 0 if j else TYPES[fn["returns"][0]], *(TYPES[p["type"]] for p in params))
            for op in block["ops"]:
                code = OPS[op["op"]]
                result, = op["out"]
                args = [ids[arg] for arg in op["args"]]
                if code == 3:
                    put(code, int(op["attrs"]["value"]), TYPES[result["type"]])
                elif code == 21:
                    put(code, labels[op["attrs"]["function"]]["start"], *args)
                else:
                    put(code, *args)
                ids[result["name"]] = len(ids) + 1
            term = block["term"]
            if term["op"] == "ret":
                put(22, ids[term["values"][0]])
            elif term["op"] == "jump":
                put(23, *edge(term))
            else:
                put(24, ids[term["cond"]], *edge(term["then"]), *edge(term["else"]))
    wire = bytes(data)
    _need(len(wire) == index * WIDTH, "inconsistent record positions")
    _check(wire)
    return wire


def _compact(fields):
    used = fields.rstrip(b"\0")
    _need(used and 0 not in used, "non-compact arguments")
    return tuple(used)


def _check(wire):
    """Reject ill-typed, out-of-profile or noncanonical records before emission."""
    _need(type(wire) is bytes and 0 < len(wire) <= MAX_ROWS * WIDTH and len(wire) % WIDTH == 0,
          "bad wire extent")
    rows = [wire[i:i+WIDTH] for i in range(0, len(wire), WIDTH)]
    _need(rows[0][:5] == bytes((1, U8, U8, 0, 0)), "wrong entry signature")
    owners, params = {}, {}
    fn = None
    for pos, row in enumerate(rows):
        if row[0] in (1, 2):
            if row[0] == 1:
                fn = pos
            owners[pos] = fn
            params[pos] = _compact(row[2:5])
            _need(set(params[pos]) <= {U8, BOOL}, "parameter type")

    def signature(ids):
        _need(all(1 <= v <= len(values) for v in ids), "undefined local")
        return tuple(values[v-1] for v in ids)

    incoming = set()

    def edge(fields, call=False):
        target = fields[0]
        _need(pos < target and target in owners, "invalid forward target")
        _need((owners[target] == target) if call else (owners[target] == fn and target != fn),
              "wrong edge kind or scope")
        _need(signature(_compact(fields[1:])) == params[target], "edge signature")
        incoming.add(target)
        return rows[target][1]

    functions = 0
    closed = True
    for pos, row in enumerate(rows):
        op = row[0]
        _need(1 <= op <= 24 and closed == (op in (1, 2)), "block structure")
        if op in (1, 2):
            if op == 1:
                fn, blocks, operations, calls = pos, 0, 0, 0
                functions += 1
                _need(functions <= 4 and row[1] in (U8, BOOL), "function signature")
            else:
                _need(pos in incoming and row[1] == 0, "unreachable or invalid block")
            blocks += 1
            _need(blocks <= 6 and not any(row[5:]), "block header")
            closed, values = False, list(params[pos])
            continue
        if op >= 22:
            if op == 22:
                _need(signature(row[1:2]) == (rows[fn][1],) and not any(row[2:]), "return")
            elif op == 23:
                edge(row[1:5])
                _need(not any(row[5:]), "jump padding")
            else:
                _need(signature(row[1:2]) == (BOOL,) and not any(row[10:]), "branch")
                edge(row[2:6])
                edge(row[6:10])
            closed = True
            continue
        operations += 1
        if op == 3:
            result = row[2]
            _need((result == U8 or result == BOOL and row[1] <= 1) and not any(row[3:]), "constant")
        elif op == 21:
            calls += 1
            result = edge(row[1:5], call=True)
            _need(not any(row[5:]), "call padding")
        else:
            count = 1 if op in (7, 19) else 3 if op == 20 else 2
            args = signature(row[1:1+count])
            _need(not any(row[1+count:]), "operation padding")
            if op == 20:
                _need(args[0] == BOOL and args[1] == args[2], "select type")
                result = args[1]
            else:
                operand = args[0] if op in (11, 12) else BOOL if op >= 17 else U8
                _need(args == (operand,) * count, "operand types")
                result = U8 if op <= 10 else BOOL
        values.append(result)
        _need(operations <= 24 and calls <= 3 and len(values) <= 27, "function or local bound")
    _need(closed, "unterminated block")
    return rows


# Instruction words independent of the existing v8 object producer.
_ALU = {
    4: (0x0b010000, 0x53001c00),  # add followed by uxtb
    5: (0x4b010000, 0x53001c00),
    6: (0x1b017c00, 0x53001c00),
    7: (0x2a2003e0, 0x53001c00),
    8: (0x4a010000,),
    9: (0x0a010000,),
    10: (0x2a010000,),
    17: (0x0a010000,),
    18: (0x2a010000,),
    19: (0x52000000,),             # eor w0,w0,#1
    20: (0x7100001f, 0x1a821020),  # cmp w0,#0 and csel w0,w1,w2,ne
}


def emit(wire: bytes) -> bytes:
    """Emit an ELF directly. The only shared emitter pieces are the header and fixed harness."""
    from experiments.hia_worker_public_f0.byte_arm64.link import CODE, OFFSET, STUB, header

    rows = _check(wire)
    words, starts, fixups = [], [], []

    def load(args):
        for reg, slot in enumerate(args):
            if slot:
                words.append(0xb94003e0 | ((slot - 1) << 10) | reg)

    def transfer(args, call=False):
        load(args[1:])
        fixups.append((len(words), args[0]))
        words.append(0x94000000 if call else 0x14000000)

    for row in rows:
        starts.append(len(words))
        op = row[0]
        if op in (1, 2):
            if op == 1:  # sub sp,sp,#128 and str x30,[sp,#120]
                words.extend((0xd10203ff, 0xf9003ffe))
            slots = len(row[2:5].rstrip(b"\0"))
            for i in range(slots):
                words.append(0xb90003e0 | (i << 10) | i)
        elif op == 22:
            load(row[1:2])
            words.extend((0xf9403ffe, 0x910203ff, 0xd65f03c0))
        elif op == 23:
            transfer(row[1:5])
        elif op == 24:
            load(row[1:2])
            site = len(words)
            words.append(0x34000000)  # cbz w0,else
            transfer(row[2:6])
            words[site] |= (len(words) - site) << 5
            transfer(row[6:10])
        else:
            if op == 3:
                words.append(0x52800000 | (row[1] << 5))
            elif op == 21:
                transfer(row[1:5], call=True)
            else:
                load(row[1:4])
                if 11 <= op <= 16:
                    condition = (0, 1, 3, 9, 8, 2)[op - 11]  # eq ne lo ls hi hs
                    words.extend((0x6b01001f, 0x1a9f07e0 | ((condition ^ 1) << 12)))
                else:
                    words.extend(_ALU[op])
            words.append(0xb90003e0 | (slots << 10))
            slots += 1

    for site, target in fixups:
        displacement = starts[target] - site
        _need(0 < displacement < 1 << 25, "branch range")
        words[site] |= displacement
    stub = list(STUB)
    _need(CODE == 256 and OFFSET == 176 and stub[4] == 0x94000000, "unexpected harness")
    stub[4] |= (CODE - OFFSET) // 4 - 4
    size = CODE + len(words) * 4
    return header(size) + pack("<20I", *stub) + pack(f"<{len(words)}I", *words)
