"""AVX2-only inventory activation using an independently pinned proof receipt.

Two offers on an empty cache followed by two in the same warm process.
Only previously verified byte-identical products can be loaded. Keep the
incumbent installed and charge all four decisions, including declined work.
"""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import ctypes as C
import json
from pathlib import Path
import platform
import random
import shutil
from statistics import median
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import inventory_agent as original
from inventory_agent import (base, loop, wide, pin, wire, clock, observe, need, N, REQUEST,
                             HORIZONS, OFFSETS, DRIVER)

SCHEMA = "hepta.hia.inventory.cached.v1"
RECEIPT = "95d9a3e5e4b43d03f845d5b4f3ca070d3b2224a0ec978d0ba52a9e273e9e9b7f"
FLOOR = 128
PANEL = ["incumbent", "avx2"]


def approved(context):
    """Trust the exact historical report, never an unverified cache entry."""
    report = json.loads(loop.fixed(HERE/"inventory-static.json", RECEIPT, 1 << 20))
    need(all(report[k] == v for k, v in original.metadata(context).items()), "receipt source identity")
    offer = report["offer"]
    need(offer["context"] == pin(wire(context)) and offer["binding"]["plan"] == "a-b+c-d+e-f" and
         offer["horizon"] == list(HORIZONS), "exact context")
    proof, = [r for r in report["checks"] if r["bits"] == 256]
    return offer, proof


def product(context, compiler, paths, work, recertify=False):
    offer, proof = approved(context)
    if recertify:
        need(original.propose(context) == offer, "source Core and fusion proof")
    tools = []
    for path, src, target in (
        (HERE/"wide_loop.hepta", wide.SOURCE, wide.PRODUCER),
        (HERE.parent/"hia_multi_leaf/native/link.hepta", loop.LINK_SRC, loop.LINKER)):
        raw = loop.fixed(path, src, 1 << 17)
        tool = loop.invoke(compiler, raw, work)
        need(pin(tool) == target, "pinned HIA producer")
        if recertify:
            parsed = loop.assemble_program(raw)
            normal = loop.render_assembly(parsed).encode()
            need(loop.assemble_program(normal).canonical_bytes == parsed.canonical_bytes and
                 loop.invoke(compiler, normal, work) == tool, "independent canonical rebuild")
        tools.append(tool)
    emit, link = tools
    plan = offer["binding"]["plan"]
    obj = loop.invoke(emit, bytes.fromhex(offer["packets"]["256"]), work)
    image = loop.invoke(link, obj, work)
    need(pin(obj) == proof["object"] and pin(image) == proof["image"], "certified product")
    bound = loop.bind_scalar_leaf_artifact(obj, image, "fold_loop")
    code = bound["text"]
    symbol = {"name": "fold_loop", "offset": 0, "size": len(code), "global": True}
    need(bound["entry"] == 0 and bound["text_vaddr"] == 4096 and pin(code) == proof["text"] and
         code == wide.prefix(256) + wide.tail(plan, 64) and
         loop._reference_write_elf_object(code, [symbol], []) == obj, "whole object")
    if recertify:
        wide.crosscheck(paths["objdump"], work, 256)
        need(wide.transition(256, 64, plan, code) == proof["step"] and
             wide.bounds(256) == proof["reads"], "arithmetic and addresses")
    return image, code


def training(calls=None):
    rng = random.Random(427631)
    records = []
    for a in OFFSETS:
        table, row = original.batch(490301+a, a, True)
        order = [[0, 1], [1, 0]] * 8
        rng.shuffle(order)
        row["order"] = order
        if calls is not None:
            for fn, arg in calls:
                for bad in (0, N-1, N+1):
                    need(fn(arg, table, bad) == 0, "count guard")
                need(fn(arg, table, N) == row["answer"], "calibration warmup")
            row["ns"] = []
            for seq in order:
                ns = [None, None]
                for j in seq:
                    fn, arg = calls[j]
                    begin = clock()
                    result = fn(arg, table, N)
                    ns[j] = clock()-begin
                    need(result == row["answer"], "calibration result")
                row["ns"].append(ns)
            need(pin(bytes(table)) == row["table"], "training writes")
        records.append(row)
    return records


