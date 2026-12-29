"""Derive an offline display cost profile from two previously published intake sessions."""
from hashlib import sha1, sha256
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from audit_pretty_intake import QUALIFIED, TIMING, ENGINES, wire, read, check, verify

TIMES = {721901: "28a17c6c99cc6fa95da03f79f6417a46a88d4fdbf72e3f0a2a0754277661d16e",
         721902: "40e102f4f4677f6df254212db54d9552d6772721a546d1b7aa61a12ddabe0144"}


def medians(report, band):
    samples = {key: {} for key in ENGINES}
    for block in report["blocks"]:
        group, _, labels, orders = block["schedule"]
        if group != "main":
            continue
        for label, order, row in zip(labels, orders, block["values"], strict=True):
            if label.partition("_")[0] != band:
                continue
            for i, (_, _, _, action, fields) in zip(order, row, strict=True):
                engine, mode = report["main"][i]
                if mode == "agent":
                    samples[engine].setdefault(label, []).append((action, fields[6]))
    for rows in samples.values():
        check(len(rows) == 10 and all(len(v) == 4 for v in rows.values()), "medians")
    # Preserve half-nanoseconds exactly. Only round signed gains down at the end.
    def twice(values):
        a, b, c, d = sorted(values)
        return b+c
    return {engine: {key: (twice(x for x, _ in items), twice(y for _, y in items))
                     for key, items in group.items()} for engine, group in samples.items()}


def credits(reports, band):
    tables = [medians(report, band) for report in reports]
    credit = {k: {} for k in ENGINES}
    for current in ENGINES:
        for target in ENGINES:
            display, action = [], []
            for observed in tables:
                ordinary = observed[current]
                diffs = [observed[target][key] for key in ordinary]
                display += [old[1]-other[1] for old, other in zip(ordinary.values(), diffs, strict=True)]
                per_file = sorted(old[0]-other[0] for old, other in zip(ordinary.values(), diffs, strict=True))
                action.append(per_file[2])
            credit[current][target] = min(*display, *action)//2
    return credit


def build():
    proof, signature = read("pretty-intake-qualified.json")
    driver = (HERE/"time_pretty_intake.py").read_bytes()
    check(signature == QUALIFIED and sha1(b"blob "+str(len(driver)).encode()+b"\0"+driver).hexdigest() == TIMING,
          "qualification")
    reports = []
    for seed, digest in TIMES.items():
        report, key = read(f"pretty-intake-{seed}.json")
        check(key == digest and verify(seed, proof, sha256(driver).hexdigest())["raw"] == key, "raw and score")
        reports.append(report)
    host = reports[0]["before"]
    check(all(r[when]["model"] == host["model"] and r[when]["affinity"] == [1]
              for r in reports for when in ("before", "after")), "fixed CPU")
    setup = {k: max(sum(r["costs"][k].values()) for r in reports) for k in ENGINES if k != "python"}
    setup["python"] = 0
    return dict(schema="hepta.hia.pretty-offer.profile.v1", engines=list(ENGINES), model=host["model"],
                affinity=[1], timings=[TIMES[s] for s in TIMES], images=proof["images"],
                experiments_ns=sum(r["experiment_ns"] for r in reports), maximum_setup_ns=setup,
                credit_ns={band: credits(reports, band) for band in ("medium", "large")},
                scope="Past local display and action clocks per file, not a guaranteed bound on future calls. "
                      "Trained before single-pass admission, which can change action costs.")


if __name__ == "__main__":
    sys.stdout.buffer.write(wire(build())+b"\n")
