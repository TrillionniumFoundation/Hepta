"""Lossless second Android receipt, permitting only clock and stream-hash deltas."""
from copy import deepcopy
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def need(ok, label):
    if not ok:
        raise ValueError(label)


def canonical(doc):
    return (json.dumps(doc, sort_keys=True, separators=(",", ":"))+"\n").encode()


def measurements(doc):
    return [[r["stdout_sha256"], [i.get("elapsed_ns") for i in r["rows"]] if "rows" in r else [r["scalar_ns"]]]
            for r in doc["device"]["runs"]]


def recover(a, changes):
    out = deepcopy(a)
    runs = out["device"]["runs"]
    need(len(runs) == len(changes), "stream count")
    for run, (stream, times) in zip(runs, changes):
        if run["status"] == 86:
            need(stream == run["stdout_sha256"] and times == [None], "guard terminal")
            continue
        need(run["stdout_sha256"] != stream and all(type(t) is int and 0 < t <= 20000000000 for t in times),
             "independent measured stream")
        run["stdout_sha256"] = stream
        if "rows" in run:
            need(len(times) == len(run["rows"]), "timed calls")
            for row, elapsed in zip(run["rows"], times):
                row["elapsed_ns"] = elapsed
        else:
            run["scalar_ns"], = times
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", type=Path, help="Verify a new results.json from the same replay profile")
    parser.add_argument("--recover", type=Path, help="Reconstitute the retained second receipt")
    args = parser.parse_args()
    sys.path.insert(0, str(HERE))
    import audit
    base = audit.retained()
    if args.compare:
        raw = args.compare.read_bytes()
        other = json.loads(raw)
        audit.verify(other)
        need(canonical(recover(base, measurements(other))) == raw, "unexpected difference")
        print("PASS", audit.pin(raw))
    else:
        delta = (HERE/"second.json").read_bytes()
        need(audit.pin(delta) == audit.SECOND, "second receipt delta")
        result = recover(base, json.loads(delta))
        audit.verify(result)
        raw = canonical(result)
        need(audit.pin(raw) == audit.FULL_SECOND, "second receipt digest")
        if args.recover:
            with args.recover.open("xb") as dest:
                dest.write(raw)
        print("PASS", audit.pin(raw))
