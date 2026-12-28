"""Store and audit an exact second receipt using only measured differences."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parent))
from audit import HERE, PIN, need, pin, verify


def canonical(doc):
    return (json.dumps(doc, sort_keys=True, separators=(",", ":"))+"\n").encode()


def reproduce(doc, second):
    # stdout contains the timestamps as well as mapped code, statuses and payload.
    new = deepcopy(doc)
    runs = new["android"]["runs"]
    need(len(runs) == len(second["batches"]), "repeat batch count")
    for r, diff in zip(runs, second["batches"]):
        need(len(r["rows"]) == len(diff["elapsed_ns"]) and r["stdout_sha256"] != diff["stdout_sha256"],
             "separate batch observation")
        r["stdout_sha256"] = diff["stdout_sha256"]
        for row, ns in zip(r["rows"], diff["elapsed_ns"]):
            row["elapsed_ns"] = ns
    need(pin(canonical(new)) == second["sha256"], "second receipt reconstruction")
    verify(new)
    return new


def delta(doc, raw):
    full = json.loads(raw)
    verify(full)
    small = {"sha256": pin(raw), "batches": [
        {"stdout_sha256": batch["stdout_sha256"], "elapsed_ns": [r["elapsed_ns"] for r in batch["rows"]]}
        for batch in full["android"]["runs"]]}
    need(canonical(reproduce(doc, small)) == raw, "only timing and timed stream digests differ")
    return small


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", type=Path, help="Fresh receipt to compare with the retained run")
    parser.add_argument("--reconstruct", type=Path, help="Write reconstructed receipt to a new file")
    opts = parser.parse_args()
    raw = (HERE/"results.json").read_bytes()
    need(pin(raw) == PIN, "first receipt")
    doc = json.loads(raw)
    verify(doc)
    if opts.compare:
        print(canonical(delta(doc, opts.compare.read_bytes())).decode(), end="")
    else:
        diff = (HERE/"second.json").read_bytes()
        need(pin(diff) == "cdd4e2ebc806f5069808869bd176c83c31feb4bbb10271529de13b37f08ff5aa", "repeat observation")
        recovered = reproduce(doc, json.loads(diff))
        if opts.reconstruct:
            with opts.reconstruct.open("xb") as dest:
                dest.write(canonical(recovered))
        print("PASS two independent receipts", pin(canonical(recovered)))
