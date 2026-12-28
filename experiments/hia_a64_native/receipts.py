"""Split the first receipt into readable JSON groups and losslessly encode a fresh replay."""
from copy import deepcopy
import hashlib
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
GROUPS = {"generations":(0, 10), "workloads":(10, 35), "corpus":(35, 46), "probes":(46, None)}


def pin(raw):
    return hashlib.sha256(raw).hexdigest()


def canonical(doc):
    return (json.dumps(doc, sort_keys=True, separators=(",", ":"))+"\n").encode()


def need(ok, why):
    if not ok:
        raise ValueError(why)


def pieces(first):
    meta = deepcopy(first)
    runs = meta["device"].pop("runs")
    for key, (i, j) in GROUPS.items():
        yield key+".json", runs[i:j]
    yield "results.json", meta


def combine(folder):
    doc = json.loads((folder/"results.json").read_bytes())
    doc["device"]["runs"] = [r for k in GROUPS for r in json.loads((folder/(k+".json")).read_bytes())]
    return doc


def untimed(doc):
    result = deepcopy(doc)
    for run in result["device"]["runs"]:
        if run["status"] == 0:
            del run["stdout_sha256"]
            for r in run["rows"]:
                del r["elapsed_ns"]
    return pin(canonical(result))


def delta(other):
    return [[run["stdout_sha256"], [row["elapsed_ns"] for row in run["rows"]]]
            for run in other["device"]["runs"] if run["status"] == 0]


def recover(first, edits):
    result = deepcopy(first)
    runs = [r for r in result["device"]["runs"] if r["status"] == 0]
    changed = 0
    for run, (digest, clocks) in zip(runs, edits, strict=True):
        changed += int(run["stdout_sha256"] != digest)
        need(len(bytes.fromhex(digest)) == 32, "timed response")
        run["stdout_sha256"] = digest
        for row, ns in zip(run["rows"], clocks, strict=True):
            need(type(ns) is int and 0 < ns <= 20000000000, "clock")
            row["elapsed_ns"] = ns
    need(changed*10 >= 9*len(runs), "distinct replay timing streams")
    return result


def retain(first, second, folder):
    folder.mkdir(exist_ok=False)
    a, b = map(json.loads, (first, second))
    for key, data in pieces(a):
        (folder/key).write_bytes(canonical(data))
    base = combine(folder)
    need(canonical(base) == first, "exact first receipt")
    edits = delta(b)
    need(canonical(recover(base, edits)) == second and untimed(a) == untimed(b), "exact second receipt")
    (folder/"second.json").write_bytes(canonical(edits))
    print("first", pin(first), "second", pin(second), "delta", pin(canonical(edits)), "semantic", untimed(a))
