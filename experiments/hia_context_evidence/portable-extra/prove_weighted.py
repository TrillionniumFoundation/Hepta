"""Check all four input words for the exact offline-linked weighted body."""
from pathlib import Path
import json
import subprocess
import sys

import cvc5
import z3 as z

sys.path.insert(0, str(Path(__file__).resolve().parent))
from check_weighted import CORE, INPUT, SHARED, TEXT, digest, inspect, link, require, subject

HEAD = "3f622aba742181d329ff87e59e1868bad097c658"
MODEL = "90cf7d22ac77a7d06e57d02b243a4374b71ed20f325a125a50fcfe987374b7e6"


def clean(root):
    def git(*args):
        return subprocess.check_output(["git", "--no-replace-objects", "--no-optional-locks",
                                        "-C", root, *args], text=True, timeout=15).strip()
    require(git("rev-parse","HEAD") == HEAD and not git("status","--porcelain")
            and digest((root/"hepta/hia_arm64_object_machine.py").read_bytes()) == MODEL,
            "clean pinned Hepta checkout required")


def solve(term, outcome):
    query = z.SolverFor("QF_BV", ctx=term.ctx)
    query.add(term)
    smt = query.sexpr() + "\n(check-sat)\n"
    query.set(timeout=20000)
    require(str(query.check()) == outcome, "unexpected Z3 answer")
    solver = cvc5.Solver()
    solver.setLogic("QF_BV")
    solver.setOption("tlimit-per", "20000")
    parser = cvc5.InputParser(solver)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6, smt, "weighted")
    commands = []
    while True:
        command = parser.nextCommand()
        if command.isNull():
            break
        name = command.getCommandName()
        require("check-sat" not in commands and name in ("declare-fun","assert","check-sat"),
                "unexpected SMT command")
        commands.append(name)
        if name != "check-sat":
            require(not command.invoke(solver, parser.getSymbolManager()), "unexpected solver output")
    require(commands[-2:] == ["assert","check-sat"] and commands.count("assert") == 1,
            "unexpected SMT shape")
    require(str(solver.checkSat()) == outcome, "unexpected cvc5 answer")
    return {"z3":outcome, "cvc5":outcome, "smt_sha256":digest(smt.encode())}


def run(root):
    require(sys.flags.isolated and sys.dont_write_bytecode and z.get_version_string() == "4.15.4"
            and cvc5.__version__ == "1.3.1", "use -I -B with pinned solvers")
    clean(root)
    sys.path.insert(0, str(root))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_arm64_object_machine import execute_arm64_scalar
    from hepta.hia_safe_core import _Theory, _profile

    obj, original, _ = subject()
    raw = link(obj)
    code = inspect(raw).get_section_by_name(".text").data()
    require(code == original, "link changed the reviewed code")
    checked = assemble_program((INPUT / "weighted.hepta").read_bytes())
    require(checked.sha256 == CORE, "wrong Core")
    fn, blocks = _profile(checked)
    theory = _Theory(z, 30000)
    theory.arguments(fn)
    covered, abort, core_value, _ = theory.merge(theory.reference(fn, blocks, None))
    x, gain, bias, charge = theory.words
    word = lambda name: z.BitVec(name, 64, ctx=theory.ctx)
    regs = tuple(theory.words) + tuple(word("x"+str(i)) for i in range(4,31))
    sp = word("entry_sp")
    valid = z.And(sp & 15 == 0, z.UGE(sp, 576), regs[30] & 3 == 0)
    body = execute_arm64_scalar(code, z, theory.ctx, regs, sp, theory.check_time)
    require(body["stack_bytes"] == 80 and body["instructions_executed"] == 41
            and all(-80 <= a["offset"] <= -8 for a in body["memory_accesses"]),
            "unexpected frame or code extent")
    result = body["result"]
    bad = z.Or(z.Not(covered), abort, result != core_value, result != x*gain+bias-charge,
               body["memory_fault"], body["abi_fault"], body["termination_fault"])
    proof = solve(z.And(valid, bad), "unsat")
    control = solve(z.And(valid, x == 7, gain == 6, bias == 9, charge == 2,
                          result == 49, x*gain+charge-bias == 35), "sat")
    clean(root)
    return {"schema":"hia.weighted.android-arm64-linked-model.v1", "hepta":HEAD,
            "solver_versions":{"z3":z.get_version_string(), "cvc5":cvc5.__version__},
            "core_sha256":CORE, "shared_sha256":SHARED, "text_sha256":TEXT,
            "machine_model_sha256":MODEL, "input_words":4, "word_bits":64,
            "assumed_private_stack":576, "allocated_stack":80, "instructions":41,
            "disagreement_or_fault":proof, "swapped_operand_witness":control,
            "android_loader_proved":False, "native_execution":False}


if __name__ == "__main__":
    print(json.dumps(run(Path(sys.argv[1]).resolve()), indent=2, sort_keys=True))
