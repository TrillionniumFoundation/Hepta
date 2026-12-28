"""Collect all workspace touch windows with the same verified-Core evaluator."""
import operator
from mmap import mmap
from packet import need, WIDTH

MASK = {ty:(1 << n)-1 for ty, n in WIDTH.items()}
OPS = {
    "bit.and":operator.and_, "bit.or":operator.or_, "bit.xor":operator.xor,
    "bool.and":operator.and_, "bool.or":operator.or_, "int.add.wrap":operator.add,
    "int.sub.wrap":operator.sub, "int.mul.wrap":operator.mul,
    "int.div.checked":operator.floordiv, "int.rem.checked":operator.mod,
    "int.shl.checked":operator.lshift, "int.shr.checked":operator.rshift,
    "compare.eq":operator.eq, "compare.ne":operator.ne, "compare.lt":operator.lt,
    "compare.le":operator.le, "compare.gt":operator.gt, "compare.ge":operator.ge,
}


class Trap(Exception):
    pass


def require(condition):
    if not condition:
        raise Trap("expected native guard")


def evaluate(unit, raw, *, area, cap=1048576):
    output = bytearray(b"\xa5"*cap)
    work = mmap(-1, area)
    windows = set()
    bad = None
    tick = 0
    functions = {k["name"]:{b["id"]:b for b in k["blocks"]} for k in unit.doc["functions"]}

    def invoke(key, args, depth):
        nonlocal tick, bad
        require(depth < 128)
        block = functions[key]["b0"]
        while True:
            env = {p["name"]:v for p, v in zip(block["params"], args, strict=True)}
            tick += len(block["ops"])+1
            need(tick <= 4000000, "interpreter step budget")
            redo = False
            for row in block["ops"]:
                kind, attrs = row["op"], row["attrs"]
                a = [env[k] for k in row["args"]]
                if kind == "const":
                    value = int(attrs["value"])
                elif kind == "call":
                    target = attrs["function"]
                    if (target == key and row is block["ops"][-1] and
                            block["term"] == {"op":"ret", "values":[row["out"][0]["name"]]}):
                        block, args = functions[key]["b0"], a
                        redo = True
                        break
                    value = invoke(target, a, depth+1)
                elif kind == "select":
                    value = a[1] if a[0] else a[2]
                elif kind == "int.cast":
                    value = a[0]
                elif kind == "buffer.len":
                    value = len(a[0])
                elif kind == "buffer.fill_range":
                    buf, pos, n, b = a
                    if buf is work:
                        if pos+n > len(work):
                            bad = (key, kind, pos, n)
                        else:
                            windows.update(range(pos//64, (pos+n+63)//64))
                    require(pos+n <= len(buf))
                    buf[pos:pos+n] = bytes([b])*n
                    continue
                elif kind in ("buffer.load", "buffer.store", "buffer.load.u64.le", "buffer.store.u64.le"):
                    n = 8 if kind.endswith(".u64.le") else 1
                    buf, pos = a[:2]
                    if buf is work:
                        if pos+n > len(work):
                            bad = (key, kind, pos, n)
                        else:
                            windows.update(range(pos//64, (pos+n+63)//64))
                    require(pos+n <= len(buf))
                    if len(a) == 3:
                        buf[pos:pos+n] = a[2].to_bytes(n, "little")
                        continue
                    value = int.from_bytes(buf[pos:pos+n], "little")
                else:
                    if kind in ("int.div.checked", "int.rem.checked"):
                        require(a[1] != 0)
                    if kind in ("int.shl.checked", "int.shr.checked"):
                        require(a[1] < WIDTH[row["out"][0]["type"]])
                    value = OPS[kind](*a)
                v, = row["out"]
                env[v["name"]] = value & MASK[v["type"]]
            if redo:
                continue
            term = block["term"]
            if term["op"] == "ret":
                return env[term["values"][0]]
            edge = term if term["op"] == "jump" else term["then" if env[term["cond"]] else "else"]
            block, args = functions[key][edge["target"]], [env[k] for k in edge["args"]]

    try:
        value = invoke("f0", (raw, output, work), 0)
    except Trap:
        need(bad is not None, "trap outside workspace")
        return None, b"", {}, bad
    else:
        need(len(windows) <= 8192, "work windows")
        areas = {64*i:work[64*i:64*i+64] for i in sorted(windows)}
        return value, bytes(output[:value]) if value <= cap else b"", areas, None
    finally:
        work.close()
