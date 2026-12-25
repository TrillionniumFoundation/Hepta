"""Check two guards extracted from the self-host compiler authoring source.

The model starts after both resource arguments are known live with the same
root, permission tracking enabled and a resolved direct call. It assumes
consistent variable lookup for repeated SSA IDs. This checks local expressions,
not the source-to-machine translation, liveness analysis or runtime.
"""
import ast
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import z3 as z

PIN = "31ee3bf8893e77efc850dc32b4e14b85afbb7fac"
SOURCE = "02d0ac3cd1cc05b98df61f53c437e5b657b761b5ed5c911c07c08778f0eaec54"


def require(test, why):
    if not test:
        raise ValueError(why)


def translate(node, env):
    if isinstance(node, ast.Name):
        return env[node.id]
    if isinstance(node, ast.Constant) and type(node.value) is int:
        return z.BitVecVal(node.value, 64)
    if isinstance(node, ast.BoolOp) and isinstance(node.op, (ast.And, ast.Or)):
        op = z.And if isinstance(node.op, ast.And) else z.Or
        return op(*(translate(item, env) for item in node.values))
    if isinstance(node, ast.Compare) and len(node.ops) == 1:
        left, right = translate(node.left, env), translate(node.comparators[0], env)
        if isinstance(node.ops[0], ast.Eq):
            return left == right
        if isinstance(node.ops[0], ast.NotEq):
            return left != right
        if isinstance(node.ops[0], ast.GtE):
            return z.UGE(left, right)
    raise ValueError("unmodelled expression")


def check(repo):
    require(subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"], text=True).strip() == PIN,
            "unexpected source")
    src = (repo / "tools/generate_hia_selfhost.py").read_bytes()
    require(sha256(src).hexdigest() == SOURCE, "unexpected guard source")
    lines = src.decode().splitlines()

    def guard(prefix, failure):
        (i,) = [i for i, line in enumerate(lines) if line.strip().startswith("if " + prefix)]
        require(lines[i + 1].strip() == failure and lines[i].endswith(":"), "failure site")
        return lines[i].strip()[3:-1]

    formal = guard("typ != formal", "fail(w, 25)")
    pair = guard("(actual >= 7 or prior >= 7)", "return fail(w, 62)")
    a, b, p, q, x, y, v, w = z.BitVecs("actual prior param prior_param callee caller v other", 64)
    consistent = z.Implies(v == w, a == b)
    roots = z.And(consistent, z.UGE(a, 6), z.ULE(a, 9), z.UGE(b, 6), z.ULE(b, 9))

    def matches(actual, param):
        tree = ast.parse(formal, mode="eval").body
        return z.Not(translate(tree, dict(typ=actual, formal=param, x=x, caller=y)))

    def permit(expr):
        tree = ast.parse(expr, mode="eval").body
        ok = z.Not(translate(tree, dict(actual=a, prior=b, current_param=p, prior_param=q,
                                        v=v, other=w, callee=x, caller=y)))
        return z.And(matches(a, p), matches(b, q), ok)

    allowed = permit(pair)
    old_read = z.And(a == 6, b == 6, p == 6, q == 6)
    new_read = z.And(a == 7, b == 7, v == w, x != y, p == 6, q == 6)
    claims = {
        "single_argument_exact_or_nonself_shared": z.Xor(matches(a, p),
            z.Or(a == p, z.And(a == 7, p == 6, x != y))),
        "same_root_exact_set": z.And(roots, z.Xor(allowed, z.Or(old_read, new_read))),
        "no_shared_write_or_owned_formal": z.And(roots, allowed, z.Or(p != 6, q != 6)),
        "no_duplicate_owner": z.And(roots, allowed, z.Or(z.UGE(a, 8), z.UGE(b, 8))),
        "no_self_downgrade": z.And(roots, allowed, x == y, z.Or(a != p, b != q)),
        "no_new_distinct_descriptors": z.And(roots, allowed, v != w, z.Not(old_read)),
        "old_reads_kept": z.And(roots, old_read, z.Not(allowed)),
        "new_reads_admitted": z.And(roots, new_read, z.Not(allowed)),
    }

    def solve(claim, expected):
        solver = z.Solver()
        solver.set(timeout=5000)
        solver.add(claim)
        state = solver.check()
        require(state == expected, "unexpected solver result " + str(state))
        return str(state)

    tests = {name: solve(claim, z.unsat) for name, claim in claims.items()}
    # Independently remove the permission gate on each argument. Demand the
    # mixed write/read witness in the corresponding argument order.
    controls = {}
    for name, first, second in (("current_param", 7, 6), ("prior_param", 6, 7)):
        term = " or " + name + " != 6"
        require(pair.count(term) == 1, "guard mutation")
        bad = permit(pair.replace(term, ""))
        witness = z.And(roots, a == 7, b == 7, v == w, x != y, p == first, q == second)
        controls[name] = solve(z.And(witness, bad, z.Not(allowed)), z.sat)
    return {"hepta": PIN, "source": SOURCE, "driver": sha256(Path(__file__).read_bytes()).hexdigest(),
            "z3": z.get_version_string(), "formal_guard": formal, "pair_guard": pair,
            "counterexample_queries": tests, "relaxed_guard_controls": controls,
            "scope": "two local guards, resolved live same-root resource pair, tracking enabled",
            "compiler_correctness_proved": False}


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]).resolve()), sort_keys=True, indent=2))
