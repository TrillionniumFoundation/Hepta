"""Measure one client pass against fixed matrix ledgers. No matrix build, load or execution."""
from __future__ import annotations

import argparse
import asyncio
import ctypes
from hashlib import sha1, sha256
from importlib.metadata import version
import json
import os
from pathlib import Path
import random
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

HERE = Path(__file__).resolve().parent
SCHEMA = "hepta.hia.matrix-sdk-cost.v1"
PINS = {
    "MATRIX_SDK_PROTOCOL.md": "7475b7271bf0d8fab703ec7651f07ac49da4c26d",
    "matrix_offer_stdio.py": "54b384555114083ba2110fb72d7e111bd5c3bbed",
    "reuse-710703.json": "339e31e993f6e791f41b3bd485271901121bf3d8",
    "reuse-710704.json": "65f08b17e3c0bd93d70071a11f828dfb4f295782",
    "offer-710803.json": "bd1c0bd2f715d32a46e6a27741c34877051bae81",
    "offer-710804.json": "bf3d022875bdeed57af54fefdb7eb3fa37e17d90",
}
HISTORY = {k: v for k, v in PINS.items() if k.startswith("reuse-")}
OLD = ("hia_sse2", "gxx_avx2", "clangxx_avx2", "rustc_avx2")
TASKS = ("short", "probe", "primary", "repeat", "shift")
SEEDS = (710803, 710804)
PANELS = ("cold", "warm")
SHUFFLE = 710901
CONTEXT = "hia_matrix_offer_context"
OFFER = "hia_matrix_offer"
CPU = ctypes.CDLL(None).sched_getcpu
CPU.argtypes, CPU.restype = [], ctypes.c_int


def ns():
    return time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)


