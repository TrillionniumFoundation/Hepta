"""One explicit agent decision over a real HIA call graph and forecast.

The incumbent already exists when timing begins. The candidate pays for its
own verification, generation, mapping, calibration and in-process selection.
"""
from __future__ import annotations

import argparse
from array import array
from contextlib import ExitStack
import ctypes as C
from itertools import permutations
import json
from pathlib import Path
import platform
import random
import shutil
from statistics import median
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns as clock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import wide_fusion as wide
from wide_fusion import base, loop, need, pin, wire, observe, fusion, trial, N
from trial_core_loop import rebuild
import core_loop

SCHEMA = "hepta.hia.inventory.agent.v1"
REQUEST = HERE / "inventory-request.json"
PLANS = ("incumbent", "avx2", "avx512")
HORIZONS = (16, 32768)
OFFSETS = (0, 8)
DRIVER = C.CFUNCTYPE(C.c_uint64, C.c_void_p, C.POINTER(C.c_uint64), C.c_uint64)
# Use one FFI call for the incumbent as well as for the fused reduction.
WRAPPER = b"""using u64=unsigned long long;
using fold=u64(*)(const void*,const u64*,u64);
extern "C" u64 inventory(const void* context,const u64* p,u64 n){
    if(n!=32768)return 0;
    auto f=static_cast<const fold*>(context);
    return f[0](nullptr,p,n)+f[1](nullptr,p+2,n)+f[2](nullptr,p+4,n);
}
"""


def propose(context):
    """Read-only agent boundary. Returns evidence and two closed requests."""
    need(context["schema"] == "hepta.hia.inventory.request.v1" and
         context["read_only"] is True and context["row_bytes"] == 48 and context["width"] == 64,
         "immutable inventory schema")
    need(context["alignment_mod64"] == [0, 8] and context["mix"] == [1, 1] and
         all(type(n) is int and 0 < n <= 1 << 32 and n % 2 == 0 for n in context["horizons"]),
         "equal alignment mix and declared volume")
    parts = []
    groups = context["groups"]
    need(len(groups) == 3, "three movement groups")
    for j, item in enumerate(groups):
        need((item["sign"], item["offset"], item["plan"]) == ("+", 2*j, "a-b"), "movement schema")
        raw = item["source"].encode("ascii")
        need(0 < len(raw) <= 4096, "Core source extent")
        parts.append(("+", 2*j, "a-b", loop.assemble_program(raw)))
    record = fusion.fuse(parts, 64, rows=context["rows"], mode=context["mode"],
                         final_only=context["final_only"])
    plan = record["plan"]
    _, core = fusion.business(plan, 64)
    need(plan == "a-b+c-d+e-f" and core.sha256 == record["core"], "folded identity")
    packets = {str(bits): wide.request(core, 64, plan, bits).hex() for bits in wide.SPEC}
    return dict(context=pin(wire(context)), binding=record, packets=packets,
                horizon=list(context["horizons"]), execution_authorized=False)


def negative_checks(context):
    cases = [dict(mode="chain"), dict(read_only=False), dict(final_only=False),
             dict(rows=N-1), dict(width=32), dict(row_bytes=40)]
    for change in cases:
        try:
            propose({**context, **change})
        except ValueError:
            continue
        raise ValueError("invalid context accepted")
    return len(cases)


def load(stack, product):
    image, code = product
    lib, fd = stack.enter_context(base.loaded(image))
    ptr = base.pointer(lib, "fold_loop", code)
    observe(fd, ptr, code)
    return ptr, (fd, ptr, code)


def incumbent(stack, compiler, work, paths):
    # Reproduce the previously checked two-column HIA split product. Its
    # identity and the already-installed calling wrapper are shared costs.
    emit, link = rebuild(compiler, work)
    _, core = fusion.business("a-b", 64)
    args = (core, 64, "a-b", "stream", "split")
    obj = loop.invoke(emit, core_loop.request(*args), work)
    image = loop.invoke(link, obj, work)
    index = wire(json.loads((HERE/"check-loop.json").read_bytes())["records"])
    proof = core_loop.bind(*args, index, obj, image)
    code = image[4096:4096+proof["text_bytes"]]
    ptr, mapping = load(stack, (image, code))
    (work/"compare.cc").write_bytes(WRAPPER)
    for key, opts in (("gxx", trial.CPP), ("ld", base.LD)):
        subprocess.run([paths[key], *opts], cwd=work, check=True, timeout=90)
    library = (work/"compare.so").read_bytes()
    dl, _ = stack.enter_context(base.loaded(library))
    body = base.symbols(library, 3)["inventory"][1]
    fn = DRIVER(base.pointer(dl, "inventory", body))
    return (fn, (C.c_void_p*3)(ptr, ptr, ptr)), mapping, dict(
        image=pin(image), wrapper=pin(library), source=pin(WRAPPER), cpp=trial.CPP, link=base.LD,
        gxx_sha256=pin(paths["gxx"].read_bytes()), ld_sha256=pin(paths["ld"].read_bytes()))


