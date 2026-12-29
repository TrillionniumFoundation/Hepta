"""Cross-check one bounded stdio subset against the original SDK peers.

The client imports neither the planner nor any timing/measurement module.
The earlier records supply the prior panels. The later records are holdouts.
"""
from __future__ import annotations

import asyncio
from copy import deepcopy
from hashlib import sha1, sha256
from importlib.metadata import version
import json
from pathlib import Path
import sys
from tempfile import TemporaryDirectory

import argparse
from contextlib import asynccontextmanager
import os
import random
from statistics import median
import subprocess
import time

HERE = Path(__file__).resolve().parent
CLIENT = "5fab4b0918771c3de26ccc023a989fa12ff72f3c"
PROTOCOL = "b1764fc6d35a1b5a22c1d06d2f25192bc71e35a0"
HISTORY = {"reuse-710703.json": "339e31e993f6e791f41b3bd485271901121bf3d8",
           "reuse-710704.json": "65f08b17e3c0bd93d70071a11f828dfb4f295782"}
HOLDOUT = {"offer-710803.json": "bd1c0bd2f715d32a46e6a27741c34877051bae81",
           "offer-710804.json": "bf3d022875bdeed57af54fefdb7eb3fa37e17d90"}
CONTEXT = "hia_matrix_offer_context"
CHECK = "hia_matrix_offer"
OLD = ("hia_sse2", "gxx_avx2", "clangxx_avx2", "rustc_avx2")
TASKS = ("short", "probe", "primary", "repeat", "shift")
CANDIDATE = "hia_avx2"
RESERVE = 1000000


def need(ok, message):
    if not ok:
        raise ValueError(message)


