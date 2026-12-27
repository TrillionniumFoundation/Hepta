# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""A fixed x86-64 SysV leaf, the compact HIA source and an exact 65-bit objective.

No HIA compiler, assembler, linker, runtime or plan emitter is imported. GNU
objdump decodes a non-executable data file. No supplied code is ever run.
"""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import NamedTemporaryFile

import z3 as z

ROOT = Path(__file__).resolve().parent
TEXT_PIN = "231670d1a3de7f0e3a3c7f7556adc58af90d30d830b95827cb84467b0cc99449"
OBJECT_PIN = "cf2ab652040b1468bf7df5470782a7eedbf1035cd789b1ddebdcb21cbd638a88"
SIZE = 86
POLICY_PIN = "365aa02edf042df0aa938bc95fd3d6f552c9cc7b3639169aa4cf706361713c61"
ARGS = ("direct", "planned", "leaf", "planned_charge", "leaf_charge", "min_gain")
ABI = ("rdi", "rsi", "rdx", "rcx", "r8", "r9")
GPR = (*ABI, "rax", "r10", "r11")
LOW = dict(zip(("edi", "esi", "edx", "ecx", "r8d", "r9d", "eax", "r10d", "r11d"),
               GPR, strict=True))
CMOV = ("cmovbe", "cmovae", "cmove", "cmovb", "cmova")
MAX = (1 << 64) - 1
WITNESS = (100, 90, 0, 0, 0, 10)


def must(ok, message):
    if not ok:
        raise ValueError(message)


def digest(data):
    return sha256(data).hexdigest()


def parse_record(raw):
    def unique(pairs):
        must(len(dict(pairs)) == len(pairs), "duplicate member")
        return dict(pairs)
    must(len(raw) <= 65536, "plan record too large")
    plan = json.loads(raw, object_pairs_hook=unique)
    must(type(plan) is dict and type(plan.get("text_hex")) is str and
         re.fullmatch(r"[a-f0-9]{%d}" % (2 * SIZE), plan["text_hex"]),
         "expected canonical lower-case text_hex")
    text = bytes.fromhex(plan["text_hex"])
    must(digest(text) == TEXT_PIN and plan.get("text_sha256", TEXT_PIN) == TEXT_PIN,
         "text identity")
    for key, value in dict(target="x86_64-linux-sysv", result="rax", source_sha256=POLICY_PIN,
                           text_bytes=SIZE, instructions=23, parameter_registers=list(ABI)).items():
        must(key not in plan or (type(plan[key]) is type(value) and plan[key] == value),
             "inconsistent plan metadata")
    obj = None
    if any(k in plan for k in ("object_hex","object_sha256","object_bytes")):
        must(type(plan.get("object_hex")) is str and
             re.fullmatch("[0-9a-f]{1488}", plan["object_hex"]) and
             plan.get("object_sha256") == OBJECT_PIN and plan.get("object_bytes") == 744,
             "object metadata")
        obj = bytes.fromhex(plan["object_hex"])
        must(digest(obj) == OBJECT_PIN, "object identity")
    return text, obj


def check_container(obj, text):
    must(len(obj) == 744 and digest(obj) == OBJECT_PIN, "object identity")
    must(obj[64:64+SIZE] == text, "object text differs")
    with NamedTemporaryFile("wb") as tmp:
        tmp.write(obj)
        tmp.flush()
        report = subprocess.check_output(["/usr/bin/readelf", "-WhSsr", tmp.name],
            env={"LC_ALL":"C", "PATH":"/usr/bin:/bin"}, text=True, timeout=10)
    must(re.search(r"Type:\s+REL ", report) and "Advanced Micro Devices X86-64" in report
         and re.search(r"\[\s*1\]\s+\.text\s+PROGBITS\s+0+\s+000040\s+000056\s+00\s+AX", report)
         and re.search(r"0000000000000000\s+86 FUNC\s+GLOBAL DEFAULT\s+1 choose\b", report)
         and "There are no relocations in this file." in report, "unexpected ELF layout")


def tool(*args):
    return subprocess.check_output(
        ["/usr/bin/objdump", *args], text=True,
        env={"LC_ALL":"C", "PATH":"/usr/bin:/bin"}, timeout=10)


def decode(text):
    must(len(text) == SIZE and digest(text) == TEXT_PIN, "text identity")
    with NamedTemporaryFile("wb") as tmp:
        tmp.write(text)
        tmp.flush()
        dump = tool("-D", "-z", "-w", "-b", "binary", "-m", "i386:x86-64", "-M", "intel", tmp.name)
    pos, result = 0, []
    for line in dump.splitlines():
        if not re.match(r"^\s*[0-9a-f]+:\t", line):
            continue
        offset, raw, asm = line.strip().split("\t")
        block = bytes.fromhex(raw)
        must(block and int(offset[:-1], 16) == pos and text[pos:pos+len(block)] == block,
             "objdump coverage")
        parts = asm.split(None, 1)
        op = parts[0]
        operands = tuple(s.strip() for s in parts[1].split(",")) if len(parts) == 2 else ()
        # Reject hidden prefixes and any memory ModRM form in the three register families.
        if op == "ret":
            must(block == b"\xc3", "noncanonical return")
        elif op in CMOV or op in ("cmp", "add", "sub") or (
                op == "mov" and len(operands) == 2 and operands[1] in GPR):
            must(len(block) == (4 if op in CMOV else 3) and 0x48 <= block[0] <= 0x4f and
                 block[-1] & 0xc0 == 0xc0, "expected REX.W register-only form")
        else:
            must(op in ("mov", "movabs") and len(operands) == 2 and
                 ((operands[0] in LOW and operands[1] in ("0x0","0x1","0x2")) or
                  (operands[0] in GPR and operands[1] == "0xffffffffffffffff")),
                 "unexpected constant form or opcode")
        result.append((pos, op, operands))
        pos += len(block)
    must(pos == SIZE and len(result) == 23, "objdump coverage")
    return result


def machine(decoded, words):
    """Abstract GPR state. Only CF/ZF are observable in the accepted fragment."""
    state = dict(zip(ABI, words, strict=True))
    written = set()
    flags = None
    must(decoded and decoded[-1] == (SIZE-1, "ret", ()), "final ret required")
    for _, op, args in decoded[:-1]:
        must(len(args) == 2, "unexpected operands or early return")
        dst, src = args
        if op == "mov" and dst in LOW:
            must(src in ("0x0", "0x1", "0x2"), "unsupported 32-bit source")
            dst = LOW[dst]
            value = z.ZeroExt(32, z.BitVecVal(int(src, 16), 32))
        else:
            must(dst in GPR, "nonvolatile or non-register destination")
            if op in ("mov", "movabs") and src == "0xffffffffffffffff":
                value = z.BitVecVal(MAX, 64)
            else:
                must(src in GPR and src in state, "unknown or uninitialized source")
                value = state[src]
                if op != "mov":
                    must(dst in state, "uninitialized destination read")
                    left, right = state[dst], value
                    if op in ("add", "sub", "cmp"):
                        x, y = z.ZeroExt(1, left), z.ZeroExt(1, right)
                        wide = x+y if op == "add" else x-y
                        value = z.Extract(63, 0, wide)
                        flags = (z.Extract(64, 64, wide) == 1, value == 0)
                        if op == "cmp":
                            continue
                    elif op in CMOV:
                        must(flags is not None, "initial flags are not an input")
                        cf, zf = flags
                        test = {"cmovbe":z.Or(cf, zf), "cmovae":z.Not(cf), "cmove":zf,
                                "cmovb":cf, "cmova":z.Not(z.Or(cf, zf))}[op]
                        # CMOVcc leaves both flags intact, including for successive CMOVs.
                        value = z.If(test, right, left)
                    else:
                        raise ValueError("unsupported operation")
        state[dst] = value
        written.add(dst)
    must("rax" in written, "undefined return register")
    return state["rax"], sorted(written)


def source_value(source, words):
    """Independent straight-line evaluator for only this pinned v2/Core-v8 fragment."""
    must(digest(source) == POLICY_PIN, "source identity")
    lines = [s.strip() for s in source.decode("ascii").splitlines()]
    signature = "fn choose(" + ",".join(k + ":u64" for k in ARGS)
    must(lines[:3] == ["hia-asm.v2 hepta.hia.program.v8 measured_plan_selection",
                       signature + ") -> (u64) effects() entry(entry)", "block entry(*)"]
         and lines[-2:] == ["ret(action)", "end"], "source skeleton")
    env = dict(zip(ARGS, words, strict=True))
    ops = {"compare.lt":z.ULT, "compare.le":z.ULE, "compare.gt":z.UGT,
           "int.add.wrap":lambda x,y:x+y, "int.sub.wrap":lambda x,y:x-y,
           "bool.and":z.And, "select":z.If}
    for line in lines[3:-2]:
        binding, expression = line.split(" = ")
        name, kind = binding.split(":")
        must(name not in env, "redefined SSA name")
        if expression.startswith("const "):
            number = int(expression[6:])
            must(0 <= number <= MAX, "source constant")
            value = z.BitVecVal(number, 64)
        else:
            operation, operands = expression.removesuffix(")").split("(")
            must(operation in ops, "unsupported source operation")
            value = ops[operation](*(env[arg] for arg in operands.split(",")))
        must((kind == "bool" and z.is_bool(value)) or
             (kind == "u64" and z.is_bv(value) and value.size() == 64), "source sort")
        env[name] = value
    return env["action"]


def objective(words):
    """A distinct objective on unsigned 65-bit words, without wrapped scoring."""
    d, p, l, pf, lf, minimum = [z.ZeroExt(1, w) for w in words]
    active = z.And(d != MAX, minimum != 0, z.ULE(minimum, d))
    eligible_p = z.And(p != 0, p != MAX, pf != MAX)
    eligible_l = z.And(l != 0, l != MAX, lf != MAX)
    # The sum of two zero-extended u64 inputs never exceeds 2**65-2.
    p_cost, l_cost = p + pf, l + lf
    take_p = z.And(active, eligible_p, z.ULE(p_cost, d-minimum),
                   z.Or(z.Not(eligible_l), z.ULT(p_cost, l_cost)))
    take_l = z.And(active, eligible_l, z.ULE(l_cost, d-minimum),
                   z.Or(z.Not(eligible_p), z.ULT(l_cost, p_cost)))
    winner = z.If(take_p, z.BitVecVal(1,64), z.If(take_l, z.BitVecVal(2,64), z.BitVecVal(0,64)))
    return winner, z.And(take_p, take_l)


def prove(text, source, obj=None):
    must(z.get_version_string()=="4.15.4", "expected Z3 4.15.4")
    words = [z.BitVec(n,64) for n in ARGS]
    if obj is not None:
        check_container(obj, text)
    decoded = decode(text)
    actual, written = machine(decoded, words)
    compact = source_value(source, words)
    ideal, conflicting = objective(words)

    # A symbolic negative control only. No altered machine object is emitted or run.
    pc, op, operands = decoded[-2]
    must((op,operands) == ("cmovbe", ("rax","rcx")), "expected final comparison")
    changed = [*decoded[:-2], (pc, "cmovb", operands), decoded[-1]]
    mutant, _ = machine(changed, words)
    fixed = [w == n for w,n in zip(words,WITNESS,strict=True)]
    predicates = {
        "register": (z.Or(actual != ideal, conflicting), z.unsat),
        "compact": (z.Or(compact != ideal, conflicting), z.unsat),
        "counterexample": (z.And(*fixed, mutant != ideal, ideal == 1, mutant == 0), z.sat),
    }
    reports, sources = {}, {}
    for label, (formula, expected) in predicates.items():
        solver = z.SolverFor("QF_BV")
        solver.add(formula)
        data = (solver.sexpr() + "\n(check-sat)\n").encode("ascii")
        solver.set(timeout=60000)
        result = solver.check()
        must(result == expected, "unexpected or incomplete proof result: "+label)
        reports[label] = dict(query_sha256=digest(data), result=str(result))
        sources[label] = data
    summary = dict(
        schema="hia.register-independent.v1", solver="Z3", version=z.get_version_string(),
        text_sha256=TEXT_PIN, text_bytes=SIZE, compact_sha256=POLICY_PIN,
        independent_objective_bits=65,
        disassembler=tool("--version").splitlines()[0],
        instruction_count=len(decoded), operations=dict(Counter(op for _,op,_ in decoded)),
        abi=dict(entry_offset=0, arguments=list(ABI), return_register="rax", written=written,
                 callee_saved_preserved=True, stack_frame_bytes=0, explicit_data_reads=0,
                 memory_writes=0, ret_reads_caller_address_bytes=8, final_rsp_delta=8),
        queries=reports, symbolic_control=dict(offset=pc, original="cmovbe", replacement="cmovb",
                                              input=list(WITNESS), expected=1, altered=0),
        execution_observed=False, compiler_provenance_proved=False)
    if obj is not None:
        summary["checked_et_rel_sha256"] = digest(obj)
    return summary, sources


def read_inputs(plan, policy):
    with Path(plan).open("rb") as f:
        text, obj = parse_record(f.read(65537))
    with Path(policy).open("rb") as f:
        source = f.read(4097)
    must(digest(source) == POLICY_PIN, "source identity")
    return text, source, obj


if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit("independent.py PLAN_JSON CHOOSE_SHORT_HEPTA")
    report, formulas = prove(*read_inputs(*sys.argv[1:]))
    for tag, source in formulas.items():
        must((ROOT/(tag+".smt2")).read_bytes() == source, "retained formula changed: "+tag)
    print(json.dumps(report, sort_keys=True, indent=2))
