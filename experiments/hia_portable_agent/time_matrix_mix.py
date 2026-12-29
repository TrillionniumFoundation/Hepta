"""One process, twelve mixed jobs and sixty real SDK decisions with complete wall accounting."""
from __future__ import annotations

import argparse
import asyncio
from contextlib import ExitStack
from hashlib import sha1
from importlib.metadata import version
import json
import os
from pathlib import Path
import random
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import time_matrix_live as live
from time_matrix_live import cache, trial, prior, avx, ref, ordered, fixed, wire, digest, need, ns, observe, CPU
from time_matrix_live import sdk_ref, CONTRACT, IMAGES, NEW, limit, discover, template, checked, independent, activate

SCHEMA = "hepta.hia.mixed-matrix.v1"
SEEDS = (711003, 711004)
OLD = ("gxx_avx2", "clangxx_avx2", "rustc_avx2")
PINS = {"MATRIX_MIX_PROTOCOL.md": "950090df3f5b4b39064558ff4aab18c90062e8c0",
        "time_matrix_live.py": "905be5e26c8617dfc354300a284f1ab8fd7ab161"}


def identity(seed):
    need(type(seed) is int and seed in SEEDS, "mixed seed")
    for name, oid in PINS.items():
        data = (HERE/name).read_bytes()
        need(sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest() == oid, name)
    # Pin the interface, not its old timing records.
    old_code = live.identity(live.SEEDS[0])
    jobs = [dict(incumbent=key, group=i) for i in range(4) for key in OLD]
    random.Random(seed).shuffle(jobs)
    return dict(schema=SCHEMA, seed=seed, driver=digest(Path(__file__).read_bytes()), pins=PINS,
                prior_pins=live.PINS, contract=CONTRACT, images=IMAGES, clock="CLOCK_MONOTONIC_RAW",
                adapter_sha256=old_code["adapter_sha256"], requests=cache.REQUESTS, jobs=jobs,
                schedule_seeds=[seed*64+i*5 for i in range(12)], data_seeds=[seed*4+i for i in range(4)],
                scope="One complete client process. All residual wall time charged to the offer. "
                      "Prior proof and model costs unknown.")


# Same budget and priorities as the single-job trial. A previously loaded
# image can be reused, but the current job must pass all checks afresh.
async def choose(session, i, old, original, stack, candidate, loaded, activated, adapter):
    task = cache.REQUESTS[i]
    budget = limit(task)
    image, text, product = candidate
    begin = ns()
    if i == 0:
        await discover(session)
    q = await template(session, old, task, adapter)
    raw = await checked(session, sdk_ref.OFFER, dict(request=q, local_upper_ns=budget), adapter)
    consulted = ns()
    local = independent(old, i)
    need(all(raw[k] == v for k, v in local.items()), "independent cost decision")
    advised = local["reason"] == "accepted"
    if advised:
        need(prior.host() == CONTRACT["host"] and avx.available() and sys.platform == "linux" and
             os.uname().machine == "x86_64" and trial.certificate()["candidate"] == product and
             digest(image) == IMAGES[NEW] and digest(text) == CONTRACT["text"], "live identity")
    ready = ns()
    repeat = task["name"] == "repeat"
    permitted = advised and (not repeat or activated) and ready-begin <= budget
    mapped = False
    if permitted:
        if loaded is not None:
            observe(*loaded[2])
        else:
            need(task["name"] == "primary", "first activation")
            loaded = activate(stack, image, text)
            mapped = True
    checked_at = ns()
    target = loaded[1] if permitted and checked_at-begin <= budget else original
    selected = NEW if target is not original else old
    end = ns()
    if end-begin > budget and selected == NEW:
        target, selected = original, old
        end = ns()
    return target, loaded, dict(advice=local, response_sha256=digest(wire(raw)),
                                sdk_ns=consulted-begin, before_load_ns=ready-begin,
                                checked_ns=checked_at-begin, charge_ns=end-begin, mapped=mapped,
                                permitted=permitted, selected=selected, over_budget=end-begin > budget)


async def run_session(report, originals, data, candidate, stack):
    start = ns()
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    imported = ns()
    adapter = report["adapter_sha256"]
    params = StdioServerParameters(command=sys.executable, args=["-IB", str(HERE/"matrix_offer_stdio.py")],
                                   env={"PATH": ""}, cwd=os.getcwd())
    loaded = None
    observations = []
    async with stdio_client(params) as streams, ClientSession(*streams) as sdk:
        info = await sdk.initialize()
        await discover(sdk)
        await template(sdk, report["jobs"][0]["incumbent"], cache.REQUESTS[0], adapter)
        warm = ns()
        for job, seed in zip(report["jobs"], report["schedule_seeds"], strict=True):
            old, group = job["incumbent"], job["group"]
            original = originals[old]
            activated = False
            responses = []
            for i, task in enumerate(cache.REQUESTS):
                selected, loaded, decision = await choose(sdk, i, old, original, stack, candidate,
                                                          loaded, activated, adapter)
                spread = task["spread"]
                inputs = data[group][spread]
                row = live.application(seed, i, inputs, (original, selected))
                if task["name"] == "primary":
                    activated = decision["selected"] == NEW
                key = "mixed" if spread == 4 else "shifted"
                need([[digest(x) for x in triple] for triple in inputs] == report["inputs"][group][key],
                     "matrix immutability")
                responses.append(dict(decision=decision, timing=row))
            observations.append(responses)
        closing = ns()
    end = ns()
    if loaded:
        observe(*loaded[2])
    return dict(sdk=version("mcp"), protocol=info.protocolVersion, sdk_import_ns=imported-start,
                warmup_ns=warm-imported, work_ns=closing-warm, close_ns=end-closing, observations=observations)


