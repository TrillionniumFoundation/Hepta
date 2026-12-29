"""Warm read-only MCP advice with a separate local numerical trial on one fixed matrix image."""
from __future__ import annotations

import argparse
from array import array
import asyncio
from contextlib import ExitStack
import ctypes as C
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
import time_matrix_sdk as sdk_ref
import time_matrix_cache as cache
from time_matrix_cache import trial, prior, avx, ref, ordered, fixed, wire, digest, need, ns, observe
from time_matrix_agent import address, CPU, U

SCHEMA = "hepta.hia.matrix-live.v1"
SEEDS = (710903, 710904)
OLD = sdk_ref.OLD
NEW = "hia_avx2"
IMAGES = {
    "clangxx_avx2": "29614ee24df6c6ebaa78441d9d7d2dd6b83a694208ac96a761c38e9255a4eacb",
    "gxx_avx2": "6456aaf9d9cb0b2db4f1fa8e36ab4a02aa73f274a85878059a0b47a4edfb1f38",
    "hia_avx2": "6247847f3dfcaed4435d1e3268ec0a359132a232f1cd827da819d61ec3f82d44",
    "hia_sse2": "192560f6c2ea879cc8149e9e0ad97304531e137da8a6aa1f4c818f524631ff0d",
    "rustc_avx2": "7a9af595b217e659cfd0884a186031d33a2775e0330fe268177aed1d46e9945f"
}
CONTRACT = {
    "abi": "SysV (H,h_bytes,W,w_bytes,Y,y_bytes,N)->u64",
    "arithmetic": "finite binary32 lifted to binary64, separate ordered mul and add, RNE",
    "core": "3f07dbc2dc8092ba9b9f01c341ac0470d34106eea92029c4c25a2e3b93fbf975",
    "generator": "time_matrix_agent.ring",
    "h_layout": "rows",
    "history": {
        "reuse-710703.json": "339e31e993f6e791f41b3bd485271901121bf3d8",
        "reuse-710704.json": "65f08b17e3c0bd93d70071a11f828dfb4f295782"
    },
    "host": {
        "affinity": [
            1
        ],
        "clocksource": "tsc",
        "governor": "performance",
        "model": "AMD RYZEN AI MAX+ 395 w/ Radeon 8060S",
        "processor": 1,
        "resolution_seconds": 1e-9
    },
    "image": "6247847f3dfcaed4435d1e3268ec0a359132a232f1cd827da819d61ec3f82d44",
    "isa": "Linux x86_64 AVX2",
    "k": 128,
    "n": 512,
    "qualification": "3a2b89440c10a99398e2286c493993e9c34921417db9b111345aef1dec2f7db9",
    "rows": 2,
    "source": "c300771e450c0257d85e752520f85699c0eae053",
    "symbol": "r17_gemm2x128",
    "text": "678539552711cdec429a1f2be40fb33c2f43eb696199c1326d80adf60146c73f",
    "w_layout": "columns",
    "y_layout": "rows"
}
PINS = {"time_matrix_sdk.py": "c09545f072fe964e34cc8a137336987229bcebaa",
        "time_matrix_cache.py": "4b854d5b7e678134a402077d505afb41f24c5ef4",
        "MATRIX_LIVE_PROTOCOL.md": "a0cff103a96298466c08f6daf961a3d1dfa93412"}


def identity(seed):
    from hashlib import sha1
    need(type(seed) is int and seed in SEEDS, "predeclared seed")
    for name, oid in PINS.items():
        data = (HERE/name).read_bytes()
        need(sha1(b"blob "+str(len(data)).encode()+b"\0"+data).hexdigest() == oid, name)
    cache.identity(cache.SEEDS[0])
    sequence = list(OLD)
    random.Random(seed).shuffle(sequence)
    return dict(schema=SCHEMA, seed=seed, source_sha256=digest(Path(__file__).read_bytes()),
                sources=PINS, contract=CONTRACT, images=IMAGES, incumbent_order=sequence,
                history=sdk_ref.HISTORY, adapter_sha256=digest(sdk_ref.read("matrix_offer_stdio.py")),
                requests=cache.REQUESTS, clock="CLOCK_MONOTONIC_RAW", other_increment_ns=0,
                scope="Warm SDK and verified inert local candidate. Activation requires two decisions. "
                      "Model development and prior qualification costs unknown.")


