"""Lossless split and recovery of two Android cold-start receipts."""
from copy import deepcopy
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/"hia_a64_native"))
import receipts
from receipts import canonical, need, pin

GROUPS = {"generations":(0, 10), "workloads":(10, 35), "corpus":(35, 46), "probes":(46, 129),
          "extended":(129, None)}


def split(doc):
    rest = deepcopy(doc)
    runs = rest["device"].pop("runs")
    yield "results.json", rest
    for label, (start, end) in GROUPS.items():
        yield label+".json", runs[start:end]


def combine(folder):
    doc = json.loads((folder/"results.json").read_bytes())
    doc["device"]["runs"] = [row for label in GROUPS for row in json.loads((folder/(label+".json")).read_bytes())]
    return doc


def untimed(doc):
    reduced = deepcopy(doc)
    del reduced["boot"]["elapsed_ns"]
    return receipts.untimed(reduced)


def delta(d):
    return {"boot_ns":d["boot"]["elapsed_ns"], "runs":receipts.delta(d)}


def recover(a, data):
    b = receipts.recover(a, data["runs"])
    n = data["boot_ns"]
    need(type(n) is int and 0 < n <= 300000000000 and n != a["boot"]["elapsed_ns"], "fresh host observation")
    b["boot"]["elapsed_ns"] = n
    return b


def retain(first, second, folder):
    folder.mkdir(exist_ok=False)
    a, b = map(json.loads, (first, second))
    for name, item in split(a):
        (folder/name).write_bytes(canonical(item))
    base = combine(folder)
    need(canonical(base) == first, "entire first result")
    edits = delta(b)
    need(canonical(recover(base, edits)) == second and untimed(base) == untimed(b), "only measured deltas")
    (folder/"second.json").write_bytes(canonical(edits))
    print("first", pin(first), "second", pin(second), "delta", pin(canonical(edits)), "semantic", untimed(a))
