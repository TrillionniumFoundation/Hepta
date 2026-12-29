"""Recompute compact preflight ledgers and test its acceptance subset with an independent JSON reader."""
from collections import Counter
from hashlib import sha1, sha256
from itertools import product
import json
from pathlib import Path
import random
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
QUALIFIED = "e33cea4daa634d16a8e6e990913aea42f026904ee604a40809bf22f11dfc70d5"
TIMING = "cf2e106507baf436954a7e2cc0f3a2646d99c118"
CANDIDATE = "d91e1516b22af17fd64691ee60b16c21bc131db9"
PRIMARY = ("fresh_medium", "fresh_large")
GROUPS = ("fresh_small", *PRIMARY, "old_medium", "old_large", "spaces", "truncated", "assembly")
COLUMNS = ("install", "setup", "read", "admit", "display", "release", "restore", "child")


def need(ok, message):
    if not ok:
        raise ValueError(message)


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)+"\n").encode()


def read(name):
    data = (HERE/name).read_bytes()
    item = json.loads(data)
    need(canonical(item) == data, "canonical record "+name)
    return item, sha256(data).hexdigest()


def classify_checks():
    from pretty_preflight import confirms

    def unique(pairs):
        if len(dict(pairs)) != len(pairs):
            raise ValueError("duplicate")
        return dict(pairs)

    def unsupported(token):
        raise ValueError("noninteger")

    def admitted(text, nodes, depth):
        try:
            document = json.loads(text, object_pairs_hook=unique, parse_float=unsupported,
                                  parse_constant=unsupported)
        except ValueError:
            return False
        stack = [(document, 0)]
        while stack:
            item, at = stack.pop()
            nodes -= 1
            if nodes < 0 or at > depth:
                return False
            if type(item) in (list, dict):
                children = item if type(item) is list else item.values()
                stack.extend((x, at+1) for x in children)
        return True

    def examples():
        for n in range(6):
            for row in product('[]{}":,x-0', repeat=n):
                yield "".join(row), 16, 4
        rng = random.Random(721823)
        for i in range(4096):
            value = {"a": i, str(i): [None, {}, False, True, "[:] {} -0", -i]}
            text = json.dumps(value, separators=(",", ":"))
            yield text, 9, 2
            yield text, 8, 2
            yield text, 9, 1
            pos = rng.randrange(len(text))
            yield text[:pos]+rng.choice('[]{}":,x-0123456789')+text[pos+1:], 64, 8
            yield text[:pos]+text[pos+1:], 64, 8

    counts = Counter()
    for text, n, d in examples():
        before = admitted(text, n, d)
        candidate = confirms(text, n, d)
        # The constructed domain is compact escape-free ASCII. The only space
        # is in a quoted token, unless an edit moves it outside that token.
        need(not candidate or before, "unexpected compact recognition")
        counts["confirmed" if candidate else "declined"] += 1
        counts["reference_accept" if before else "reference_reject"] += 1
    return counts


def expected(seed):
    rng = random.Random(seed)
    for pair in (0, 1):
        groups = list(GROUPS)
        rng.shuffle(groups)
        for group in groups:
            bucket = group.partition("_")[-1] or "medium"
            labels = [f"{bucket}_{n:02}" for n in range(10)]
            rng.shuffle(labels)
            leaders = [0, 1]*5
            rng.shuffle(leaders)
            yield [pair, group, 0, labels, leaders]
            yield [pair, group, 1, labels, [1-x for x in leaders]]


