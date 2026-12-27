"""Prove and emulate the fixed short HIA selector on the register-only A64 plan."""
import argparse
from collections import Counter
from io import BytesIO
import json
from pathlib import Path
import struct
import subprocess
import sys

import cvc5
import elftools
from elftools.elf.elffile import ELFFile
import unicorn as uc
from unicorn import arm64_const as ar
import z3 as z

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import corpus
import disassembly as isa
import register_plan as plan
from register_plan import require, digest

HEAD = "3f622aba742181d329ff87e59e1868bad097c658"
TEXT = isa.TEXT_SHA256
OBJECT = "2f3649afa66756684b7e3164233241c1253cafd1b16c9051a92fbddbc335bd07"


def clean_checkout(root):
    def git(*args):
        return subprocess.check_output(["git", "--no-optional-locks", "--no-replace-objects",
                                        "-C", root, *args], text=True).strip()
    require(git("rev-parse", "HEAD") == HEAD and not git("status", "--porcelain"),
            "a clean, pinned Hepta checkout is required")


def subject(root):
    clean_checkout(root)
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_machine_aarch64_elf import write_elf_object

    source = HERE.parent / "compact" / "choose_short.hepta"
    if not source.is_file():
        source = HERE.parent / "release-evidence" / "compact" / "choose_short.hepta"
    raw = source.read_bytes()
    require(digest(raw) == plan.SOURCE, "fixed HIA selector required")
    program = assemble_program(raw)
    schedule = plan.lower(program)
    emitted = plan.encode(schedule)
    require(len(emitted) == 76 and digest(emitted) == TEXT, "A64 text changed")
    obj = write_elf_object(emitted, [{"name": "choose", "offset": 0, "size": len(emitted),
                                      "global": True}], [])
    require(len(obj) == 760 and digest(obj) == OBJECT, "A64 ELF identity changed")
    elf = ELFFile(BytesIO(obj))
    require(elf.little_endian and elf.elfclass == 64 and elf["e_type"] == "ET_REL"
            and elf["e_machine"] == "EM_AARCH64", "wrong object format")
    symtab = elf.get_section_by_name(".symtab")
    public = [s for s in symtab.iter_symbols() if s["st_info"]["bind"] != "STB_LOCAL"]
    require(len(public) == 1 and public[0].name == "choose" and public[0]["st_value"] == 0
            and public[0]["st_info"]["type"] == "STT_FUNC" and public[0]["st_size"] == 76
            and public[0]["st_shndx"] == elf.get_section_index(".text"), "wrong ELF export")
    code = elf.get_section_by_name(".text")
    require(code.data() == emitted and code["sh_flags"] == 6 and
            all(not s.data_size for s in elf.iter_sections()
                if s["sh_type"] in ("SHT_REL", "SHT_RELA")), "unexpected ELF code or relocations")
    text = code.data()
    version, lines = isa.decode(text)
    decoded = isa.parse(lines)
    require(decoded == tuple(insn for _, insn in schedule), "schedule and LLVM listing disagree")
    listing = [{"offset": i*4, "ssa": origin, "assembly": line}
               for i, ((origin, _), line) in enumerate(zip(schedule, lines, strict=True))]
    return program, obj, text, decoded, listing, version


def wide_objective(words):
    """66-bit costs with a sentinel above every possible u64 pair sum."""
    d, p, l, pc, lc, g = (z.ZeroExt(2, w) for w in words)
    m = 2**64 - 1
    unavailable = z.BitVecVal(1 << 65, 66, ctx=words[0].ctx)

    def score(base, fee):
        return z.If(z.Or(base == 0, base == m, fee == m), unavailable, base + fee)

    active = z.And(d != m, g != 0, z.ULE(g, d))
    planned, leaf = score(p, pc), score(l, lc)
    prefer_p = z.And(active, z.ULT(planned, leaf), z.ULE(planned, d - g))
    prefer_l = z.And(active, z.ULT(leaf, planned), z.ULE(leaf, d - g))
    result = lambda n: z.BitVecVal(n, 64, ctx=words[0].ctx)
    return z.If(prefer_p, result(1), z.If(prefer_l, result(2), result(0)))


def _second_solver(smt):
    """Send only the local disagreement formula to cvc5."""
    solver = cvc5.Solver()
    solver.setLogic("QF_BV")
    solver.setOption("tlimit-per", "30000")
    parser = cvc5.InputParser(solver)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6, smt, "selector")
    commands = Counter()
    while True:
        command = parser.nextCommand()
        if command.isNull():
            break
        name = command.getCommandName()
        require(name in ("declare-fun", "assert", "check-sat") and not commands["check-sat"],
                "unexpected SMT command")
        commands[name] += 1
        if name != "check-sat":
            require(not command.invoke(solver, parser.getSymbolManager()), "unexpected solver output")
    require(commands == Counter({"declare-fun": 6, "assert": 1, "check-sat": 1}),
            "wrong query inventory")
    return str(solver.checkSat())


