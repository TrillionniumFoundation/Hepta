"""Reference mnemonics from verified Core. No backend constants or assembly calls here."""
import snippets as seq


def assembly(fn, arm):
    blocks = fn["blocks"]
    index = {b["id"]: i for i, b in enumerate(blocks)}
    definitions = [v for b in blocks for v in
                   (b["params"] + [out for op in b["ops"] for out in op["out"]])]
    offsets = {v["name"]: 128+8*i for i, v in enumerate(definitions) if v["type"] not in ("readbuf", "mutbuf")}
    types = {v["name"]: v["type"] for v in definitions}
    names = ["x9", "x10", "x11"] if arm else ["rax", "rcx", "rdx"]
    result = "x0" if arm else "rax"
    inp = ["w4", "w5"] if arm else ["r8d", "r9d"]
    lines = [".text"] if arm else [".text", ".intel_syntax noprefix"]
    emit = lines.append

    def load(reg, off):
        emit(f"ldr {reg},[sp,#{off}]" if arm else f"{{disp32}} mov {reg},QWORD PTR [rsp+{off}]")

    def store(reg, off):
        emit(f"str {reg},[sp,#{off}]" if arm else f"{{disp32}} mov QWORD PTR [rsp+{off}],{reg}")

    def jump(label):
        emit(("b " if arm else "{disp32} jmp ")+label)

    def edge(e):
        target = index[e["target"]]
        for i, arg in enumerate(e["args"]):
            if arg in offsets:
                load(names[0], offsets[arg])
                store(names[0], 8*i)
        for i, param in enumerate(blocks[target]["params"]):
            if param["type"] not in ("readbuf", "mutbuf"):
                load(names[0], 8*i)
                store(names[0], offsets[param["name"]])
        jump(f".Lblock{target}")

    arithmetic = {
        "int.add.wrap": ("add", "add"), "int.sub.wrap": ("sub", "sub"),
        "int.mul.wrap": ("imul", "mul"), "bit.and": ("and", "and"), "bit.or": ("or", "orr"),
        "bit.xor": ("xor", "eor"), "bool.and": ("and", "and"), "bool.or": ("or", "orr"),
    }
    comparisons = {"eq": ("e", "eq"), "ne": ("ne", "ne"), "lt": ("b", "lo"),
                   "le": ("be", "ls"), "gt": ("a", "hi"), "ge": ("ae", "hs")}
    emit(seq.PREFIX[arm])
    for param, reg in zip(fn["params"][2:], inp):
        emit(f"mov w9,{reg}" if arm else f"mov eax,{reg}")
        store(names[0], offsets[param["name"]])
    if index[fn["entry"]]:
        jump(".Lblock"+str(index[fn["entry"]]))
    for i, b in enumerate(blocks):
        emit(f".Lblock{i}:")
        for ins in b["ops"]:
            op = ins["op"]
            args = ins["args"]
            if op.startswith("buffer."):
                mutable = types[args[0]] == "mutbuf"
                word = op.endswith(".u64.le")
                if op.startswith("buffer.store"):
                    load(names[0], offsets[args[1]])
                    load(names[2], offsets[args[2]])
                    emit(seq.bounds(arm, True, word))
                    emit(seq.write(arm, word))
                    continue
                if op in ("buffer.copy", "buffer.copy_range"):
                    if op == "buffer.copy":
                        emit("mov x9,xzr\nmov x10,xzr" if arm else "xor eax,eax\nxor ecx,ecx")
                        load(names[2], offsets[args[2]])
                    else:
                        for reg, v in zip(names, args[2:], strict=True):
                            load(reg, offsets[v])
                    emit(seq.range_guard(arm, True))
                    emit(seq.range_guard(arm, False))
                    emit(seq.BULK_COPY[arm])
                    continue
                if op in ("buffer.fill", "buffer.fill_range"):
                    if op == "buffer.fill":
                        emit("mov x9,xzr\nmov x11,x3" if arm else "xor eax,eax\nmov rdx,r11")
                        load(names[1], offsets[args[1]])
                    else:
                        for k, v in zip((0, 2, 1), args[1:], strict=True):
                            load(names[k], offsets[v])
                        emit(seq.range_guard(arm, True))
                    emit(seq.BULK_FILL[arm])
                    continue
                args = args[1:]
            for name, reg in zip(args, names):
                load(reg, offsets[name])
            if op == "const":
                value = ins["attrs"]["value"]
                if arm:
                    emit(f"movz x9,#{value & 65535}")
                    for shift in (16, 32, 48):
                        emit(f"movk x9,#{(value >> shift) & 65535},lsl #{shift}")
                else:
                    emit(f"movabs rax,{value}")
            elif op == "buffer.len":
                if arm:
                    emit("mov x9,x3" if mutable else "mov x9,x1")
                else:
                    emit("mov rax,r11" if mutable else "mov rax,rsi")
            elif op in ("buffer.load", "buffer.load.u64.le"):
                emit(seq.bounds(arm, mutable, word))
                emit(seq.read(arm, mutable, word))
            elif op == "int.add.checked":
                lines.extend(["adds x9,x9,x10", "b.cc 7f", "udf #0", "7:"] if arm else
                             ["add rax,rcx", "jnc 7f", "ud2", "7:"])
            elif op == "int.sub.checked":
                lines.extend(["subs x9,x9,x10", "b.hs 7f", "udf #0", "7:"] if arm else
                             ["sub rax,rcx", "jnc 7f", "ud2", "7:"])
            elif op == "int.shr.checked":
                lines.extend(["cmp x10,#64", "b.lo 7f", "udf #0", "7: lsrv x9,x9,x10"] if arm else
                             ["cmp rcx,64", "jb 7f", "ud2", "7: shr rax,cl"])
            elif op in arithmetic:
                emit(arithmetic[op][arm] + (" x9,x9,x10" if arm else " rax,rcx"))
            elif op == "bit.not":
                emit("mvn x9,x9" if arm else "not rax")
            elif op == "bool.not":
                emit("eor w9,w9,#1" if arm else "xor rax,1")
            elif op.startswith("compare."):
                cc = comparisons[op.split(".")[1]][arm]
                lines.extend(["cmp x9,x10", "cset w9,"+cc] if arm else
                             ["cmp rax,rcx", f"set{cc} al", "movzx eax,al"])
            elif op == "select":
                lines.extend(["cmp x9,#0", "csel x9,x10,x11,ne"] if arm else
                             ["test rax,rax", "cmovne rdx,rcx", "mov rax,rdx"])
            elif op != "int.cast" or ins["attrs"] != {"mode": "wrap"}:
                raise ValueError(op)
            out, = ins["out"]
            if out["type"] == "u8":
                emit("and w9,w9,#255" if arm else "movzx eax,al")
            if out["type"] == "u32":
                emit("mov w9,w9" if arm else "mov eax,eax")
            store(names[0], offsets[out["name"]])
        term = b["term"]
        if term["op"] == "ret":
            load(result, offsets[term["values"][0]])
            emit("add sp,sp,#1152" if arm else "add rsp,1152")
            emit("ret")
        elif term["op"] == "jump":
            edge(term)
        else:
            load(names[0], offsets[term["cond"]])
            if not arm:
                emit("test eax,eax")
            emit(("cbz w9," if arm else "{disp32} jz ") + f".Lelse{i}")
            edge(term["then"])
            emit(f".Lelse{i}:")
            edge(term["else"])
    return ("\n".join(lines)+"\n").encode()