def reconcile(seed, driver, proof, earlier):
    record, raw = read(f"pretty-preflight-{seed}.json")
    score, short = read(f"pretty-preflight-{seed}.score.json")
    need(record["driver"] == driver and record["qualified"] == QUALIFIED and record["seed"] == seed and
         canonical(record["score"]) == canonical(score) and record["fields"] == list(COLUMNS) and
         record["product"] == earlier["products"]["hia"], "record identity")
    selected = proof["selection"]["fixtures"]
    old = earlier["selection"]["fixtures"]
    need(len({row["compact"] for row in [*selected.values(), *old.values()]}) == 60, "disjoint panels")
    sums = {g: {"original": Counter(), "candidate": Counter()} for g in GROUPS}
    clocks = {g: {"action": [], "admit": []} for g in GROUPS}
    orders = Counter()
    total = calls = 0
    for block, wanted in zip(record["blocks"], expected(seed), strict=True):
        need(block["order"] == wanted, "balanced schedule")
        _, group, _, labels, leaders = wanted
        for name, leader, items in zip(labels, leaders, block["rows"], strict=True):
            sample = (old if group.startswith("old_") else selected)[name]
            info = record["examples"][group][name]
            need(sample["compact"] == info["compact"] and sample["blob"] == info["blob"], "fixed snapshot")
            if group != "truncated":
                need(info["error"] is None and info["output"] == sample["output"], "accepted output")
            else:
                need(info["output"] is None and info["error"]["code"] == "E_HIA_FORMAT", "controlled refusal")
            if group not in ("spaces", "truncated"):
                need(info["payload"] == sample["assembly" if group == "assembly" else "compact"], "fixed bytes")
            orders[group, name, leader] += 1
            values = {}
            for arm, (route, moved, elapsed, row) in zip((leader, 1-leader), items, strict=True):
                desired = "refused" if group == "truncated" else "python" if group == "fresh_small" else "child"
                need(type(elapsed) is int and all(type(t) is int and t >= 0 for t in row) and
                     elapsed == sum(row[:-1]) and (row[0] > 0) == (row[6] > 0) == bool(arm)
                     and route == info["route"] == desired and moved == 0 and row[7] <= row[4] and
                     (row[7] != 0) == (desired == "child"), "sample")
                times = dict(zip(COLUMNS, row, strict=True))
                times["action"] = elapsed
                sums[group]["candidate" if arm else "original"].update(times)
                values[arm] = times
                calls += 1
                total += elapsed
            for key in clocks[group]:
                clocks[group][key].append((values[0][key], values[1][key]))
    need(calls == 640 and len(orders) == 160 and set(orders.values()) == {2} and
         record["experiment_ns"] >= total+sum(record["setup_ns"].values()), "complete clock coverage")
    sections = {}
    for group, tracks in clocks.items():
        fields = {}
        passed = True
        for track, pairs in tracks.items():
            deltas = [a-b for a, b in pairs]
            typical = median([b/a for a, b in pairs])
            positive = sum(t > 0 for t in deltas)
            fields[track] = dict(pairs=len(pairs), median_ratio=typical, positive=positive, saved_ns=sum(deltas))
            passed &= typical < 0.95 and positive >= 28 and sum(deltas) > 0
        balance = fields["action"]["saved_ns"]-record["setup_ns"]["candidate_import"]
        sections[group] = dict(**fields, totals_ns=sums[group], after_import_ns=balance,
                               eligible=sum(x["eligible"] for x in record["examples"][group].values()),
                               clears=bool(passed and balance > 0))
    passed = all(sections[name]["clears"] for name in PRIMARY)
    predicted = dict(seed=seed, calls=calls, cpu_changes=0, groups=sections, observed_ns=total,
                     setup_ns=record["setup_ns"], experiment_ns=record["experiment_ns"], primary_pass=passed)
    need(canonical(predicted) == canonical(score), "independent clocks and predicates")
    return dict(raw=raw, score=short, primary_pass=passed, measured_ns=total, pairs=calls//2,
                per_group_after_import_ns={g: v["after_import_ns"] for g, v in sections.items()})


def main():
    for source, pin in (("pretty_preflight.py", CANDIDATE), ("time_pretty_preflight.py", TIMING)):
        payload = (HERE/source).read_bytes()
        need(sha1(b"blob "+str(len(payload)).encode()+b"\0"+payload).hexdigest() == pin, "source "+source)
    proof, fingerprint = read("pretty-preflight-qualified.json")
    old, previous = read("pretty-vector-qualified.json")
    need(fingerprint == QUALIFIED and previous == proof["previous"], "qualifications")
    driver = sha256((HERE/"time_pretty_preflight.py").read_bytes()).hexdigest()
    runs = {str(s): reconcile(s, driver, proof, old) for s in (721801, 721802)}
    sys.stdout.buffer.write(canonical(dict(schema="hepta.hia.compact-intake.audit.v1", runs=runs,
        independent_cases=classify_checks(), scope="Independent finite checks of compact confirmations, recorded "
        "stages and balanced pairs. Native timings and project outputs are observations, not regenerated here.")))


if __name__ == "__main__":
    main()
