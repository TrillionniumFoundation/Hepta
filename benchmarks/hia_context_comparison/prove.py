"""Check the three benchmark return functions over all u64 inputs.

This independent straight-line symbolic evaluation admits only closed u64
arithmetic and branches whose guards reduce to constants. It proves no ELF
properties and is deliberately outside the Agent verification authorities.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import z3
from compare import HERE, CALLS, assemble_program, digest, specialization


def require(condition, reason):
    if not condition:
        raise ValueError(reason)


def evaluate(fn, x):
    require(fn["returns"] == ["u64"] and not fn["effects"]
            and [p["type"] for p in fn["params"]] == ["u64"], "unexpected ABI")
    blocks = {b["id"]: b for b in fn["blocks"]}
    block_id, incoming = fn["entry"], [x]
    for visits in range(1, 65):
        block = blocks[block_id]
        require(all(p["type"] == "u64" for p in block["params"]), "unexpected parameter type")
        values = dict(zip((p["name"] for p in block["params"]), incoming, strict=True))
        for ins in block["ops"]:
            op = ins["op"]
            args = [values[a] for a in ins["args"]]
            out, = ins["out"]
            require(out["type"] == ("bool" if op == "compare.ne" else "u64"), "unexpected output type")
            if op == "const":
                value = z3.BitVecVal(ins["attrs"]["value"], 64)
            elif op == "int.mul.wrap":
                value = args[0] * args[1]
            elif op == "int.add.wrap":
                value = args[0] + args[1]
            elif op == "int.sub.wrap":
                value = args[0] - args[1]
            elif op == "compare.ne":
                value = args[0] != args[1]
            else:
                raise ValueError("unsupported operation " + op)
            values[out["name"]] = value
        term = block["term"]
        if term["op"] == "ret":
            return values[term["values"][0]], visits
        if term["op"] == "jump":
            edge = term
        elif term["op"] == "branch":
            flag = z3.simplify(values[term["cond"]])
            require(z3.is_true(flag) or z3.is_false(flag), "data-dependent control")
            edge = term["then" if z3.is_true(flag) else "else"]
        else:
            raise ValueError("unsupported terminator")
        block_id = edge["target"]
        incoming = [values[a] for a in edge["args"]]
    raise ValueError("control exceeded the observation bound")


def query(left, right):
    solver = z3.SolverFor("QF_BV")
    solver.set(timeout=15000)
    solver.add(left != right)
    return str(solver.check())


def run(report):
    results = json.loads(report.read_bytes())
    for name, expected in results["sources"].items():
        require(digest(HERE / name) == expected, "benchmark source drift")
    raw = (HERE / "kernels.hepta").read_text()
    expanded = specialization(raw)
    x = z3.BitVec("input_word", 64)
    reference = {"add7": x + 7, "quadratic": x * x + 7}
    y = x
    for _ in range(32):
        y = y * y + 7
    reference["iterate"] = y
    observations = {}
    for arm, text in (("canonical", raw), ("v5", raw), ("specialized", expanded)):
        admitted = assemble_program(text)
        core = admitted.as_dict()
        require(admitted.sha256 == results["builds"][arm]["core_sha256"], "wrong benchmark Core")
        require(core["exports"] == list(CALLS) == [f["name"] for f in core["functions"]], "exports")
        rows = {}
        for fn in core["functions"]:
            value, visits = evaluate(fn, x)
            outcome = query(value, reference[fn["name"]])
            require(outcome == "unsat", "return equality not established")
            rows[fn["name"]] = {"visits": visits, "different_return": outcome}
        observations[arm] = rows
    changed = expanded.replace("int.add.wrap(sq31,seven)", "int.add.wrap(sq31,sq31)")
    require(changed != expanded, "control not applied")
    changed_term, _ = evaluate(assemble_program(changed).as_dict()["functions"][-1], x)
    control = query(z3.substitute(changed_term, (x, z3.BitVecVal(0, 64))),
                    z3.substitute(y, (x, z3.BitVecVal(0, 64))))
    require(control == "sat", "control failed to produce a differing value")
    for counter, expected in (("x", "data-dependent control"), ("rounds", "control exceeded")):
        trial = (raw.replace("jump loop(x,rounds)", f"jump loop(x,{counter})")
                 if counter == "x" else raw.replace("const 32", "const 99"))
        try:
            evaluate(assemble_program(trial).as_dict()["functions"][-1], x)
        except ValueError as error:
            require(expected in str(error), "wrong refusal")
        else:
            raise ValueError("unsupported control was accepted")
    return {"schema": "hia.context-comparison.return-model.v1", "benchmark_sha256": digest(report),
            "checker_sha256": digest(Path(__file__)), "solver": z3.get_version_string(),
            "observations": observations, "modified_final_add_at_zero_differs": control,
            "data_dependent_and_over_budget_controls_refused": True,
            "machine_refinement_established": False, "execution_authority": False}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("report", type=Path)
    print(json.dumps(run(parser.parse_args().report), sort_keys=True, indent=2))
