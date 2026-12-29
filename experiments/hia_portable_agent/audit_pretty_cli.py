"""Independent replay of display and action-body clocks, without loading the application."""
from collections import Counter
from hashlib import sha1, sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
TIMING = "f64f8ccb284fe9d613a8c3c3cb6dd811a0844dc9"
RECEIPT = "692f5ef0ebc8edc66cb2281f1d20b1bfb6bc16e1791220f6c892d9edcf21fac6"
ARMS = ("original", "no_sort", "python_last", "hia", "context")
ACTIONS = ("normalize", "import-assembly")
JOBS = {"same": ["source_fusion"]*10,
        "rotating": ["bitmap_gate", "probe_header", "source_fusion", "pretty_core"]*5,
        "changes": [f"revision_{n:02}" for n in range(10)]}


def check(cond, name):
    if not cond:
        raise ValueError(name)


def wire(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()


def read(name):
    raw = (HERE/name).read_bytes()
    doc = json.loads(raw)
    check(wire(doc) == raw, name)
    return doc, sha256(raw).hexdigest()


def verify_panel(obs, fixtures, setup):
    timings = {k: [] for k in ARMS}
    display = Counter()
    routes = {k: Counter() for k in ARMS}
    names = JOBS[obs["job"]]
    for start in range(0, len(names), 10):
        block = obs["order"][start:start+10]
        slots = Counter((pos, n) for order in block for pos, n in enumerate(order))
        pairs = Counter((x, y) for order in block for x, y in zip(order, order[1:]))
        check(all(sorted(row) == list(range(5)) for row in block) and
              len(slots) == 25 and len(pairs) == 20 and set(slots.values()) == set(pairs.values()) == {2},
              "five-arm balance")
    previous = None
    for name, order, row in zip(names, obs["order"], obs["values"], strict=True):
        info = fixtures[name]
        for index, (total, part, choice, moved) in zip(order, row, strict=True):
            method = ARMS[index]
            check(type(total) is int and type(part) is int and 0 < part <= total and moved == 0, "sample")
            equal = previous == info["compact"]
            expected = {"original": "original", "no_sort": "python",
                        "python_last": "equal" if equal else "python", "hia": "hia",
                        "context": "equal" if equal else "hia" if info["compact_bytes"] >= 16384 else "python"}
            check(choice == expected[method], "route")
            timings[method].append(total)
            display[method] += part
            routes[method][choice] += 1
        previous = info["compact"]
    actions = {k: sum(v) for k, v in timings.items()}
    first = {k: v[0] for k, v in timings.items()}
    ledgers = {}
    for method in ARMS[-2:]:
        check(routes[method]["hia"] > 0, "uses formatter")
        def difference(values, cost):
            return {k: v-(values[method]+cost) for k, v in values.items()}
        ledgers[method] = dict(fee_ns=setup, warm_ns=difference(actions, 0), cold_ns=difference(actions, setup),
                               display_net_ns=difference(display, setup), first_net_ns=difference(first, setup))
    return dict(action_ns=actions, display_ns=display, first_ns=first, routes=routes, ledgers=ledgers)


def audit(seed, driver, receipt):
    report, raw = read(f"pretty-{seed}.json")
    score, summary = read(f"pretty-{seed}.score.json")
    check(report["driver"] == driver and report["qualified"] == RECEIPT and report["jobs"] == JOBS
          and report["arms"] == list(ARMS) and score["seed"] == report["seed"] == seed
          and wire(report["score"]) == wire(score), "record pins")
    setup = report["build_ns"]+report["close_ns"]
    charged = setup+report["fixture_ns"]
    expected = [a+"/"+j for a in ACTIONS for j in JOBS]
    keys = [panel["action"]+"/"+panel["job"] for panel in report["panels"]]
    check(sorted(keys) == sorted(expected) and sorted(score["panels"]) == sorted(expected), "coverage")
    fixtures = report["examples"]
    check(len({d["compact"] for d in fixtures.values()}) == 14 and
          all(fixtures[k] == v for k, v in receipt["examples"].items()), "examples")
    shared = {k: -setup for k in ARMS[:3]}
    items = {}
    stages, whole, strong = [], [], []
    for key, obs in zip(keys, report["panels"], strict=True):
        row = verify_panel(obs, fixtures, setup)
        check(wire(row) == wire(score["panels"][key]), "all balances "+key)
        charged += sum(row["action_ns"].values())
        ledger = row["ledgers"]["context"]
        for k in shared:
            shared[k] += ledger["warm_ns"][k]
        margins = ledger["cold_ns"]
        stage = ledger["display_net_ns"]["original"]
        if obs["job"] != "same":
            stages.append(stage)
            whole.append(margins["original"])
            strong.extend((margins["python_last"], margins["no_sort"]))
        items[key] = dict(display_net_ns=stage, action_net_ns=margins["original"],
                          remaining_difference_ns=margins["original"]-stage,
                          first_net_ns=ledger["first_net_ns"]["original"],
                          vs_python_last_ns=margins["python_last"], vs_no_sort_ns=margins["no_sort"],
                          unconditional_ns=row["ledgers"]["hia"]["cold_ns"]["original"])
    displayed = sum(fixtures[k]["display_bytes"] for seq in JOBS.values() for k in seq)*len(ACTIONS)*len(ARMS)
    check(setup == score["setup_ns"] and score["calls"] == 400 and displayed == score["display_bytes"]
          and report["experiment_ns"] == score["experiment_ns"] >= charged and score["cpu_changes"] == 0
          and shared == score["shared_net_ns"], "coverage and shared setup")
    tests = dict(display_pass=min(stages) > 0, action_pass=min(whole) > 0, strong_pass=min(strong) > 0)
    check(all(score[k] is v for k, v in tests.items()), "predicates")
    return dict(raw=raw, score=summary, results=items, tests=tests, shared_net_ns=shared)


def main():
    driver = (HERE/"time_pretty_cli.py").read_bytes()
    check(sha1(b"blob "+str(len(driver)).encode()+b"\0"+driver).hexdigest() == TIMING, "driver")
    receipt, oid = read("pretty-qualified.json")
    check(oid == RECEIPT, "receipt")
    runs = {str(s): audit(s, sha256(driver).hexdigest(), receipt) for s in (721301, 721302)}
    print(wire(dict(schema="hepta.hia.pretty-cli.audit.v1", runs=runs,
                    scope="Observed time outside rendering includes admission and state management. "
                          "This accounting does not attribute its variation to the formatter.")).decode(), end="")


if __name__ == "__main__":
    main()
