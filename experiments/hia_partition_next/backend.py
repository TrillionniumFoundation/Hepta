"""Author an opt-in HIA compiler from the verified, unchanged M3 authoring profile."""
import argparse
import ast
from hashlib import sha256
from pathlib import Path
import sys


INPUT = "30381e13a4a993d78d118169f4d5b91e6a6ac1dee4dc3adacc1d59b43a69da35"
AUTHOR = "46ec42b4a400628d05f3058c2826a3cfa77f5a20ab66f74025584a1b07f1c5ce"
HEADER = b"hia-asm.v1 hepta.hia.program.v9 selfhost\n"


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def once(text, old, new):
    require(text.count(old) == 1, "author context drift " + old[:60])
    return text.replace(old, new)


def direct_edges(text):
    # define() admits each SSA ID once per function. variable() accepts
    # operands only in the current block. Thus distinctly numbered source
    # and target blocks have disjoint slot sets. A self edge may be a
    # permutation, so retain its original two-phase parallel copies.
    start = text.index("def edge(")
    end = text.index("def instruction(", start)
    edge = text[start:end]
    edge = once(edge, """            copy_argument(o, w, v, i, t)
            i = i + 1
        i = 0
        while i < n:""", """            if bid == state_get32(w, 88):
                copy_argument(o, w, v, i, t)
            else:
                target = get(w, bb + 32 + i * 16)
                load_var(o, w, 0, v, 0)
                store_var(o, w, target, 0)
                if t >= 6 and t <= 9:
                    load_var(o, w, 0, v, 1)
                    store_var(o, w, target, 1)
            i = i + 1
        i = choose(bid == state_get32(w, 88),0,n)
        while i < n:""")
    return text[:start] + edge + text[end:]


def forward_register(text):
    # The existing emitter records the exact RAX slot, word and output
    # position after storing a value. MOV r64,RAX preserves flags. No
    # instruction, call or control-flow join may intervene.
    return once(text, """    if reg == 0 and v < 2048 and word < 2:
        if get(w, 1040560) == v * 2 + word + 1 and get(w, 1040568) == state_get32(w, 56):
            # The preceding MOV to this SSA slot left RAX unchanged. Exact
            # emission-position equality excludes intervening clobbers.
            return 0""", """    if reg < 8 and v < 2048 and word < 2:
        if get(w, 1040560) == v * 2 + word + 1 and get(w, 1040568) == state_get32(w, 56):
            if reg != 0:
                emit_bytes(o, w, 0xc08948 + reg * 65536, 3)
            return 0""")


def fold_address(text):
    # Keep both guards in the original order. The effective address for
    # the single load/store is [RAX + RCX]. The value for a store remains
    # in RDX. Endian conversion stays after loads and before stores.
    begin = text.index("def word_memory(")
    head, body = text[:begin], text[begin:]
    body = once(body, """    # The base+offset calculation occurs only after both guards.
    emit_bytes(o, w, 0xc80148, 3)
""", "")
    for before, after in (("0x008b48", "0x08048b48"), ("0x00b60f", "0x0804b60f"),
                          ("0x108948", "0x08148948"), ("0x1088", "0x081488")):
        body = once(body, "emit_bytes(o, w, " + before + ", " + str(len(before[2:]) // 2) + ")",
                    "emit_bytes(o, w, " + after + ", " + str(len(after[2:]) // 2) + ")")
    return head + body


def compact_encoding(text):
    # B8+r imm32 zero-extends in long mode. Keep MOV r64,imm64 for
    # every other literal. Both encodings preserve flags.
    text = once(text, """            emit_bytes(o, w, 0xb848 + reg * 256, 2)
            emit8(o, w, get(w, 1022128 + v * 8))""", """            if get(w, 1022128 + v * 8) <= 4294967295:
                emit(o, w, 184 + reg)
                emit4(o, w, get(w, 1022128 + v * 8))
                return 0
            emit_bytes(o, w, 0xb848 + reg * 256, 2)
            emit8(o, w, get(w, 1022128 + v * 8))""")
    # Unsigned wraparound maps [-128,127] to [0,255].
    return once(text, """    emit(o, w, 128 + reg * 8 + base)
    emit4(o, w, disp)""", """    if disp + 128 <= 255:
        emit(o, w, 64 + reg * 8 + base)
        emit(o, w, disp & 255)
        return 0
    emit(o, w, 128 + reg * 8 + base)
    emit4(o, w, disp)""")


def emit(author, text):
    nodes = ast.parse(text).body
    names = {node.name: "f" + str(i) for i, node in enumerate(nodes)}
    sigs = {node.name: ([a.annotation.id for a in node.args.args], node.returns.id) for node in nodes}
    total = author.total_scalar_functions(nodes)
    functions = []
    for node in nodes:
        b = author.Builder(node, names, sigs, total)
        b.statements(node.body)
        functions.append({"name": names[node.name], "params": [b.param(arg) for arg in b.params],
                          "returns": [b.returns], "effects": ["read", "write", "trap"],
                          "entry": "b0", "blocks": b.blocks})
    core = {"schema": author.AUTHORING_SCHEMA, "module": "selfhost", "functions": functions}
    result = author.fold_authoring_constants(author.compact_authoring_cfg(core))
    return author.render_assembly(result).encode()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--mode", choices=("stock", "edge", "memory", "full", "compact"), default="full")
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    baseline = (root / "examples/hia_bootstrap/selfhost.hepta").read_bytes()
    require(sha256(baseline).hexdigest() == INPUT
            and sha256((root / "tools/generate_hia_selfhost.py").read_bytes()).hexdigest() == AUTHOR,
            "wrong selfhost author")
    sys.path.insert(0, str(root))
    from tools import generate_hia_selfhost as author
    text = author.source_program()
    require(emit(author, text) == baseline, "unmodified regeneration failed")
    if args.mode in ("edge", "full", "compact"):
        text = direct_edges(text)
    if args.mode in ("memory", "full", "compact"):
        text = fold_address(forward_register(text))
    if args.mode == "compact":
        text = compact_encoding(text)
    output = emit(author, text) if args.mode != "stock" else baseline
    require(output.startswith(HEADER) and len(output) < 1 << 20, "unexpected compiler profile")
    sys.stdout.buffer.write(HEADER[:-1] + b"_exec\n" + output[len(HEADER):])


if __name__ == "__main__":
    main()
