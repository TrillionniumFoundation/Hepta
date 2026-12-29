"""Recalculate matched display, first-call, action and shared ledgers from the raw clocks."""
from collections import Counter
from hashlib import sha1, sha256
import json
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
TIMING = "0d2a0f58af65a052f951a55bd48f416d9a80340d"
RECEIPT = "65bb4d28500ff13be7ae0eea7e8ebe925200265507dec0843d4929a54604de25"
ENGINES = ["hia", "gxx", "clangxx", "rustc"]
METHODS = ["original", "python_last", "hia", "hia_context", "gxx", "gxx_context",
           "clangxx", "clangxx_context", "rustc", "rustc_context"]
JOBS = {"same": ["source_fusion"]*10, "rotating": ["bitmap_gate", "probe_header", "source_fusion", "pretty_core"]*5,
        "changes": [f"revision_{i:02}" for i in range(10)]}
TESTS = {"warm_display_pass": ("display", "warm"), "warm_action_pass": ("action", "warm"),
         "source_cold_pass": ("action", "cold_both"), "installed_pass": ("action", "cold_hia_only")}


def require(cond, msg):
    if not cond:
        raise ValueError(msg)


def wire(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()


def read(name):
    raw = (HERE/name).read_bytes()
    obj = json.loads(raw)
    require(raw == wire(obj), "canonical "+name)
    return obj, sha256(raw).hexdigest()


def check_design(rows, n):
    for start in range(0, len(rows), n):
        block = rows[start:start+n]
        positions = Counter((i, k) for row in block for i, k in enumerate(row))
        transitions = Counter((a, b) for row in block for a, b in zip(row, row[1:]))
        require(all(sorted(row) == list(range(n)) for row in block) and len(positions) == n*n and
                len(transitions) == n*(n-1) and set(positions.values()) == set(transitions.values()) == {1},
                "balanced even design")


def cost(row, fees, suffix):
    def boot(c):
        return fees[c]["bind_ns"]+fees[c]["close_ns"]
    def build(c):
        return boot(c)+fees[c]["build_ns"]
    def duration(c):
        return row[c+suffix]
    h = duration("hia")
    return {k: dict(warm=duration(k)-h, ready_images=duration(k)+boot(k)-(h+boot("hia")),
                    cold_both=duration(k)+build(k)-(h+build("hia")), cold_hia_only=duration(k)-(h+build("hia")))
            for k in ENGINES[1:]}


def verify_panel(panel, examples, fees):
    rows = panel["rows"]
    check_design(rows, 10)
    order = JOBS[panel["job"]]
    series = {name: [] for name in METHODS}
    stages = Counter()
    routes = {name: Counter() for name in METHODS}
    prev = None
    for key, seq, samples in zip(order, rows, panel["values"], strict=True):
        item = examples[key]
        cached = item["compact"] == prev
        expected = "equal" if cached else "child" if item["compact_bytes"] >= 16384 else "python"
        choices = ["original", "equal" if cached else "python"]+["child", expected]*4
        for k, (elapsed, form, selected, moved) in zip(seq, samples, strict=True):
            name = METHODS[k]
            require(type(elapsed) is int and type(form) is int and 0 < form <= elapsed and
                    selected == choices[k] and type(moved) is int and moved == 0, "sample")
            series[name].append(elapsed)
            stages[name] += form
            routes[name][selected] += 1
        prev = item["compact"]
    total = {k: sum(v) for k, v in series.items()}
    first = {k: v[0] for k, v in series.items()}
    matched = {strategy: {window: cost(row, fees, suffix)
                          for window, row in (("display", stages), ("action", total), ("first", first))}
               for strategy, suffix in (("always", ""), ("context", "_context"))}
    host = {k: total[k]-total["hia_context"]-sum(fees["hia"].values()) for k in METHODS[:2]}
    return dict(action_ns=total, display_ns=stages, first_ns=first, routes=routes, matches=matched,
                cold_vs_python_ns=host)


def audit(seed, driver, fixture):
    report, raw = read(f"pretty-match-{seed}.json")
    score, summary = read(f"pretty-match-{seed}.score.json")
    require(report["driver"] == driver and report["qualified"] == RECEIPT and report["seed"] == score["seed"] == seed and
            report["arms"] == METHODS and wire(report["score"]) == wire(score) and report["jobs"] == JOBS, "identity")
    fees = report["costs"]
    require(fees == score["costs"] and set(fees) == set(ENGINES) and
            all(set(v) == {"build_ns", "bind_ns", "close_ns"} and
                all(type(t) is int and t > 0 for t in v.values()) for v in fees.values()), "costs")
    fixture_bytes = report["examples"]
    require(len({d["compact"] for d in fixture_bytes.values()}) == 14 and
            all(fixture_bytes[k] == v for k, v in fixture["examples"].items()), "fixture identities")
    measured = report["inventory_ns"]+report["fixture_ns"]+sum(sum(assoc.values()) for assoc in fees.values())
    triage = report["tiny_panel"]
    tiny = {k: [] for k in ENGINES}
    check_design(triage["rows"], 4)
    require(len(triage["rows"]) == 32, "diagnostic count")
    for row, values in zip(triage["rows"], triage["values"], strict=True):
        for k, (elapsed, moved) in zip(row, values, strict=True):
            require(type(elapsed) is int and elapsed > 0 and moved == 0, "diagnostic")
            tiny[ENGINES[k]].append(elapsed)
            measured += elapsed
    require({k: median(v) for k, v in tiny.items()} == score["tiny_median_ns"], "diagnostic median")
    names = [a+"/"+j for a in ("normalize", "import-assembly") for j in JOBS]
    observed = [r["action"]+"/"+r["job"] for r in report["panels"]]
    require(sorted(observed) == sorted(names) == sorted(score["panels"]), "panel identities")
    sums = Counter()
    checks = {name: [] for name in TESTS}
    details = {}
    for name, panel in zip(observed, report["panels"], strict=True):
        item = verify_panel(panel, fixture_bytes, fees)
        require(wire(item) == wire(score["panels"][name]), "all ledger fields "+name)
        measured += sum(item["action_ns"].values())
        sums.update(item["action_ns"])
        ctx = item["matches"]["context"]
        details[name] = {c: dict(display_ns=ctx["display"][c]["warm"],
                                 outside_display_ns=ctx["action"][c]["warm"]-ctx["display"][c]["warm"],
                                 **ctx["action"][c]) for c in ENGINES[1:]}
        if panel["job"] != "same":
            for test, (window, level) in TESTS.items():
                checks[test].extend(ctx[window][c][level] for c in ENGINES[1:])
    total_bytes = 20*sum(fixture_bytes[k]["display_bytes"] for items in JOBS.values() for k in items)
    require(score["shared_context_ns"] == cost(sums, fees, "_context") and score["cpu_changes"] == 0 and
            score["calls"] == 800 and score["display_bytes"] == total_bytes and
            score["experiment_ns"] == report["experiment_ns"] >= measured, "full extent")
    require(all(len(v) == 12 and score[k] is (min(v) > 0) for k, v in checks.items()), "four predicates")
    return dict(raw=raw, score=summary, details=details,
                positive_of_12={k: sum(t > 0 for t in v) for k, v in checks.items()})


def main():
    payload = (HERE/"time_pretty_controls.py").read_bytes()
    require(sha1(b"blob "+str(len(payload)).encode()+b"\0"+payload).hexdigest() == TIMING, "driver pin")
    fixture, pin = read("pretty-control-qualified.json")
    require(pin == RECEIPT, "qualification")
    runs = {str(s): audit(s, sha256(payload).hexdigest(), fixture) for s in (721401, 721402)}
    print(wire(dict(schema="hepta.hia.pretty-control.audit.v1", runs=runs,
                    scope="Closed recorded panels only. Positive counts are descriptive and never replace "
                          "the preregistered all-positive criteria.")).decode(), end="")


if __name__ == "__main__":
    main()