def prepare(offer, compiler, work, paths):
    # Build only the two products for this operation, never the entire corpus.
    tools = []
    for path, source, target in (
        (HERE/"wide_loop.hepta", wide.SOURCE, wide.PRODUCER),
        (HERE.parent/"hia_multi_leaf/native/link.hepta", loop.LINK_SRC, loop.LINKER)):
        raw = loop.fixed(path, source, 1 << 17)
        parsed = loop.assemble_program(raw)
        normal = loop.render_assembly(parsed).encode()
        need(loop.assemble_program(normal).canonical_bytes == parsed.canonical_bytes, "Core")
        tool = loop.invoke(compiler, raw, work)
        need(pin(tool) == target and tool == loop.invoke(compiler, normal, work), "producer")
        tools.append(tool)
    emit, link = tools
    plan = offer["binding"]["plan"]
    products, checks = [], []
    for bits in wide.SPEC:
        packet = bytes.fromhex(offer["packets"][str(bits)])
        obj = loop.invoke(emit, packet, work)
        image = loop.invoke(link, obj, work)
        bound = loop.bind_scalar_leaf_artifact(obj, image, "fold_loop")
        code = bound["text"]
        symbol = {"name": "fold_loop", "offset": 0, "size": len(code), "global": True}
        need(bound["entry"] == 0 and bound["text_vaddr"] == 4096 and
             loop._reference_write_elf_object(code, [symbol], []) == obj, "linked product")
        wide.crosscheck(paths["objdump"], work, bits)
        checks.append(dict(bits=bits, step=wide.transition(bits, 64, plan, code),
                           reads=wide.bounds(bits), object=pin(obj), image=pin(image), text=pin(code)))
        products.append((image, code))
    return products, checks


def batch(seed, alignment, train):
    if train:
        raw = array("Q", random.Random(seed).randbytes(loop.SPAN))
    else:
        raw = trial.tables(seed)["holdout"]
    need(len(raw) == N*6, "row layout")
    totals = [sum(raw[i::6]) for i in range(6)]
    want = sum(totals[::2])-sum(totals[1::2])
    view = trial.allocate(raw, alignment)
    return view, dict(mod64=alignment, answer=want & base.FULL, table=pin(bytes(view)))


def training(calls=None):
    records = []
    rng = random.Random(716347)
    for a in OFFSETS:
        table, row = batch(376801+a, a, True)
        order = list(permutations(range(3))) * 4
        rng.shuffle(order)
        row["order"] = [list(p) for p in order]
        if calls is not None:
            for fn, arg in calls:
                for n in (0, N-1, N+1):
                    need(fn(arg, table, n) == 0, "count guard")
                need(fn(arg, table, N) == row["answer"], "training checksum")
            row["ns"] = []
            for sequence in order:
                ns = [None]*3
                for j in sequence:
                    fn, arg = calls[j]
                    start = clock()
                    value = fn(arg, table, N)
                    elapsed = clock()-start
                    need(elapsed > 0 and value == row["answer"], "calibration")
                    ns[j] = elapsed
                row["ns"].append(ns)
            need(pin(bytes(table)) == row["table"], "input mutation")
        records.append(row)
    return records


def fit(training_rows):
    choice = {}
    for row in training_rows:
        times = row["ns"]
        need(len(times) == 24 and all(len(t) == 3 and all(type(x) is int and x > 0 for x in t)
                                     for t in times), "calibration observations")
        j = 2 if median(t[2]/t[1] for t in times) < 0.98 else 1
        paired = sorted(t[0]-t[j] for t in times)
        # Sixth order statistic among 24 paired savings. Treat uncertain
        # or tiny benefits as zero rather than billing them as future gains.
        viable = paired[5] > 0 and median(t[j]/t[0] for t in times) < 0.98
        choice[str(row["mod64"])] = dict(plan=PLANS[j if viable else 0],
                                         credit_ns=paired[5] if viable else 0)
    need(set(choice) == {"0", "8"}, "training coverage")
    return choice