def fit(records):
    result = {}
    for row in records:
        times = row["ns"]
        need(len(times) == 16 and all(len(t) == 2 and all(type(x) is int and x > 0 for x in t)
                                     for t in times), "training shape")
        credit = sorted(a-b for a, b in times)[3]
        margin = median(b/a for a, b in times)
        use = credit > 0 and margin < 0.9
        result[str(row["mod64"])] = dict(credit_ns=credit if use else 0, ratio=margin,
                                          plan=PANEL[int(use)])
    need(set(result) == {"0", "8"}, "alignment coverage")
    return result


def decide(policy, n, cost, status):
    if status == "declined_before_build":
        need(n < FLOOR and policy is None, "early admission")
        return dict(horizon=n, accept=False, forecast_ns=None, routes={"0": PANEL[0], "8": PANEL[0]})
    predicted = n//2 * sum(policy[str(a)]["credit_ns"] for a in OFFSETS)
    use = predicted > 2*cost
    return dict(horizon=n, accept=use, forecast_ns=predicted,
                routes={str(a): policy[str(a)]["plan"] if use else PANEL[0] for a in OFFSETS})


class Session:
    """One private slot bound to this context, process, receipt and loaded code."""
    def __init__(self, stack, compiler, paths, work, baseline):
        self.stack, self.compiler, self.paths, self.work = stack, compiler, paths, work
        self.calls = [baseline]
        self.entry = None
        self.mapping = None
        self.training = None

    def admit(self, raw, horizon):
        begin = clock()
        context = json.loads(raw)
        need(horizon in context["horizons"], "volume")
        key = pin(wire([RECEIPT, loop.COMPILER, pin(wire(context)), 256]))
        if self.entry is None and horizon < FLOOR:
            status, policy = "declined_before_build", None
        elif self.entry is None:
            flags = [set(line.split(":", 1)[1].split()) for line in
                     Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("flags")]
            need(flags and all("avx2" in f for f in flags), "AVX2 required")
            image, text = product(context, self.compiler, self.paths, self.work)
            ptr, self.mapping = original.load(self.stack, (image, text))
            self.calls.append((DRIVER(ptr), None))
            self.training = training(self.calls)
            policy = fit(self.training)
            self.entry = (key, wire(policy), ptr, text)
            status = "activated"
        else:
            saved, frozen, ptr, text = self.entry
            need(key == saved and C.string_at(ptr, len(text)) == text, "cache identity")
            policy = json.loads(frozen)
            status = "hit"
        checked = clock()
        pick = decide(policy, horizon, checked-begin, status)
        route = {int(a): self.calls[PANEL.index(name)] for a, name in pick["routes"].items()}
        done = clock()
        return dict(status=status, key=key, activation_ns=checked-begin,
                    decision_ns=done-checked, choice=pick), route


def summary(report):
    policy = fit(report["training"])
    proposed = report["requests"]
    need(pin(wire([policy, proposed])) == report["frozen"], "frozen calibration and offers")
    statuses = ("declined_before_build", "activated", "hit", "hit")
    outcomes, calls = [], 0
    for n, status, req, trace in zip(2*HORIZONS, statuses, proposed, report["traces"], strict=True):
        cost, plan_ns = req["activation_ns"], req["decision_ns"]
        need(type(cost) is type(plan_ns) is int and min(cost, plan_ns) > 0, "decision cost")
        expected = decide(None if status == statuses[0] else policy, n, cost, status)
        need(expected == req["choice"] and req["status"] == status and
             req["key"] == pin(wire([RECEIPT, loop.COMPILER, report["context"], 256])), "gate")
        rows = trace["ns"]
        need(len(rows) == n and all(len(row) == 2 and
             all(type(t) is int and 0 < t < 1 << 63 for t in row) for row in rows), "timing rows")
        incumbent, dispatched = (sum(values) for values in zip(*rows, strict=True))
        full = cost+plan_ns+dispatched
        calls += n*2
        outcomes.append(dict(status=status, **expected, activation_ns=cost, decision_ns=plan_ns,
                             incumbent_ns=incumbent, routed_ns=dispatched, total_ns=full,
                             net_saving_ns=incumbent-full, ratio=full/incumbent,
                             observed_cpu_changes=trace["observed_cpu_changes"]))
    net = sum(o["net_saving_ns"] for o in outcomes)
    certification = report["recertification_ns"]
    need(type(certification) is int and certification > 0, "one-time certification")
    return dict(policy=policy, outcomes=outcomes, paired_calls=calls, net_with_receipt_ns=net,
                one_time_recertification_ns=certification, net_after_recertification_ns=net-certification)


