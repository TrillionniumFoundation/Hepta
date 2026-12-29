"""Replay pins, case inventory, fixed schema bounds and native transition observations."""
from collections import Counter
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from prepare import driver
from gate import NAMES, TOOL, words
from vectors import cases


def need(test, reason):
    if not test:
        raise ValueError(reason)


def get(name, digest):
    raw = (HERE / name).read_bytes()
    need(sha256(raw).hexdigest() == digest, name)
    return json.loads(raw)


def stable(record):
    data = deepcopy(record)
    windows = data["crash_windows"]
    events = [r["event"] for r in windows] + [data["unknown_invocation"]["kill_event"]]
    for event in events:
        need(type(event["pid"]) is int and event["pid"] > 0, "fixture process")
        del event["pid"]
    for run in data["concurrent_acquisition"]:
        ids = run["lease_ids"]
        need(len(ids) == 6 and len(set(ids)) == 1 and ids[0].startswith("lease-"), "lease identity")
        del run["lease_ids"]
    return data


def check_trial(run, original, fixture):
    updated = stable(run)
    baseline = stable(original)
    baseline["fixture"] = fixture
    counts = baseline["parent"]
    expected = (12, 1, 1, 9, 6, 4, 9, 9, 8)
    need(len(NAMES) == len(expected) and sum(expected) == counts["writes"] == 59, "invocation count")
    counts.update({"guard_" + k: n for k, n in zip(NAMES, expected)})
    counts["statements"] += sum(expected)
    counts["sent"] += sum(expected)
    need(updated == baseline, "lifecycle or transaction counter drift")


def verify_vectors():
    report = get("vectors.json", "db7955d1b06d8abf81f3dfe2b4c4103dd9f00b004b8ededb288d5a1661ad8bcb")
    digest, counts, accepted = sha256(), Counter(), 0
    for name, code, data in cases():
        counts[name] += 1
        digest.update(words(len(data), code, code) + data)
        accepted += int(code != 0)
    need(report == {"image": TOOL, "accepted": 15, "refused": 564,
                    "cases": counts, "sha256": digest.hexdigest()}, "vector evidence")
    need(accepted == 15 and sum(counts.values()) == 579, "case totals")


def main():
    product = (HERE / "gate.hepta").read_bytes()
    need(sha256(product).hexdigest() == "2ccb86f9792b7865bc84d5e69c6abe8349196c1feff971d5c98d55720df38987",
         "HIA assembly")
    blocks = [line for line in product.splitlines() if line.startswith(b"block ")]
    need(blocks and max(b.count(b",") + 1 for b in blocks) <= 16, "block capacity")
    fixture = {k: sha256(v).hexdigest() for k, v in driver()}
    verify_vectors()
    for name, product_pin, original_pin in (
        ("amd.json", "5722461562b4520806170d01399e87aee62e73d9384b5576b9b8a747cc57ff35",
         "46dd119ed7c5c4869ea4fcaad4243bc56dcabaf095fdd2ac410aa8a5a51bd08c"),
        ("intel.json", "ad8a9a619ce096c07c1f1a23b8f77d8ba47ec5f5d31bbcec1ce95209d01076d0",
         "54e3e2e039ea63689b9f16655a733e9d36fc13f953af483dbfeda6ece8550c2e"),
    ):
        trial = get(name, product_pin)
        previous = get("../hia_store_owners/" + name, original_pin)
        check_trial(trial, previous, fixture)
        for change in ("guard_acquire", "guard_complete", "statements", "sent"):
            copy = deepcopy(trial)
            copy["parent"][change] -= 1
            try:
                check_trial(copy, previous, fixture)
            except ValueError:
                continue
            raise AssertionError(change)
    verify_rollback()
    print("Verified two native trials, nine transitions, five transactional refusals and 579 vector cases")


def verify_rollback():
    report = get("rollback.json", "e6ac15152bfa0a5029ef743c73a7029308d4094997e11566d69991d030c9ef20")
    need(report == {
        "refusals": ["replaced binding", "replaced terminal receipt", "two state changes with ordinary release",
                     "removed terminal call", "backward invocation"],
        "reopened": True, "statements": 154, "calls": 1, "active_after_close": 0, "native_opens": 2,
    }, "transaction refusals")


if __name__ == "__main__":
    main()
