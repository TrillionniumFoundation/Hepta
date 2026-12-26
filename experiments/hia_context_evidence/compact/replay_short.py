#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Recheck one immutable short selector disagreement formula with cvc5, without running HIA."""
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path

import cvc5

PIN = "b965026cb9e2a1a514d83af77c48de0a5ea96403afb3f59c8cbb34bacf41f0c7"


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


def replay(data):
    if cvc5.__version__ != "1.3.1":
        raise ValueError("expected cvc5 1.3.1")
    if sha256(data).hexdigest() != PIN:
        raise ValueError("query identity mismatch")
    answer = solve(data.decode("ascii"))
    if answer != "unsat":
        raise ValueError("disagreement or incomplete solve")
    return dict(schema="hia.short-selector-cvc5.v1", solver="cvc5", version=cvc5.__version__,
                disagreement=answer, query_sha256=PIN)


if __name__ == "__main__":
    data = Path(__file__).resolve().with_name("short-direct.smt2").read_bytes()
    print(json.dumps(replay(data), indent=2, sort_keys=True))
