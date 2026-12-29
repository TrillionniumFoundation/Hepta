"""Reuse a fixed integer-checked training set and measure an in-process matrix choice.

This is a local trial. Both cold requests really build and train. The probe's
result cannot populate the cache. The later hit requires the primary's context.
"""
from __future__ import annotations

import argparse
from array import array
from contextlib import ExitStack
from hashlib import sha1
import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import time_matrix_agent as trial
from time_matrix_agent import avx, four, ordered, prior, ref, fixed, observe, digest, wire, need, ns

SCHEMA = "hepta.hia.matrix-cache.v1"
PINS = {"time_matrix_agent.py": "c300771e450c0257d85e752520f85699c0eae053",
        "MATRIX_CACHE_PROTOCOL.md": "90612a7e27488c0e35440f7596fbf5a143fcd519"}
SEEDS = (710703, 710704)
# The independent binary64 integer oracle in both 710603 and 710604 gave these digests.
DIGESTS = [
    ["14e413558a81255c6b26c7677b5422a0ab6c8ec27f66cefb07e73c0f6b8fbab7",
     "7fd862b4799ae043eb3eb830a4bb42fea0e5e56419bded1d2db255b7e523d8e4",
     "67366d4e9f0a57aea9d50378968b78a883d7d89b43150522f486848d62813556"],
    ["f16390fb9c8f9e1d7d40d8c11a68a8bf7f4f8d3cd82428a08bced0e7c91862a6",
     "8771d044e140be7c897229e9a18e1594125d4ce5e3db95392e5f71621ea0b482",
     "9d7f455ed0221bd6655a63504771297e54130ee0af209604b96ceddb8192a029"],
]
REQUESTS = [
    dict(name="short", mode="keep", calls=16, spread=4),
    dict(name="probe", mode="cold", calls=512, spread=4),
    dict(name="primary", mode="cold", calls=131072, spread=4),
    dict(name="repeat", mode="reuse", calls=16384, spread=4),
    dict(name="shift", mode="reuse", calls=512, spread=8),
]


def identity(seed):
    need(type(seed) is int and seed in SEEDS, "cache trial seed")
    for name, oid in PINS.items():
        raw = (HERE/name).read_bytes()
        need(sha1(b"blob "+str(len(raw)).encode()+b"\0"+raw).hexdigest() == oid, name)
    trial.identity(trial.SEEDS[0])
    return dict(schema=SCHEMA, seed=seed, driver=digest(Path(__file__).read_bytes()),
                pins=PINS, prior=trial.PINS, certified=trial.CERTIFIED, clock="CLOCK_MONOTONIC_RAW",
                requests=REQUESTS, controls=list(trial.BILL), training_seed=trial.TRAIN,
                calibration_digests=DIGESTS, reservation_ns=trial.RESERVE,
                scope="Training asset, two builds and five requests. Model and prior proof costs unknown.")


def prepare():
    chunks = tuple(tuple(x.tobytes() for x in values) for values, _ in trial.training())
    need([[digest(x) for x in chunk] for chunk in chunks] == DIGESTS, "integer oracle")
    size = sum(len(x) for chunk in chunks for x in chunk)
    need(size == 802816, "exact fixture extent")
    return chunks, dict(bytes=size, sha256=digest(b"".join(x for chunk in chunks for x in chunk)))


def calibration(chunks):
    rng = random.Random(trial.TRAIN)
    for label, chunk, wanted in zip(("spread", "bounded"), chunks, DIGESTS, strict=True):
        values = tuple(array("Q", x) for x in chunk)
        need([digest(x) for x in values] == wanted, "fixed fixture")
        yield values, dict(name=label, digests=wanted, words=768, order=trial.order(rng, 2, 16))


def activate(compiler, work, gemm, stack, base, chunks):
    start = ns()
    receipt = trial.certificate()
    target, mapping, info = avx.build(compiler, work, gemm, stack, expected=receipt["candidate"])
    built = ns()
    rows = trial.measure(calibration(chunks), (base, target[1]), warm=True)
    model = trial.fit(rows)
    end = ns()
    setup = dict(candidate=info, build_ns=built-start, training_ns=end-built,
                 total_ns=end-start, training=rows, model=model)
    return setup, target, mapping


def acceptable(calls, model, cost):
    if not model["qualifies"] or model["credit_ns"] <= 0:
        return "training"
    if calls*model["credit_ns"] <= 2*(cost+trial.RESERVE):
        return "cost"
    return "accepted"