def wire(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(value):
    return sha256(wire(value)).hexdigest()


def read(name, oid):
    need(Path(name).name == name, "filename")
    data = (HERE/name).read_bytes()
    need(sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest() == oid, name)
    return data


def history_margins(priors, index, key):
    amount = []
    for record in priors:
        event = record["events"][index]
        need(event["decision"]["name"] == TASKS[index] and event["decision"]["route"] == CANDIDATE,
             "prior selection")
        labels = record["controls"]
        direct, routed = labels.index(key), labels.index("routed")
        samples = record["queries"][index]["ns"]
        amount.append(sum(row[direct]-row[routed] for row in samples))
    return amount


def reconstruct(priors, i, key, local, extra=0):
    if i in (0, 1):
        return "volume", [], None
    if i == 4:
        return "distribution", [], None
    if key == "gxx_avx2":
        return "no_matched_history", [], None
    values = history_margins(priors, i, key)
    limit = 2*(local+extra+RESERVE)
    return "accepted" if all(n > limit for n in values) else "cost", values, limit


def corroborate(reply, why, amounts, threshold):
    ok = why == "accepted"
    need(reply["status"] == ("eligible_for_local_check" if ok else "retain") and
         reply["conditional_candidate"] == (CANDIDATE if ok else None) and
         reply["reason"] == why and reply["history"] == (HISTORY if amounts else {}) and
         reply["historical_savings_ns"] == amounts and reply["threshold_ns"] == threshold and
         reply["reserve_ns"] == RESERVE, "independent reconstruction")


async def evaluate_records(call, priors, holdouts):
    templates = {}
    for name in TASKS:
        for old in OLD:
            data = await call(CONTEXT, dict(incumbent=old, task=name))
            q = data["request"]
            need(data["status"] == "template" and q["opt_in"] is False and q["other_upper_ns"] is None and
                 q["task"] == name and q["incumbent"] == old and q["contract"]["history"] == HISTORY,
                 "disabled template")
            templates[name, old] = q
    accepts = 0
    ledger = {}
    for record in holdouts:
        net = dict.fromkeys(OLD, 0)
        need(record["contract"]["history"] == HISTORY and record["reserve_ns"] == RESERVE and
             record["external_increment_ns"] == 0, "prior cost contract")
        for i, name in enumerate(TASKS):
            group = record["events"][i]
            row = record["queries"][i]
            for old in OLD:
                event = group[old]
                local = event["elapsed_ns"]
                q = dict(templates[name, old], opt_in=True, other_upper_ns=0)
                need(digest(q) == event["request_sha256"] and q["contract"] == record["contract"] and
                     q["incumbent_image"] == record["images"][old] and row["calls"] == q["calls"],
                     "recorded request")
                answer = await call(CHECK, dict(request=q, local_upper_ns=local))
                need(answer["request_sha256"] == digest(q) and answer["local_upper_ns"] == local and
                     answer["other_upper_ns"] == 0, "proposal identity")
                reason, savings, fee = reconstruct(priors, i, old, local)
                corroborate(answer, reason, savings, fee)
                use = reason == "accepted"
                accepts += use
                need(event["decision"] == dict(reason=reason, use_candidate=use,
                     selected=CANDIDATE if use else old), "previous decision")
                if savings:
                    need(event["current"]["savings_ns"] == savings, "earlier admission evidence")
                left = record["controls"].index(old)
                right = record["controls"].index("offer_"+old)
                amount = sum(sample[left]-sample[right] for sample in row["ns"])-event["charge_ns"]
                need(amount == record["metrics"]["by_task"][name][old]["net_ns"], "raw balance")
                net[old] += amount
        need(all(amount == record["metrics"]["sessions"][key]["net_ns"] for key, amount in net.items()),
             "total balance")
        ledger[str(record["seed"])] = net
    need(accepts == 12, "conditional count")
    return templates, ledger


async def edge_cases(call, priors, samples):
    base = samples["primary", "rustc_avx2"]
    query = dict(base, opt_in=True, other_upper_ns=0)
    async def test(q, local, why):
        data = await call(CHECK, dict(request=q, local_upper_ns=local))
        if why in ("accepted", "cost"):
            expected = reconstruct(priors, 2, "rustc_avx2", local, q["other_upper_ns"])
            need(expected[0] == why, "budget label")
            corroborate(data, *expected)
        else:
            corroborate(data, why, [], None)
        return data
    await test(base, None, "not_opted_in")
    await test(dict(base, opt_in=True), 1, "unknown_cost")
    await test(query, None, "unknown_local_cost")
    await test(dict(query, installed=False), 1, "not_installed")
    await test(dict(query, calls=131071), 1, "request_mismatch")
    await test(dict(query, ring=["spread"]*8), 1, "request_mismatch")
    await test(dict(query, incumbent_image=samples["primary", "hia_sse2"]["incumbent_image"]),
               1, "request_mismatch")
    # floor((minimum-1)/2) is the last integral total fee that can pass.
    limit = (min(history_margins(priors, 2, "rustc_avx2"))-1)//2-RESERVE
    edge = await test(query, limit, "accepted")
    await test(query, limit+1, "cost")
    await test(dict(query, other_upper_ns=1), limit, "cost")
    bad = deepcopy(query)
    bad["contract"]["host"]["processor"] = 2
    for args in (dict(request=bad, local_upper_ns=0),
                 dict(request=query, local_upper_ns=-1),
                 dict(request=query, local_upper_ns=0, savings_ns=[10, 20]),
                 dict(request=query, local_upper_ns=0, path="unsupported")):
        await call(CHECK, args, error=True)
    await call("hia_matrix_install", {}, error=True)
    need(await test(query, limit, "accepted") == edge, "stateless repeat")
    return limit


read("MATRIX_SUBSET_PROTOCOL.md", PROTOCOL)
read("matrix_subset_client.py", CLIENT)
sys.path.insert(0, str(HERE))
import matrix_subset_client as subset

MODES = ("sdk", "subset")


def ns():
    return time.clock_gettime_ns(time.CLOCK_MONOTONIC_RAW)


@asynccontextmanager
async def connect(client, server, work):
    if client == "sdk":
        from mcp import ClientSession, StdioServerParameters
        from mcp.client.stdio import stdio_client
        script, _ = subset.peer(server)
        cmd = StdioServerParameters(command=sys.executable, args=["-IB", str(script)], env={"PATH": ""}, cwd=work)
        async with stdio_client(cmd) as streams, ClientSession(*streams) as sdk:
            yield sdk
    else:
        async with subset.session(server, work) as sdk:
            yield sdk


async def session(client, server):
    _, adapter = subset.peer(server)
    priors = [json.loads(read(k, v)) for k, v in HISTORY.items()]
    held = [json.loads(read(k, v)) for k, v in HOLDOUT.items()]
    with TemporaryDirectory(prefix="offer-pair-") as work:
        start = ns()
        async with connect(client, server, work) as sdk:
            info = await sdk.initialize()
            tools = (await sdk.list_tools()).tools
            need([t.name for t in tools] == [CONTEXT, CHECK] and
                 all(t.annotations.readOnlyHint and not t.annotations.destructiveHint and
                     not t.annotations.openWorldHint and t.annotations.idempotentHint for t in tools),
                 "only read-only tools")
            need(info.protocolVersion == "2025-11-25", "MCP revision")
            start_calls = ns()
            description = [dict(name=t.name, description=t.description, inputSchema=t.inputSchema,
                annotations={k: getattr(t.annotations, k) for k in (
                    "destructiveHint", "idempotentHint", "readOnlyHint", "openWorldHint")}) for t in tools]
            transcript = []
            sources = {}

            async def call(name, args, error=False):
                reply = await sdk.call_tool(name, args)
                need(bool(reply.isError) == error, "MCP response type "+name)
                data = reply.structuredContent
                if not error:
                    need(data["schema"] == "hepta.hia.matrix-offer-advice.v1" and
                         data["adapter_sha256"] == adapter and data["fallback"] == "original" and
                         all(data[flag] is False for flag in ("execution_authorized", "replacement_enabled",
                             "local_image_checked", "target_checked", "measurements_verified",
                             "server_measured", "caller_costs_verified")), "read-only result")
                    need(len(reply.content) == 1 and json.loads(reply.content[0].text) == data,
                         "text and structured result")
                    if not sources:
                        for file, blob in data["sources"].items():
                            read(file, blob)
                            sources[file] = blob
                    need(len(sources) == 10 and data["sources"] == sources, "unchanged server sources")
                elif data is not None:
                    need(data["status"] == "retain" and not data["execution_authorized"] and
                         data["conditional_candidate"] is None, "no proposal on MCP error")
                # Keep the actual identity above. Ignore only that field in the
                # semantic projection, and do not compare diagnostic wording.
                projected = None if error else {k: v for k, v in data.items() if k != "adapter_sha256"}
                transcript.append([name, digest(args), error, digest(projected)])
                return data

            templates, ledger = await evaluate_records(call, priors, held)
            limit = await edge_cases(call, priors, templates)
            need(not list(Path(work).iterdir()) and len(transcript) == 76 and
                 sum(row[2] for row in transcript) == 5, "scope or count")
            observations = dict(toolset_sha256=digest(description), protocol=info.protocolVersion, tools=[t.name for t in tools],
                        adapter_sha256=adapter, calls=len(transcript), protocol_errors=5,
                        templates=20, reconstructed=40, conditional=12, retained=28,
                        independent_net_ns=ledger, rust_primary_last_local_ns=limit,
                        transcript_sha256=digest(transcript), candidate_execution=False)


            closing = ns()
        finish = ns()
        need(not list(Path(work).iterdir()), "empty workspace")
    return dict(observations=observations, setup_ns=start_calls-start, calls_ns=closing-start_calls,
                close_ns=finish-closing)


def schedule():
    rng = random.Random(711101)
    pairs = [(c, s) for c in MODES for s in MODES]
    for j in range(3):
        rng.shuffle(pairs)
        for c, s in pairs:
            yield dict(client=c, server=s, repeat=j)


def identity():
    return dict(schema="hepta.hia.stdio-cross.v1", sdk=version("mcp"), seed=711101,
                source=sha256(Path(__file__).read_bytes()).hexdigest(), client=CLIENT, protocol=PROTOCOL,
                peers={k: subset.peer(k)[1] for k in MODES}, history=HISTORY, held=HOLDOUT,
                scope="Two read-only tools and serial MCP 2025-11-25 stdio messages only.")


def run():
    report = identity()
    need(report["sdk"] == "1.29.0" and os.sched_getaffinity(0) == {1}, "SDK and CPU")
    records = []
    for entry in schedule():
        cmd = [sys.executable, "-IB", str(Path(__file__).resolve()), "--pair", entry["client"], entry["server"]]
        with TemporaryDirectory(prefix="cross-") as work:
            start = ns()
            trial = subprocess.run(cmd, cwd=work, capture_output=True, timeout=60)
            elapsed = ns()-start
            need(trial.returncode == 0, trial.stderr.decode("utf-8", "replace")[-2600:])
            need(not list(Path(work).iterdir()), "no local files")
        records.append(dict(entry, elapsed_ns=elapsed, **json.loads(trial.stdout)))
    return dict(report, runs=records)


def score(record):
    need(all(record[k] == v for k, v in identity().items()) and record["sdk"] == "1.29.0", "pinned driver")
    groups = {}
    reference = None
    for spec, item in zip(schedule(), record["runs"], strict=True):
        need(all(item[k] == v for k, v in spec.items()), "schedule")
        evidence = dict(item["observations"])
        need(evidence.pop("adapter_sha256") == record["peers"][spec["server"]] and
             evidence["protocol"] == "2025-11-25" and evidence["calls"] == 76 and
             evidence["reconstructed"] == 40 and evidence["conditional"] == 12 and evidence["retained"] == 28
             and evidence["protocol_errors"] == 5 and not evidence["candidate_execution"], "test scope")
        if reference is None:
            reference = evidence
        need(reference == evidence, "schema, transcript or replay mismatch")
        group = groups.setdefault(spec["client"]+"_"+spec["server"], {})
        for key in ("elapsed_ns", "setup_ns", "calls_ns", "close_ns"):
            need(type(item[key]) is int and item[key] > 0, "wall measurement")
            group.setdefault(key, []).append(item[key])
        need(item["elapsed_ns"] >= item["setup_ns"]+item["calls_ns"]+item["close_ns"], "client process clock")
    need(len(groups) == 4, "complete pairs")
    values = {g: {k: dict(min=min(v), median=median(v), max=max(v)) for k, v in fields.items()}
              for g, fields in groups.items()}
    return dict(reference=reference, timings=values, sessions=12, tool_calls=912,
                approved_for_fixed_trial=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument("--measure", action="store_true")
    mode.add_argument("--replay", type=Path)
    mode.add_argument("--pair", nargs=2, choices=MODES, help=argparse.SUPPRESS)
    opts = parser.parse_args()
    if opts.pair:
        result = asyncio.run(session(*opts.pair))
    elif opts.replay:
        raw = opts.replay.read_bytes()
        record = json.loads(raw)
        result = score(record)
        need(raw == wire(record)+b"\n" and result == record["metrics"], "summary replay")
    else:
        result = run()
        result["metrics"] = score(result)
    sys.stdout.buffer.write(wire(result)+b"\n")


if __name__ == "__main__":
    main()
