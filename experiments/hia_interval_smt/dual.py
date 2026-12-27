"""Check each generated standalone query in two fresh solver instances."""
import argparse
import json
from pathlib import Path
import sys

if __package__ in (None,""):
    sys.path.insert(0, str(Path(__file__).resolve().parent))

    import prove
    from isa import need
    from subject import sha
else:
    from . import prove
    from .isa import need
    from .subject import sha


def z3_check(z3, script):
    terms = z3.parse_smt2_string(script)
    need(len(terms)==1, "one assertion")
    solver = z3.SolverFor("QF_BV")
    solver.set(timeout=30000)
    solver.add(terms[0])
    return str(solver.check())


def cvc5_check(cvc5, script):
    solver = cvc5.Solver()
    solver.setOption("tlimit-per","30000")
    parser = cvc5.InputParser(solver)
    parser.setStringInput(cvc5.InputLanguage.SMT_LIB_2_6, script, "interval")
    manager = parser.getSymbolManager()
    lines = []
    while True:
        cmd = parser.nextCommand()
        if cmd.isNull():
            break
        reply = cmd.invoke(solver, manager)
        if reply:
            lines.extend(reply.splitlines())
    need(len(lines)==1, "one cvc5 reply")
    return lines[0]


def main():
    p = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    p.add_argument("--provers", type=Path, help="trusted directory of both Python wheels")
    args = p.parse_args()
    if args.provers is not None:
        sys.path.insert(0, str(args.provers.resolve(strict=True)))
    import z3
    import cvc5
    need(z3.get_version()==(4,15,4,0) and cvc5.__version__=="1.3.1", "solver versions")
    common, tests = prove.cases()
    report = prove.index(common,tests)
    report.update(solver_invoked=True, z3="4.15.4.0", cvc5="1.3.1", standalone=True)
    for row in report["tests"]:
        script = prove.render(common, tests, row["test"])
        need(sha(script)==row["standalone_sha256"], "query identity")
        row["z3"] = z3_check(z3, script.decode("ascii"))
        row["cvc5"] = cvc5_check(cvc5, script.decode("ascii"))
        need(row["z3"]==row["cvc5"]==row["expected"], "unexpected result at "+row["test"])
    need(prove.index(*prove.cases())==prove.index(common,tests), "input drift")
    print(json.dumps(report, sort_keys=True, indent=2))


if __name__=="__main__":
    main()
