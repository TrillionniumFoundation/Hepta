"""Closed QF_BV obligations. No native execution or link."""
import argparse
import json
from pathlib import Path
import sys

if __package__ in (None,""):
    sys.path.insert(0, str(Path(__file__).resolve().parent))

    from isa import ABI, BV, Circuit, Leaf, app, bv, need
    import subject as s
else:
    from .isa import ABI, BV, Circuit, Leaf, app, bv, need
    from . import subject as s

PRELUDE = ["(set-logic QF_BV)", *(f"(declare-fun {name} () {BV})" for name in ("p","l","u"))]

# Coordinates are instruction categories. Re-decode the modified bytes from zero.
CASES = {
    "minus_zero": ((0, s.Z, 0), 0, 6),
    "half_equal": ((5, s.H, s.H), 5, 4),
    "action_first": ((6, s.ONE+1, 0), 7, 6),
    "bounds_first": ((0, s.ONE+1, 0), 6, 8),
}


def change(code, leaf, test):
    out = bytearray(code)

    def site(label, index=0):
        return [pc for pc,_,tag in leaf.trace if tag==label][index]

    if leaf.abi=="arm":
        if test=="minus_zero":
            pc = site("csel.0")
            mask, new = 31<<5, 1<<5  # XZR -> X1
        elif test=="half_equal":
            pc = site("csel.11")
            mask, new = 15<<12, 13<<12  # LT -> LE
        elif test=="action_first":
            pc = site("csinc.9")
            mask, new = 15<<12, 8<<12   # LS -> HI
        else:
            pc = site("ccmp.9")
            word = int.from_bytes(code[pc:pc+4],"little")
            mask, new = 31<<16, ((word>>5)&31)<<16  # Compare the first bound with itself.
        word = int.from_bytes(code[pc:pc+4],"little")
        out[pc:pc+4] = ((word & ~mask) | new).to_bytes(4,"little")
    else:
        old,index,new = {"minus_zero":(0,0,4), "half_equal":(13,0,15),
                         "action_first":(7,0,2), "bounds_first":(2,-1,7)}[test]
        pc = site(f"cmov.{old}", index)
        need(out[pc+2]==0x40+old, "x86 condition")
        out[pc+2] = 0x40+new
    need(out!=code, "unchanged control")
    return bytes(out), pc


def disagreement(actual, expected):
    return app("or", *(app("distinct", actual, item) for item in expected))


def cases():
    data = s.files()
    bodies, cores = s.bodies(data), s.cores(data)
    base = Circuit("core")
    rules = s.rule(base)
    expected = [s.translate_core(base, cores[k]) for k in (29,27)]
    common = [*PRELUDE, *base.rows]
    tests = {"core_rule":("unsat", [], disagreement(rules, expected), {})}
    for index, (name,(plan,abi,count)) in enumerate(s.BODIES.items()):
        code = bodies[name]
        circuit = Circuit(f"b{index}")
        leaf = Leaf(circuit, abi)
        result = leaf.translate(code)
        need(len(leaf.trace)==count, "decoded count")
        observation = dict(abi=abi, plan=plan, text_sha256=s.sha(code), bytes=len(code),
                           instructions=count, input_gprs=list(map(leaf.name, ABI[abi][0])),
                           output=leaf.name(0), written=sorted(map(leaf.name, leaf.written)),
                           allowed=sorted(map(leaf.name, leaf.permitted)))
        tests[name] = ("unsat",circuit.rows,disagreement(result,[rules,*expected]),observation)
        for j,(fault,(args,correct,wrong)) in enumerate(CASES.items()):
            mutated, pc = change(code,leaf,fault)
            bad = Circuit(f"m{index}e{j}")
            candidate = Leaf(bad,abi)
            other = candidate.translate(mutated)
            need(len(candidate.trace)==count and candidate.written==leaf.written, "control coverage")
            same = [app("=",x,bv(value)) for x,value in zip(("p","l","u"),args,strict=True)]
            good = [app("=",x,bv(correct)) for x in [rules,*expected,result]]
            witness = app("and", *same, *good, app("=",other,bv(wrong)),
                          app("distinct",result,other))
            control = dict(pc=pc, mutated_sha256=s.sha(mutated),
                           args=[f"{x:016x}" for x in args], correct=correct, mutated=wrong)
            tests[name+"_"+fault] = ("sat",[*circuit.rows,*bad.rows],witness,control)
    need(len(tests)==31, "proof inventory")
    return common, tests


def render(common, tests, select=None):
    if select:
        need(select in tests, "unknown obligation")
    lines = list(common)
    for name,(_,definitions,formula,_) in tests.items():
        if select and name!=select:
            continue
        lines.append("; " + name)
        if not select:
            lines.append("(push 1)")
        lines.extend(definitions)
        lines.extend(("(assert "+formula+")","(check-sat)"))
        if not select:
            lines.append("(pop 1)")
    return ("\n".join(lines)+"\n").encode("ascii")


def index(common, tests):
    results = []
    for name,(expected,_,_,record) in tests.items():
        row = dict(test=name, expected=expected,
                   standalone_sha256=s.sha(render(common,tests,name)), **record)
        results.append(row)
    return dict(schema="hia.interval-smt.v1", qfbv_sha256=s.sha(render(common,tests)),
                inputs=s.PINS, tests=results, equivalence_input_bits=192,
                equivalence_unrestricted=True, controls_fixed_inputs=True,
                expected_unsat=7, expected_sat=24, solver_invoked=False, native_execution=False)


def check(tests, data):
    actual = data.decode("ascii").splitlines()
    need(len(actual)==len(tests), "solver result count")
    for (name,(expected,*_)),status in zip(tests.items(),actual,strict=True):
        need(expected==status, "unexpected solver result at " + name)
    return dict(actual=actual, sat=actual.count("sat"), unsat=actual.count("unsat"))


def main():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--smt2", action="store_true", help="incremental SMT-LIB batch")
    group.add_argument("--one", metavar="TEST", help="one self-contained QF_BV script")
    group.add_argument("--check", action="store_true", help="compare stdin status lines only")
    args = parser.parse_args()
    common, tests = cases()
    if args.smt2 or args.one is not None:
        if args.one is not None and args.one not in tests:
            parser.error("unknown obligation")
        sys.stdout.buffer.write(render(common, tests, args.one))
    else:
        report = index(common,tests)
        if args.check:
            raw = sys.stdin.buffer.read(1025)
            need(len(raw)<=1024,"unexpected output size")
            report["external_statuses"] = check(tests,raw)
        print(json.dumps(report, indent=2, sort_keys=True))


if __name__=="__main__":
    main()
