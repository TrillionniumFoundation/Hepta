"""Supplementary static proof of two f0 block prefixes. Never grants admission.

Run in the checked source checkout. The target image is never loaded.
The established fragment binder is used unchanged for the complete artifact.
The checks below separately decode f0 and bind the selected external imports.
"""
from hashlib import sha256
import json
from pathlib import Path
import struct
import sys

sys.path.insert(0, str(Path.cwd()))
import z3 as z
from hepta.hia_agent_assembly import assemble_program
from hepta import hia_safe_core_compiler as compiler
from hepta.hia_safe_core_x64 import decode
from hepta.hia_safe_core_elf import _functions

# Original linked virtual addresses and RBP-relative locations. The block
# entry correspondence and the scratch liveness annotations are assumptions.
SLICES = {
    "b6": (0x16c6, 0x17c9, -488, 7, (-504, -512, -520, -528, -536)),
    "b8": (0x1aca, 0x1b65, -680, 5, (-696, -704, -712, -720)),
}
TEXT, ABORT = 0x1030, 0x67d0
ABORT_PLT, MEMSET_PLT = 0x1010, 0x1020
CALLS = {0x174b: "memset", 0x17c4: "memset", 0x1b60: "memset", ABORT: "abort"}
FRAME = 4096 + 528


def require(test, message):
    if not test:
        raise ValueError(message)


def digest(b):
    return sha256(b).hexdigest()


def inputs(folder):
    source = Path("examples/hia_bootstrap/selfhost.hepta").read_bytes()
    require(digest(source) == compiler.SOURCE_SHA256, "different assembly")
    checked = assemble_program(source.decode("ascii"))
    require(checked.sha256 == checked.input_sha256 == compiler.CORE_SHA256, "different Core")
    obj, image = [(folder / name).read_bytes() for name in ("compiler.o", "compiler.so")]
    # Run the unchanged complete pins, symbol partition, PLT checks and all
    # 1956 relocation checks for the reviewed f37 scope. Its semantic claim
    # is not extended here. f0 has its own identification and checks below.
    _, _, scope, _ = compiler.buffer_reference(checked, "f37", compiler.FOREIGN)
    binding = compiler.bind(obj, image, scope)
    require(binding["binding"]["relocations_checked"] == 1956, "incomplete binding")
    function = "__hia_native_fn_0"
    a, b = compiler._CompilerELF(obj, 1), compiler._CompilerELF(image, 3)
    for elf, base in ((a, 0), (b, TEXT)):
        section = elf.section(".text", 1)
        symbol = _functions(elf, section, ".symtab")[function]
        require(section["addr"] == symbol["value"] == base and symbol["size"] == 22439
                and symbol["info"] == symbol["other"] == 2, "different f0 symbol")
    text = binding["text"][:22439]
    code = {pc + TEXT: insn for pc, insn in decode(text).items()}
    require(len(code) == 3276, "unexpected f0 instruction inventory")
    symbols, found = a.symbols(".symtab"), {}
    for offset, info, addend in struct.iter_unpack("<QQq", a.section(".rela.text", 4)["data"]):
        pc = TEXT + offset - 1
        if pc in CALLS:
            name = symbols[info >> 32]["name"]
            require(name == CALLS[pc] and (info & 0xffffffff) == 4 and addend == -4, "different call")
            target = MEMSET_PLT if name == "memset" else ABORT_PLT
            require(code[pc].op == "call" and code[pc].args == (target - TEXT,), "wrong linked PLT call")
            found[pc] = name
    require(found == CALLS and code[ABORT + 5].op == "ud2", "changed imports")
    require({pc for pc, op in code.items() if op.op == "call" and op.args == (MEMSET_PLT - TEXT,)}
            == set(CALLS) - {ABORT}, "unaccounted f0 memset")
    shape = [(insn.op, insn.args) for insn in list(code.values())[:6]]
    require(shape == [("push", (5,)), ("mov", (5, 4)), ("immediate_alu", ("sub", 4, 4096)),
                      ("load", (11, 4, 0)), ("immediate_alu", ("sub", 4, 528)), ("load", (11, 4, 0))],
            "f0 frame shape changed")
    f0 = checked.as_dict()["functions"][0]
    blocks = {row["id"]: row for row in f0["blocks"]}
    require(f0["name"] == "f0" and len(blocks) == 52 and
            sum(op["op"] == "buffer.fill_range" for row in blocks.values() for op in row["ops"]) == 3,
            "changed f0 source")
    return blocks, code, text


