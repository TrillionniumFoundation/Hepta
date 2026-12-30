"""Generate reference mnemonics from verified Core, independently of HIA numeric encodings."""


def assembly(fn, arm):
    blocks = fn["blocks"]
    index = {b["id"]: i for i, b in enumerate(blocks)}
    definitions = [item["name"] for b in blocks for item in
                   (b["params"] + [op["out"][0] for op in b["ops"]])]
    offsets = {name: 64+4*i for i, name in enumerate(definitions)}
    names = ["w9", "w10", "w11"] if arm else ["eax", "ecx", "edx"]
    result = "w0" if arm else "eax"
    inp = [f"w{i}" for i in range(6)] if arm else ["edi", "esi", "edx", "ecx", "r8d", "r9d"]
    lines = [".text"] if arm else [".text", ".intel_syntax noprefix"]
    emit = lines.append

    def load(reg, off):
        emit(f"ldr {reg},[sp,#{off}]" if arm else f"{{disp32}} mov {reg},DWORD PTR [rsp+{off}]")

    def store(reg, off):
        emit(f"str {reg},[sp,#{off}]" if arm else f"{{disp32}} mov DWORD PTR [rsp+{off}],{reg}")

    def jump(label):
        emit(("b " if arm else "{disp32} jmp ")+label)

    def edge(e):
        target = index[e["target"]]
        for i, arg in enumerate(e["args"]):
            load(names[0], offsets[arg])
            store(names[0], 4*i)
        for i, param in enumerate(blocks[target]["params"]):
            load(names[0], 4*i)
            store(names[0], offsets[param["name"]])
        jump(f".Lblock{target}")

    arithmetic = {
        "int.add.wrap": ("add", "add"), "int.sub.wrap": ("sub", "sub"),
        "int.mul.wrap": ("imul", "mul"), "bit.and": ("and", "and"), "bit.or": ("or", "orr"),
        "bit.xor": ("xor", "eor"), "bool.and": ("and", "and"), "bool.or": ("or", "orr"),
    }
    comparisons = {"eq": ("e", "eq"), "ne": ("ne", "ne"), "lt": ("b", "lo"),
                   "le": ("be", "ls"), "gt": ("a", "hi"), "ge": ("ae", "hs")}
    emit("sub sp,sp,#576" if arm else "sub rsp,576")
    for param, reg in zip(fn["params"], inp):
        store(reg, offsets[param["name"]])
    if index[fn["entry"]]:
        jump(".Lblock"+str(index[fn["entry"]]))
    for i, b in enumerate(blocks):
        emit(f".Lblock{i}:")
        for ins in b["ops"]:
            for name, reg in zip(ins["args"], names):
                load(reg, offsets[name])
            op = ins["op"]
            if op == "const":
                value = ins["attrs"]["value"]
                if arm:
                    emit(f"movz w9,#{value & 65535}")
                    emit(f"movk w9,#{value >> 16},lsl #16")
                else:
                    emit(f"mov eax,{value}")
            elif op in arithmetic:
                emit(arithmetic[op][arm] + (" w9,w9,w10" if arm else " eax,ecx"))
            elif op == "bit.not":
                emit("mvn w9,w9" if arm else "not eax")
            elif op == "bool.not":
                emit("eor w9,w9,#1" if arm else "xor eax,1")
            elif op.startswith("compare."):
                cc = comparisons[op.split(".")[1]][arm]
                lines.extend(["cmp w9,w10", "cset w9,"+cc] if arm else
                             ["cmp eax,ecx", f"set{cc} al", "movzx eax,al"])
            elif op == "select":
                lines.extend(["cmp w9,#0", "csel w9,w10,w11,ne"] if arm else
                             ["test eax,eax", "cmovne edx,ecx", "mov eax,edx"])
            else:
                raise ValueError(op)
            store(names[0], offsets[ins["out"][0]["name"]])
        term = b["term"]
        if term["op"] == "ret":
            load(result, offsets[term["values"][0]])
            emit("add sp,sp,#576" if arm else "add rsp,576")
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
