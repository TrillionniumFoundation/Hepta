"""Explicit opt-in for one installed, already-qualified matrix implementation.

Only the local benchmark supplies live observations. The public rule returns
a name and reason. It never builds, loads or invokes an implementation.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha1
import json
import os
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import time_matrix_cache as cache
from time_matrix_cache import trial, avx, prior, ordered, wire, digest, need, ns, observe

SCHEMA = "hepta.hia.matrix-offer.v1"
OLD = ("hia_sse2", "gxx_avx2", "clangxx_avx2", "rustc_avx2")
NEW = "hia_avx2"
IMAGES = {
    "hia_sse2": "192560f6c2ea879cc8149e9e0ad97304531e137da8a6aa1f4c818f524631ff0d",
    "gxx_avx2": "6456aaf9d9cb0b2db4f1fa8e36ab4a02aa73f274a85878059a0b47a4edfb1f38",
    "clangxx_avx2": "29614ee24df6c6ebaa78441d9d7d2dd6b83a694208ac96a761c38e9255a4eacb",
    "rustc_avx2": "7a9af595b217e659cfd0884a186031d33a2775e0330fe268177aed1d46e9945f",
    NEW: "6247847f3dfcaed4435d1e3268ec0a359132a232f1cd827da819d61ec3f82d44",
}
HISTORY = {
    "reuse-710703.json": "339e31e993f6e791f41b3bd485271901121bf3d8",
    "reuse-710704.json": "65f08b17e3c0bd93d70071a11f828dfb4f295782",
}
HOST = dict(model="AMD RYZEN AI MAX+ 395 w/ Radeon 8060S", processor=1, affinity=[1],
            clocksource="tsc", governor="performance", resolution_seconds=1e-9)
CONTRACT = dict(isa="Linux x86_64 AVX2", host=HOST, core=ordered.CORE, symbol=ordered.NAME,
                abi="SysV (H,h_bytes,W,w_bytes,Y,y_bytes,N)->u64", rows=2, k=128, n=512,
                h_layout="rows", w_layout="columns", y_layout="rows",
                arithmetic="finite binary32 lifted to binary64, separate ordered mul and add, RNE",
                qualification=trial.CERTIFIED, text=avx.TEXT, image=IMAGES[NEW],
                source="c300771e450c0257d85e752520f85699c0eae053",
                generator="time_matrix_agent.ring", history=HISTORY)
TASKS = {x["name"]: x for x in cache.REQUESTS}


def pinned(name, oid):
    raw = (HERE/name).read_bytes()
    need(sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest() == oid, name)
    return raw


def request(incumbent, name, *, opt_in=False, other_upper_ns=None):
    """Build a description only for a caller that knows the actual request profile."""
    task = TASKS[name]
    ring = ["spread", "bounded"]*4 if task["spread"] == 4 else ["spread"]*8
    return dict(schema=SCHEMA, contract=deepcopy(CONTRACT), incumbent=incumbent,
                incumbent_image=IMAGES[incumbent], installed=True, ring=ring, task=name,
                calls=task["calls"], opt_in=opt_in, other_upper_ns=other_upper_ns)


def refusal(query):
    """Fail closed on incomplete descriptions, opt-out, unknown fees, and unseen contexts."""
    if type(query) is not dict or query.get("opt_in") is not True:
        return "not_opted_in"
    if query.get("installed") is not True:
        return "not_installed"
    bound = query.get("other_upper_ns")
    if type(bound) is not int or not 0 <= bound < 1 << 64:
        return "unknown_cost"
    incumbent, name = query.get("incumbent"), query.get("task")
    if incumbent not in OLD or type(name) is not str or name not in TASKS:
        return "unknown_request"
    try:
        expected = request(incumbent, name, opt_in=True, other_upper_ns=bound)
        if wire(query) != wire(expected):
            return "request_mismatch"
    except (TypeError, ValueError, RecursionError):
        return "request_mismatch"
    if name == "shift":
        return "distribution"
    if name not in ("primary", "repeat"):
        return "volume"
    if incumbent not in trial.BILL:
        return "no_matched_history"
    return None


def savings(incumbent, name):
    """Reconstruct the two historical balances from exact fixed observations."""
    need(incumbent in OLD and incumbent in trial.BILL and name in ("primary", "repeat"), "history key")
    index = tuple(TASKS).index(name)
    amounts = []
    for (file, oid), seed in zip(HISTORY.items(), cache.SEEDS, strict=True):
        raw = json.loads(pinned(file, oid))
        event, row = raw["events"][index], raw["queries"][index]
        need(raw["seed"] == seed and raw["schema"] == cache.SCHEMA and
             raw["certified"] == trial.CERTIFIED and raw["requests"] == cache.REQUESTS and
             raw["controls"] == list(trial.BILL) and raw["before"] == raw["after"] == HOST and
             event["context"] == cache.context(TASKS[name], HOST, True) and
             event["decision"]["route"] == NEW and event["decision"]["name"] == name and
             raw["events"][2]["setup"]["candidate"]["image"] == IMAGES[NEW] and
             row["calls"] == TASKS[name]["calls"] and row["batch"] == 128 and
             len(row["ns"])*128 == row["calls"], "prior fixed context")
        image = (raw["incumbent"] if incumbent == "hia_sse2"
                 else raw["avx2_controls"]["products"][incumbent.split("_")[0]])["image"]
        need(image == IMAGES[incumbent], "historical incumbent")
        totals = trial.totals(row, trial.BILL)
        amounts.append(totals[incumbent]-totals["routed"])
    return amounts


def result(query, reason):
    return dict(use_candidate=(reason == "accepted"), reason=reason,
                selected=NEW if reason == "accepted" else query.get("incumbent"))


def evaluate(query, *, current=None, elapsed_ns=None):
    """Pure, opt-in decision over a trusted local observation and two prior balances.

    The caller keeps its existing implementation on any refusal, including
    a missing live observation. Display names are never resolved as code.
    """
    why = refusal(query)
    if why:
        return result(query if type(query) is dict else {}, why)
    if type(current) is not dict or current.get("target") != HOST or current.get("avx2") is not True:
        return result(query, "target")
    old = query["incumbent"]
    if current.get("candidate") != IMAGES[NEW] or current.get("incumbent") != IMAGES[old]:
        return result(query, "product")
    amounts = current.get("savings_ns")
    if type(amounts) is not list or len(amounts) != 2 or any(type(x) is not int for x in amounts):
        return result(query, "history")
    if type(elapsed_ns) is not int or not 0 <= elapsed_ns < 1 << 63:
        return result(query, "unknown_elapsed")
    limit = 2*(elapsed_ns+trial.RESERVE+query["other_upper_ns"])
    return result(query, "accepted" if min(amounts) > limit else "cost")


def observation(query, images, binding):
    """Use only locally checked handles. Do not accept client-supplied timings."""
    if refusal(query):
        return None
    current = dict(target=prior.host(), avx2=avx.available() and sys.platform == "linux"
                   and os.uname().machine == "x86_64")
    if current["target"] != HOST or not current["avx2"]:
        return current
    receipt = trial.certificate()
    observe(*binding)
    old = query["incumbent"]
    need(receipt["candidate"]["image"] == images[NEW] and digest(binding[2]) == avx.TEXT,
         "live candidate")
    return dict(**current, candidate=images[NEW], incumbent=images[old],
                savings_ns=savings(old, query["task"]))


def checks():
    """Exercise opt-out, identity mismatches, insufficient budget and exact comparison."""
    q = request("rustc_avx2", "primary", opt_in=True, other_upper_ns=0)
    sample = dict(target=HOST, avx2=True, candidate=IMAGES[NEW], incumbent=IMAGES["rustc_avx2"],
                  savings_ns=savings("rustc_avx2", "primary"))
    def reason(a=q, b=sample, t=1):
        return evaluate(a, current=b, elapsed_ns=t)["reason"]
    need(reason() == "accepted", "qualified historical example")
    refused = [reason(None), reason(request("rustc_avx2", "primary")), reason(b=None), reason(t=None)]
    for key in q:
        r = deepcopy(q)
        del r[key]
        refused.append(reason(r))
    for key in CONTRACT:
        r = deepcopy(q)
        r["contract"][key] = None
        refused.append(reason(r))
    for label, value in (("calls", 131071), ("calls", 131072.0), ("ring", ["spread"]*8),
                         ("incumbent_image", IMAGES["clangxx_avx2"]), ("opt_in", 1),
                         ("other_upper_ns", True), ("other_upper_ns", None), ("other_upper_ns", -1),
                         ("other_upper_ns", 1 << 64), ("unrecognized", True)):
        refused.append(reason(dict(q, **{label: value})))
    for field in sample:
        refused.append(reason(b=dict(sample, **{field: None})))
    for stage in ("short", "probe", "shift"):
        refused.append(reason(request("hia_sse2", stage, opt_in=True, other_upper_ns=0)))
    refused.append(reason(request("gxx_avx2", "primary", opt_in=True, other_upper_ns=0)))
    edge = 2*(trial.RESERVE+1)
    for delta in (-1, 0, 1):
        test = reason(b=dict(sample, savings_ns=[edge+delta, edge+99]))
        need(test == ("accepted" if delta > 0 else "cost"), "strict budget")
    need("accepted" not in refused, "unexpected substitution")
    return dict(refused=len(refused), budget_edges=3, example=reason(), default=reason(request("hia_sse2", "primary")))


if __name__ == "__main__":
    sys.stdout.buffer.write(wire(checks())+b"\n")
