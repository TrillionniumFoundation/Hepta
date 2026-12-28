"""Validate an independent rerun and preserve its complete receipt by exact delta."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent


def need(ok, label):
    if not ok:
        raise ValueError(label)


def canonical(doc):
    return (json.dumps(doc, sort_keys=True, separators=(",", ":"))+"\n").encode()


def delta(b):
    scalar = b["android"]["scalar"]
    return dict(times=[[r.get("elapsed_ns") for r in run["rows"]] for run in b["android"]["runs"]],
                streams=[run["stdout_sha256"] for run in b["android"]["runs"]],
                scalar_stdout_sha256=scalar["stdout_sha256"], scalar_stdout_bytes=scalar["stdout_bytes"])


def recover(a, changes):
    out = deepcopy(a)
    runs = out["android"]["runs"]
    need(len(changes["times"]) == len(changes["streams"]) == len(runs), "stream count")
    for run, values, digest in zip(runs, changes["times"], changes["streams"]):
        need(len(values) == len(run["rows"]), "call count")
        if run["status"] == 86:
            need(values == [None] and digest == run["stdout_sha256"], "trap stream")
            continue
        need(run["stdout_sha256"] != digest, "independent timed stream")
        run["stdout_sha256"] = digest
        for item, elapsed in zip(run["rows"], values):
            need(type(elapsed) is int and 0 < elapsed <= 20000000000, "observed clock")
            item["elapsed_ns"] = elapsed
    s = out["android"]["scalar"]
    s["stdout_bytes"] = changes["scalar_stdout_bytes"]
    s["stdout_sha256"] = changes["scalar_stdout_sha256"]
    return out


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compare", type=Path)
    parser.add_argument("--recover", type=Path)
    args = parser.parse_args()
    sys.path.insert(0, str(HERE))
    import audit
    base = audit.retained()
    if args.compare:
        data = args.compare.read_bytes()
        b = json.loads(data)
        audit.verify(b)
        need(canonical(recover(base, delta(b))) == data, "all measured differences accounted for")
        print("PASS", audit.pin(data))
    else:
        raw = (HERE/"second.json").read_bytes()
        need(audit.pin(raw) == audit.SECOND, "retained timing observations")
        result = recover(base, json.loads(raw))
        audit.verify(result)
        data = canonical(result)
        need(audit.pin(data) == audit.FULL_SECOND, "full second result")
        if args.recover:
            with args.recover.open("xb") as dest:
                dest.write(data)
        print("PASS", audit.pin(data))