def context(request, host, supported):
    return dict(core=ordered.CORE, product=avx.TEXT, certified=trial.CERTIFIED,
                target=host, avx2=supported, n=512, spread=request["spread"],
                bounded=8-request["spread"])


def decision(request, ctx, state, setup):
    """Pure rule. State holds no executable addresses and can be replayed."""
    def keep(reason):
        return dict(name=request["name"], route="hia_sse2", reason=reason), state
    if not ctx["avx2"]:
        return keep("avx2_unavailable")
    if (ctx["n"], ctx["spread"], ctx["bounded"]) != (512, 4, 4):
        return keep("distribution_or_shape")
    if request["mode"] == "keep":
        return keep("short")
    if request["mode"] == "cold":
        reason = acceptable(request["calls"], setup["model"], setup["total_ns"])
        if reason != "accepted":
            return keep(reason)
        # Only the primary is allowed to populate the one-entry cache.
        if request["name"] == "primary":
            state = dict(context=ctx, model=setup["model"], product=setup["candidate"])
        return dict(name=request["name"], route="hia_avx2", reason="activated"), state
    if not state:
        return keep("empty")
    if state["context"] != ctx:
        return keep("context_changed")
    reason = acceptable(request["calls"], state["model"], 0)
    if reason != "accepted":
        return keep(reason)
    return dict(name=request["name"], route="hia_avx2", reason="hit"), state


def freeze(base, compiler, work, gemm, stack, chunks):
    events, choices, loaded = [], [], []
    state = cached = None
    for request in REQUESTS:
        start = ns()
        ctx = context(request, prior.host(), avx.available())
        setup = target = mapping = None
        if request["mode"] == "cold":
            setup, target, mapping = activate(compiler, work, gemm, stack, base, chunks)
            loaded.append((target, mapping))
        choice, state = decision(request, ctx, state, setup)
        if choice["reason"] == "hit":
            target, mapping = cached
            need(trial.certificate()["candidate"] == state["product"], "cached qualification")
            observe(*mapping)
        if choice["reason"] == "activated" and request["name"] == "primary":
            cached = (target, mapping)
        fn = base if choice["route"] == "hia_sse2" else target[1]
        charged = ns()-start
        choices.append(fn)
        events.append(dict(context=ctx, setup=setup, decision=choice, charge_ns=charged))
    return events, choices, loaded


def fixtures(seed):
    data, info = trial.ring(seed)
    shifted = [ref.matrix(seed*16+i, 512) for i in range(8, 16)]
    return {4: data, 8: shifted}, dict(mixed=info, shifted=[[digest(x) for x in row] for row in shifted])


def verify_events(report):
    state = None
    for request, event in zip(REQUESTS, report["events"], strict=True):
        ctx = event["context"]
        need(ctx == context(request, ctx["target"], True) and ctx["target"]["affinity"] == [1],
             "supported context")
        setup = event["setup"]
        need(trial.positive(event["charge_ns"]) and (setup is not None) == (request["mode"] == "cold"),
             "activation charge")
        if setup:
            need(all(trial.positive(setup[k]) for k in ("build_ns", "training_ns")) and
                 setup["build_ns"]+setup["training_ns"] == setup["total_ns"] < event["charge_ns"],
                 "build and training clocks")
            need(setup["model"] == trial.fit(setup["training"]) and sum(sum(row) for item in
                 setup["training"] for row in item["ns"]) <= setup["training_ns"], "training")
        outcome, state = decision(request, ctx, state, setup)
        need(event["decision"] == outcome, "choice")
    need(report["frozen"] == digest(wire(report["events"])), "decision receipt")


def products(report):
    receipt = trial.certificate()
    for item in report["events"]:
        if item["setup"]:
            trial.products(dict(report, setup=item["setup"]), receipt)


def balance(sums, cost):
    controls = [name for name in sums if name != "routed"]
    charged = cost+sums["routed"]
    return dict(raw_ns=sums, charge_ns=cost, charged_ns=charged,
                net_ns={k: sums[k]-charged for k in controls},
                charged_over={k: charged/sums[k] for k in controls})


