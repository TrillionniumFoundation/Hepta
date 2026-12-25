"""Check a single frozen loop's Core step cost and explicit arithmetic obligations.

Assume successful allocation, the documented VM tick cost and the original
input. This is not a bound on physical time or generated machine code.
"""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys

import z3 as z

PIN = "31ee3bf8893e77efc850dc32b4e14b85afbb7fac"
FIXTURE = "formal/cfg_borrow_trace_cases/loop_reborrow.hepta"
SOURCE = "535334bd6ed94b94a94c6db84967118110cc8d1970f3785a75b81fda665bee43"
VM = "db118314608168799a0d2c1210cec04ba38981a329e8da6cf4debcd07b267aa0"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def check(repo):
    raw = (repo / FIXTURE).read_bytes()
    require(subprocess.check_output(["git", "-C", repo, "rev-parse", "HEAD"]).decode().strip() == PIN
            and sha256(raw).hexdigest() == SOURCE
            and sha256((repo / "hepta/hia_program_runtime.py").read_bytes()).hexdigest() == VM,
            "wrong loop or tick model")
    sys.path.insert(0, str(repo))
    from hepta.hia_program import verify_program, execute_program
    from hepta.hia_program_runtime import HIAProgramBudgetExceeded
    program = verify_program(raw)
    fn, = program.as_dict()["functions"]
    blocks = {b["id"]: b for b in fn["blocks"]}
    require(fn["name"] == "loop_reborrow" and set(blocks) == {"entry", "header", "body", "exit"},
            "frozen CFG")
    b = blocks["body"]
    require([o["op"] for o in b["ops"]] == ["borrow.read", "borrow.read", "buffer.load",
            "buffer.load", "loan.end", "loan.end", "buffer.store", "int.add.wrap"]
            and b["term"]["target"] == "header" and blocks["header"]["ops"][0]["op"] == "compare.lt"
            and blocks["header"]["term"]["then"]["target"] == "body"
            and blocks["header"]["term"]["else"]["target"] == "exit", "loop structure")
    # Every operation and terminator costs one tick, plus a single entry tick.
    costs = {k: 1 + len(v["ops"]) for k, v in blocks.items()}
    overhead = 1 + costs["entry"] + costs["header"] + costs["exit"]
    per_iter = costs["header"] + costs["body"]
    limit = (1_000_000 - overhead) // per_iter
    require((overhead, per_iter, limit) == (14, 11, 90907), "unexpected budget")
    n, k = z.Ints("n counter")
    domain = z.And(n >= 0, n < 2**32)
    active = z.And(domain, k >= 0, k < n)
    more = (k + 1) % (2**32)
    violation = {
        "counter_no_wrap": z.And(active, more != k + 1),
        "decreasing_distance": z.And(active, z.Or(n - more < 0, n - more >= n - k)),
        "exit_counter": z.And(domain, k >= 0, k <= n, z.Not(k < n), k != n),
        "budget_boundary": z.And(domain, z.Xor(n <= limit, overhead + per_iter * n <= 1_000_000)),
    }
    queries = {}
    for key, pred in violation.items():
        solver = z.Solver()
        solver.set(timeout=5000)
        solver.add(pred)
        outcome = solver.check()
        require(outcome == z.unsat, key)
        queries[key] = str(outcome)
    samples = []
    for count in (0, 1, 2, limit, limit + 1):
        try:
            answer = execute_program(program, fn["name"], [count])
        except HIAProgramBudgetExceeded as exc:
            require(count == limit + 1 and exc.code == "steps" and exc.report["steps"] == 1_000_001,
                    "unexpected stop")
            samples.append({"n": count, "stop": exc.code, "observed": exc.report["steps"]})
            continue
        resources = answer["resources"]
        require(count <= limit and answer["status"] == "returned" and answer["values"] == [7]
                and answer["steps"] == overhead + per_iter * count
                and resources["loans_started"] == resources["loans_ended"] == 1 + 2 * count
                and resources["live_owners"] == resources["live_local_loans"] == 0, "resource or value")
        samples.append({"n": count, "observed": answer["steps"], "return": 7,
                        "loans_ended": resources["loans_ended"]})
    return {"hepta": PIN, "file": FIXTURE, "source": SOURCE, "vm": VM, "core": program.sha256,
            "driver": sha256(Path(__file__).read_bytes()).hexdigest(), "costs": costs,
            "base": overhead, "per_iteration": per_iter, "max_default_iterations": limit,
            "z3": z.get_version_string(), "arithmetic_queries": queries, "samples": samples,
            "machine_execution_authorized": False, "allocation_success_assumed": True}


if __name__ == "__main__":
    print(json.dumps(check(Path(sys.argv[1]).resolve()), sort_keys=True, indent=2))
