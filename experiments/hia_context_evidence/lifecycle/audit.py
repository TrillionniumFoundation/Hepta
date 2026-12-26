"""Recompute one lifecycle comparison from the four frozen inputs, without native execution."""
from collections import Counter
import json
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE / "cache")]
import run as exp
import run_cache as cached

PINS = dict(fresh="c9b585823ac643a92ff229499f00c74ab8824114afdd3819b8953e7c7cf741d3",
            cache="7f2c1b615c720ea878d675fd667d90e2f592161a9367863a6ecbb44498df02bd")
PHASES = ("selection_ns", "prepare_ns", "checks_ns", "invoke_ns", "close_ns")


def aggregate(groups):
    sums = {p: sum(row[p]["total_ns"] for row in groups) for p in arms}
    return dict(pairs=len(groups), total_ns=sums,
                phase_totals_ns={p: {f:sum(row[p][f] for row in groups) for f in PHASES}
                                 for p in arms},
                adaptive_vs={p: dict(delta_ns=sums["adaptive"] - sums[p],
                                      saved_percent=round(100*(1-sums["adaptive"]/sums[p]), 3),
                                      paired_wins=sum(row["adaptive"]["total_ns"] < row[p]["total_ns"]
                                                      for row in groups),
                                      median_paired_delta_ns=median(
                                          row["adaptive"]["total_ns"]-row[p]["total_ns"] for row in groups))
                             for p in arms[:2]})


def read(folder, name):
    raw = (folder / (name + ".json")).read_bytes()
    return json.loads(raw), rep.digest(raw)


def fresh_choices(folder, d, dh, sel):
    cal, ch = read(folder, "calibration")
    require(cal["design_sha256"] == dh and sel["calibration_sha256"] == ch, "fee chain changed")
    require([[s["case"], s["method"]] for s in cal["samples"]] == d["fee_order"] and
            all(type(s["ns"]) is int and s["ns"] > 0 for s in cal["samples"]),
            "calibration sample mismatch")
    fees = exp.bill(cal["samples"])
    require(fees == cal["median_ns"], "wrong fees")
    expected, thresholds = {}, {}
    for case in exp.CASES:
        expected[case] = {}
        for n in range(1, max(exp.HORIZONS)+1):
            args = exp.inputs(rep.costs(first["cases"][case]["samples"]), fees[case], n)
            action = rep.oracle(args)
            if action:
                thresholds.setdefault(case, n)
            if n in exp.HORIZONS:
                expected[case][str(n)] = dict(args=args, action=action, method=exp.METHODS[action])
        thresholds.setdefault(case, None)
    require(rep.wire(sel["choices"]) == rep.wire(expected), "non-oracle selection")
    return cal, [expected[g["case"]][str(g["batches"])] for g in d["groups"]], thresholds


def audit(folder, pinned):
    d, dh = read(folder, "design")
    sel, sh = read(folder, "selection")
    raw, rh = read(folder, "raw")
    require(not pinned or rh == PINS[mode], "raw digest differs")
    reference = cached.design() if reuse else exp.design(first)
    require(rep.wire(reference) == rep.wire(d), "source, design or order changed")
    require(raw["selection_sha256"] == sh, "selection link changed")
    if reuse:
        require(sel["design_sha256"] == dh and sel["calibration_sha256"] == cached.FEE_PIN,
                "design or calibration changed")
        cal = sel
        decisions = cached.choose_stream(d, cached.fees(), rep.oracle)
        require(rep.wire(sel["choices"]) == rep.wire(decisions), "wrong dynamic choice")
    else:
        cal, decisions, thresholds = fresh_choices(folder, d, dh, sel)
    receipt = (rep.HERE / "OBSERVATION.json").read_bytes()
    require(rep.digest(receipt) == exp.SELECTOR_PIN and
            cal["selector_subject"] == json.loads(receipt)["selector"]["subject"] and
            raw["matched_all_final_live_mappings"] is True and
            raw["adoption_authorized"] is False and raw["general_speedup_established"] is False,
            "selector or scope mismatch")
    alive = {(k,p):set() for k in exp.CASES for p in arms}
    builds, groups, batch_count = Counter(), [], 0
    for block, decision, rows in zip(d["groups"], decisions, raw["groups"], strict=True):
        case, n = block["case"], block["batches"]
        require([r["policy"] for r in rows] == block["order"], "wrong arm order")
        for r in rows:
            p = r["policy"]
            m = ("direct", "leaf_v2", decision["method"])[arms.index(p)]
            require(r["method"] == m and
                    r["checksum_each"] == first["cases"][case]["batch_checksum"],
                    "unexpected method or checksum")
            require(len(r["batch_ns"]) == n and all(type(t) is int and t > 0 for t in r["batch_ns"])
                    and sum(r["batch_ns"]) <= r["invoke_ns"], "bad invocation measurements")
            require(all(type(r[k]) is int and r[k] >= 0 for k in PHASES) and
                    sum(r[k] for k in PHASES) == r["total_ns"], "lifecycle totals changed")
            loaded = alive[case,p]
            build = m != "direct" and m not in loaded
            builds[p] += int(build)
            if reuse:
                require(r["built"] is build, "unaccounted build")
                if build:
                    loaded.add(m)
                require(sorted(r["released"]) == (sorted(loaded) if block["final"] else []),
                        "unaccounted release")
                if block["final"]:
                    loaded.clear()
            batch_count += n
        groups.append((case, n, {r["policy"]:r for r in rows}))
    require(not any(alive.values()), "unclosed candidate")
    mixed = aggregate([g for _, _, g in groups])
    result = dict(schema="hia.lifecycle-summary.v1", raw_sha256=rh, mode=mode,
                  timed_arms=len(groups)*3, batches=batch_count, calls_excluding_checks=batch_count*exp.BATCH,
                  decisions=Counter(d["method"] for d in decisions), fresh_builds=builds,
                  mixed=mixed, additional_selector_setup_ns=cal["selector_cold_ns"],
                  horizons={str(h):aggregate([g for _, n, g in groups if n == h]) for h in exp.HORIZONS},
                  kernels={k:aggregate([g for case, _, g in groups if case == k]) for k in exp.CASES})
    if not reuse:
        calibration = sum(s["ns"] for s in cal["samples"])
        result.update(predicted_first_nonkeep_within_64_batches=thresholds,
                      additional_calibration_ns=calibration,
                      mixed_adaptive_with_selector_setup_and_calibration_ns=(
                          mixed["total_ns"]["adaptive"] + cal["selector_cold_ns"] + calibration))
    return result


if __name__ == "__main__":
    if len(sys.argv) not in (3, 4) or sys.argv[2] not in PINS:
        raise SystemExit("audit.py CLEAN_HEPTA fresh|cache [NEW_RECORDS_DIRECTORY]")
    root = Path(sys.argv[1]).resolve()
    exp.pin(root)
    sys.path.insert(0, str(root))
    from experiments.hia_plan_selection import replay as rep
    exp.rep = cached.rep = rep
    require = cached.require = rep.require
    first = cached.first = rep.read_record(rep.FIRST)
    mode = sys.argv[2]
    reuse = mode == "cache"
    arms = cached.ARMS if reuse else exp.ARMS
    packaged = len(sys.argv) == 3
    folder = (cached.HERE if reuse else HERE) / "observations" if packaged else Path(sys.argv[3])
    print(json.dumps(audit(folder, packaged), sort_keys=True, indent=2, allow_nan=False))

