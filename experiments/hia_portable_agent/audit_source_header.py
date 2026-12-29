"""Audit recorded header-session charges and split the algorithm and native effects."""
from collections import Counter
from hashlib import sha1, sha256
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
QUALIFIED = "15cd8ea3f59a2672423139a0143ddb140c9703d3ac1734f4ad866e9f79fa7fe2"
TIMING = "6a9ff11a16504f0cf1a4fedb7ebdffa001939d95"
TREE = "23b69e6a46105c3ea88e4c7c2d635ca41656e84c"
MANIFEST = "2f23f92babf6f8e5ee67b182838fcafd65ec601507a9b5395b66d1a0055246ea"
PY = ["find", "fast", "content", "prefix", "identity"]
FOREIGN = ["gxx_direct", "gxx_vector", "clangxx_direct", "clangxx_vector", "rustc_direct", "rustc_vector"]
STRATEGIES = ["original", *PY, "hia", *FOREIGN, "context", *(c+"_reuse" for c in FOREIGN)]
CHANGES = {"one": [611]*20, "stable": [611]+[0]*59, "edits": [611]+[40]*59, "refresh": [611]*60}


def require(cond, name):
    if not cond:
        raise ValueError(name)


def wire(obj):
    return (json.dumps(obj, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()


def read(name):
    raw = (HERE/name).read_bytes()
    obj = json.loads(raw)
    require(wire(obj) == raw, "canonical record")
    return obj, sha256(raw).hexdigest()


def timing(panel):
    rows = panel["order"]
    changes = CHANGES[panel["job"]]
    require(len(rows) == len(changes) and [r["changed"] for r in panel["rows"]] == changes,
            "request sequence")
    for start in range(0, len(rows), 20):
        block = rows[start:start+20]
        slots = Counter((pos, x) for row in block for pos, x in enumerate(row))
        adj = Counter((x, y) for row in block for x, y in zip(row, row[1:]))
        require(all(sorted(row) == list(range(20)) for row in block) and
                len(slots) == 400 and len(adj) == 380 and set(slots.values()) == set(adj.values()) == {1},
                "balanced scheduling")
    clocks = {name: [] for name in STRATEGIES}
    for order, values in zip(rows, panel["values"], strict=True):
        for k, (ns, moved) in zip(order, values, strict=True):
            require(type(ns) is int and ns > 0 and type(moved) is int and moved == 0, "time sample")
            clocks[STRATEGIES[k]].append(ns)
    return clocks


def audit(seed, driver):
    report, raw = read(f"header-{seed}.json")
    score, summary = read(f"header-{seed}.score.json")
    require(report["seed"] == score["seed"] == seed and report["qualified"] == QUALIFIED
            and report["driver"] == driver and report["tree"] == TREE and report["manifest"] == MANIFEST
            and report["arms"] == STRATEGIES and wire(report["score"]) == wire(score), "experiment identity")
    setup = report["build_ns"]+report["postcheck_ns"]
    charged = setup+report["tree_fixture_ns"]+report["controls_fixture_ns"]
    require(setup == score["setup_ns"] and 0 < setup < report["experiment_ns"], "setup")
    require(sorted(p["job"] for p in report["panels"]) == sorted(CHANGES), "coverage")
    shared, result = Counter(), {}
    cold, python, other = [], [], []
    for panel in report["panels"]:
        job = panel["job"]
        df = score["jobs"][job]
        series = timing(panel)
        total = {k: sum(v) for k, v in series.items()}
        reuse = job in ("stable", "edits")
        key = "hia_reuse" if reuse else "hia"
        guards = panel["decisions"]
        require(len(guards) == (20 if job == "one" else 1)
                and all(k == key and type(t) is int and t > 0 for k, t in guards), "selection")
        guard = sum(t for k, t in guards)
        charged += guard+sum(total.values())
        selected = total["context"]+guard
        warm_ns = {k: v-selected for k, v in total.items() if k != "context"}
        cold_ns = {k: v-len(guards)*setup for k, v in warm_ns.items()}
        matching = [k+"_reuse" if reuse else k for k in FOREIGN]
        observed = dict(selected=key, elapsed_ns=total, decision_ns=guard, warm_ns=selected,
                        cold_ns=selected+setup*len(guards), warm_net_ns=warm_ns, cold_net_ns=cold_ns,
                        matching=matching, requests=len(CHANGES[job]), source_bytes=sum(
                            r["size"] for r in panel["rows"]), native_rows=sum(CHANGES[job]),
                        fallback_rows=sum(r["fallback"] for r in panel["rows"]),
                        native_batches=sum(n > 0 for n in CHANGES[job]), original_ratio=selected/total["original"])
        require(wire(df) == wire(observed), "whole session ledger "+job)
        if job != "one":
            shared.update(warm_ns)
            cold.append(cold_ns["original"])
            python.extend(warm_ns[k] for k in PY)
            other.extend(warm_ns[k] for k in matching)
        same = "identity" if reuse else "fast"
        best_py = min(PY, key=total.get)
        best_native = min(matching, key=total.get)
        result[job] = dict(matched_python=same, original_to_python_ns=total["original"]-total[same],
                           python_to_warm_context_ns=warm_ns[same], warm_vs_original_ns=warm_ns["original"],
                           best_python=best_py, warm_vs_best_python_ns=warm_ns[best_py],
                           best_foreign=best_native, warm_vs_best_foreign_ns=warm_ns[best_native],
                           context_minus_direct_hia_ns=selected-total["hia"],
                           records_packed=observed["native_rows"], bytes_packed=64*observed["native_rows"],
                           records_deferred=observed["fallback_rows"], records_reused=len(CHANGES[job])*611
                           -observed["native_rows"])
    require({k: value-setup for k, value in shared.items()} == score["shared_long_net_ns"], "one shared build")
    require(report["experiment_ns"] == score["experiment_ns"] >= charged and score["cpu_changes"] == 0
            and score["batches"] == 4000 and score["file_results"] == 2444000, "measurement extent")
    tests = dict(cold_original_pass=min(cold) > 0, warm_python_pass=min(python) > 0,
                 warm_matched_pass=min(other) > 0)
    require(all(score[k] is v for k, v in tests.items()), "predicates")
    return dict(raw=raw, score=summary, results=result, tests=tests)


def main():
    driver = (HERE/"time_source_header.py").read_bytes()
    require(sha1(b"blob "+str(len(driver)).encode()+b"\0"+driver).hexdigest() == TIMING, "driver")
    require(read("header-qualified.json")[1] == QUALIFIED, "receipt")
    report = dict(schema="hepta.hia.header-probe.audit.v1",
                  scope="Recomputed ledgers and observed differences. The decomposition uses fast Python "
                        "for full refresh and identity for reuse. It cannot assign hardware causality "
                        "or authenticate historical clocks.",
                  runs={str(seed): audit(seed, sha256(driver).hexdigest()) for seed in (721201, 721202)})
    print(wire(report).decode(), end="")


if __name__ == "__main__":
    main()
