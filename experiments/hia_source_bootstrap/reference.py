"""Independent cold-start witness for one exact HIA source bundle, not a public compiler."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import sys

BUNDLE = "7047904c6a9949b602e5376f0bc515f2175e8161ee7ac2d48017ec2499f2c3ca"
ROLES = {2: "normalize", 3: "emit", 12: "pack", 13: "link_image"}
TYPES = {"u8": "uint8_t", "u32": "uint32_t", "u64": "uint64_t", "usize": "uint64_t",
         "bool": "_Bool", "readbuf": "Span", "mutbuf": "Span"}
BINARY = {"int.add.wrap": "+", "int.sub.wrap": "-", "int.mul.wrap": "*",
          "compare.eq": "==", "compare.lt": "<", "compare.le": "<=",
          "compare.ne": "!=", "compare.gt": ">", "compare.ge": ">=",
          "bool.or": "||", "bool.and": "&&", "bit.and": "&", "bit.or": "|", "bit.xor": "^"}
HELPERS = {"buffer.load": "byte_at", "buffer.load.u64.le": "word_at",
           "buffer.store": "put_byte", "buffer.store.u64.le": "put_word",
           "buffer.fill_range": "fill", "int.shl.checked": "shl64", "int.shr.checked": "shr64",
           "int.div.checked": "div64", "int.rem.checked": "rem64"}


def require(ok, detail):
    if not ok:
        raise ValueError(detail)


def match(pattern, text):
    result = re.fullmatch(pattern, text, re.ASCII)
    require(result, text[:140])
    return result.groups()


def sources(bundle):
    require(sha256(bundle).hexdigest() == BUNDLE and bundle[:8] == b"HIABLD02", "bundle")
    pos = 8
    for i in range(1, 17):
        size = int.from_bytes(bundle[pos:pos+8], "little")
        pos += 8
        require(0 < size <= 1048576 and size + pos <= len(bundle), "frame")
        if i in ROLES:
            yield ROLES[i], bundle[pos:pos+size].decode("ascii")
        pos += size
    require(pos == len(bundle), "trailing bytes")


def variables(text):
    return [match(r"(v[0-9]+):([a-z0-9]+)", s) for s in text.split(",")] if text else []


def values(text):
    names = text.split(",") if text else []
    require(all(re.fullmatch("v[0-9]+", v) for v in names), "argument")
    return names


def function(head):
    name, args, out, entry = match(
        r"fn (f[0-9]+)\((.*?)\) -> \((u32|u64)\) effects\([a-z,]*\) entry\((b[0-9]+)\)", head)
    args = variables(args)
    return name, args, out, entry


def signature(head):
    name, args, out, _ = function(head)
    args = ", ".join(TYPES[t] + " arg_" + v for v, t in args) or "void"
    return f"static {TYPES[out]} {name}({args})"


def expression(op, args, options, types):
    actual = ", ".join(args)
    if op == "const":
        n = options["value"]
        require(type(n) is int and 0 <= n < 2**64, "literal")
        return f"UINT64_C({n})"
    if op == "int.cast":
        require(options == {"mode": "wrap"}, "cast")
        return args[0]
    if op == "call":
        callee, = match(r"(f[0-9]+)", options["function"])
        return f"{callee}({actual})"
    require(not options, op)
    if op == "select":
        cond, yes, no = args
        return f"{cond} ? {yes} : {no}"
    if op in BINARY:
        a, b = args
        return f"((uint64_t){a} {BINARY[op]} (uint64_t){b})"
    if op == "buffer.len":
        return args[0] + ".n"
    if op.startswith("int."):
        require(types[args[0]] == "u64", op)
    return f"{HELPERS[op]}({actual})"


def lower(lines, counts):
    _, formal, _, entry = function(lines[0])
    blocks = {}
    types = {}
    for line in lines:
        if line.startswith("block "):
            label, params = match(r"block (b[0-9]+)\((.*?)\)", line)
            blocks[label] = variables(params)
            for v, t in blocks[label]:
                require(v not in types, "parameter reused")
                types[v] = t
        elif " = " in line and not line.startswith("  _"):
            v, t = variables(line.split(" = ")[0].strip())[0]
            require(v not in types, "value reused")
            types[v] = t
    counts["functions"] += 1
    counts["blocks"] += len(blocks)
    counts["values"] += len(types)
    yield signature(lines[0]) + " {"
    for t, c_type in TYPES.items():
        members = [v for v, vt in types.items() if vt == t]
        if members:
            yield f"  {c_type} " + ", ".join(members) + ";"
    for (dest, t), (v, src) in zip(blocks[entry], formal, strict=True):
        require(t == src, "formal")
        yield f"  {dest} = arg_{v};"
    yield f"  goto {entry};"

    def edge(reference):
        label, actual = match(r"(b[0-9]+)\((.*?)\)", reference)
        transfers = list(zip(blocks[label], values(actual), strict=True))
        yield "  {"
        for i, ((_, t), v) in enumerate(transfers):
            require(t == types[v], ("edge", t, v))
            yield f"    {TYPES[t]} tmp{i} = {v};"
        for i, ((dest, _), _) in enumerate(transfers):
            yield f"    {dest} = tmp{i};"
        yield f"    goto {label};"
        yield "  }"

    for ins in lines[1:]:
        ins = ins.strip()
        if ins.startswith("block "):
            yield ins.split(" ")[1].split("(")[0] + ": ;"
        elif ins.startswith("ret("):
            v, = match(r"ret\((v[0-9]+)\)", ins)
            yield f"  return {v};"
            counts["ret"] += 1
        elif ins.startswith("jump "):
            yield from edge(ins[5:])
            counts["jump"] += 1
        elif ins.startswith("branch "):
            _, v, yes, no = ins.split()
            require(types[v] == "bool", "branch")
            yield f"  if ({v})"
            yield from edge(yes)
            yield from edge(no)
            counts["branch"] += 1
        else:
            dest, op, params, opts = match(
                r"(_|v[0-9]+:[a-z0-9]+) = ([.a-z0-9_]+)\((.*?)\)(?: (\{.*\}))?", ins)
            rhs = expression(op, values(params), json.loads(opts) if opts else {}, types)
            if dest == "_":
                yield f"  {rhs};"
            else:
                v, t = dest.split(":")
                yield f"  {v} = ({TYPES[t]})({rhs});"
            counts[op] += 1
    yield "}"


def convert(role, source, folder):
    lines = source.splitlines()
    require(lines[0].startswith("hia-asm.v1 ") and lines[-1] == "end", role)
    heads = [i for i, line in enumerate(lines) if line.startswith("fn ")]
    counts = Counter()
    with (folder / (role + ".c")).open("x") as f:
        print('#include "span.h"', file=f)
        for i in heads:
            print(signature(lines[i]) + ";", file=f)
        for i, end in zip(heads, heads[1:] + [len(lines)]):
            require(lines[end-1] == "end", "function boundary")
            for statement in lower(lines[i:end-1], counts):
                print(statement, file=f)
        print(f"uint32_t {role}(Span a, Span b, Span c) {{ return f0(a,b,c); }}", file=f)
    return dict(counts=counts, input_sha256=sha256(source.encode()).hexdigest(),
                c_sha256=sha256((folder / (role + ".c")).read_bytes()).hexdigest())


if __name__ == "__main__":
    records = {name: convert(name, text, Path(sys.argv[2]))
               for name, text in sources(Path(sys.argv[1]).read_bytes())}
    print(json.dumps(records, indent=2, sort_keys=True))
