"""Recalculate stage splits and matched SIMD results as data, using only Python 3.10+."""
from collections import Counter
from hashlib import sha1, sha256
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from audit_pretty_controls import METHODS, ENGINES, JOBS, cost, check_design, read, require, wire

QUALIFIED = "7e6285d75d3f0e478a9f3b1b5027aba988c3fbb1871a7797f41c93856b1b6817"
PINS = {"time_pretty_vector.py": "2d163acf38a30566d108d30fd4b883ecc59dbfe3",
        "audit_pretty_controls.py": "b4c802a119b3fd875500841a04e12760b1023289",
        "pretty_vector.py": "6556455b263c7d767a849442fcc14ae070f2fe19",
        "pretty_vector.cc": "72f1b82382a83a5257de8a0f8bfc0127607a9b6b",
        "pretty_vector.rs": "1fc648a68733820c09411dc6f7d0c5269e22e7b8"}
PHASES = ["setup", "read", "admit", "render", "release", "inside_child"]
TRACKS = {"warm_display": ("display", "warm"), "warm_action": ("action", "warm"),
          "source_cold": ("action", "cold_both"), "installed": ("action", "cold_hia_only")}
BANDS = {b: [f"{b}_{i:02}" for i in range(10)] for b in ("small", "medium", "large")}
FRESH = BANDS["medium"]+BANDS["large"]
JOURNEYS = {**JOBS, "medium": BANDS["medium"], "large": BANDS["large"], "mixed": []}
for i in range(5):
    JOURNEYS["mixed"].extend([BANDS["small"][2*i], BANDS["medium"][i],
                              BANDS["medium"][i], BANDS["small"][2*i+1]])


def check_examples(report, proof):
    cases = report["examples"]
    selected = proof["selection"]
    history = selected["prefix"]
    require(len(history) == 52 and [x for x, _ in history] == sorted({x for x, _ in history}),
            "sorted candidate prefix")
    require(set(cases) == {k for job in JOURNEYS.values() for k in job} and len(cases) == 44 and
            len({v["compact"] for v in cases.values()}) == 44 and
            len({v["assembly"] for v in cases.values()}) == 44, "unique snapshots")
    for name, bounds in (("small", (1, 16)), ("medium", (16, 64)), ("large", (64, 160))):
        for key in BANDS[name]:
            doc = selected["fixtures"][key]
            require([doc["blob"], key] in history and doc == cases[key] and
                    0 < doc["source_bytes"] <= 65536 and doc["display_bytes"]+132 <= 1048576 and
                    bounds[0]*1024 <= doc["compact_bytes"] < bounds[1]*1024, "frozen group "+key)
    return cases


def loops(report, score, proof):
    raw, expected = report["loop"], score["loop"]
    require(raw["proof"]["objects"] == proof["objects"] and report["loop_repeats"] == 32,
            "exact objects and count")
    totals, observed, batches = {}, {}, 0
    wall = 0
    for group in raw["groups"]:
        key = group["name"]
        require(key not in observed and len(group["rows"]) == 8, "loop key")
        check_design(group["rows"], 4)
        times = {k: [] for k in ENGINES}
        for row, values in zip(group["rows"], group["values"], strict=True):
            for i, (t, outer, moved) in zip(row, values, strict=True):
                require(type(t) is int and type(outer) is int and 0 < t < outer and moved == 0,
                        "batch clocks")
                times[ENGINES[i]].append(t)
                wall += outer
                batches += 1
        v = {k: median(xs) for k, xs in times.items()}
        totals[key] = v
        diff = {k: v[k]-v["hia"] for k in ENGINES[1:]}
        observed[key] = dict(median_32_ns=v, saved_32_ns=diff)
    require(batches == 1088 and wall <= report["loop_ns"] and
            set(observed) == set(JOBS["rotating"]+FRESH+BANDS["small"]), "all batches")
    summary, details = {}, {}
    for name, keys in (("old", sorted(set(JOBS["rotating"]))), ("small", BANDS["small"]),
                       ("primary", FRESH)):
        parts = {}
        for c in ENGINES[1:]:
            pairs = [(totals[k]["hia"], totals[k][c]) for k in keys]
            ratios = [a/b for a, b in pairs]
            parts[c] = dict(pairs=len(keys), positive=sum(a < b for a, b in pairs),
                            faster2=sum(100*a < 98*b for a, b in pairs),
                            slower2=sum(100*a > 102*b for a, b in pairs),
                            median_ratio=median(ratios), min_ratio=min(ratios), max_ratio=max(ratios))
        details[name] = parts
        summary[name] = {k: sum(item[k] for item in parts.values())
                         for k in ("pairs", "positive", "faster2", "slower2")}
        summary[name]["passed"] = summary[name]["pairs"] == summary[name]["positive"]
    result = dict(fixtures=observed, batches=batches, outer_ns=wall, procedure_ns=report["loop_ns"],
                  cpu_changes=0, summary=summary)
    require(wire(result) == wire(expected), "loop score")
    return details