def build_bytes(compiler, work, gemm, receipt):
    """Recreate the one qualified object and image. No mapping, dlsym or matrix call."""
    from hepta.hia_safe_core_leaf_elf import bind_scalar_leaf_artifact
    need(gemm.classify(gemm.reference_program()).sha256 == CONTRACT["core"] and
         gemm.BUFFER_EXPORTS == ((CONTRACT["symbol"], 1 << 20),), "fixed application")
    emitter = ordered.invoke(compiler, fixed(HERE/"ordered_avx2.hepta", avx.SOURCE, 1 << 17), work)
    linker = ordered.invoke(compiler, fixed(HERE.parent/"hia_multi_leaf/native/link.hepta",
                            ordered.LINK_SRC, 1 << 17), work)
    need(digest(emitter) == avx.EMITTER and digest(linker) == ordered.LINKER, "qualified tools")
    obj = ordered.invoke(emitter, avx.REQUEST, work)
    image = ordered.invoke(linker, obj, work)
    binding = bind_scalar_leaf_artifact(obj, image, ordered.NAME)
    text = binding["text"]
    info = dict(object=digest(obj), image=digest(image), text=digest(text), text_bytes=len(text))
    need(info == receipt["candidate"] and info["text"] == avx.TEXT and info["image"] == IMAGES[NEW]
         and binding["entry"] == 0 and binding["text_vaddr"] == 4096, "qualified inert candidate")
    return image, text, info


def activate(stack, image, text):
    """This sole mapping point is reachable only after the two independent checks."""
    need(digest(image) == IMAGES[NEW] and digest(text) == CONTRACT["text"], "approved candidate")
    fd, path = stack.enter_context(ordered.sealed(image))
    library = C.CDLL(path)
    target = ref.GEMM((ordered.NAME, library))
    ptr = C.cast(target, C.c_void_p).value
    observe(fd, ptr, text)
    return library, target, (fd, ptr, text)


def request(old, task):
    ring = ["spread", "bounded"]*4 if task["spread"] == 4 else ["spread"]*8
    return dict(schema="hepta.hia.matrix-offer.v1", contract=CONTRACT, incumbent=old,
                incumbent_image=IMAGES[old], installed=True, task=task["name"],
                calls=task["calls"], ring=ring, opt_in=True, other_upper_ns=0)


def limit(task):
    return 11000000 if task["name"] == "repeat" else 40000000


def independent(old, i):
    """No import of the server or its selection rule. Use the pre-offer raw panels only."""
    task = cache.REQUESTS[i]
    cap = limit(task)
    savings = []
    threshold = None
    if task["spread"] != 4:
        reason = "distribution"
    elif task["calls"] not in (131072, 16384):
        reason = "volume"
    elif old == "gxx_avx2":
        reason = "no_matched_history"
    else:
        for filename in sdk_ref.HISTORY:
            prior_run = json.loads(sdk_ref.read(filename))
            row = prior_run["queries"][i]
            event = prior_run["events"][i]
            need(row["calls"] == task["calls"] and event["decision"]["route"] == NEW and
                 event["context"]["target"] == CONTRACT["host"] and event["context"]["n"] == 512 and
                 event["context"]["core"] == CONTRACT["core"] and event["context"]["spread"] == 4 and
                 prior_run["certified"] == CONTRACT["qualification"], "historical context")
            panel = prior_run["controls"]
            a, b = panel.index(old), panel.index("routed")
            savings.append(sum(turn[a]-turn[b] for turn in row["ns"]))
        threshold = 2*(cap+1000000)
        reason = "accepted" if min(savings) > threshold else "cost"
    accepted = reason == "accepted"
    return dict(reason=reason, status="eligible_for_local_check" if accepted else "retain",
                request_sha256=digest(wire(request(old, task))),
                conditional_candidate=NEW if accepted else None, history=sdk_ref.HISTORY if savings else {},
                historical_savings_ns=savings, local_upper_ns=cap, other_upper_ns=0,
                reserve_ns=1000000, threshold_ns=threshold)


async def discover(session):
    tools = (await session.list_tools()).tools
    need([x.name for x in tools] == [sdk_ref.CONTEXT, sdk_ref.OFFER] and
         all(t.annotations.readOnlyHint and not t.annotations.destructiveHint and
             not t.annotations.openWorldHint for t in tools), "fixed read-only tools")


