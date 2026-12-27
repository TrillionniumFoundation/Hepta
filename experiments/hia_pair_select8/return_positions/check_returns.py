"""Regression matrix for scalar return operands that use different local names."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE.parents[2]), str(HERE.parent / "order_classes")]
from check_order import classify, sources
from hepta.hia_optimization import (DEFAULT_POLICY, SCALAR_CFG_PROFILE, checker_identity,
                                    verify_optimization)
from hepta.hia_program import verify_program


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def solve(left, right, expected, policy=None):
    verify_program(left)
    verify_program(right)
    r = verify_optimization(left, right, policy)
    require(r["status"] == expected, (expected, r["status"], r["reason"]))
    if expected == "verified":
        require(r["obligations"] and all(o["result"] == "unsat" for o in r["obligations"]), "no proof")
    if expected == "rejected":
        require(r["obligations"][-1]["result"] == "sat", "no distinguishing model")
    return r


def program(doc, version):
    d = deepcopy(doc)
    d["schema"] = "hepta.hia.program.v" + str(version)
    if version < 9:
        del d["exports"]
    return d


def matrix(corpus, version):
    counts = Counter()
    pairs = {}
    names = 0
    for i, (a, u) in corpus.items():
        for j, (b, v) in corpus.items():
            left, right = program(a, version), program(b, version)
            outcome = "verified" if u == v else "rejected"
            r = solve(left, right, outcome)
            require(r["profile"] == SCALAR_CFG_PROFILE, "wrong profile")
            step, = r["obligations"]
            first, second = [p["functions"][0]["blocks"][0]["term"]["values"] for p in (left, right)]
            require(step["observed"] == first and step.get("candidate_observed", first) == second,
                    "return operand receipt")
            names += "candidate_observed" in step
            counts[outcome] += 1
            pairs[i + "/" + j] = (step["result"], step["smt2_sha256"])
    require(counts == {"verified": 50, "rejected": 146} and names == 50, "matrix size")
    raw = json.dumps(pairs, sort_keys=True, separators=(",", ":")).encode()
    return {"counts": dict(counts), "different_return_names": names,
            "matrix_sha256": sha256(raw).hexdigest(),
            "direct_projection": pairs["0100/x"], "wrong_projection": pairs["0100/y"]}


def returns(doc, *args):
    d = deepcopy(doc)
    fn = d["functions"][0]
    fn["returns"] = ["u32"] * len(args)
    fn["blocks"][0]["term"]["values"] = list(args)
    return d


def operation(op, args, name, typ="u32", **attrs):
    return {"op": op, "args": args, "attrs": attrs, "out": [{"name": name, "type": typ}]}


def controls(corpus):
    base, x, y = [corpus[k][0] for k in ("0100", "x", "y")]
    seen = {}

    def record(label, a, b, expect, **limits):
        r = solve(a, b, expect, {**DEFAULT_POLICY, **limits} if limits else None)
        seen[label] = {"status": r["status"], "reason": r["reason"],
                       "results": [o["result"] for o in r["obligations"]]}

    record("same_operations_wrong_return", x, y, "rejected")
    record("mixed_return", returns(base, "result", "y"), returns(x, "x", "y"), "verified")
    record("duplicate_return", returns(base, "result", "result"), returns(x, "x", "x"), "verified")
    record("return_swap", returns(x, "x", "y"), returns(x, "y", "x"), "rejected")
    record("return_repeat_error", returns(x, "x", "y"), returns(x, "x", "x"), "rejected")
    record("cross_schema", program(x, 8), x, "unknown")
    record("legacy_unchanged", program(x, 7), program(y, 7), "unknown")
    record("deadline", base, x, "timeout", timeout_ms=0)
    record("obligation_limit", base, x, "unknown", max_obligations=0)
    record("operation_limit", base, x, "unknown", max_scalar_operations=1)

    def scalar(typ, name):
        d = returns(x, name)
        fn = d["functions"][0]
        fn["returns"] = [typ]
        for place in (fn, fn["blocks"][0]):
            for arg in place["params"]:
                arg["type"] = typ
        return d

    record("unit", scalar("unit", "x"), scalar("unit", "y"), "verified")
    record("bool", scalar("bool", "x"), scalar("bool", "y"), "rejected")
    record("signed", scalar("i64", "x"), scalar("i64", "y"), "rejected")
    record("signature", scalar("unit", "x"), scalar("u8", "x"), "unknown")

    def traps(ops, name):
        d = returns(base, name)
        d["functions"][0]["effects"] = ["trap"]
        d["functions"][0]["blocks"][0]["ops"].extend(ops)
        return d

    div = operation("int.div.checked", ["x", "y"], "div")
    add = operation("int.add.checked", ["x", "x"], "add")
    record("same_trap", traps([div], "result"), traps([div], "x"), "verified")
    record("removed_dead_trap", traps([add, div], "result"), traps([add], "x"), "rejected")
    record("trap_order", traps([add, div], "result"), traps([div, add], "x"), "rejected")

    def calls(term, names=("x", "y"), callee="x"):
        d = returns(x, term)
        d["functions"][0]["blocks"][0]["ops"] = [
            operation("call", list(names), "called", function="inner"),
            operation("bit.or", ["called", "called"], "alias")]
        function = returns(x, callee)["functions"][0]
        function["name"] = "inner"
        d["functions"].append(function)
        return d

    record("call_alias", calls("called"), calls("alias"), "verified")
    record("call_result", calls("called"), calls("y"), "rejected")
    record("call_argument_order", calls("called"), calls("called", ("y", "x")), "unknown")
    record("different_callee", calls("called"), calls("called", callee="y"), "rejected")

    def resource(name):
        d = program(returns(x, name), 8)
        fn = d["functions"][0]
        for place in (fn, fn["blocks"][0]):
            place["params"].append({"type": "readbuf", "name": "input"})
        return d

    record("resource_skeleton", resource("x"), resource("y"), "unknown")
    return seen


def run():
    corpus = {}
    for key, source in sources():
        label, doc, signature = classify(source)
        require(label == key, key)
        corpus[key] = doc.as_dict(), signature
    controls_report = controls(corpus)
    versions = {str(v): matrix(corpus, v) for v in (8, 9)}
    return {"schema": "hia.scalar-position-regression.v1", "checker": checker_identity(),
            "driver": sha256(Path(__file__).read_bytes()).hexdigest(),
            "order_checker": sha256((HERE.parent / "order_classes/check_order.py").read_bytes()).hexdigest(),
            "matrices": versions, "controls": controls_report, "production_installed": False}


if __name__ == "__main__":
    print(json.dumps(run(), indent=2, sort_keys=True))