def decide(policy, horizon, setup_ns):
    """No holdout argument. Decisions depend only on past cost and forecast."""
    pair = sum(policy[str(a)]["credit_ns"] for a in OFFSETS)
    saving = horizon//2*pair
    use = saving > setup_ns
    routes = {str(a): policy[str(a)]["plan"] if use else PLANS[0] for a in OFFSETS}
    return dict(horizon=horizon, estimated_saving_ns=saving, accept=use, routes=routes,
                first_profitable_even_horizon=2*(setup_ns//pair+1) if pair else None)


def sequence(seed, horizon):
    rng = random.Random(seed+horizon)
    # Every block visits all eight tables in a random order. Each table
    # sees both possible call orders equally often, including short traces.
    for _ in range(horizon//16):
        first = [rng.randrange(2) for _ in range(8)]
        for flip in (0, 1):
            keys = list(range(8))
            rng.shuffle(keys)
            for idx in keys:
                yield idx, first[idx] ^ flip


def run_trace(seed, decision, calls, tables, routes):
    fallback = calls[0]
    cpu = C.CDLL(None).sched_getcpu
    cpu.restype, cpu.argtypes = C.c_int, []
    pairs, changes = [], 0
    for idx, agent_first in sequence(seed, decision["horizon"]):
        table, row = tables[idx]
        elapsed = [None, None]
        for agent in (agent_first, 1-agent_first):
            first = cpu()
            start = clock()
            # Charge the candidate for observing alignment and looking up a
            # route on every batch. Fallback remains callable throughout.
            fn, arg = routes.get(C.addressof(table) % 64, fallback) if agent else fallback
            value = fn(arg, table, N)
            dt = clock() - start
            last = cpu()
            need(dt > 0 and min(first, last) >= 0 and value == row["answer"], "trace result")
            elapsed[agent] = dt
            changes += first != last
        pairs.append(elapsed)
    return dict(ns=pairs, observed_cpu_changes=changes)


def summarize(report):
    cost = report["setup_ns"]
    need(set(cost) == {"evidence_and_build", "load", "calibration_and_fit"} and
         all(type(x) is int and x > 0 for x in cost.values()), "startup costs")
    budget = sum(cost.values())
    policy = fit(report["training"])
    decisions = [decide(policy, n, budget) for n in HORIZONS]
    frozen = dict(policy=policy, decisions=decisions, setup_ns=cost, offer=report["offer"])
    need(report["frozen_sha256"] == pin(wire(frozen)) and
         report["decisions"] == decisions and report["policy"] == policy, "frozen decisions")
    outcomes = []
    for pick, plan_ns, trace in zip(decisions, report["planning_ns"], report["traces"], strict=True):
        horizon, pairs = pick["horizon"], trace["ns"]
        need(type(plan_ns) is int and plan_ns > 0 and len(pairs) == horizon and
             all(len(row) == 2 and all(type(x) is int and 0 < x < 1 << 63 for x in row) for row in pairs),
             "paired timings")
        old, agent = (sum(col) for col in zip(*pairs, strict=True))
        total = agent + budget + plan_ns
        outcomes.append(dict(**pick, incumbent_ns=old, routed_ns=agent, decision_ns=plan_ns,
                             warm_saving_ns=old-agent, full_agent_ns=total, net_saving_ns=old-total,
                             full_ratio=total/old, warm_ratio=agent/old,
                             observed_cpu_changes=trace["observed_cpu_changes"]))
    return dict(setup_ns=cost, total_setup_ns=budget, calibration_calls=144, policy=policy,
                outcomes=outcomes, timed_trace_calls=2*sum(HORIZONS))


def metadata(context):
    return dict(schema=SCHEMA, wrapper=pin(WRAPPER), compiler=loop.COMPILER,
                producer=wide.PRODUCER, linker=loop.LINKER, plans=list(PLANS),
                context=pin(wire(context)), sources={name: pin((HERE/name).read_bytes()) for name in
                    ("inventory_agent.py", "fuse_stream.py", "time_fusion.py", "wide_fusion.py",
                     "inventory-request.json", "wide_loop.hepta", "core_loop.py")},
                traces_description="Eight rotating synthetic inventory batches, both call orders. "
                    "All samples retained. Each forecast charged full incremental setup independently.")


def holdout(seed):
    return [batch(seed*8+j, OFFSETS[j % 2], False) for j in range(8)]


def replay(path, context):
    with path.open("rb") as f:
        raw = f.read((4 << 20)+1)
    need(0 < len(raw) <= 4 << 20, "report size")
    report = json.loads(raw)
    need(raw == wire(report)+b"\n" and type(report["seed"]) is int and
         0 <= report["seed"] < 1 << 32, "canonical report")
    need(all(report[k] == v for k, v in metadata(context).items()), "identity")
    offer = propose(context)
    need(report["offer"] == offer and report["rejections"] == negative_checks(context), "request")
    for bits, rec in zip(wide.SPEC, report["checks"], strict=True):
        p = offer["binding"]["plan"]
        code = wide.prefix(bits) + wide.tail(p, 64)
        symbol = {"name": "fold_loop", "offset": 0, "size": len(code), "global": True}
        need(rec["bits"] == bits and pin(code) == rec["text"] and
             rec["object"] == pin(loop._reference_write_elf_object(code, [symbol], [])) and
             rec["step"] == wide.transition(bits, 64, p, code) and rec["reads"] == wide.bounds(bits),
             "four-row binding")
    for row, expected in zip(report["training"], training(), strict=True):
        need(all(row[k] == v for k, v in expected.items()), "training design")
    need(report["tables"] == [meta for _, meta in holdout(report["seed"])], "input or checksums")
    need(report["order_sha256"] == [pin(wire(list(sequence(report["seed"], n))))
                                    for n in HORIZONS], "trace order")
    result = summarize(report)
    need(result == report["metrics"], "derived costs")
    return result


def run(opts, context):
    need(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64")
    need(0 <= opts.seed < 1 << 32 and context["horizons"] == list(HORIZONS), "fixed protocol")
    report = metadata(context)
    report["seed"] = opts.seed
    compiler = loop.fixed(opts.compiler.resolve(strict=True), loop.COMPILER, 2 << 20)
    paths = {k: Path(shutil.which(getattr(opts, k))).resolve(strict=True)
             for k in ("gxx", "ld", "objdump")}
    with TemporaryDirectory(prefix="hia-inventory-") as cwd, ExitStack() as stack:
        work = Path(cwd)
        if opts.static_only:
            report["offer"] = propose(context)
            report["rejections"] = negative_checks(context)
            _, report["checks"] = prepare(report["offer"], compiler, work, paths)
            return report
        old, baseline, report["incumbent"] = incumbent(stack, compiler, work, paths)
        mappings, calls = [baseline], [old]
        # The incumbent and the pinned compiler are already installed. The
        # candidate pays for all new products, even if ultimately declined.
        start = clock()
        flags = [set(line.split(":", 1)[1].split()) for line in
                 Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("flags")]
        need(flags and all({"avx2", "avx512f"} <= f for f in flags), "AVX2 and AVX-512F required")
        report["offer"] = propose(context)
        products, report["checks"] = prepare(report["offer"], compiler, work, paths)
        verified = clock()
        for product in products:
            ptr, binding = load(stack, product)
            calls.append((DRIVER(ptr), None))
            mappings.append(binding)
        loaded = clock()
        report["training"] = training(calls)
        policy = fit(report["training"])
        fitted = clock()
        cost = dict(evidence_and_build=verified-start, load=loaded-verified,
                    calibration_and_fit=fitted-loaded)
        report["setup_ns"] = cost
        report["policy"] = policy
        decisions, plans, routes = [], [], []
        for n in HORIZONS:
            begin = clock()
            pick = decide(policy, n, sum(cost.values()))
            route = {int(a): calls[PLANS.index(plan)] for a, plan in pick["routes"].items()}
            plans.append(clock()-begin)
            decisions.append(pick)
            routes.append(route)
        report["decisions"] = decisions
        report["planning_ns"] = plans
        report["frozen_sha256"] = pin(wire(dict(policy=policy, decisions=decisions,
                                               setup_ns=cost, offer=report["offer"])))
        # The first test table is constructed only after BOTH offers have
        # been fixed. The short trace cannot influence the long decision.
        tables = holdout(opts.seed)
        report["tables"] = [meta for _, meta in tables]
        report["order_sha256"] = [pin(wire(list(sequence(opts.seed, n)))) for n in HORIZONS]
        report["traces"] = [run_trace(opts.seed, decision, calls, tables, route)
                            for decision, route in zip(decisions, routes, strict=True)]
        for mapped in mappings:
            observe(*mapped)
        need(all(pin(bytes(table)) == meta["table"] for table, meta in tables), "input changed")
        report["rejections"] = negative_checks(context)
        report["metrics"] = summarize(report)
    return report


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--propose", type=Path, help="read-only request from a JSON context")
    action.add_argument("--compiler", type=Path, help="benchmark only the repository fixture")
    action.add_argument("--replay", type=Path)
    cli.add_argument("--static-only", action="store_true")
    cli.add_argument("--seed", type=int, default=738401)
    cli.add_argument("--gxx", default="g++")
    cli.add_argument("--ld", default="ld")
    cli.add_argument("--objdump", default="objdump")
    opts = cli.parse_args()
    with (opts.propose or REQUEST).open("rb") as f:
        raw = f.read(16385)
    need(0 < len(raw) <= 16384, "context length")
    context = json.loads(raw)
    if opts.propose:
        result = propose(context)
    elif opts.replay:
        result = replay(opts.replay, context)
    else:
        result = run(opts, context)
    sys.stdout.buffer.write(wire(result)+b"\n")


if __name__ == "__main__":
    main()
