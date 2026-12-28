"""Check exact HIA Core block transitions, including mixed words and quote edges."""
import argparse
import json
from pathlib import Path
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from benchmark import require, run, snapshot, vector
import verify
from verify import old, C, P, N, READ, X, z
from check_steps import ONE, ZERO

# The low byte of the carried lane has only one semantic bit, bit 7.
# Quantify over all 256 low bytes and require re-entry to preserve that bound.
PRIOR = z.ZeroExt(56, z.BitVec("prior_mask", 8))
BATCH = {"bulk", "partial", "first_bad", "remainder", "nonempty_tail"}


def inline(blocks):
    """Run the five-block word fragment until a scalar exit or a new word."""
    exits = {}
    checks = []
    visited = set()

    def execute(name, args, path):
        require(name not in visited, "unexpected cycle or join")
        visited.add(name)
        block = blocks[name]
        env = {p["name"]: v for p, v in zip(block["params"], args, strict=True)}
        obligations = []
        for op in block["ops"]:
            out, = op["out"]
            env[out["name"]] = old.expression(op["op"], [env[x] for x in op["args"]],
                                               op["attrs"], out["type"], obligations)
        checks.extend(z.Implies(path, predicate) for predicate in obligations)
        term = block["term"]
        require(term["op"] == "branch", "word fragment requires two-way control flow")
        cond = env[term["cond"]]
        for side, guard in (("then", cond), ("else", z.Not(cond))):
            target = term[side]["target"]
            values = tuple(env[x] for x in term[side]["args"])
            condition = z.And(path, guard)
            if target in BATCH and target != "bulk":
                execute(target, values, condition)
            else:
                require(target not in exits, "unexpected duplicate exit")
                exits[target] = (condition, values)

    execute("bulk", (READ, P, C, PRIOR), z.BoolVal(True))
    require(visited == BATCH, "missing word blocks")
    return exits, checks


def oracle(direct):
    """Sequential grammar. No packed operations or magic-word constants."""
    active = (PRIOR & 128) != 0
    prefix_count = C
    prefix = z.BoolVal(True)
    cases = []
    for i, b in enumerate(X):
        repeat = z.And(active, old.name(b))
        blank = old.among(b, b" \n")
        accepted = z.Or(old.first(b), blank, old.among(b, b"(),-:={}["), repeat)
        after = P+i+1
        quote = z.And(b == 34, z.UGE(N-after, 8)) if direct else b == 34
        cases.append((f"stop{i}", z.And(prefix, z.Not(accepted)), {
            "string_span" if direct else "string": (quote, (READ, after, prefix_count)),
            "symbol": (z.Not(quote), (READ, after, prefix_count, b)),
        }))
        prefix = z.And(prefix, accepted)
        prefix_count = prefix_count + z.If(z.Or(repeat, blank), ZERO, ONE)
        active = old.name(b)
    pos = P+8
    again = z.UGE(N-pos, 8)
    tail = z.And(z.Not(again), pos != N)
    cases.append(("complete", prefix, {
        "bulk": (again, (READ, pos, prefix_count, active)),
        "done": (pos == N, (prefix_count,)),
        "name": (z.And(tail, active), (READ, pos, prefix_count)),
        "tail": (z.And(tail, z.Not(active)), (READ, pos, prefix_count)),
    }))
    return cases


def check_words(blocks, direct):
    exits, bounds = inline(blocks)
    cases = oracle(direct)
    require(set(exits) == set().union(*(set(e) for _, _, e in cases)), "wrong exits")
    premise = z.And(z.ULE(N, run.LIMIT), z.ULE(P, N), z.UGE(N-P, 8))
    rows = []
    cover = z.Or(*(condition for _, condition, _ in cases))
    for label, condition, spec in cases + [("coverage", True, {})]:
        checks = list(bounds) if spec else [cover]
        for target, (guard, values) in exits.items() if spec else ():
            if target not in spec:
                checks.append(z.Not(guard))
                continue
            expected_guard, reference = spec[target]
            checks.append(guard == expected_guard)
            if target != "done":
                cursor = values[1]
                need = {"bulk": 8, "string_span": 8, "tail": 1, "name": 1}.get(target, 0)
                checks.append(z.Implies(guard, z.And(z.ULT(P, cursor), z.ULE(cursor, N),
                                                     z.UGE(N-cursor, need))))
            for i, (actual, expected) in enumerate(zip(values, reference, strict=True)):
                if expected is READ:
                    require(actual is READ, "input loan changed")
                elif target == "bulk" and i == 3:
                    checks.append(z.Implies(guard, z.And(z.ULT(actual, 256),
                                                         ((actual & 128) != 0) == expected)))
                else:
                    checks.append(z.Implies(guard, actual == expected))
        solver = z.SolverFor("QF_BV")
        solver.set(timeout=30000)
        solver.add(premise, condition)
        require(solver.check() == z.sat, "unsatisfiable lane premise")
        solver.add(z.Not(z.And(*checks)))
        query = solver.to_smt2()
        answer = solver.check()
        if answer != z.unsat:
            detail = str(solver.model()) if answer == z.sat else solver.reason_unknown()
            raise ValueError(f"{label} {answer} {detail}")
        rows.append({"case": label, "checks": len(checks), "premise": "sat",
                     "disagreement": str(answer), "query_sha256": run.digest(query.encode())})
    return rows