def prove(key, blocks, code, text, out):
    start, end, slot, source_count, scratch = SLICES[key]
    require(start in code and end in code, "non-instruction slice boundary")
    p, n, q, rbp = z.BitVecs("base length arbitrary_byte_address rbp", 64)
    original = z.BitVec("arbitrary_initial_byte", 8)
    rsp = rbp - FRAME
    assumptions = [z.ULE(n, 1 << 20), z.UGE(rbp, 16384), z.ULE(rbp, (1 << 64) - 17),
                   rbp & 15 == 0, z.UGE(p + n, p), z.Or(n == 0, p != 0),
                   z.Or(n == 0, z.ULE(p + n, rbp - 16384), z.UGE(p, rbp + 16))]
    # Core uses unbounded natural offsets. For a single arbitrary probe,
    # write effects can be evaluated without materializing thousands of stores.
    block = blocks[key]
    buf = block["params"][2]
    require(buf["type"] == "mutbuf", "wrong source descriptor")
    constants, fills = {}, []
    live, value, core = z.BoolVal(True), original, []
    for op in block["ops"][:source_count]:
        if op["op"] == "const":
            constants[op["out"][0]["name"]] = int(op["attrs"]["value"])
            continue
        require(op["op"] == "buffer.fill_range" and op["args"][0] == buf["name"], "bad fill source")
        offset, count, byte = (constants[k] for k in op["args"][1:])
        require(offset >= 0 and count > 0 and offset + count <= 1 << 20 and 0 <= byte <= 255, "bad fill constant")
        enough = z.UGE(n, offset + count)
        core.append((z.And(live, z.Not(enough)), True, value, len(fills)))
        live = z.And(live, enough)
        hit = z.And(z.UGE(q, p + offset), z.ULT(q, p + offset + count))
        value = z.If(hit, z.BitVecVal(byte, 8), value)
        fills.append([offset, count, byte])
    core.append((live, False, value, len(fills)))
    require(len(fills) == (2 if key == "b6" else 1), "fill source count changed")

    # Interpret only the original instructions in the declared intervals.
    # An undefined register, flag or stack read fails. Volatile values and
    # flags become unavailable after every external call.
    registers, stack, flags = {}, {slot: p, slot + 8: n}, {}
    pc, path, value, calls = start, z.BoolVal(True), original, 0
    machine, faults, scratch_writes, decoded = [], [], [], []
    while pc != end:
        require(start <= pc < end and pc in code, "control left the selected interval")
        insn = code[pc]
        op, args = insn.op, insn.args
        decoded.append(pc)
        if op == "imm":
            registers[args[0]] = z.BitVecVal(args[1], 64)
        elif op == "load":
            dst, base, disp = args
            require(base == 5 and -FRAME <= disp <= -8 and disp % 8 == 0, "bad frame load")
            registers[dst] = stack[disp]
        elif op == "store":
            base, disp, src = args
            require(base == 5 and -FRAME <= disp <= -8 and disp in scratch, "non-scratch write")
            scratch_writes.append(disp)
            stack[disp] = registers[src]
        elif op in ("add", "sub", "cmp", "test"):
            dst, src = args
            left, right = registers[dst], registers[src]
            result = left & right if op == "test" else left + right if op == "add" else left - right
            carry = z.BoolVal(False) if op == "test" else z.ULT(result, left) if op == "add" else z.ULT(left, right)
            flags = {"cf": carry, "zf": result == 0}
            if op in ("add", "sub"):
                registers[dst] = result
        elif op == "jcc":
            cond, target = args[0], args[1] + TEXT
            if cond == 7 and target == ABORT:
                taken = z.And(z.Not(flags["cf"]), z.Not(flags["zf"]))
                machine.append((z.And(path, taken), True, value, calls))
                path = z.And(path, z.Not(taken))
            else:
                # Each zero-length branch must simplify to false, or reject.
                require(cond == 4 and target in code and pc < target <= end
                        and z.is_false(z.simplify(flags["zf"])), "unaccounted branch")
        elif op == "call":
            require(CALLS.get(pc) == "memset", "unmodeled import")
            dst, count = registers[7], registers[2]
            byte = z.Extract(7, 0, registers[6])
            safe = z.And(z.UGE(dst, p), z.ULE(dst, p + n), z.ULE(count, p + n - dst), z.UGE(dst + count, dst))
            faults.append(z.And(path, z.Not(safe)))
            # Trusted memset contract. The modular displacement test here
            # differs from the independently expressed Core interval test.
            value = z.If(z.ULT(q - dst, count), byte, value)
            calls += 1
            registers, flags = {}, {}
        else:
            raise ValueError("unmodeled instruction " + op)
        pc += insn.size
    machine.append((path, False, value, calls))
    require(tuple(scratch_writes) == scratch and calls == len(fills), "unexpected scratch or call inventory")
    covered = lambda rows: z.Or(*[r[0] for r in rows])
    mismatches = [z.And(a, b, z.Or(ab != bb, av != bv, ac != bc))
                  for a, ab, av, ac in core for b, bb, bv, bc in machine]
    checks = [
        ("normal_reachable", z.And(core[-1][0], machine[-1][0]), "sat"),
        ("abort_reachable", z.And(core[0][0], z.Or(*[m[0] for m in machine if m[1] and m[3] == 0])), "sat"),
        ("complete_paths", z.Not(z.And(covered(core), covered(machine))), "unsat"),
        ("memset_and_stack_bounds", z.Or(*faults, (rsp & 15) != 0, z.ULT(rsp - 8, rbp - 16384)), "unsat"),
        ("abort_count_and_arbitrary_caller_byte", z.Or(*mismatches), "unsat"),
    ]
    if key == "b6":
        checks.append(("changed_bytes_before_second_abort",
            z.Or(*[z.And(c[0], m[0], c[2] != original, m[2] != original)
                   for c in core if c[1] and c[3] == 1 for m in machine if m[1] and m[3] == 1]), "sat"))
    results = {}
    for name, formula, expected in checks:
        solver = z.Solver()
        solver.set(timeout=30000)
        solver.add(*assumptions, formula)
        raw = (solver.sexpr() + "\n(check-sat)\n").encode()
        filename = out / (key + "-" + name + ".smt2")
        filename.write_bytes(raw)
        actual = str(solver.check())
        require(actual == expected, f"{key} {name} got {actual} expected {expected}")
        replay = z.Solver(ctx=z.Context())
        replay.set(timeout=30000)
        replay.from_string(filename.read_text())
        require(str(replay.check()) == expected, name + " replay")
        results[name] = {"result": expected, "replay": expected, "sha256": digest(raw)}
    return {"interval": [start, end], "instructions": len(decoded), "source_prefix_ops": source_count,
            "linked_span_sha256": digest(text[start - TEXT:end - TEXT]), "fills": fills, "checks": results}


