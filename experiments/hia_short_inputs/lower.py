"""A private, graph-pinned short path before the existing store16 ABI wrapper."""
from hashlib import sha256
from hepta import hia_program_native as native
from hepta.hia_leaf_facts import analyze, need
from hepta.hia_leaf_registers import validate
from hepta.hia_leaf_stream import _identity
from hepta.hia_program import verify_program
from experiments.hia_leaf_store16.store16 import WordFlow

CORE = "fb52d2d9763e7ae54d515912e7eba3ab2260d469c14b2f400e087998443999b3"
EXPORTS = (("histogram", 1048576), ("json_marks", 1048576))


def entry(emitter, leaf):
    c = emitter.c
    (scalar, single), = leaf.tables
    (keys, ids), (rows, pairs) = leaf.extra
    need((len(single), len(ids), len(pairs)) == (2048, 65536, 2592), "transition layout")
    need(max(single[1::2]) <= 2 and max(ids) < 81 and max(pairs[2::8]) <= 2
         and all(not any(pairs[i+3:i+8]) for i in range(0, len(pairs), 8)), "row closure")
    slow, safe, even, done = (emitter.label(n) for n in ("standard", "safe", "even", "done"))
    take = [done] + [emitter.label("pairs") for _ in range(7)]
    c.align(32)
    begin = c.offset
    # SysV RDI, RSI, RDX, RCX, R8. Until the last test the arguments stay
    # untouched. Even dirty high bits on the u32 seed go to the full wrapper.
    c.alu_imm("cmp", "rsi", 15)
    c.jcc("a", slow)
    c.cmp("rsi", "rcx")
    c.jcc("ne", slow)
    c.alu_imm("cmp", "r8", 2)
    c.jcc("a", slow)
    for base, end in (("rdi", "r9"), ("rdx", "r10")):
        c.test(base, base)
        c.jcc("e", slow)
        c.mov_rr(end, base)
        c.add(end, "rsi")
        c.jcc("b", slow)
    c.cmp("r9", "rdx")
    c.jcc("be", safe)
    c.cmp("r10", "rdi")
    c.jcc("a", slow)
    c.label(safe)
    # For odd sizes consume the leading byte using the existing scalar table.
    c.emit(bytes.fromhex("40 f6 c6 01"))            # test sil,1
    c.jcc("e", even)
    c._branch(b"\x4c\x8d\x1d", scalar)               # lea r11,[rip+scalar]
    c.emit(bytes.fromhex("0f b6 07 49 8d 04 c3"))    # eax=*p; rax=r11+8*rax
    c.emit(bytes.fromhex("46 0f b7 04 40"))          # r8d=word [rax+2*r8]
    c.emit(bytes.fromhex("44 88 02 41 c1 e8 08"))    # *q=r8b; r8d>>=8
    c.label(even)
    c._branch(b"\x48\x8d\x0d", keys)               # rcx=class map
    c._branch(b"\x4c\x8d\x1d", rows)               # r11=packed states

    # A direct branch tree enters a shared suffix. End pointers never move.
    def dispatch(left, right):
        if right == left + 2:
            c.alu_imm("cmp", "rsi", (left + 1) * 2)
            c.jcc("b", take[left])
            if right != 8:
                c.jmp(take[left + 1])
            return
        upper = emitter.label("upper")
        mid = (left + right) // 2
        c.alu_imm("cmp", "rsi", 2 * mid)
        c.jcc("ae", upper)
        dispatch(left, mid)
        c.label(upper)
        dispatch(mid, right)

    dispatch(0, 8)
    for i in range(7, 0, -1):
        c.label(take[i])
        d = bytes([256 - 2*i])
        c.emit(bytes.fromhex("41 0f b7 41") + d)    # eax=word [r9-2*i]
        c.emit(bytes.fromhex("0f b6 04 01"))        # eax=byte [rcx+rax]
        c.emit(bytes.fromhex("c1 e0 05 4c 01 d8"))  # eax<<=5; rax+=r11
        c.emit(bytes.fromhex("46 8b 04 c0"))        # r8d=dword [rax+8*r8]
        c.emit(bytes.fromhex("66 45 89 42") + d)    # word [r10-2*i]=r8w
        c.emit(bytes.fromhex("41 c1 e8 10"))        # r8d>>=16
    c.label(done)
    c.mov_rr("rax", "r8")
    c.ret()
    c.label(slow)
    size = c.offset - begin
    emitter.wrapper(leaf.fn)
    symbol = emitter.symbols[-1]
    need(symbol["name"] == "json_marks" and symbol["offset"] == begin + size, "wrapper extent")
    symbol.update(offset=begin, size=symbol["size"] + size)
    return begin, size


def emit(program):
    owner = _identity()
    checked = verify_program(program)
    need(checked.sha256 == CORE and checked.canonical_bytes == program.canonical_bytes
         and checked.structured_bytes is None, "only the frozen two-function workload")
    ordinary = native.emit_program_machine(checked, foreign_buffer_exports=EXPORTS)
    doc = checked.as_dict()
    emitter = native._Emitter(doc, checked.scalar_entrypoints, foreign_buffer_exports=EXPORTS)
    need(type(emitter) is native._Emitter and type(emitter.c) is native.Code, "unselected emitter")
    emitter.c = native.Code(move_immediate="mov32_if_exact", alu_immediate="imm8_if_exact")
    leaves = []
    for n, fn in enumerate(doc["functions"]):
        validate(fn)
        leaf = WordFlow(emitter, fn, n)
        _, actions = analyze(fn)
        leaf.omit = {id(b["ops"][i]): reason for b in fn["blocks"]
                     for i, reason in actions[b["id"]].items()}
        leaf.render()
        leaves.append(leaf)
    emitter.wrapper(leaves[0].fn)
    start, width = entry(emitter, leaves[1])
    tables = {leaf.fn["name"]: leaf.emit_tables() for leaf in leaves}
    text, relocations = emitter.c.finalize()
    need(len(text) <= native.MAX_TEXT_BYTES and tuple(sorted(emitter.exports)) == ordinary.exports,
         "budget or exports")
    obj = native.write_elf_object(text, emitter.symbols, relocations, text_alignment=32)
    need(len(obj) <= native.MAX_ARTIFACT_BYTES and
         native._inspect_object(obj, ordinary.exports)["undefined"] == ["abort"], "ELF imports")
    need(owner == _identity(), "backend changed")
    return obj, dict(core=CORE, ordinary=ordinary.sha256, backend=owner, tables=tables,
                     entry=start, guard_and_fast_path_bytes=width, text_bytes=len(text),
                     entry_sha256=sha256(text[start:start+width]).hexdigest())