def prove(program, decoded):
    from hepta.hia_safe_core import _Theory, _profile
    fn, blocks = _profile(program)
    theory = _Theory(z, 30000)
    theory.arguments(fn)
    covered, abort, expected, _ = theory.merge(theory.reference(fn, blocks, None))
    result = isa.evaluate(decoded, theory.words, z)
    queries = {"a64_vs_core": z.Or(z.Not(covered), abort, result != expected),
               "a64_vs_wide_cost": result != wide_objective(theory.words)}
    checks = {}
    for name, bad in queries.items():
        solver = z.SolverFor("QF_BV", ctx=theory.ctx)
        solver.set(timeout=30000)
        solver.add(bad)
        smt = solver.sexpr() + "\n(check-sat)\n"
        first = solver.check()
        require(first == z.unsat, "incomplete or failed Z3 comparison " + name)
        second = _second_solver(smt)
        require(second == "unsat", "incomplete or failed cvc5 comparison " + name)
        checks[name] = {"z3": str(first), "cvc5": second, "query_sha256": digest(smt.encode())}
    return checks


def emulate(text):
    """Only the locally generated, double-checked 19 instructions enter Unicorn."""
    require(type(text) is bytes and digest(text) == TEXT and len(text) == 76, "unreviewed text")
    base, stop = 0x100000, 0x400000
    vm = uc.Uc(uc.UC_ARCH_ARM64, uc.UC_MODE_ARM)
    vm.ctl_set_page_size(4096)
    vm.mem_map(base, 4096, uc.UC_PROT_READ | uc.UC_PROT_EXEC)
    vm.mem_write(base, text)
    # No stack or data pages. Trap even a data read of the RX page.
    accesses, trace = [], []
    vm.hook_add(uc.UC_HOOK_MEM_READ | uc.UC_HOOK_MEM_WRITE,
                lambda v, op, at, size, value, data: accesses.append((op, at)))
    vm.hook_add(uc.UC_HOOK_CODE, lambda v, at, size, data: trace.append(at))
    expected_trace = list(range(base, base + len(text), 4))
    regs = [getattr(ar, f"UC_ARM64_REG_X{i}") for i in range(31)]
    preserved = regs[8:30] + [getattr(ar, f"UC_ARM64_REG_D{i}") for i in range(8, 16)]
    initial = {reg: 0xdead000012345600 + i for i, reg in enumerate(preserved)}
    initial.update({ar.UC_ARM64_REG_SP: 0x300000, regs[30]: stop})
    for reg, value in initial.items():
        vm.reg_write(reg, value)
    calls, counts = 0, Counter()
    observed = bytearray()
    raw = corpus.corpus()
    for row in struct.iter_unpack("<7Q", raw):
        args, expected = row[:6], row[6]
        for reg, value in zip(regs[:6], args, strict=True):
            vm.reg_write(reg, value)
        vm.reg_write(regs[6], 0x9999999900000000 + calls)
        vm.reg_write(regs[7], 0x8888888800000000 + calls)
        vm.reg_write(ar.UC_ARM64_REG_NZCV, (calls % 16) << 28)
        trace.clear()
        vm.emu_start(base, stop, count=20)
        result = vm.reg_read(regs[0])
        require(trace == expected_trace and not accesses and vm.reg_read(ar.UC_ARM64_REG_PC) == stop,
                "control flow or data access violation")
        require(all(vm.reg_read(r) == v for r, v in initial.items()), "preservation failure")
        require(result == expected, "corpus disagreement")
        calls += 1
        counts[result] += 1
        observed.extend(struct.pack("<7Q", *args, result))
    require(calls == 4096 and bytes(observed) == raw and bytes(vm.mem_read(base, 76)) == text,
            "incomplete corpus or altered code")
    return {"calls": calls, "packed_rows_sha256": digest(raw),
            "outcomes": {str(key): counts[key] for key in sorted(counts)},
            "instructions_per_call": len(expected_trace), "data_accesses": len(accesses),
            "preserved": ["SP", "LR", "X8-X29", "D8-D15"],
            "executable_pages": 1, "data_pages": 0}


def run(root, output=None):
    require(sys.flags.isolated and sys.dont_write_bytecode, "use python -I -B")
    require(z.get_version_string() == "4.15.4" and cvc5.__version__ == "1.3.1"
            and uc.__version__ == "2.1.4" and elftools.__version__ == "0.32", "use reviewed tool versions")
    program, obj, text, decoded, listing, version = subject(root)
    proof = prove(program, decoded)
    replay = emulate(text)
    clean_checkout(root)
    report = {"schema": "hia.arm64-register-selector.v1", "status": "PASS",
              "hepta": HEAD, "source_sha256": plan.SOURCE, "core_sha256": plan.CORE,
              "abi": "AAPCS64", "elf_kind": "ET_REL", "elf_sha256": digest(obj),
              "elf_bytes": len(obj), "text_sha256": digest(text), "text_bytes": len(text),
              "input_widths": [64] * 6, "cost_width": 66, "core_operations": 23, "instructions": len(decoded), "stack_bytes": 0,
              "registers": plan.LOCATIONS, "listing": listing, "proof": proof,
              "tools": {"llvm_disassembler": version, "unicorn": uc.__version__,
                        "pyelftools": elftools.__version__,
                        "z3": z.get_version_string(), "cvc5": cvc5.__version__},
              "emulation": replay, "native_execution": False, "android_delivery": False,
              "self_hosted": False, "production_adopted": False}
    if output is not None:
        require(output.suffix == ".o", "new .o path required")
        with output.open("xb") as out:
            out.write(obj)
    return report


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("hepta_root", type=Path)
    parser.add_argument("--emit-object", type=Path, help="optional new ELF .o, after verification")
    args = parser.parse_args()
    print(json.dumps(run(args.hepta_root.resolve(), args.emit_object), sort_keys=True, indent=2))