def single(panel, cases, fees):
    sequence = JOURNEYS[panel["job"]]
    check_design(panel["rows"], len(METHODS))
    durations = {k: [] for k in METHODS}
    phases = {k: Counter() for k in METHODS}
    routes = {k: Counter() for k in METHODS}
    previous = None
    for key, row, values, split in zip(sequence, panel["rows"], panel["values"], panel["stages"], strict=True):
        doc = cases[key]
        equal = previous == doc["compact"]
        ctx = "equal" if equal else "child" if doc["compact_bytes"] >= 16384 else "python"
        policy = ["original", "equal" if equal else "python"]+["child", ctx]*4
        for i, (total, display, route, moved), parts in zip(row, values, split, strict=True):
            name = METHODS[i]
            require(type(total) is int and type(display) is int and 0 < display <= total and
                    moved == 0 and route == policy[i], "matched policy")
            require(len(parts) == 6 and all(type(t) is int and t >= 0 for t in parts) and
                    sum(parts[:5]) == total and display == parts[3] and parts[-1] <= display and
                    (parts[-1] > 0) == (route == "child"), "nested intervals")
            phases[name].update(dict(zip(PHASES, parts, strict=True)))
            durations[name].append(total)
            routes[name][route] += 1
        previous = doc["compact"]
    total = {k: sum(v) for k, v in durations.items()}
    first = {k: v[0] for k, v in durations.items()}
    display = {k: v["render"] for k, v in phases.items()}
    paired = {mode: {label: cost(times, fees, suffix)
                     for label, times in (("first", first), ("action", total), ("display", display))}
              for mode, suffix in (("context", "_context"), ("always", ""))}
    host = {k: total[k]-total["hia_context"]-sum(fees["hia"].values()) for k in METHODS[:2]}
    entry = dict(action_ns=total, first_ns=first, display_ns=display, routes=routes,
                 matches=paired, cold_vs_python_ns=host)
    return entry, phases


