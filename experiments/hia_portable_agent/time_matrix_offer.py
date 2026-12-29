"""Measure four direct installed implementations alongside opt-in for each incumbent."""
from __future__ import annotations

import argparse
from array import array
from contextlib import ExitStack
import ctypes as C
import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import matrix_offer as offer
from matrix_offer import cache, trial, avx, ordered, prior, wire, digest, need, observe, ns, OLD, NEW
from time_matrix_agent import address, ref, fixed, U, CPU

SCHEMA = "hepta.hia.matrix-installed.v1"
SEEDS = (710803, 710804)
PINS = {"time_matrix_cache.py": "4b854d5b7e678134a402077d505afb41f24c5ef4",
        "matrix_offer.py": "41980cee93acd90a9fccff389635b8cb1fe4587b",
        "MATRIX_OFFER_PROTOCOL.md": "3aa8002cf543c40f7a1535be31d1fb0851118d7b"}
LABELS = (*OLD, *("offer_"+name for name in OLD))


def identity(seed):
    need(type(seed) is int and seed in SEEDS, "seed")
    for name, oid in PINS.items():
        offer.pinned(name, oid)
    cache.identity(cache.SEEDS[0])
    return dict(schema=SCHEMA, seed=seed, driver=digest(Path(__file__).read_bytes()), pins=PINS,
                history=offer.HISTORY, contract=offer.CONTRACT, requests=cache.REQUESTS,
                clock="CLOCK_MONOTONIC_RAW", images=offer.IMAGES, controls=list(LABELS),
                tests=offer.checks(), reserve_ns=trial.RESERVE, external_increment_ns=0,
                scope="Qualified resident implementation. Rebuild measured separately. "
                      "Earlier development, model and qualification costs unknown.")


def products(report, receipt):
    need(report["candidate"] == receipt["candidate"] and report["foreign"] == receipt["controls"],
         "qualified candidate and matched control products")
    incumbent = json.loads((HERE/"ordered-static.json").read_bytes())["ordered"]["4"]
    need(report["installed"] == incumbent, "installed SSE2 image")
    images = {key+"_avx2": record["image"] for key, record in report["foreign"]["products"].items()}
    images.update(hia_sse2=incumbent["image"], hia_avx2=report["candidate"]["image"])
    need(images == offer.IMAGES, "registered product identities")
    return images


def freeze(images, entries, mapping):
    events, routes = [], []
    for task in cache.REQUESTS:
        group, chosen = {}, []
        for old in OLD:
            start = ns()
            query = offer.request(old, task["name"], opt_in=True, other_upper_ns=0)
            current = offer.observation(query, images, mapping)
            elapsed = ns()-start
            answer = offer.evaluate(query, current=current, elapsed_ns=elapsed)
            selected = entries[NEW if answer["use_candidate"] else old]
            charge = ns()-start
            group[old] = dict(request_sha256=digest(wire(query)), current=current, elapsed_ns=elapsed,
                              decision=answer, charge_ns=charge)
            chosen.append(selected)
        events.append(group)
        routes.append([entries[x] for x in OLD]+chosen)
    return events, routes


def verify_decisions(report):
    need(report["frozen"] == digest(wire(report["events"])), "frozen decision set")
    for task, event in zip(cache.REQUESTS, report["events"], strict=True):
        need(set(event) == set(OLD), "incumbents")
        for old, item in event.items():
            query = offer.request(old, task["name"], opt_in=True, other_upper_ns=0)
            expected = None if offer.refusal(query) else dict(
                target=offer.HOST, avx2=True, candidate=offer.IMAGES[NEW], incumbent=offer.IMAGES[old],
                savings_ns=offer.savings(old, task["name"]))
            elapsed, charge = item["elapsed_ns"], item["charge_ns"]
            need(trial.positive(elapsed) and trial.positive(charge) and elapsed <= charge,
                 "local admission clock")
            answer = offer.evaluate(query, current=expected, elapsed_ns=elapsed)
            need(item["request_sha256"] == digest(wire(query)) and item["current"] == expected and
                 answer == item["decision"], "contract, history or decision")


