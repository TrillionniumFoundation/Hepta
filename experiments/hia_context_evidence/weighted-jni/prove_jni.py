"""All-word model for the exact weighted JNI bridge and the wrapped HIA body."""
import json
from pathlib import Path
import struct
import sys

import cvc5
import z3 as z

sys.path.insert(0, str(Path(__file__).resolve().parent))
import weighted_jni as w
from weighted_jni import digest, require

MODEL = "90cf7d22ac77a7d06e57d02b243a4374b71ed20f325a125a50fcfe987374b7e6"


def bridge(code, regs, sp, entry):
    words = struct.unpack_from("<9I", code)
    require(words[:2] == (0xa9bf7bfd,0x910003fd) and words[6:] ==
            (0x94000006,0xa8c17bfd,0xd65f03c0), "frame, call or return")
    require(code[36:48] == bytes(12) and digest(code[48:]) == w.ARM_TEXT, "body location")
    inner = list(regs)
    inner[29], inner[30] = sp-16, entry+28
    for i, word in enumerate(words[2:6]):
        dest, source = word & 31, (word>>16)&31
        require(word & 0xffe0ffe0 == 0xaa0003e0 and dest == i and source == i+2,
                "JNI arguments require 64-bit X2 through X5 in order")
        inner[dest] = inner[source]
    return tuple(inner)


def solve(term, answer):
    query = z.SolverFor("QF_BV", ctx=term.ctx)
    query.add(term)
    text = query.sexpr() + "\n(check-sat)\n"
    query.set(timeout=30000)
    require(str(query.check()) == answer, "unexpected Z3 result")
    solver = cvc5.Solver()
    solver.setLogic("QF_BV")
    solver.setOption("tlimit-per","30000")
    parser = cvc5.InputParser(solver)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6,text,"weighted")
    commands = []
    while True:
        command = parser.nextCommand()
        if command.isNull():
            break
        name = command.getCommandName()
        require("check-sat" not in commands and name in ("assert","check-sat","declare-fun"),
                "unexpected formula")
        commands.append(name)
        if name != "check-sat":
            require(not command.invoke(solver,parser.getSymbolManager()), "unexpected solver output")
    require(commands[-2:] == ["assert","check-sat"] and commands.count("assert") == 1,
            "incomplete formula")
    require(str(solver.checkSat()) == answer, "unexpected cvc5 result")
    return {"z3":answer,"cvc5":answer,"smt_sha256":digest(text.encode())}


def prove(root, path):
    w.clean(root)
    require(sys.flags.isolated and sys.dont_write_bytecode and z.get_version_string()=="4.15.4"
            and cvc5.__version__=="1.3.1", "use -I -B and pinned solver releases")
    require(digest((root/"hepta/hia_arm64_object_machine.py").read_bytes()) == MODEL, "model identity")
    sys.path.insert(0,str(root))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_safe_core import _Theory, _profile
    from hepta.hia_arm64_object_machine import execute_arm64_scalar

    raw = w.packaged(path.read_bytes())
    code = w.inspect_mobile(raw)[0].get_section_by_name(".text").data()
    source = (w.INPUT/"weighted.hepta").read_bytes()
    checked = assemble_program(source)
    require(digest(source) == w.SOURCE and checked.sha256 == w.CORE, "source or Core mismatch")
    fn, blocks = _profile(checked)
    th = _Theory(z,30000)
    th.arguments(fn)
    covered, abort, expected, _ = th.merge(th.reference(fn,blocks,None))
    x, gain, bias, charge = th.words
    variable = lambda name:z.BitVec(name,64,ctx=th.ctx)
    regs = [variable("x"+str(i)) for i in range(31)]
    regs[2:6] = th.words
    sp, entry = variable("sp"), variable("entry")
    valid = z.And(sp & 15 == 0, z.UGE(sp,592), regs[30] & 3 == 0,
                  entry & 3 == 0, z.ULE(entry,2**64-len(code)))
    inner = bridge(code,regs,sp,entry)
    body = execute_arm64_scalar(code[48:],z,th.ctx,inner,sp-16,th.check_time)
    # The fixed LDP restores FP/LR from disjoint bridge slots. The body only
    # touches addresses below its own SP and therefore cannot alter these slots.
    require(body["instructions_executed"] == 41 and body["stack_bytes"] == 80
            and all(-80 <= a["offset"] <= -8 for a in body["memory_accesses"]),
            "inner frame overlap")
    result = body["result"]
    bad = z.Or(body["memory_fault"], body["abi_fault"], body["termination_fault"],
               z.Not(covered), abort, result != expected, result != x*gain+bias-charge)
    proof = solve(z.And(valid,bad),"unsat")
    # Omitting the implicit handle pair shifts the real arguments by two registers.
    wrong = solve(z.And(valid,regs[0]==7,regs[1]==6,x==9,gain==2,bias==0,charge==0,
                        result==18,regs[0]*regs[1]+x-gain==49),"sat")
    w.clean(root)
    return {"schema":"hia.weighted-jni-proof.v1","hepta":w.HEPTA,"aar_sha256":w.AAR_PIN,
            "elf_sha256":digest(raw),"core_sha256":w.CORE,"model_sha256":MODEL,
            "solver_versions":{"z3":z.get_version_string(),"cvc5":cvc5.__version__},
            "instructions":50,"private_stack_assumption":592,"allocated_stack":96,
            "input_registers":["X2","X3","X4","X5"],"disagreement_or_fault":proof,
            "omitted_handles_witness":wrong,"android_loader_proved":False,"art_proved":False}


if __name__ == "__main__":
    print(json.dumps(prove(Path(sys.argv[1]).resolve(),Path(sys.argv[2])),sort_keys=True,indent=2))
