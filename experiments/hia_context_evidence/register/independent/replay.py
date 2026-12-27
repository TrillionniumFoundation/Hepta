#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Recheck two fixed equivalence checks and a positive counterexample with cvc5, without running HIA."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import cvc5

PINS = {
    "compact": {
        "query_sha256": "0ce5f69f96a42cff6e5b76e0c27fde0130be3c01ec73545b4113c5777fdca975",
        "result": "unsat"
    },
    "counterexample": {
        "query_sha256": "3f36afea974228d6026f7e4ff6278aecc33c8a3dc463f26607e498076973b9ae",
        "result": "sat"
    },
    "register": {
        "query_sha256": "724d8aa75edad268b9c106242f0edde36ed39f99acd7dedc79461f2c997eeeec",
        "result": "unsat"
    }
}


def solve(source):
    solver = cvc5.Solver()
    solver.setLogic("QF_BV")
    solver.setOption("tlimit-per", "60000")
    parser = cvc5.InputParser(solver)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6, source, "selector")
    commands = Counter()
    while True:
        command = parser.nextCommand()
        if command.isNull():
            break
        name = command.getCommandName()
        if commands["check-sat"] or name not in ("declare-fun", "assert", "check-sat"):
            raise ValueError("unexpected command")
        commands[name] += 1
        if name != "check-sat" and command.invoke(solver, parser.getSymbolManager()) != "":
            raise ValueError("unexpected solver response")
    if commands != Counter({"declare-fun": 6, "assert": 1, "check-sat": 1}):
        raise ValueError("incomplete query")
    return str(solver.checkSat())


def checked(name, data):
    if cvc5.__version__ != "1.3.1":
        raise ValueError("expected cvc5 1.3.1")
    pin = PINS[name]
    if sha256(data).hexdigest() != pin["query_sha256"]:
        raise ValueError("query identity mismatch")
    answer = solve(data.decode("ascii"))
    if answer != pin["result"]:
        raise ValueError("unexpected or incomplete proof result: "+name)
    return dict(result=answer, query_sha256=pin["query_sha256"])


def replay(folder):
    results = {name:checked(name, (folder / (name+".smt2")).read_bytes()) for name in PINS}
    return dict(schema="hia.register-independent-cvc5.v1", solver="cvc5",
                version=cvc5.__version__, queries=results)


if __name__ == "__main__":
    print(json.dumps(replay(Path(__file__).resolve().parent), indent=2, sort_keys=True))
