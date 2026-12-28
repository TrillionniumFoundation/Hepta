"""Execute a checked HIA unit as typed Python basic blocks for one cold bootstrap.

Only the retained compiler is translated. The generated program uses
bounded buffers and calls in this module. No host machine-code generator,
object reader, ELF linker, foreign call or process startup is involved.
"""
from struct import pack_into, unpack_from
from packet import need, WIDTH
from wide import number

BINARY = {"bit.and":"&", "bit.or":"|", "bit.xor":"^", "bool.and":"&", "bool.or":"|",
          "int.add.wrap":"+", "int.sub.wrap":"-", "int.mul.wrap":"*", "compare.eq":"==",
          "compare.ne":"!=", "compare.lt":"<", "compare.le":"<=", "compare.gt":">", "compare.ge":">="}


def left(value, shift, width):
    need(0 <= shift < width, "shift")
    return value << shift


def right(value, shift, width):
    need(0 <= shift < width, "shift")
    return value >> shift


def store(buf, pos, value):
    buf[pos] = value


def word(buf, pos):
    return unpack_from("<Q", buf, pos)[0]


def write(buf, pos, value):
    pack_into("<Q", buf, pos, value)


def fill(buf, pos, n, value):
    need(pos <= len(buf) and n <= len(buf)-pos, "fill bounds")
    buf[pos:pos+n] = bytes([value])*n


def variable(name):
    return "v"+str(number(name))


def render(unit):
    table = {f["name"]:"fn"+str(i) for i, f in enumerate(unit.doc["functions"])}
    rows = []
    for f in unit.doc["functions"]:
        blocks = {b["id"]:b for b in f["blocks"]}

        def params(block):
            return [variable(v["name"]) for v in block["params"]]

        def edge(branch, indent):
            label = branch["target"]
            names = params(blocks[label])
            args = list(map(variable, branch["args"]))
            need(len(names) == len(args), "branch argument count")
            if names:
                rows.append(indent+",".join(names)+" = "+",".join(args))
            rows.extend((indent+"pc = "+str(int(label[1:])), indent+"continue"))

        body = ",".join(params(blocks["b0"]))
        rows.append("def "+table[f["name"]]+"("+body+"):")
        rows.extend(("    global budget", "    pc = 0", "    while True:"))
        for label, block in blocks.items():
            rows.append("        if pc == "+str(int(label[1:]))+":")
            prefix = "            "
            rows.append(prefix+"budget -= "+str(1+len(block["ops"])))
            rows.append(prefix+"if budget < 0: exhausted()")
            for op in block["ops"]:
                key = op["op"]
                args = list(map(variable, op["args"]))
                out = op["out"]
                attrs = op["attrs"]
                if key in BINARY:
                    expr = args[0]+" "+BINARY[key]+" "+args[1]
                elif key == "const":
                    expr = str(int(attrs["value"]))
                elif key == "call":
                    expr = table[attrs["function"]]+"("+",".join(args)+")"
                elif key == "select":
                    expr = args[1]+" if "+args[0]+" else "+args[2]
                elif key == "int.cast":
                    expr = args[0]
                elif key == "buffer.len":
                    expr = "len("+args[0]+")"
                elif key == "buffer.load":
                    expr = args[0]+"["+args[1]+"]"
                elif key in ("int.shl.checked", "int.shr.checked"):
                    op_name = "left" if key == "int.shl.checked" else "right"
                    expr = op_name+"("+",".join(args+[str(WIDTH[out[0]["type"]])])+")"
                else:
                    op_name = {"buffer.store":"store", "buffer.load.u64.le":"word",
                               "buffer.store.u64.le":"write", "buffer.fill_range":"fill"}[key]
                    expr = op_name+"("+",".join(args)+")"
                if out:
                    mask = (1 << WIDTH[out[0]["type"]])-1
                    expr = variable(out[0]["name"])+" = ("+expr+") & "+str(mask)
                rows.append(prefix+expr)
            term = block["term"]
            if term["op"] == "ret":
                rows.append(prefix+"return "+variable(term["values"][0]))
            elif term["op"] == "jump":
                edge(term, prefix)
            else:
                need(term["op"] == "branch", "terminator")
                rows.append(prefix+"if "+variable(term["cond"])+":")
                edge(term["then"], prefix+"    ")
                edge(term["else"], prefix)
        rows.append("        exhausted()")
    return "\n".join(rows)+"\n"


def exhausted():
    raise ValueError("out of bounds or HIA instruction budget")


def evaluate(unit, payload):
    source = render(unit)
    budget = 500000000
    scope = dict(__builtins__={}, budget=budget, exhausted=exhausted, len=len, word=word,
                 store=store, write=write, fill=fill, left=left, right=right)
    exec(compile(source, "<checked HIA basic blocks>", "exec", dont_inherit=True), scope)
    out = bytearray(b"\xa5"*(1 << 20))
    work = bytearray(1 << 20)
    result = scope["fn0"](payload, out, work)
    need(0 < result <= len(out), "HIA cold assembly result "+str(result))
    return bytes(out[:result]), budget-scope["budget"]
