"""Proof-gated scalar sidecar experiment. No loaders, executable mappings or raw opcode input."""

import hashlib
import re

ARGS = ("rdi", "rsi", "rdx", "rcx", "r8", "r9")
REGS = frozenset((*ARGS, "rax", "r10", "r11"))
CONDS = {"e", "ne", "a", "ae", "b", "be"}
OPS = {
    "const",
    "bit.and",
    "bit.or",
    "compare.eq",
    "compare.lt",
    "compare.le",
    "compare.gt",
    "compare.ge",
    "bool.and",
    "bool.or",
    "select",
}
TARGET = "target x86_64-unknown-linux-gnu sysv-amd64"
MAX_LINES = 128


class Reject(ValueError):
    pass


def need(condition, label):
    if not condition:
        raise Reject(label)


def sha(raw):
    return hashlib.sha256(raw).hexdigest()


def profile(program):
    data = program.as_dict()
    need(
        program.structured_bytes is None and len(data["functions"]) == 1,
        "one primitive function",
    )
    fn = data["functions"][0]
    need(fn["effects"] == [] and len(fn["blocks"]) == 1, "one effect-free block")
    block = fn["blocks"][0]
    need(
        fn["returns"] == ["u64"]
        and 1 <= len(fn["params"]) <= 6
        and all(v["type"] == "u64" for v in fn["params"]),
        "scalar u64 ABI",
    )
    need(
        block["id"] == fn["entry"]
        and block["params"] == fn["params"]
        and data["exports"] == [fn["name"]]
        and block["term"]["op"] == "ret",
        "scalar export",
    )
    need(
        len(block["ops"]) <= 128
        and all(
            op["op"] in OPS
            and len(op["out"]) == 1
            and op["out"][0]["type"] in ("u64", "bool")
            for op in block["ops"]
        ),
        "Core vocabulary",
    )
    return fn


def _assemble(program, plan):
    """Private candidate builder. Only qualify() returns proof-accepted output."""
    from hepta.hia_machine_x64 import Code
    from hepta.hia_machine_elf import write_elf_object

    fn = profile(program)
    need(
        type(plan) is bytes
        and 0 < len(plan) <= 8192
        and plan.endswith(b"\n")
        and re.fullmatch(rb"[\x20-\x7e\n]+", plan),
        "plan syntax",
    )
    lines = plan.decode("ascii").splitlines()
    head = ["hia-fast-leaf.v1", TARGET, "core " + program.sha256, "entry " + fn["name"]]
    head.extend(f"bind {a['name']} {reg}" for a, reg in zip(fn["params"], ARGS))
    n = len(head)
    need(lines[:n] == head and n + 2 <= len(lines) <= n + 1 + MAX_LINES, "binding")
    need(lines[n] in ("align 16", "align 32", "align 64"), "alignment")
    align = int(lines[n][6:])
    constants = {
        o["out"][0]["name"]: o["attrs"]["value"]
        for o in fn["blocks"][0]["ops"]
        if o["op"] == "const"
    }
    need(lines[-1] == "ret", "terminal ret")
    code = Code(move_immediate="mov32_if_exact", alu_immediate="imm8_if_exact")
    trace = []
    for i, line in enumerate(lines[n + 1 : -1], n + 2):
        fields = line.split(" ")
        need(all(fields) and len(fields) in (2, 3), "operand count")
        op, dst = fields[:2]
        need(dst in REGS, "destination")
        begin = code.offset
        if op.startswith("set."):
            need(op[4:] in CONDS and len(fields) == 2, "set form")
            code.setcc(op[4:], dst)
        else:
            need(len(fields) == 3, "binary form")
            src = fields[2]
            if src.startswith("@"):
                need(src[1:] in constants, "Core constant")
                src = constants[src[1:]]
            elif re.fullmatch(r"-?(?:0|[1-9][0-9]{0,9})", src):
                src = int(src)
                need(-(2**31) <= src < 2**31, "literal limit")
            else:
                need(src in REGS, "source")
            if op == "mov":
                if type(src) is int:
                    code.mov_imm(dst, src)
                else:
                    code.mov_rr(dst, src)
            elif op.startswith("cmov."):
                need(op[5:] in CONDS and src in REGS, "cmov form")
                code.cmov(op[5:], dst, src)
            elif op in {"shl", "shr"}:
                need(type(src) is int and 0 < src < 64, "constant shift")
                code.shift_imm(op, dst, src)
            elif op in ("and", "or", "cmp", "add", "sub", "xor"):
                if type(src) is int:
                    need(-(2**31) <= src < 2**31, "ALU immediate")
                    code.alu_imm(op, dst, src)
                else:
                    getattr(code, {"and": "and_", "or": "or_"}.get(op, op))(dst, src)
            else:
                raise Reject("unknown instruction")
        trace.append([i, begin, code.offset])
    trace.append([len(lines), code.offset, code.offset + 1])
    code.ret()
    text, rel = code.finalize()
    need(not rel and len(text) <= 1536, "leaf size or relocation")
    obj = write_elf_object(
        text,
        [{"name": fn["name"], "global": True, "offset": 0, "size": len(text)}],
        [],
        text_alignment=align,
    )
    return obj, text, align, trace


def qualify(source, plan):
    """Build and validate a checked HIA source plus an explicit plan. No code execution."""
    from tools.hia_plan_text import identity
    from hepta.hia_program import verify_program
    from checked import prove, object_code

    need(type(source) is bytes and 0 < len(source) <= 65536, "source limit")
    program, _ = identity(source)
    program = verify_program(program.canonical_bytes)
    fn = profile(program)
    obj, text, align, lines = _assemble(program, plan)
    need(_assemble(program, plan) == (obj, text, align, lines), "nondeterminism")
    need(object_code(obj, fn["name"], align) == text, "object identity")
    report = prove(fn, text)
    return obj, {
        "source_sha256": sha(source),
        "core_sha256": program.sha256,
        "plan_sha256": sha(plan),
        "object_sha256": sha(obj),
        "text_sha256": sha(text),
        "alignment": align,
        "text_bytes": len(text),
        "line_start_end": lines,
        **report,
    }
