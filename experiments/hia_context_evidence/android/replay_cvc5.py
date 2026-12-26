"""Recheck the fixed linked JNI query. This performs no device execution."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import cvc5 as c


def check():
    src = Path(__file__).with_name("linked.smt2").read_bytes()
    pin = sha256(src).hexdigest()
    if c.__version__ != "1.3.1" or pin != "007aff1e0724a855618b1f61d47344f3ae0d7a975ba0411d731b00d94b3aab1a":
        raise ValueError("unexpected version or formula")
    solver = c.Solver()
    solver.setLogic("QF_BV")
    solver.setOption("tlimit-per", "15000")
    parser = c.InputParser(solver)
    parser.setStringInput(c.InputLanguage.SMT_LIB_2_6, src.decode("ascii"), "jni")
    seen = Counter()
    while True:
        command = parser.nextCommand()
        if command.isNull():
            break
        name = command.getCommandName()
        if seen["check-sat"] or name not in ("declare-fun", "assert", "check-sat"):
            raise ValueError("unexpected command")
        seen[name] += 1
        if name != "check-sat" and command.invoke(solver, parser.getSymbolManager()) != "":
            raise ValueError("unexpected response")
    if seen["assert"] != 1 or seen["check-sat"] != 1:
        raise ValueError("missing query")
    answer = str(solver.checkSat())
    if answer != "unsat":
        raise ValueError("disagreement or incomplete")
    return {"solver": "cvc5", "version": c.__version__, "query_sha256": pin, "result": answer}


if __name__ == "__main__":
    print(json.dumps(check(), sort_keys=True))