def check(program, direct):
    function, = program.as_dict()["functions"]
    blocks = {b["id"]: b for b in function["blocks"]}
    refs = verify.contracts()
    refs["tail"] = refs["step"]
    refs["step"] = ((READ, P, C), 1, True, z.UGE(N-P, 8),
                    ("bulk", READ, P, C, ZERO), ("tail", READ, P, C))
    if direct:
        amount, stop = old.first_stop(old.plain)
        after = P + amount + 1
        refs["string_span"] = ((READ, P, C), 8, True, z.And(stop == 34, z.UGE(N-after, 8)),
                               ("bulk", READ, after, C+1, ZERO), ("quote_retry", READ, P, C, amount))
    # Every external edge to bulk is checked to carry exactly zero above.
    # Re-entry from the five-block fragment is checked by check_words.
    refs["bulk"] = ((READ, P, C, PRIOR), 8, True)
    require(function["entry"] == "entry" and set(blocks) == set(refs) | BATCH, "unexpected block set")
    rank = ("entry", "finish_name", "symbol", "skip", "rare", "classify", "alnum", "number",
            "number_next", "digit_span", "short_number", "number_look", "check_name", "name",
            "extend", "name_byte", "content", "escaped", "read_escape", "string", "short_string",
            "string_span", "quote_retry", "string_read", "resume", "step", "bulk", "tail", "wide")
    require(set(rank) | {"done", "bad"} == set(refs) and len(rank) == len(refs)-2, "wrong rank")
    previous = old.RANK
    try:
        old.RANK = rank
        rows = [old.verify(b, refs) for key, b in blocks.items() if key not in BATCH]
    finally:
        old.RANK = previous
    return {"core_sha256": program.sha256, "blocks": rows, "word_blocks": sorted(BATCH),
            "word_cases": check_words(blocks, direct)}


def mutants(assemble):
    """Well-typed mistakes must yield counterexamples, never a timeout or rejection."""
    cases = [
        ("high_byte_alias", "bit.or(v_word,v_slow_lane)", "bit.or(v_ascii7,v_slow_lane)", "stop0"),
        ("dropped_carry", "bit.or(v_advance_mask,prior)", "bit.or(v_advance_mask,v_advance_mask)", "stop1"),
        ("count_past_stop", "bit.and(v_prefix,v_candidates)", "bit.or(v_prefix,v_candidates)", "stop0"),
        ("opening_bounds", 'pbwidth:usize = const() {"value":8}', 'pbwidth:usize = const() {"value":7}', "stop0"),
        ("closing_bounds", 'qmin:usize = const() {"value":8}', 'qmin:usize = const() {"value":7}', "string_span"),
    ]
    rows = []
    for label, before, after, location in cases:
        source = vector.replace(vector.source(direct=True), before, after)
        program = assemble(source)
        try:
            check(program, direct=True)
        except ValueError as error:
            if not str(error).startswith(location+" sat "):
                raise
        else:
            raise ValueError("missed mutation " + label)
        rows.append({"mutation": label, "core_sha256": program.sha256,
                     "disagreement": "sat", "case": location})
    return rows


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--results", type=Path, default=HERE / "results")
    args = parser.parse_args()
    report = json.loads((args.results / "measurements.json").read_bytes())
    require(report["revision"] == run.REV, "wrong snapshot")
    with tempfile.TemporaryDirectory(dir=HERE) as scratch:
        tree, _ = snapshot(Path(scratch), core_only=True)
        sys.path.insert(0, str(tree))
        from hepta.hia_agent_assembly import assemble_program
        checked = {}
        for name in ("compact", "direct"):
            text = vector.source(direct=name == "direct")
            program = assemble_program(text)
            identity = report["build"]["variants"][name]
            require(identity["source_sha256"] == run.digest(text.encode())
                    and identity["core_sha256"] == program.sha256, "measured candidate changed")
            checked[name] = check(program, name == "direct")
        print(json.dumps({"solver": z.get_version_string(), "revision": run.REV,
                          "scope": "Core transitions, buffer bounds, shifts and cursor progress",
                          "whole_program_equivalence": False, "machine_code_refinement": False,
                          "checker_sha256": {p.name: run.digest(p.read_bytes()) for p in
                                              map(Path, (__file__, old.__file__, verify.__file__))},
                          "checked": checked, "negative_controls": mutants(assemble_program)}, indent=2))


if __name__ == "__main__":
    main()