def identity(context):
    return dict(schema=SCHEMA, receipt=RECEIPT, context=pin(wire(context)),
                driver=pin(Path(__file__).read_bytes()), compiler=loop.COMPILER,
                gate=dict(minimum_uncached_batches=FLOOR, margin_ratio=0.9, payback_factor=2),
                description="One session. All offers frozen before four disjoint synthetic traces. "
                    "Offline AVX2 recertification charged once in a separate total.")


def replay(path, context):
    with path.open("rb") as f:
        raw = f.read((4 << 20)+1)
    need(0 < len(raw) <= 4 << 20, "report size")
    report = json.loads(raw)
    need(raw == wire(report)+b"\n" and type(report["seed"]) is int and
         0 <= report["seed"] < 1 << 32, "canonical report")
    need(all(report[k] == v for k, v in identity(context).items()), "identity")
    offer, proof = approved(context)
    need(offer == original.propose(context), "verified request")
    plan = offer["binding"]["plan"]
    text = wide.prefix(256)+wide.tail(plan, 64)
    need(pin(text) == proof["text"] and wide.transition(256, 64, plan, text) == proof["step"]
         and wide.bounds(256) == proof["reads"], "approved arithmetic")
    for expected, row in zip(training(), report["training"], strict=True):
        need(all(row[k] == v for k, v in expected.items()), "training data or order")
    for j, (n, trace) in enumerate(zip(2*HORIZONS, report["traces"], strict=True)):
        seed = report["seed"]*4+j
        need(trace["tables"] == [meta for _, meta in original.holdout(seed)] and
             trace["order"] == pin(wire(list(original.sequence(seed, n)))), "test tables and order")
    metrics = summary(report)
    need(metrics == report["metrics"], "statistics")
    return metrics


def run(opts, raw, context):
    need(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64")
    need(0 <= opts.seed < 1 << 32 and context["horizons"] == list(HORIZONS), "fixed protocol")
    compiler = loop.fixed(opts.compiler.resolve(strict=True), loop.COMPILER, 2 << 20)
    paths = {k: Path(shutil.which(getattr(opts, k))).resolve(strict=True)
             for k in ("gxx", "ld", "objdump")}
    report = identity(context)
    with TemporaryDirectory(prefix="hia-inventory-cache-") as cwd, ExitStack() as stack:
        work = Path(cwd)
        if opts.static_only:
            image, text = product(context, compiler, paths, work, True)
            report.update(image=pin(image), text=pin(text))
            return report
        old, baseline, report["incumbent"] = original.incumbent(stack, compiler, work, paths)
        session = Session(stack, compiler, paths, work, old)
        requests, routes = [], []
        for n in 2*HORIZONS:
            request, route = session.admit(raw, n)
            requests.append(request)
            routes.append(route)
        report.update(seed=opts.seed, training=session.training, requests=requests, traces=[],
                      frozen=pin(wire([fit(session.training), requests])))
        # No test data or timings were available to the selector above.
        for j, (req, route) in enumerate(zip(requests, routes, strict=True)):
            seed = opts.seed*4+j
            tables = original.holdout(seed)
            trace = original.run_trace(seed, req["choice"], session.calls, tables, route)
            trace["order"] = pin(wire(list(original.sequence(seed, req["choice"]["horizon"]))))
            need(all(pin(bytes(table)) == meta["table"] for table, meta in tables), "input writes")
            trace["tables"] = [meta for _, meta in tables]
            report["traces"].append(trace)
        observe(*baseline)
        observe(*session.mapping)
        # Independently repeat the expensive AVX2-only verification after
        # the measured session so no newly generated code can seed the cache.
        begin = clock()
        product(context, compiler, paths, work, True)
        report["recertification_ns"] = clock()-begin
        report["metrics"] = summary(report)
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--compiler", type=Path)
    action.add_argument("--replay", type=Path)
    cli.add_argument("--static-only", action="store_true")
    cli.add_argument("--seed", type=int, default=950071)
    cli.add_argument("--gxx", default="g++")
    cli.add_argument("--ld", default="ld")
    cli.add_argument("--objdump", default="objdump")
    opts = cli.parse_args()
    raw = REQUEST.read_bytes()
    context = json.loads(raw)
    result = replay(opts.replay, context) if opts.replay else run(opts, raw, context)
    sys.stdout.buffer.write(wire(result)+b"\n")


if __name__ == "__main__":
    main()