def audit(seed, driver, proof):
    report, raw = read(f"pretty-vector-{seed}.json")
    score, summary = read(f"pretty-vector-{seed}.score.json")
    require(report["driver"] == driver and report["qualified"] == QUALIFIED and
            report["seed"] == score["seed"] == seed and report["arms"] == METHODS and
            report["jobs"] == JOURNEYS and report["phases"] == PHASES and
            report["primary"] == ["medium", "large"] and wire(report["score"]) == wire(score), "identity")
    require(all(report[k]["processor"] == 1 and report[k]["affinity"] == [1]
                for k in ("before", "after")), "CPU")
    cases = check_examples(report, proof)
    fees = report["costs"]
    require(report["build_stages"] == score["build_stages"] and fees == score["costs"] and
            set(fees) == set(ENGINES), "build inventory")
    for k, row in fees.items():
        steps = score["build_stages"][k]
        require(set(row) == {"build_ns", "bind_ns", "close_ns"} and
                all(type(x) is int and x > 0 for x in row.values()) and
                set(steps) == set(proof["stages"]) | {"boundary"} and
                all(type(x) is int and x >= 0 for x in steps.values()) and
                sum(steps.values()) == row["build_ns"], "build split")
    measured = sum(sum(v.values()) for v in fees.values())+report["fixture_ns"]+report["inventory_ns"]+report["loop_ns"]
    launch = report["tiny_panel"]
    check_design(launch["rows"], 4)
    tiny = {k: [] for k in ENGINES}
    for row, values in zip(launch["rows"], launch["values"], strict=True):
        for i, (elapsed, moved) in zip(row, values, strict=True):
            require(type(elapsed) is int and elapsed > 0 and moved == 0, "tiny")
            tiny[ENGINES[i]].append(elapsed)
            measured += elapsed
    require(all(len(v) == 32 and median(v) == score["tiny_median_ns"][k] for k, v in tiny.items()),
            "tiny medians")
    primary = {k: Counter() for k in [c+"_context" for c in ENGINES]+METHODS[:2]}
    grouped = {g: Counter() for g in ("old", "primary", "mixed", "all")}
    items = {g: {k: [] for k in TRACKS} for g in ("primary", "old")}
    names, calls, size = [], 0, 0
    for panel in report["panels"]:
        job = panel["job"]
        key = panel["action"]+"/"+job
        names.append(key)
        section = "old" if job in JOBS else "mixed" if job == "mixed" else "primary"
        expected, phases = single(panel, cases, fees)
        require(wire(expected) == wire(score["panels"][key]) and wire(phases) == wire(score["phase_ns"][key]),
                "action split and ledgers")
        measured += sum(expected["action_ns"].values())
        calls += len(METHODS)*len(JOURNEYS[job])
        size += len(METHODS)*sum(cases[k]["display_bytes"] for k in JOURNEYS[job])
        grouped["all"].update(expected["action_ns"])
        grouped[section].update(expected["action_ns"])
        if section == "primary":
            for k in primary:
                primary[k].update(phases[k])
        if section in items and job != "same":
            context = expected["matches"]["context"]
            for label, (period, ledger) in TRACKS.items():
                items[section][label].extend(context[period][c][ledger] for c in ENGINES[1:])
    require(sorted(names) == sorted(a+"/"+j for a in ("normalize", "import-assembly") for j in JOURNEYS)
            and calls == score["calls"] == 1600 and size == score["display_bytes"] and score["cpu_changes"] == 0
            and measured <= report["experiment_ns"] == score["experiment_ns"], "complete sessions")
    for group, values in grouped.items():
        require(cost(values, fees, "_context") == score["shared_context_ns"][group], "shared "+group)
    for group, by_label in items.items():
        for label, values in by_label.items():
            pos = sum(t > 0 for t in values)
            require(len(values) == 12 and dict(positive=pos, passed=pos == 12) == score["criteria"][group][label],
                    "criteria")
    return dict(raw=raw, score=summary, loops=loops(report, score, proof), primary_phases_ns=primary,
                primary_actions_ns={k: grouped["primary"][k] for k in primary}, criteria=score["criteria"])


def main():
    for name, oid in PINS.items():
        raw = (HERE/name).read_bytes()
        require(sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest() == oid, "source "+name)
    proof, fingerprint = read("pretty-vector-qualified.json")
    require(fingerprint == QUALIFIED, "qualification")
    driver = sha256((HERE/"time_pretty_vector.py").read_bytes()).hexdigest()
    runs = {str(s): audit(s, driver, proof) for s in (721601, 721602)}
    sys.stdout.buffer.write(wire(dict(schema="hepta.hia.pretty-vector.audit.v1", runs=runs,
        scope="Saved clocks only. Child intervals overlap render. No compilation or native execution. "
              "Regenerating the original fixture selection requires the full qualification replay.")))


if __name__ == "__main__":
    main()
