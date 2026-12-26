# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Static proof of the short selector only. No object loading.
The decoder and proof procedure follow hepta-runtime 9db1a70
scripts/prove_hia_selfhost_selector.py, with a separate artifact profile.
"""
import json
import struct
import sys
import subprocess
import time
from hashlib import sha256
from pathlib import Path

HERE = Path(__file__).resolve().parent
HEAD = "3f622aba742181d329ff87e59e1868bad097c658"
CORE = "f07b576ec75c7a264dc3fca029b2441c73412c456d8fafa9938335e088ef3d6c"
OBJECT = "8ce9545bf7fb6a6d997805f777b65e279eb33933f58ea86275ef9446c323261f"
TEXT = "90bf55ee18ee8cdf2b3184f381df2c421bcb83d43dd969a53b30ae307c877d15"
ENTRY = 693
OUTER = 160
INNER = 1056
LOW = -(8 + OUTER + 8 + 8 + INNER)


class Refusal(ValueError):
    pass


def require(ok, message):
    if not ok:
        raise Refusal(message)


def digest(data):
    return sha256(data).hexdigest()


def extract(obj):
    from hepta.hia_safe_core_elf import _ELF
    require(type(obj) is bytes and len(obj) == 1448 and digest(obj) == OBJECT, "wrong selector object")
    elf = _ELF(obj, 1)
    section = elf.section(".text", 1)
    symbols = [s for s in elf.symbols(".symtab") if s["name"] == "choose"]
    require(symbols == [dict(name="choose", info=18, other=0, shndx=section["index"],
                             value=ENTRY, size=792-ENTRY)] and not elf.section(".rela.text", 4)["data"],
            "wrong symbol, extent or relocation")
    code = section["data"]
    require(len(code) == 792 and digest(code) == TEXT, "wrong text")
    return code


def execute(code, z, words):
    """Decode from the SysV entry, then the private body. Interpret exactly one call.

    Stack addresses are signed byte offsets from entry RSP. Only qword accesses
    through checked frame offsets are admitted. RBP and saved returns are opaque
    and inaccessible as data. Read/write counts include only explicit data
    accesses. PUSH/CALL/LEAVE/RET account for three more stores and four
    more loads, including the caller return at entry RSP. The stack probe
    is unconstrained and never assumed zero.
    """
    require(len(words) == 6 and all(z.is_bv(w) and w.size() == 64 for w in words),
            "expected six machine words")
    ctx = words[0].ctx
    bv = lambda value: z.BitVecVal(value, 64, ctx=ctx)
    pc = ENTRY
    slots, visited, counters = {}, set(), {"reads": 0, "writes": 0, "instructions": 0}
    top = -8                  # push rbp and mov rbp,rsp
    outer = top - OUTER
    inner = outer - 16        # call and push rbp
    require((8 + outer) % 16 == 0 and inner - INNER == LOW and (8 + LOW) % 16 == 0,
            "misaligned stack or frame mismatch")

    def read(n):
        nonlocal pc
        require(pc >= 0 and pc+n <= len(code) and n > 0, "truncated instruction")
        span = range(pc, pc+n)
        require(visited.isdisjoint(span), "overlapping instructions")
        visited.update(span)
        pc += n
        return code[pc-n:pc]

    def exact(insn):
        raw = bytes.fromhex(insn)
        require(read(len(raw)) == raw, "instruction outside selector model")
        counters["instructions"] += 1

    def displacement():
        return struct.unpack("<i", read(4))[0]

    def address(base, disp):
        at = base + disp
        low, high = (LOW, inner) if base == inner else (outer, top)
        require(at % 8 == 0 and low <= at <= high-8,
                "unaligned or out-of-frame access")
        return at

    def store(at, value):
        slots[at] = value
        counters["writes"] += 1

    def load(at):
        counters["reads"] += 1
        require(at in slots, "uninitialized data slot")
        return slots[at]

    def prologue(frame):
        exact("55")
        exact("48 89 e5")
        exact("48 81 ec")
        require(displacement() == frame, "wrong frame allocation")

    prologue(OUTER)
    # Each exact MOV reads one SysV argument into RAX. The second MOV spills it.
    for index, move in enumerate(("4889f8", "4889f0", "4889d0", "4889c8", "4c89c0", "4c89c8")):
        exact(move)
        exact("48 89 85")
        store(address(top, displacement()), words[index])
    exact("48 8d bd")
    args = address(top, displacement())
    exact("48 8d b5")
    result = address(top, displacement())
    require(args == outer and result == top-64, "wrong input or output pointer")
    exact("e8")
    delta = displacement()
    resume = pc
    require(resume + delta == 0, "wrong private call target")
    pc = 0
    prologue(INNER)
    exact("48 8b 04 24")
    rax = z.BitVec("probe_qword", 64, ctx=ctx)
    counters["reads"] += 1
    exact("48 89 b5")
    pointer = address(inner, displacement())
    require(pointer == inner-8, "wrong saved pointer")
    store(pointer, result)  # tagged stack offset, never a scalar
    rcx = rdx = None
    while pc < ENTRY:
        op = code[pc:pc+3]
        if op == bytes.fromhex("488b95") and code[pc+7:pc+10] == bytes.fromhex("488982"):
            break
        if op[:2] in (b"\x48\xb8", b"\x48\xb9"):
            exact(op[:2].hex())
            value = bv(int.from_bytes(read(8), "little"))
            if op[1] == 0xb8:
                rax = value
            else:
                rcx = value
            continue
        kind = op.hex()
        exact(kind)
        if kind in ("488b85", "488b87", "488b8d", "488b95", "488985"):
            at = address(args if kind == "488b87" else inner, displacement())
            require(at != pointer, "saved pointer used as a scalar")
            if kind == "488985":
                store(at, rax)
            elif kind == "488b8d":
                rcx = load(at)
            elif kind == "488b95":
                rdx = load(at)
            else:
                rax = load(at)
        elif kind == "4885d2":
            # TEST RDX,RDX followed immediately by CMOVNE RAX,RCX.
            require(rdx is not None and rcx is not None, "unmodeled register input")
            exact("48 0f 45 c1")
            rax = z.If(rdx != 0, rcx, rax)
        elif kind == "4883e0":
            require(read(1) == b"\x01", "wrong boolean mask")
            rax = rax & bv(1)
        else:
            require(rcx is not None, "unmodeled RCX")
            if kind == "4839c8":
                # CMP RAX,RCX. SETcc AL changes the low byte only. The exact
                # MOVZX EAX,AL zero-extends to 32 bits and clears the high 32.
                cc = code[pc:pc+3].hex()
                predicates = {"0f92c0": z.ULT, "0f93c0": z.UGE, "0f96c0": z.ULE, "0f97c0": z.UGT}
                require(cc in predicates, "unreviewed SETcc form")
                exact(cc)
                exact("0f b6 c0")
                rax = z.If(predicates[cc](rax, rcx), bv(1), bv(0))
            elif kind == "4801c8":
                rax = rax + rcx
            elif kind == "4829c8":
                rax = rax - rcx
            elif kind == "4821c8":
                rax = rax & rcx
            else:
                raise Refusal("unknown instruction")
    exact("48 8b 95")
    require(address(inner, displacement()) == pointer and load(pointer) == result, "output pointer lost")
    exact("48 89 82")
    store(address(result, displacement()), rax)
    exact("c9")
    exact("c3")
    require(pc == ENTRY, "private body has a gap or overlaps the wrapper")
    pc = resume
    exact("48 8b 85")
    returned = load(address(top, displacement()))
    exact("c9")
    exact("c3")
    require(pc == len(code) == len(visited), "uncovered code bytes")
    return returned, {**counters, "covered_bytes": len(visited), "stack_below_entry": -LOW,
                      "direct_calls": 1, "returns": 2}


def prove(program, code):
    import z3 as z
    from hepta.hia_safe_core import _Theory, _profile, _solver_identity
    from experiments.hia_plan_selection.verify import check_policy

    require(program.sha256 == CORE, "wrong Core")
    solver = _solver_identity(z)
    policy = check_policy(program)
    fn, blocks = _profile(program)
    require(fn["name"] == "choose" and fn["effects"] == [] and fn["returns"] == ["u64"]
            and [arg["type"] for arg in fn["params"]] == ["u64"]*6, "wrong Core ABI")
    theory = _Theory(z, 15000)
    theory.arguments(fn)
    covered, abort, expected, _ = theory.merge(theory.reference(fn, blocks, None))
    actual, bounds = execute(code, z, theory.words)
    query = z.SolverFor("QF_BV", ctx=theory.ctx)
    query.add(z.Or(z.Not(covered), abort, expected != actual))
    smt = (query.sexpr() + "\n(check-sat)\n").encode()
    theory.check_time()
    query.set(timeout=max(1, int((theory.deadline-time.monotonic())*1000)))
    answer = query.check()
    theory.check_time()
    require(answer != z.unknown, "incomplete proof")
    require(answer == z.unsat, "machine and Core disagree")
    return dict(machine_disagreement="unsat", machine_query_sha256=digest(smt), solver=solver,
                policy=policy, structure=bounds, input_words=6, bits_per_word=64)


def main(root):
    require(sys.flags.isolated and sys.dont_write_bytecode and __debug__, "use -I -B")
    def clean():
        def git(*args):
            return subprocess.check_output(["git", "--no-replace-objects", "-C", root, *args],
                                           text=True).strip()
        require(git("rev-parse", "HEAD")==HEAD and not git("status", "--porcelain"), "wrong source")
    clean()
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program
    p = assemble_program((HERE / "choose_short.hepta").read_bytes())
    obj = bytes.fromhex(json.loads((HERE / "object.json").read_bytes())["object_hex"])
    code = extract(obj)
    result = prove(p, code)
    for changed in (obj[:-1], obj[:81] + bytes([obj[81]^1]) + obj[82:]):
        try:
            extract(changed)
        except Refusal:
            continue
        raise Refusal("accepted an unpinned object")
    clean()
    return dict(status="PASS", object=OBJECT, text=TEXT, core=CORE, entry=ENTRY,
                machine_model=digest(Path(__file__).read_bytes()), ir_checkout=HEAD,
                negative_object_controls=2, whole_compiler_proved=False,
                loaded_image_proved=False, **result)


if __name__ == "__main__":
    print(json.dumps(main(Path(sys.argv[1]).resolve()), sort_keys=True, indent=2))