if __name__ == "__main__":
    require(z.get_version_string() == "4.15.4", "different solver")
    root = Path(sys.argv[1])
    output = Path(sys.argv[2])
    output.mkdir(mode=0o700, exist_ok=False)
    reports = []
    for folder in ("first", "checked-first", "checked-cross", "checked-local"):
        sub = output / folder
        sub.mkdir(mode=0o700)
        inputs_for_run = inputs(root / folder)
        reports.append({key: prove(key, *inputs_for_run, sub) for key in SLICES})
    require(reports[0] == reports[1] == reports[2] == reports[3], "different proofs across original inputs")
    print(json.dumps({"script_sha256": digest(Path(__file__).read_bytes()), "slices": reports[0],
        "object_sha256": compiler.OBJECT_SHA256, "image_sha256": compiler.IMAGE_SHA256,
        "core_sha256": compiler.CORE_SHA256, "identical_runs": 4, "whole_f0_proved": False,
        "execution_authority_granted": False, "compiler_executed": False,
        "assumed": ["specified block entry and frame live-in correspondence", "specified dead scratch slots",
                    "one valid mutable loan", "SysV call and stack", "conforming memset and nonreturning abort"],
        "observed": ["abort or fallthrough", "number of completed fills", "every caller data byte"]},
        indent=2, sort_keys=True))