async def checked(session, tool, args, adapter):
    reply = await session.call_tool(tool, args)
    data = reply.structuredContent
    need(not reply.isError and len(reply.content) == 1 and json.loads(reply.content[0].text) == data,
         "consistent MCP response")
    sdk_ref.common(data, adapter)
    need(data["sources"] == sdk_ref.SOURCES, "source identities")
    return data


async def template(session, old, task, adapter):
    expected = request(old, task)
    reply = await checked(session, sdk_ref.CONTEXT, dict(incumbent=old, task=task["name"]), adapter)
    need(reply["status"] == "template" and reply["request"] == dict(expected, opt_in=False, other_upper_ns=None),
         "disabled template")
    return dict(reply["request"], opt_in=True, other_upper_ns=0)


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
        if repeat:
            need(loaded is not None, "prior primary use")
            observe(*loaded[2])
        else:
            need(loaded is None and task["name"] == "primary", "single activation")
            loaded = activate(stack, image, text)
            mapped = True
    checked_at = ns()
    target = loaded[1] if permitted and checked_at-begin <= budget else original
    selected = NEW if target is not original else old
    end = ns()
    if end-begin > budget and selected == NEW:
        target, selected = original, old
        end = ns()
    return target, loaded, dict(advice=local, sdk_ns=consulted-begin, before_load_ns=ready-begin,
                                checked_ns=checked_at-begin, charge_ns=end-begin, mapped=mapped,
                                permitted=permitted, selected=selected, over_budget=end-begin > budget)