def child(opts):
    report = identity(opts.seed)
    report["before"] = prior.host()
    need(report["before"] == CONTRACT["host"] and avx.available(), "fixed host")
    _, _, gemm = ref.load_main(opts.source_root.resolve(strict=True))
    compiler = fixed(opts.compiler.resolve(strict=True), ordered.COMPILER, 2 << 20)
    receipt = trial.certificate()
    with ExitStack() as stack, TemporaryDirectory(prefix="mixed-controls-") as build:
        work = Path(build)
        t0 = ns()
        controls, foreign = avx.controls(opts, work)
        t1 = ns()
        data, report["inputs"] = zip(*(cache.fixtures(seed) for seed in report["data_seeds"]), strict=True)
        t2 = ns()
        report["control_prep_ns"], report["inputs_ns"] = t1-t0, t2-t1
        report["inputs"] = list(report["inputs"])
        need(foreign == receipt["controls"], "qualified foreign images")
        originals = {name+"_avx2": fn for name, (_, fn) in zip(prior.COMPILERS, controls, strict=True)}
        need(all(foreign["products"][k]["image"] == IMAGES[k+"_avx2"] for k in prior.COMPILERS),
             "fixed incumbent registration")
        report["controls"] = foreign
        start = ns()
        candidate = live.build_bytes(compiler, work, gemm, receipt)
        report["rebuild_ns"] = ns()-start
        report["candidate"] = candidate[2]
        report.update(asyncio.run(run_session(report, originals, data, candidate, stack)))
    report["after"] = prior.host()
    return report


def measure(opts):
    need(opts.compiler is not None and opts.seed in SEEDS, "trial compiler and seed")
    cmd = [sys.executable, "-IB", str(Path(__file__).resolve()), "--worker",
           "--source-root", str(opts.source_root.resolve(strict=True)),
           "--compiler", str(opts.compiler.resolve(strict=True)), "--seed", str(opts.seed)]
    for key in (*prior.COMPILERS, "ld", "objdump"):
        cmd.extend(("--"+key, getattr(opts, key)))
    with TemporaryDirectory(prefix="mixed-matrix-") as folder:
        first = CPU()
        start = ns()
        result = subprocess.run(cmd, cwd=folder, capture_output=True, timeout=600)
        elapsed = ns()-start
        last = CPU()
        need(result.returncode == 0, result.stderr.decode("utf-8", "replace")[-3000:])
        need(not list(Path(folder).iterdir()), "empty temporary directory")
    return dict(json.loads(result.stdout), process_ns=elapsed, cpus=[first, last])


def checked_fee(timing, seed, i):
    design = live.paired_schedule(seed, i)
    need(all(timing[k] == v for k, v in design.items()) and
         len(timing["prepare_ns"]) == 2 and all(map(trial.positive, timing["prepare_ns"])),
         "order and preparation times")
    for full, raw in zip(timing["ns"], timing["kernel_ns"], strict=True):
        need(all(trial.positive(x) and x <= y for x, y in zip(raw, full, strict=True)), "kernel clocks")
    return [sum(column)+prep for column, prep in zip(zip(*timing["ns"], strict=True),
                                                    timing["prepare_ns"], strict=True)]


def decision(d, old, i, activated, loaded):
    task = cache.REQUESTS[i]
    expected = independent(old, i)
    cap = limit(task)
    need(d["advice"] == expected and
         d["response_sha256"] == sdk_ref.fingerprints([(live.request(old, task), expected)])[1],
         "independent SDK response")
    clocks = [d[k] for k in ("sdk_ns", "before_load_ns", "checked_ns", "charge_ns")]
    need(all(map(trial.positive, clocks)) and clocks == sorted(clocks), "decision clocks")
    permitted = (expected["reason"] == "accepted" and d["before_load_ns"] <= cap and
                 (task["name"] != "repeat" or activated))
    over = d["charge_ns"] > cap
    use = permitted and not over
    mapped = permitted and not loaded
    need(d["mapped"] is mapped and d["permitted"] is permitted and d["over_budget"] is over and
         d["selected"] == (NEW if use else old) and (not mapped or task["name"] == "primary"),
         "per-job eligibility and single mapping")
    return use, mapped


