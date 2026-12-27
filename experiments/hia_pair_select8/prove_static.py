"""Prove the finite HIA-linked static entry and return paths, with lifted u32 immediates."""
from collections import defaultdict
from itertools import product
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import z3 as z

import static_images as images
from static_images import require, digest
from static_x64 import decode

ARGS = dict(zip(("x", "y", "expected"), z.BitVecs("x y expected", 32), strict=True))
SP, PROBE = z.BitVecs("entry_rsp monitored_byte", 64)
INITIAL = z.Array("initial_memory", z.BitVecSort(64), z.BitVecSort(8))
DOMAIN = z.And(z.UGE(SP, 0x402000), z.ULT(SP, 1 << 47))


def _word(value):
    return z.BitVecVal(value, 64)


def _lo(value):
    return z.Extract(31, 0, value)


def _imm(v):
    return ARGS[v] if type(v) is str else z.BitVecVal(v, 32)


def _read(memory, address):
    return z.Concat(*(z.Select(memory, address + i) for i in reversed(range(8))))


def _write(memory, address, value):
    for i in range(8):
        memory = z.Store(memory, address + i, z.Extract(8 * i + 7, 8 * i, value))
    return memory


def _source(relation, reverse):
    x, y = ARGS["x"], ARGS["y"]
    take = {"eq": x == y, "ne": x != y, "lt": z.ULT(x, y), "le": z.ULE(x, y),
            "gt": z.UGT(x, y), "ge": z.UGE(x, y)}[relation]
    return z.If(take, y, x) if reverse else z.If(take, x, y)


def _test(cc, cf, zf):
    base = {2: cf, 4: zf, 6: z.Or(cf, zf)}[cc & ~1]
    return z.Not(base) if cc & 1 else base


def symbolic(image, relation, reverse):
    """Step the decoded instruction trace, proving every predicted transition."""
    spec = _source(relation, reverse)
    ref_exit = z.If(spec == ARGS["expected"], _word(65), _word(64))
    start, caller, leaf = image.start, image.entry, image.leaf
    # The expected trace is checked, never assumed as a return-address axiom.
    trace = start[:3] + caller[:4] + leaf + caller[4:] + start[3:-1]
    regs = {k: z.BitVec("initial_" + k, 64) for k in ("rbp", "rax", "rdi", "rsi")}
    rsp, base, mem = SP, SP & -16, INITIAL
    rip = _word(start[0].pc)
    control, stack, abi, calls = [], [], [], []
    for ins in trace:
        control.append(rip == ins.pc)
        rip = _word(ins.next_pc)
        op, a = ins.op, ins.args
        if op == "zero_ebp":
            regs["rbp"] = _word(0)
        elif op == "align":
            rsp = rsp & a[0]
        elif op == "sub":
            rsp = rsp - a[0]
        elif op == "add":
            rsp = rsp + a[0]
        elif op == "imm":
            regs[a[0]] = z.ZeroExt(32, _imm(a[1]))
        elif op == "call":
            abi.append((rsp & 15) == 0)
            if calls:
                abi.extend([regs["rdi"] == z.ZeroExt(32, ARGS["x"]),
                            regs["rsi"] == z.ZeroExt(32, ARGS["y"])])
            calls.append((rsp, ins.next_pc, regs["rbp"]))
            rsp = rsp - 8
            stack.extend([rsp == base - (8 if len(calls) == 1 else 24),
                          z.UGE(rsp, 0x401000), z.ULE(rsp, base - 8)])
            mem = _write(mem, rsp, rip)
            rip = _word(a[0])
        elif op == "mov_eax":
            regs["rax"] = z.ZeroExt(32, _lo(regs[a[0]]))
        elif op == "cmp":
            left, right = map(lambda r: _lo(regs[r]), a)
            cf, zf = z.ULT(left, right), left == right
        elif op == "cmov":
            value = z.If(_test(a[0], cf, zf), _lo(regs[a[1]]), _lo(regs["rax"]))
            regs["rax"] = z.ZeroExt(32, value)
        elif op == "cmp_imm":
            eax, k = _lo(regs["rax"]), _imm(a[0])
            cf, zf = z.ULT(eax, k), eax == k
        elif op == "set":
            al = z.If(_test(a[0], cf, zf), z.BitVecVal(1, 8), z.BitVecVal(0, 8))
            regs["rax"] = z.Concat(z.Extract(63, 8, regs["rax"]), al)
        elif op == "movzx":
            regs["rax"] = z.ZeroExt(56, z.Extract(7, 0, regs["rax"]))
        elif op == "add_eax":
            regs["rax"] = z.ZeroExt(32, _lo(regs["rax"]) + a[0])
        elif op == "ret":
            saved, resume, frame = calls.pop()
            stack.extend([rsp == saved - 8, z.UGE(rsp, base - 24), z.ULE(rsp, base - 8)])
            rip = _read(mem, rsp)
            rsp = rsp + 8
            control.extend([rip == resume, rsp == saved])
            abi.append(regs["rbp"] == frame)
            if calls:
                leaf_result = regs["rax"]
            else:
                caller_result = regs["rax"]
        elif op == "exit_arg":
            regs["rdi"] = regs["rax"]
        elif op == "syscall":
            require(not calls and ins == trace[-1], "syscall path")
        else:
            raise ValueError("unmodelled opcode")
    # No admitted encoding writes RBX or R12..R15. RBP is explicit above.
    outside = z.And(z.Or(z.ULT(PROBE, base - 8), z.UGE(PROBE, base)),
                    z.Or(z.ULT(PROBE, base - 24), z.UGE(PROBE, base - 16)))
    stack.extend([rsp == base,
                  z.Implies(outside, z.Select(mem, PROBE) == z.Select(INITIAL, PROBE))])
    properties = {
        "calls_and_returns": z.And(*control), "stack_and_memory": z.And(*stack), "abi": z.And(*abi),
        "leaf_result": leaf_result == z.ZeroExt(32, spec),
        "caller_result": caller_result == z.If(_lo(leaf_result) == ARGS["expected"], _word(65), _word(64)),
        "linux_exit": z.And(regs["rax"] == 60, regs["rdi"] == ref_exit),
    }
    return properties, regs["rdi"]