def wire(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def pin(b):
    return sha256(b).hexdigest()


def need(ok, msg):
    if not ok:
        raise ValueError(msg)


def read(name):
    data = (HERE/name).read_bytes()
    need(sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest() == PINS[name], name)
    return data


def host():
    return dict(model=next(s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                           if s.startswith("model name")), processor=CPU(), affinity=sorted(os.sched_getaffinity(0)),
                clocksource=Path("/sys/devices/system/clocksource/clocksource0/current_clocksource").read_text().strip(),
                governor=Path("/sys/devices/system/cpu/cpu1/cpufreq/scaling_governor").read_text().strip())


def schedule():
    rng = random.Random(SHUFFLE)
    items = [(s, k, p) for s in SEEDS for k in OLD for p in PANELS]
    for j in range(3):
        rng.shuffle(items)
        for s, k, p in items:
            yield dict(seed=s, incumbent=k, panel=p, repeat=j)


def scenarios(seed, old):
    """Independently derive historical raw margins and measured net balance."""
    past = [json.loads(read(name)) for name in HISTORY]
    later = json.loads(read(f"offer-{seed}.json"))
    profile = later["contract"]
    need(profile["history"] == HISTORY and later["external_increment_ns"] == 0, "fixed prior identity")
    out, net = [], 0
    for i, name in enumerate(TASKS):
        item = later["events"][i][old]
        task = later["requests"][i]
        local = item["elapsed_ns"]
        query = dict(schema="hepta.hia.matrix-offer.v1", contract=profile, incumbent=old,
                     incumbent_image=later["images"][old], installed=True, task=name,
                     calls=task["calls"], ring=["spread"]*8 if i == 4 else ["spread", "bounded"]*4,
                     opt_in=True, other_upper_ns=0)
        need(task["name"] == name and pin(wire(query)) == item["request_sha256"], "request identity")
        amounts = []
        threshold = None
        if i < 2:
            reason = "volume"
        elif i == 4:
            reason = "distribution"
        elif old == "gxx_avx2":
            reason = "no_matched_history"
        else:
            for record in past:
                need(record["events"][i]["decision"]["route"] == "hia_avx2", "prior candidate")
                left, right = (record["controls"].index(key) for key in (old, "routed"))
                amounts.append(sum(row[left]-row[right] for row in record["queries"][i]["ns"]))
            threshold = 2*(local+1000000)
            reason = "accepted" if min(amounts) > threshold else "cost"
        use = reason == "accepted"
        need(item["decision"] == dict(reason=reason, use_candidate=use, selected="hia_avx2" if use else old),
             "independent decision")
        left, right = (later["controls"].index(key) for key in (old, "offer_"+old))
        net += sum(row[left]-row[right] for row in later["queries"][i]["ns"])-item["charge_ns"]
        expected = dict(status="eligible_for_local_check" if use else "retain", reason=reason,
                        request_sha256=pin(wire(query)), conditional_candidate="hia_avx2" if use else None,
                        history=HISTORY if amounts else {}, historical_savings_ns=amounts,
                        local_upper_ns=local, other_upper_ns=0, reserve_ns=1000000, threshold_ns=threshold)
        out.append((query, expected))
    need(net == later["metrics"]["sessions"][old]["net_ns"], "original measured balance")
    return out, net


def common(data, adapter):
    need(data["schema"] == "hepta.hia.matrix-offer-advice.v1" and data["adapter_sha256"] == adapter and
         data["fallback"] == "original" and all(data[k] is False for k in (
            "execution_authorized", "replacement_enabled", "local_image_checked", "target_checked",
            "measurements_verified", "server_measured", "caller_costs_verified")), "adapter and scope")


async def traverse(sdk, cases, adapter, cached=None):
    start = ns()
    times, sources, templates = [], [], []
    if cached is None:
        mark = ns()
        tools = (await sdk.list_tools()).tools
        need([t.name for t in tools] == [CONTEXT, OFFER] and
             all(t.annotations.readOnlyHint and not t.annotations.destructiveHint and
                 not t.annotations.openWorldHint for t in tools), "tool identity")
        discovery = ns()-mark
    else:
        discovery = 0

    async def call(tool, args):
        response = await sdk.call_tool(tool, args)
        data = response.structuredContent
        need(not response.isError and json.loads(response.content[0].text) == data, "consistent result")
        common(data, adapter)
        sources.append(pin(wire(data)))
        return data

    for i, (query, expected) in enumerate(cases):
        mark = ns()
        if cached is None:
            response = await call(CONTEXT, dict(incumbent=query["incumbent"], task=query["task"]))
            template = response["request"]
            need(response["status"] == "template" and
                 template == dict(query, opt_in=False, other_upper_ns=None), "disabled template")
        else:
            template = cached[i]
        templates.append(template)
        prepared = ns()
        updated = dict(template, opt_in=True, other_upper_ns=0)
        data = await call(OFFER, dict(request=updated, local_upper_ns=expected["local_upper_ns"]))
        need(all(data[k] == v for k, v in expected.items()), "historical answer")
        times.append([prepared-mark, ns()-prepared])
    end = ns()
    return dict(elapsed_ns=end-start, discovery_ns=discovery, task_ns=times, responses=sources), templates


async def child(seed, incumbent, panel):
    begin = ns()
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    imported = ns()
    adapter = pin(read("matrix_offer_stdio.py"))
    cases, net = scenarios(seed, incumbent)
    before = CPU()
    params = StdioServerParameters(command=sys.executable, args=["-IB", str(HERE/"matrix_offer_stdio.py")],
                                   env={"PATH": ""}, cwd=os.getcwd())
    measured = ns()
    async with stdio_client(params) as streams, ClientSession(*streams) as sdk:
        info = await sdk.initialize()
        initialized = ns()
        first, _ = await traverse(sdk, cases, adapter)
        extra = {}
        if panel == "warm":
            fresh, templates = await traverse(sdk, cases, adapter)
            cached, _ = await traverse(sdk, cases, adapter, templates)
            extra = dict(discovery=fresh, cached=cached)
        closing = ns()
    end = ns()
    after = CPU()
    return dict(panel=panel, seed=seed, incumbent=incumbent, sdk=version("mcp"),
                protocol=info.protocolVersion, original_net_ns=net, cpus=[before, after],
                import_ns=imported-begin, evidence_ns=measured-imported,
                sdk_ns=end-measured, init_ns=initialized-measured, close_ns=end-closing,
                initial=first, **extra)


SOURCES = {
    "matrix_offer.py": "41980cee93acd90a9fccff389635b8cb1fe4587b",
    "time_matrix_cache.py": "4b854d5b7e678134a402077d505afb41f24c5ef4",
    "time_matrix_agent.py": "c300771e450c0257d85e752520f85699c0eae053",
    "matrix_avx2.py": "9e703d0afc143d56169817a2aedfbba4f98cfec6",
    "prove_ordered_gemm.py": "7d8e6bfea9213e02aa4325339c7a4d6a2233ad89",
    "time_four_columns.py": "e61b441f1dc056b6b0333765a6088acadf151561",
    "time_ordered_gemm.py": "a7792be20848b6126d09baf29a395f3165b5d2d0",
    "time_binary64.py": "63fdcb5ebdd8eb4390dbf6c3642799daf0645868",
    "check_binary64.py": "d2c6cbc0749b8ce7081f3f9307074ccfd96769a2",
    "typed_linux.py": "bb0d123812aa52b8675b8deb62c5c8dde36f9a07",
}


def fingerprints(cases):
    common_data = dict(schema="hepta.hia.matrix-offer-advice.v1", adapter_sha256=pin(read("matrix_offer_stdio.py")),
                       sources=SOURCES, execution_authorized=False, replacement_enabled=False,
                       fallback="original", local_image_checked=False, target_checked=False,
                       measurements_verified=False, server_measured=False, caller_costs_verified=False)
    expected = []
    for query, answer in cases:
        template = dict(query, opt_in=False, other_upper_ns=None)
        expected.append(pin(wire(dict(common_data, status="template", request=template))))
        expected.append(pin(wire(dict(common_data, **answer))))
    return expected


def identity():
    read("MATRIX_SDK_PROTOCOL.md")
    return dict(schema=SCHEMA, source_sha256=pin(Path(__file__).read_bytes()), pins=PINS,
                schedule_seed=SHUFFLE, clock="CLOCK_MONOTONIC_RAW",
                scope="Separate retrospective SDK overhead. No new matrix or model execution.")


def collect():
    report = identity()
    report["before"] = host()
    need(report["before"]["affinity"] == [1], "pin to CPU 1")
    rows = []
    for spec in schedule():
        args = [sys.executable, "-IB", str(Path(__file__).resolve()), "--child", spec["panel"],
                "--seed", str(spec["seed"]), "--incumbent", spec["incumbent"]]
        with TemporaryDirectory(prefix="matrix-client-") as work:
            first = CPU()
            start = ns()
            result = subprocess.run(args, cwd=work, capture_output=True, timeout=90)
            elapsed = ns()-start
            last = CPU()
            need(result.returncode == 0, result.stderr.decode("utf-8", "replace")[-2200:])
            need(not list(Path(work).iterdir()), "empty working directory")
            rows.append(dict(spec=spec, client=json.loads(result.stdout), cpus=[first, last],
                             cold_or_warm_process_ns=elapsed))
    report["runs"] = rows
    report["after"] = host()
    return report


def valid(x):
    return type(x) is int and 0 < x < 1 << 63


def stats(values):
    need(len(values) == 3, "three repeats")
    return dict(min=min(values), median=median(values), max=max(values))


def check_pass(data, fingerprints, cached=False):
    need(data["responses"] == (fingerprints[1::2] if cached else fingerprints), "SDK transcript")
    discovery = data["discovery_ns"]
    need((discovery == 0 if cached else valid(discovery)) and len(data["task_ns"]) == 5 and
         all(valid(a) and valid(b) for a, b in data["task_ns"]) and valid(data["elapsed_ns"]) and
         discovery+sum(a+b for a, b in data["task_ns"]) <= data["elapsed_ns"], "traversal charges")
    return data["elapsed_ns"]


def score(report):
    need(all(report[k] == v for k, v in identity().items()), "sources and pins")
    need(report["before"]["affinity"] == report["after"]["affinity"] == [1], "affinity")
    aggregate = {}
    protocols = set()
    changes = 0
    costs = 0
    for seed in SEEDS:
        for old in OLD:
            cases, net = scenarios(seed, old)
            aggregate[seed, old] = dict(original=net, expected=fingerprints(cases), observations={})
    for row, spec in zip(report["runs"], schedule(), strict=True):
        client = row["client"]
        need(row["spec"] == spec and all(client[k] == spec[k] for k in ("seed", "incumbent", "panel"))
             and client["sdk"] == "1.29.0", "fixed client identity")
        protocols.add(client["protocol"])
        for a, b in (row["cpus"], client["cpus"]):
            need(type(a) is type(b) is int and min(a, b) >= 0, "processor number")
            changes += a != b
        group = aggregate[spec["seed"], spec["incumbent"]]
        need(client["original_net_ns"] == group["original"], "net ledger")
        expected = group["expected"]
        duration = row["cold_or_warm_process_ns"]
        costs += duration
        fields = ("sdk_ns", "init_ns", "import_ns", "evidence_ns", "close_ns")
        need(valid(duration) and all(valid(client[k]) for k in fields) and
             client["import_ns"]+client["evidence_ns"]+client["sdk_ns"] <= duration,
             "child wall")
        warm = spec["panel"] == "warm"
        first = check_pass(client["initial"], expected)
        included = client["init_ns"]+first+client["close_ns"]
        if warm:
            discovery = check_pass(client["discovery"], expected)
            cached = check_pass(client["cached"], expected, cached=True)
            included += discovery+cached
            samples = dict(discovery=discovery, cached=cached, warm_process=duration)
        else:
            need("discovery" not in client and "cached" not in client, "one cold traversal")
            samples = dict(cold=duration, sdk=client["sdk_ns"], init=client["init_ns"],
                           close=client["close_ns"], imports=client["import_ns"], initial=first)
        need(included <= client["sdk_ns"], "SDK time")
        for name, t in samples.items():
            group["observations"].setdefault(name, []).append(t)
    need(len(protocols) == 1, "protocol")
    paths = ("cold", "sdk", "discovery", "cached")
    summaries = {}
    for (seed, old), group in aggregate.items():
        samples = group["observations"]
        sums = {name: stats(times) for name, times in samples.items()}
        net = {p: stats([group["original"]-t for t in samples[p]]) for p in paths}
        summaries[f"{seed}_{old}"] = dict(original_ns=group["original"], fees_ns=sums, residual_ns=net)
    passed = {path: all(v["residual_ns"][path]["median"] > 0 for k, v in summaries.items()
                        if k.endswith(("clangxx_avx2", "rustc_avx2"))) for path in paths}
    return dict(schema=SCHEMA, clients=len(report["runs"]), server_sessions=48, traversals=96,
                calls=840, protocol=next(iter(protocols)), processor_changes=changes,
                worker_total_ns=costs, before=report["before"], after=report["after"],
                medians_positive=passed, results=summaries)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    modes = cli.add_mutually_exclusive_group(required=True)
    modes.add_argument("--measure", action="store_true")
    modes.add_argument("--replay", type=Path)
    modes.add_argument("--child", choices=PANELS, help=argparse.SUPPRESS)
    cli.add_argument("--seed", type=int, choices=SEEDS, help=argparse.SUPPRESS)
    cli.add_argument("--incumbent", choices=OLD, help=argparse.SUPPRESS)
    args = cli.parse_args()
    if args.child:
        need(args.seed in SEEDS and args.incumbent in OLD, "client invocation")
        result = asyncio.run(child(args.seed, args.incumbent, args.child))
    elif args.replay:
        raw = args.replay.read_bytes()
        record = json.loads(raw)
        need(raw == wire(record)+b"\n", "canonical timing record")
        result = score(record)
        need(result == record["metrics"], "replayed summary")
    else:
        result = collect()
        result["metrics"] = score(result)
    sys.stdout.buffer.write(wire(result)+b"\n")


if __name__ == "__main__":
    main()