def combine(rows):
    keys = ("direct_ns", "routed_ns", "decision_ns", "sdk_ns", "net_ns", "switched", "retained",
            "over_budget", "fallback_charge_ns")
    return {k: sum(item[k] for item in rows) for k in keys}


def score(report, *, replay=False):
    seed = report["seed"]
    need(all(report[k] == v for k, v in identity(seed).items()), "fixed mixed trial identity")
    need(report["before"] == report["after"] == CONTRACT["host"] and report["cpus"] == [1, 1]
         and report["sdk"] == "1.29.0", "host and SDK")
    receipt = trial.certificate()
    need(report["candidate"] == receipt["candidate"] and report["controls"] == receipt["controls"],
         "approved products")
    if replay:
        for key, values in zip(report["data_seeds"], report["inputs"], strict=True):
            need(cache.fixtures(key)[1] == values, "independent matrix generation")
    coverage = trial.coverage([r["timing"] for group in report["observations"] for r in group], 2)
    need(coverage["samples"] == 2368*12 and coverage["calls"] == 296992*12 and
         coverage["words"] == 304119808*12, "complete mixed coverage")
    loaded = False
    details = []
    tasks = {k["name"]: [] for k in cache.REQUESTS}
    for job, seq, group in zip(report["jobs"], report["schedule_seeds"], report["observations"], strict=True):
        old = job["incumbent"]
        activated = False
        charges = []
        for i, (task, record) in enumerate(zip(cache.REQUESTS, group, strict=True)):
            d = record["decision"]
            use, mapped = decision(d, old, i, activated, loaded)
            loaded |= mapped
            if task["name"] == "primary":
                activated = use
            direct, routed = checked_fee(record["timing"], seq, i)
            charges.append(dict(direct_ns=direct, routed_ns=routed, decision_ns=d["charge_ns"],
                sdk_ns=d["sdk_ns"], net_ns=direct-routed-d["charge_ns"], switched=int(use),
                retained=int(not use), over_budget=int(d["over_budget"]),
                fallback_charge_ns=0 if use else d["charge_ns"]))
            tasks[task["name"]].append(charges[-1])
        details.append(dict(job, **combine(charges)))
    controls = {old: combine([r for r in details if r["incumbent"] == old]) for old in OLD}
    subtotals = {task: combine(entries) for task, entries in tasks.items()}
    total = combine(details)
    durations = {k: report[k] for k in ("control_prep_ns", "inputs_ns", "rebuild_ns", "sdk_import_ns",
                                         "warmup_ns", "work_ns", "close_ns", "process_ns")}
    need(all(map(trial.positive, durations.values())), "wall clocks")
    sdk = report["sdk_import_ns"]+report["warmup_ns"]+report["close_ns"]
    direct = total["direct_ns"]
    wall = report["process_ns"]
    shared = report["control_prep_ns"]+report["inputs_ns"]
    assigned = wall-shared-direct
    fixed = assigned-total["routed_ns"]-total["decision_ns"]
    leftover = fixed-sdk-report["rebuild_ns"]
    process_gap = wall-shared-sdk-report["rebuild_ns"]-report["work_ns"]
    need(0 <= process_gap <= leftover, "full process and work accounting")
    net = direct-assigned
    prefix, remaining = [], -fixed
    for detail in details:
        remaining += detail["net_ns"]
        prefix.append(remaining)
    need(remaining == net == total["net_ns"]-fixed, "two independent accounting forms")
    first = next((i+1 for i, v in enumerate(prefix) if v > 0), None)
    sustained = next((i+1 for i in range(len(prefix)) if min(prefix[i:]) > 0), None)
    return dict(schema=SCHEMA, seed=seed, primary_pass=net > 0, net_ns=net, charged_ns=assigned,
                charged_over_direct=assigned/direct, direct_ns=direct, process_ns=wall,
                excluded_ns=shared, fixed_ns=fixed, sdk_start_and_stop_ns=sdk, residual_ns=leftover,
                process_residual_ns=process_gap, durations=durations, totals=total, controls=controls,
                tasks=subtotals, job_details=details, coverage=coverage, mappings=int(loaded),
                prefix_ns=prefix, first_positive_job=first, positive_through_end_from_job=sustained)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--source-root", type=Path)
    action.add_argument("--replay", type=Path)
    cli.add_argument("--seed", type=int, choices=SEEDS)
    cli.add_argument("--worker", action="store_true", help=argparse.SUPPRESS)
    avx.configure(cli)
    opts = cli.parse_args()
    need(sys.byteorder == "little" and live.array("Q").itemsize == 8, "layout")
    if opts.replay:
        raw = opts.replay.read_bytes()
        report = json.loads(raw)
        need(raw == wire(report)+b"\n", "canonical JSON")
        result = score(report, replay=True)
        need(report["metrics"] == result, "full ledger")
    elif opts.worker:
        result = child(opts)
    else:
        result = measure(opts)
        result["metrics"] = score(result)
    sys.stdout.buffer.write(wire(result)+b"\n")


if __name__ == "__main__":
    main()