def query(formula, expected, name):
    solver = z.Solver()
    solver.set(timeout=10000)
    solver.add(DOMAIN, formula)
    key = digest(solver.sexpr().encode())
    result = solver.check()
    require(result == expected, f"{name}: unexpected solver response {result}")
    return key


def cover(key, rows):
    case, decoded = rows[0]
    template = decoded.lift()
    require(len(rows) == 8 and {i.constants() for _, i in rows} == set(product(images.VALUES, repeat=3)),
            "incomplete immediate inventory")
    checks, code = symbolic(template, case.relation, case.reverse)
    expected = []
    for trial, actual in rows:
        require(actual.lift() == template and actual.constants() == (trial.x, trial.y, trial.expected)
                and (actual.leaf[0].pc < actual.entry[0].pc) == trial.leaf_first, "changed template or operands")
        substitutions = tuple((arg, _imm(v)) for arg, v in zip(ARGS.values(), actual.constants(), strict=True))
        require(z.is_true(z.simplify(z.substitute(code, *substitutions) == trial.status)), "wrong exit specialization")
        expected.append([digest(trial.raw), trial.status])
    queries = {"domain": query(z.BoolVal(True), z.sat, key)}
    for name, condition in checks.items():
        queries[name] = query(z.Not(condition), z.unsat, key + "/" + name)
    return {"subject": digest(json.dumps(expected, separators=(",", ":")).encode()), "queries": queries,
            "entry_pc": template.entry[0].pc, "calculate_pc": template.leaf[0].pc,
            "resume_pcs": [template.entry[3].next_pc, template.start[2].next_pc]}


def controls(case):
    """Concrete distinguishers. Mutants are data only and never executed."""
    raw = case.raw
    ins = decode(raw)
    caller, leaf, start = ins.entry, ins.leaf, ins.start
    changes = (
        ("align8", start[1], 3, 0xf8, "abi"),
        ("no_reservation", caller[0], 3, 0, "abi"),
        ("clobber_arg", caller[1], 0, 0xbe, "abi"),
        ("no_restore", caller[4], 3, 0, "stack_and_memory"),
        ("pop_other_frame", caller[4], 3, 16, "calls_and_returns"),
        ("wrong_condition", leaf[2], 1, 0x45, "leaf_result"),
        ("setne", caller[6], 1, 0x95, "caller_result"),
        ("status_bias", caller[8], 2, 65, "linux_exit"),
        ("wrong_syscall", start[4], 1, 61, "linux_exit"),
    )
    witness = z.And(SP == 0x70000008, ARGS["x"] == case.x, ARGS["y"] == case.y,
                    ARGS["expected"] == case.expected, z.BitVec("initial_rdi", 64) == 0)
    results = {}
    for name, op, delta, b, prop in changes:
        at = op.pc - 0x400000 + delta
        data = raw[:at] + bytes([b]) + raw[at + 1:]
        require(raw != data, "mutation had no effect")
        checks, _ = symbolic(decode(data).lift(), case.relation, case.reverse)
        q = query(z.And(witness, z.Not(checks[prop])), z.sat, name)
        results[name] = {"offset": at, "value": b, "property": prop, "query": q}
    return results


def prove(cases):
    require(z.get_version_string() == "4.15.4", "requires Z3 4.15.4")
    groups = defaultdict(list)
    for case in cases:
        image = decode(case.raw)
        groups[case.key + ("-leaf-first" if case.leaf_first else "-entry-first")].append((case, image))
    require(len(groups) == 24, "missing programs or orders")
    rows = {k: cover(k, v) for k, v in sorted(groups.items())}
    reference = groups["0000-entry-first"][0][0]
    return {"schema": "hia.pair8.static-proof.v1", "status": "PASS", "z3": z.get_version_string(),
            "checked_images": sum(map(len, groups.values())),
            "queries_per_subject": {"domain": "sat", "calls_and_returns": "unsat",
                                    "stack_and_memory": "unsat", "abi": "unsat", "leaf_result": "unsat",
                                    "caller_result": "unsat", "linux_exit": "unsat"},
            "counterexample_result": "sat",
            "executables_sha256": images.EXECUTABLES_SHA, "subjects": rows,
            "witness": {"executable": digest(reference.raw), "rsp": 0x70000008, "initial_rdi": 0,
                        "x": reference.x, "y": reference.y, "expected": reference.expected},
            "counterexamples": controls(reference)}


if __name__ == "__main__":
    scripts = ("static_images.py", "static_x64.py", "prove_static.py")
    identities = {p: digest((HERE / p).read_bytes()) for p in scripts}
    data = images.sources()
    proof = prove(images.corpus(data))
    require(data == images.sources() and all(digest((HERE / p).read_bytes()) == identities[p] for p in scripts),
            "source drift")
    proof["sources"] = {**identities, **{k: digest(v) for k, v in data.items()}}
    print(json.dumps(proof, sort_keys=True, indent=2))