def metrics(report):
    verify_events(report)
    ledger = {}
    training = []
    sums = dict.fromkeys(trial.BILL, 0)
    charges = 0
    for event, row in zip(report["events"], report["queries"], strict=True):
        choice, setup, charged = event["decision"], event["setup"], event["charge_ns"]
        entry = balance(trial.totals(row, trial.BILL), charged)
        entry.update(decision=choice, calls=row["calls"], decision_ns=charged)
        if setup:
            training.extend(setup["training"])
            entry.update(build_ns=setup["build_ns"], training_ns=setup["training_ns"],
                         decision_ns=charged-setup["total_ns"], train=setup["model"])
        ledger[choice["name"]] = entry
        charges += charged
        for name, amount in entry["raw_ns"].items():
            sums[name] += amount
    primary = ledger["primary"]
    prepare_ns = report["prepare_ns"]
    a, b = trial.coverage(training, 2), trial.coverage(report["queries"], 4)
    need(a["samples"] == 128 and a["words"] == 98304 and b["samples"] == 4704
         and b["calls"] == 593984 and b["words"] == 608239616, "coverage")
    need(trial.positive(prepare_ns) and trial.positive(report["elapsed_ns"]) and
         report["elapsed_ns"] >= prepare_ns+charges+sum(sums.values()) and
         all(report[k]["affinity"] == [1] for k in ("before", "after")), "trial duration")
    return dict(seed=report["seed"], ledger=ledger, training=a, queries=b, prepare_ns=prepare_ns,
                before=report["before"], after=report["after"], elapsed_ns=report["elapsed_ns"],
                frozen=report["frozen"], with_fixture=balance(sums, charges),
                including_preparation=balance(sums, charges+prepare_ns),
                primary_pass=all(primary["net_ns"][k] > 0 for k in ("rustc_avx2", "clangxx_avx2")))


def replay(path):
    raw = path.read_bytes()
    report = json.loads(raw)
    seed = report["seed"]
    need(raw == wire(report)+b"\n" and all(report[k] == v for k, v in identity(seed).items()),
         "canonical record")
    products(report)
    chunks, info = prepare()
    need(report["fixture"] == info, "integer-verified immutable data")
    for event in report["events"]:
        if event["setup"]:
            for row, (_, expected) in zip(event["setup"]["training"], calibration(chunks), strict=True):
                need(dict(expected, ns=row["ns"], cpus=row["cpus"]) == row, "training data")
    need(report["inputs"] == fixtures(seed)[1], "two evaluation sets")
    for i, (query, request) in enumerate(zip(report["queries"], REQUESTS, strict=True)):
        design = trial.batches(seed+i, request["calls"])
        need(dict(design, ns=query["ns"], cpus=query["cpus"]) == query, "paired design")
    result = metrics(report)
    need(result == report["metrics"], "replayed metrics")
    return result


def run(opts, work, stack):
    seed = opts.seed
    report = identity(seed)
    need(opts.compiler is not None and avx.available(), "trial requires AVX2 controls")
    _, _, gemm = ref.load_main(opts.source_root.resolve(strict=True))
    compiler = fixed(opts.compiler.resolve(strict=True), ordered.COMPILER, 2 << 20)
    plans, mappings, info = ordered.build(compiler, work, gemm, stack)
    report["incumbent"] = info["4"]
    old, report["sse2_controls"] = four.controls(opts, work)
    advanced, report["avx2_controls"] = avx.controls(opts, work)
    base = plans[1][1]
    report["before"] = prior.host()
    start = ns()
    chunks, report["fixture"] = prepare()
    report["prepare_ns"] = ns()-start
    events, choices, loaded = freeze(base, compiler, work, gemm, stack, chunks)
    report["events"] = events
    report["frozen"] = digest(wire(events))
    products(report)
    data, report["inputs"] = fixtures(seed)
    report["queries"] = []
    for i, (request, chosen) in enumerate(zip(REQUESTS, choices, strict=True)):
        spread = request["spread"]
        targets = (base, chosen, advanced[1][1], advanced[2][1])
        row = trial.trace(seed+i, request["calls"], data[spread], targets)
        report["queries"].append(row)
        key = "mixed" if spread == 4 else "shifted"
        need([[digest(x) for x in triple] for triple in data[spread]] == report["inputs"][key],
             "immutable evaluation data")
    report["elapsed_ns"] = ns()-start
    report["after"] = prior.host()
    for mapping in mappings:
        observe(*mapping)
    for _, mapping in loaded:
        observe(*mapping)
    report["metrics"] = metrics(report)
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--source-root", type=Path)
    action.add_argument("--replay", type=Path)
    cli.add_argument("--seed", type=int, choices=SEEDS)
    avx.configure(cli)
    opts = cli.parse_args()
    need(sys.byteorder == "little" and array("Q").itemsize == 8, "word layout")
    if opts.replay:
        result = replay(opts.replay)
    else:
        with TemporaryDirectory(prefix="matrix-reuse-") as directory, ExitStack() as stack:
            result = run(opts, Path(directory), stack)
    sys.stdout.buffer.write(wire(result)+b"\n")


if __name__ == "__main__":
    main()