def paired_schedule(seed, i):
    task = cache.REQUESTS[i]
    width = [1, 64, 128, 128, 64][i]
    turns = trial.order(random.Random(seed+i), 2, task["calls"]//width)
    return dict(calls=task["calls"], batch=width, order=turns)


def jobs(data, width):
    out = (U*(1024*width))()
    inputs = [(address(h), address(w), y.tobytes()) for h, w, y in data]
    groups = []
    for start in range(8 if width == 1 else 1):
        arguments, wanted = [], bytearray()
        for j in range(width):
            h, w, y = inputs[(start+j)%8]
            p = C.cast(C.byref(out, 8192*j), ref.PTR)
            arguments.append((h, 2048, w, 524288, p, 8192, 512))
            wanted.extend(y)
        groups.append((arguments, bytes(wanted)))
    return out, groups


def application(seed, i, data, contenders):
    row = paired_schedule(seed, i)
    buffers, fees = [None]*2, [None]*2
    for j in row["order"][0]:
        start = ns()
        buffers[j] = jobs(data, row["batch"])
        fees[j] = ns()-start
    row.update(prepare_ns=fees, ns=[], kernel_ns=[], cpus=[])
    for k, turn in enumerate(row["order"]):
        times, kernels, cpus = [None]*2, [None]*2, [None]*2
        for j in turn:
            first = CPU()
            start = ns()
            out, groups = buffers[j]
            args, wanted = groups[k%len(groups)]
            fn = contenders[j]
            C.memset(out, 255, C.sizeof(out))
            status = 0
            begin = ns()
            for a in args:
                status |= fn(*a)
            end = ns()
            need(status == 0 and bytes(out) == wanted, "exact result")
            times[j] = ns()-start
            kernels[j] = end-begin
            cpus[j] = [first, CPU()]
        row["ns"].append(times)
        row["kernel_ns"].append(kernels)
        row["cpus"].append(cpus)
    return row


async def live(opts, stack, original, candidate, data, report, adapter):
    begin = ns()
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client
    imported = ns()
    old = opts.worker
    params = StdioServerParameters(command=sys.executable, args=["-IB", str(HERE/"matrix_offer_stdio.py")],
                                   env={"PATH": ""}, cwd=os.getcwd())
    loaded, activated = None, False
    trials = []
    async with stdio_client(params) as streams, ClientSession(*streams) as sdk:
        info = await sdk.initialize()
        await discover(sdk)
        await template(sdk, old, cache.REQUESTS[0], adapter)
        warm = ns()
        for i, task in enumerate(cache.REQUESTS):
            target, loaded, decision = await choose(sdk, i, old, original, stack, candidate, loaded,
                                                    activated, adapter)
            count = task["spread"]
            row = application(opts.seed, i, data[count], (original, target))
            if task["name"] == "primary":
                activated = decision["selected"] == NEW
            key = "mixed" if count == 4 else "shifted"
            need([[digest(x) for x in triple] for triple in data[count]] == report["inputs"][key],
                 "stable inputs and oracle")
            trials.append(dict(decision=decision, timing=row))
        closing = ns()
    end = ns()
    if loaded is not None:
        observe(*loaded[2])
    return dict(sdk=version("mcp"), protocol=info.protocolVersion, sdk_import_ns=imported-begin,
                warmup_ns=warm-imported, work_ns=closing-warm, close_ns=end-closing, trials=trials)


def worker(opts, work, stack):
    start = ns()
    adapter = identity(opts.seed)["adapter_sha256"]
    old = opts.worker
    report = dict(incumbent=old, seed=opts.seed, before=prior.host())
    need(report["before"] == CONTRACT["host"] and avx.available(), "declared host")
    _, _, gemm = ref.load_main(opts.source_root.resolve(strict=True))
    compiler = fixed(opts.compiler.resolve(strict=True), ordered.COMPILER, 2 << 20)
    receipt = trial.certificate()
    if old == "hia_sse2":
        controls, mappings, info = ordered.build(compiler, work, gemm, stack)
        original = controls[1][1]
        product = info["4"]
    else:
        controls, foreign = avx.controls(opts, work)
        mappings = []
        need(foreign == receipt["controls"], "registered controls")
        key = old.split("_")[0]
        product = foreign["products"][key]
        original = controls[prior.COMPILERS.index(key)][1]
    report["product"] = product
    need(product["image"] == IMAGES[old], "registered incumbent")
    built = ns()
    candidate = build_bytes(compiler, work, gemm, receipt)
    prepared = ns()
    report["candidate"] = candidate[2]
    data, report["inputs"] = cache.fixtures(opts.seed)
    ready = ns()
    report.update(control_prep_ns=built-start, rebuild_ns=prepared-built, inputs_ns=ready-prepared)
    report.update(asyncio.run(live(opts, stack, original, candidate, data, report, adapter)))
    for mapping in mappings:
        observe(*mapping)
    report["after"] = prior.host()
    return report


def run(opts):
    report = identity(opts.seed)
    configured = []
    for key in (*prior.COMPILERS, "ld", "objdump"):
        configured.extend(("--"+key, getattr(opts, key)))
    runs = {}
    for old in report["incumbent_order"]:
        cmd = [sys.executable, "-IB", str(Path(__file__).resolve()), "--worker", old,
               "--source-root", str(opts.source_root.resolve(strict=True)),
               "--compiler", str(opts.compiler.resolve(strict=True)), "--seed", str(opts.seed), *configured]
        with TemporaryDirectory(prefix="matrix-live-") as folder:
            start = ns()
            result = subprocess.run(cmd, cwd=folder, capture_output=True, timeout=240)
            elapsed = ns()-start
            need(result.returncode == 0, result.stderr.decode("utf-8", "replace")[-2400:])
            need(not list(Path(folder).iterdir()), "empty temporary directory")
            runs[old] = dict(json.loads(result.stdout), process_ns=elapsed)
    report["runs"] = runs
    return report


def verify_choice(d, old, i, activated):
    task = cache.REQUESTS[i]
    cap = limit(task)
    expected = independent(old, i)
    need(d["advice"] == expected and
         all(trial.positive(d[k]) for k in ("sdk_ns", "before_load_ns", "checked_ns", "charge_ns")) and
         d["sdk_ns"] <= d["before_load_ns"] <= d["checked_ns"] <= d["charge_ns"], "admission stages")
    permitted = (expected["reason"] == "accepted" and d["before_load_ns"] <= cap and
                 (activated or task["name"] != "repeat"))
    over = d["charge_ns"] > cap
    use = permitted and not over
    need(d["permitted"] is permitted and d["mapped"] is (permitted and task["name"] == "primary")
         and d["over_budget"] is over and d["selected"] == (NEW if use else old), "actual dispatch")
    return use


def session(seed, old, report, inputs, receipt):
    need(report["incumbent"] == old and report["seed"] == seed and report["inputs"] == inputs and
         report["before"] == report["after"] == CONTRACT["host"] and report["sdk"] == "1.29.0",
         "session identity")
    need(report["candidate"] == receipt["candidate"] and report["product"]["image"] == IMAGES[old],
         "qualified products")
    if old != "hia_sse2":
        need(report["product"] == receipt["controls"]["products"][old.split("_")[0]], "exact incumbent")
    rows = [x["timing"] for x in report["trials"]]
    coverage = trial.coverage(rows, 2)
    need(coverage["samples"] == 2368 and coverage["calls"] == 296992 and coverage["words"] == 304119808,
         "paired coverage")
    ledger = {}
    activated = False
    for i, (task, item) in enumerate(zip(cache.REQUESTS, report["trials"], strict=True)):
        name = task["name"]
        d, timing = item["decision"], item["timing"]
        use = verify_choice(d, old, i, activated)
        if name == "primary":
            activated = use
        need(all(timing[k] == v for k, v in paired_schedule(seed, i).items()) and
             len(timing["prepare_ns"]) == 2 and all(map(trial.positive, timing["prepare_ns"])),
             "balanced design and argument cost")
        for full, kernel in zip(timing["ns"], timing["kernel_ns"], strict=True):
            need(all(trial.positive(raw) and raw <= total for raw, total in zip(kernel, full, strict=True)),
                 "per-batch elapsed")
        direct, routed = (sum(times)+prep for times, prep in zip(zip(*timing["ns"], strict=True),
                                                                timing["prepare_ns"], strict=True))
        kernels = [sum(column) for column in zip(*timing["kernel_ns"], strict=True)]
        total = routed+d["charge_ns"]
        ledger[name] = dict(incumbent=old, selected=d["selected"], mapped=d["mapped"],
                            reason=d["advice"]["reason"], over_budget=d["over_budget"],
                            sdk_ns=d["sdk_ns"], decision_ns=d["charge_ns"],
                            direct_ns=direct, routed_ns=routed, charged_ns=total,
                            kernel_ns=kernels, net_ns=direct-total)
    sums = {k: sum(item[k] for item in ledger.values()) for k in
            ("sdk_ns", "decision_ns", "direct_ns", "routed_ns", "charged_ns", "net_ns")}
    other = {k: report[k] for k in ("control_prep_ns", "rebuild_ns", "inputs_ns", "sdk_import_ns",
                                     "warmup_ns", "work_ns", "close_ns")}
    need(all(map(trial.positive, other.values())) and trial.positive(report["process_ns"]) and
         report["process_ns"] >= sum(other.values()) and
         report["work_ns"] >= sums["direct_ns"]+sums["charged_ns"], "process expenses")
    fixed = other["sdk_import_ns"]+other["warmup_ns"]+other["close_ns"]
    return dict(ledger=ledger, totals=sums, coverage=coverage, other_ns=other,
                process_ns=report["process_ns"], process_residual_ns=report["process_ns"]-sum(other.values()),
                over_budget=sum(int(d["over_budget"]) for d in ledger.values()),
                with_rebuild_net_ns=sums["net_ns"]-other["rebuild_ns"],
                with_sdk_preparation_net_ns=sums["net_ns"]-fixed,
                with_both_net_ns=sums["net_ns"]-fixed-other["rebuild_ns"])


def score(report, *, replay=False):
    seed = report["seed"]
    need(all(report[k] == v for k, v in identity(seed).items()) and set(report["runs"]) == set(OLD),
         "record identity")
    inputs = cache.fixtures(seed)[1] if replay else report["runs"][OLD[0]]["inputs"]
    receipt = trial.certificate()
    cases = {old: session(seed, old, report["runs"][old], inputs, receipt) for old in OLD}
    passed = all(cases[key]["ledger"]["primary"]["selected"] == NEW and
                 cases[key]["totals"]["net_ns"] > 0 for key in ("rustc_avx2", "clangxx_avx2"))
    return dict(schema=SCHEMA, seed=seed, sessions=cases, primary_pass=passed)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--source-root", type=Path)
    mode.add_argument("--replay", type=Path)
    cli.add_argument("--seed", type=int, choices=SEEDS)
    cli.add_argument("--worker", choices=OLD, help=argparse.SUPPRESS)
    avx.configure(cli)
    opts = cli.parse_args()
    need(sys.byteorder == "little" and array("Q").itemsize == 8, "word layout")
    if opts.replay:
        raw = opts.replay.read_bytes()
        record = json.loads(raw)
        need(raw == wire(record)+b"\n", "canonical record")
        result = score(record, replay=True)
        need(result == record["metrics"], "ledger")
    elif opts.worker:
        with TemporaryDirectory(prefix="live-matrix-build-") as folder, ExitStack() as stack:
            result = worker(opts, Path(folder), stack)
    else:
        need(opts.compiler is not None, "fixed HIA compiler")
        result = run(opts)
        result["metrics"] = score(result)
    sys.stdout.buffer.write(wire(result)+b"\n")


if __name__ == "__main__":
    main()