def batches(seed, calls):
    width = 1 if calls == 16 else 64 if calls == 512 else 128
    return dict(calls=calls, batch=width, order=trial.order(random.Random(seed+calls), 8, calls//width))


def trace(seed, calls, data, functions):
    """Each output gets its own slot and is verified before the next contender starts."""
    row = batches(seed, calls)
    width = row["batch"]
    out = (U*(1024*width))()
    inputs = [(address(h), address(w), y.tobytes()) for h, w, y in data]
    jobs = []
    for offset in range(8 if width == 1 else 1):
        args = []
        wanted = bytearray()
        for j in range(width):
            a, b, y = inputs[(offset+j)%8]
            p = C.cast(C.byref(out, 8192*j), ref.PTR)
            args.append((a, 2048, b, 512*1024, p, 8192, 512))
            wanted.extend(y)
        jobs.append((args, bytes(wanted)))
    row["ns"], row["cpus"] = [], []
    for i, turn in enumerate(row["order"]):
        times, cpus = [None]*8, [None]*8
        args, wanted = jobs[i%len(jobs)]
        for j in turn:
            fn = functions[j]
            C.memset(out, 255, C.sizeof(out))
            status = 0
            first = CPU()
            start = ns()
            for a in args:
                status |= fn(*a)
            elapsed = ns()-start
            last = CPU()
            need(status == 0 and bytes(out) == wanted, "batch "+LABELS[j])
            times[j], cpus[j] = elapsed, [first, last]
        row["ns"].append(times)
        row["cpus"].append(cpus)
    return row


def ledger(report):
    result, aggregate = {}, {}
    direct_gxx = 0
    for task, event, row in zip(cache.REQUESTS, report["events"], report["queries"], strict=True):
        times = trial.totals(row, LABELS)
        direct_gxx += times["gxx_avx2"]
        group = {}
        for old in OLD:
            item = event[old]
            direct, routed = times[old], times["offer_"+old]
            selected = item["decision"]
            total = routed+item["charge_ns"]
            group[old] = dict(reason=selected["reason"], selected=selected["selected"],
                              direct_ns=direct, routed_ns=routed, admission_ns=item["charge_ns"],
                              charged_ns=total, net_ns=direct-total,
                              charged_over_direct=total/direct)
        result[task["name"]] = group
    for old in OLD:
        keys = ("direct_ns", "routed_ns", "admission_ns", "charged_ns", "net_ns")
        fees = {key: sum(entry[old][key] for entry in result.values()) for key in keys}
        count = sum(entry[old]["selected"] == NEW for entry in result.values())
        fee = report["rebuild_ns"] if count else 0
        aggregate[old] = dict(**fees, selected_count=count, net_with_rebuild_ns=fees["net_ns"]-fee,
                              charged_over_direct=fees["charged_ns"]/fees["direct_ns"])
    primary_pass = all(result["primary"][key]["selected"] == NEW and aggregate[key]["net_ns"] > 0
                       for key in ("clangxx_avx2", "rustc_avx2"))
    return dict(by_task=result, sessions=aggregate, primary_pass=primary_pass,
                hia_route_net_vs_direct_gxx_ns=direct_gxx-aggregate["hia_sse2"]["charged_ns"])


def metrics(report):
    verify_decisions(report)
    coverage = trial.coverage(report["queries"], 8)
    need(coverage["calls"] == 1187968 and coverage["words"] == 1216479232 and
         coverage["samples"] == 9472, "complete checked queries")
    need(report["before"] == report["after"] == offer.HOST, "exact measured host")
    sums = ledger(report)
    need(trial.positive(report["rebuild_ns"]) and trial.positive(report["elapsed_ns"]) and
         report["elapsed_ns"] >= report["rebuild_ns"]+
         sum(x["direct_ns"]+x["charged_ns"] for x in sums["sessions"].values()), "elapsed clock")
    return dict(seed=report["seed"], coverage=coverage, before=report["before"], after=report["after"],
                elapsed_ns=report["elapsed_ns"], rebuild_ns=report["rebuild_ns"],
                frozen=report["frozen"], **sums)


def replay(path):
    raw = path.read_bytes()
    report = json.loads(raw)
    seed = report["seed"]
    need(raw == wire(report)+b"\n" and all(report[k] == v for k, v in identity(seed).items()),
         "trial identity")
    products(report, trial.certificate())
    need(report["inputs"] == cache.fixtures(seed)[1], "held-out inputs and oracle")
    for i, (row, request) in enumerate(zip(report["queries"], cache.REQUESTS, strict=True)):
        design = batches(seed+i, request["calls"])
        need(row == dict(design, ns=row["ns"], cpus=row["cpus"]), "matched call order")
    result = metrics(report)
    need(report["metrics"] == result, "replayed outcomes")
    return result


def run(opts, work, stack):
    seed = opts.seed
    report = identity(seed)
    need(opts.compiler is not None and avx.available(), "resident AVX2 controls")
    _, _, gemm = ref.load_main(opts.source_root.resolve(strict=True))
    compiler = fixed(opts.compiler.resolve(strict=True), ordered.COMPILER, 2 << 20)
    plans, mappings, info = ordered.build(compiler, work, gemm, stack)
    report["installed"] = info["4"]
    controls, report["foreign"] = avx.controls(opts, work)
    report["before"] = prior.host()
    start = ns()
    receipt = trial.certificate()
    candidate, mapping, report["candidate"] = avx.build(compiler, work, gemm, stack,
                                                       expected=receipt["candidate"])
    report["rebuild_ns"] = ns()-start
    images = products(report, receipt)
    entries = dict(zip(OLD, [plans[1][1], *(fn for _, fn in controls)], strict=True))
    entries[NEW] = candidate[1]
    report["events"], routes = freeze(images, entries, mapping)
    report["frozen"] = digest(wire(report["events"]))
    data, report["inputs"] = cache.fixtures(seed)
    report["queries"] = []
    for i, (task, targets) in enumerate(zip(cache.REQUESTS, routes, strict=True)):
        spread = task["spread"]
        row = trace(seed+i, task["calls"], data[spread], targets)
        report["queries"].append(row)
        key = "mixed" if spread == 4 else "shifted"
        need([[digest(x) for x in triple] for triple in data[spread]] == report["inputs"][key],
             "immutable input")
    report["elapsed_ns"] = ns()-start
    report["after"] = prior.host()
    for item in (*mappings, mapping):
        observe(*item)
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
        with TemporaryDirectory(prefix="installed-offer-") as directory, ExitStack() as stack:
            result = run(opts, Path(directory), stack)
    sys.stdout.buffer.write(wire(result)+b"\n")


if __name__ == "__main__":
    main()
