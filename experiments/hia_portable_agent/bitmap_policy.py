"""A volume- and distribution-aware bitmap policy with a retained sparse fallback.

No changes to the earlier emitter or timing driver. Learn on separate generated
blocks, freeze before the first held-out call, and charge the whole calibration.
"""
from __future__ import annotations

import argparse
from array import array
from collections import Counter
from contextlib import ExitStack
import ctypes as C
from itertools import permutations
import json
from pathlib import Path
import platform
import random
from statistics import median
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns as clock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import filter_trial as prior
from filter_trial import base, loop, pin, wire, need, observe

SCHEMA = "hepta.hia.bitmap-policy.v1"
PRIOR = "92d08ee7f42e922dc7ea839426be866a28d2aa1a84db0526b5170f3d43927a14"
RECEIPT = "99cf1971bc50b4c946d4e3c7789053492b8388f722a3a613279ff1339fc68eb0"
VOLUMES = (8, 512)
TRAIN = (192, 98304)
TEST = (256, 131072)
SHAPES = prior.SHAPES
PLANS = prior.METHODS
STEP = 8  # Shift by eight 64-row blocks to preserve 64-byte alignment.
PTR = C.POINTER(C.c_uint64)
FN = C.CFUNCTYPE(C.c_uint64, PTR, PTR, C.c_uint64)


def receipt():
    loop.fixed(HERE/"filter_trial.py", PRIOR, 1 << 17)
    fixed = json.loads(loop.fixed(HERE/"filter-static.json", RECEIPT, 1 << 20))
    need(fixed["driver"] == PRIOR and fixed["source"] == prior.SOURCE and
         fixed["compiler"] == loop.COMPILER and fixed["emitter"] == prior.EMITTER and
         fixed["linker"] == loop.LINKER and fixed["cutoffs"] == list(prior.CUTS), "prior experiment")
    return fixed


def prepare(compiler, work, stack, cuts):
    report = receipt()
    core = loop.assemble_program(prior.FILTER)
    need(report["core"] == core.sha256, "selected-row Core")
    tools = []
    for path, source, target in (
        (HERE/"filter_loop.hepta", prior.SOURCE, prior.EMITTER),
        (HERE.parent/"hia_multi_leaf/native/link.hepta", loop.LINK_SRC, loop.LINKER)):
        tool = loop.invoke(compiler, loop.fixed(path, source, 1 << 17), work)
        need(pin(tool) == target, "producer")
        tools.append(tool)
    emit, link = tools
    calls, bindings = [], []
    for cut in cuts:
        packet = prior.request(core, cut, contract="sum_u64_over_bitmap64")
        obj = loop.invoke(emit, packet, work)
        lib = loop.invoke(link, obj, work)
        bound = loop.bind_scalar_leaf_artifact(obj, lib, "sum_flags")
        code = bound["text"]
        rec = [cut, packet.hex(), pin(obj), pin(lib), pin(code), len(code)]
        need(rec == report["checked"]["records"][cut] and code == prior.reference(cut) and
             bound["text_vaddr"] == 4096 and bound["entry"] == 0, "certified product")
        if stack is not None:
            dll, fd = stack.enter_context(base.loaded(lib))
            ptr = base.pointer(dll, "sum_flags", code)
            observe(fd, ptr, code)
            calls.append(FN(ptr))
            bindings.append((fd, ptr, code))
    return calls, bindings


def classify(masks, n):
    """Read only 128 words of the first window. No generator labels enter."""
    tier = "small" if 192 <= n <= 256 else "large" if 98304 <= n <= 131072 else None
    if tier is None or len(masks) < n:
        return "unknown"
    rng = random.Random(0x7200+n)
    selected, flips = [], 0
    for j in range(64):
        first = rng.randrange(j*n//64, (j+1)*n//64-1)
        a, b = masks[first].bit_count(), masks[first+1].bit_count()
        selected.extend((a, b))
        flips += (a <= 4) != (b <= 4)
    zero = selected.count(0)
    low = sum(0 < x <= 4 for x in selected)
    mid = sum(5 <= x <= 15 for x in selected)
    high = sum(x > 15 for x in selected)
    if zero >= 96:
        group = "mostly_empty"
    elif low >= 96:
        group = "light"
    elif mid >= 96:
        group = "middle"
    elif high >= 96:
        group = "heavy"
    elif min(low, high) >= 20:
        group = "mixed_fast" if flips >= 8 else "mixed_runs"
    else:
        return "unknown"
    return tier + "/" + group


def training_masks(shape):
    # Independent of both test seeds. Repeat the 192-word tile only during
    # calibration. Its values, counts and positions differ from every holdout.
    rng = random.Random(802399+SHAPES.index("bursts" if shape == "shuffled" else shape))
    data = array("Q")
    for j in range(192):
        if shape == "rare":
            word = 1 << rng.randrange(64) if j % 12 == 0 else 0
        elif shape in ("sparse", "boundary"):
            count = rng.randint(1, 3) if shape == "sparse" else rng.randint(6, 10)
            word = sum(1 << i for i in rng.sample(range(64), count))
        elif shape == "dense":
            word = rng.getrandbits(64)
        else:
            word = (1 << rng.randrange(64)) if j//48 % 2 else rng.getrandbits(64)
        data.append(word)
    if shape == "shuffled":
        rng.shuffle(data)
    return data


def fit(times):
    need(len(times) == 12 and all(len(row) == 3 and all(type(x) is int and 0 < x < 1 << 63
         for x in row) for row in times), "calibration samples")
    # Third smallest saving among 12 pairs. Keep sparse unless both a
    # conservative positive saving and a 10% median margin are observed.
    tested = []
    for j in (1, 2):
        credit = sorted(ns[0]-ns[j] for ns in times)[2]
        relative = median(ns[j]/ns[0] for ns in times)
        if credit > 0 and relative < 0.90:
            tested.append((credit, -j))
    if not tested:
        return dict(choice="sparse", credit_ns=0)
    credit, index = max(tested)
    return dict(choice=PLANS[-index], credit_ns=credit)


def calibrate(calls=None):
    rng = random.Random(329571)
    cells = {}
    setup = {}
    for n in TRAIN:
        begin = clock()
        splits = n//192
        column = array("Q", (rng.getrandbits(64) for _ in range(64)))
        if calls:
            p = prior.allocate(column*n)
            setup[str(n)] = clock()-begin
        order = list(SHAPES)
        rng.shuffle(order)
        for shape in order:
            begin = clock()
            tile = training_masks(shape)
            masks = tile*splits
            key = classify(masks, n)
            need(key != "unknown" and key not in cells, "distinct calibration descriptors " + key)
            want = (prior.expected(tile, column*192)*splits) & base.FULL
            seq = list(permutations(range(3)))*2
            rng.shuffle(seq)
            record = dict(blocks=n, masks=pin(masks), column=pin(column), answer=want,
                          order=[list(row) for row in seq])
            if calls:
                m = prior.allocate(masks)
                for fn in calls:
                    need(fn(m, p, n) == want, "calibration warmup")
                times = []
                for row in seq:
                    ns = [None]*3
                    for j in row:
                        fn = calls[j]
                        start = clock()
                        result = fn(m, p, n)
                        ns[j] = clock()-start
                        need(result == want, "paired calibration")
                    times.append(ns)
                record.update(ns=times, policy=fit(times), training_ns=clock()-begin)
            cells[key] = record
    need(len(cells) == 12, "two sizes and six descriptors")
    return cells, setup


def policy_table(cells, setup, total_ns):
    # The forecast contains one cohort per descriptor in each size class.
    # Charge each cell for its calibration, a sixth of its column setup
    # and a twelfth of all common costs. Actual totals use exact ns.
    need(set(setup) == {str(n) for n in TRAIN} and
         all(type(v) is int and v > 0 for v in setup.values()), "column setup")
    common = total_ns-sum(setup.values())-sum(cell["training_ns"] for cell in cells.values())
    need(type(common) is int and common > 0, "common costs")
    result = {}
    for key, record in cells.items():
        chosen = fit(record["ns"])
        need(chosen == record["policy"] and type(record["training_ns"]) is int and
             record["training_ns"] > 0, "training policy")
        fee = record["training_ns"] + (setup[str(record["blocks"])]+5)//6 + (common+11)//12
        result[key] = dict(**chosen, fee_ns=fee)
    return result


def dispatch(policy, masks, n, volume):
    if volume < 128:
        return dict(key="insufficient_volume", choice="sparse")
    key = classify(masks, n)
    if key == "unknown" or key not in policy:
        return dict(key="unknown", choice="sparse")
    row = policy[key]
    use = row["credit_ns"]*volume > 2*row["fee_ns"]
    return dict(key=key, choice=row["choice"] if use else "sparse")


def schedule(seed, volume):
    rng = random.Random(seed)
    rows = []
    for _ in range(volume//4):
        perm = list(range(4))
        rng.shuffle(perm)
        for shift in range(4):
            rows.append([perm[(i+shift) % 4] for i in [0, 1, 3, 2]])
    rng.shuffle(rows)
    slots = Counter((i, j) for row in rows for i, j in enumerate(row))
    pairs = Counter((a, b) for row in rows for a, b in zip(row, row[1:]))
    need(len(rows) == volume and len(slots) == 16 and len(pairs) == 12 and
         set(slots.values()) == set(pairs.values()) == {volume//4}, "balanced windows")
    return rows


def rolling_oracle(masks, amounts, n, volume):
    """Independent sums for sliding windows. Adjacent windows exchange 512 rows."""
    value = prior.expected(masks[:n], amounts[:64*n])
    out = [value]
    def group(at):
        return prior.expected(masks[at:at+STEP], amounts[64*at:64*(at+STEP)])
    for j in range(volume-1):
        value = (value-group(STEP*j)+group(n+STEP*j)) & base.FULL
        out.append(value)
    need(value == prior.expected(masks[-n:], amounts[-64*n:]), "last window full-sum check")
    return out


def windows(seed):
    rng = random.Random(seed)
    for volume in VOLUMES:
        sizes = list(TEST)
        rng.shuffle(sizes)
        for n in sizes:
            # Add complete blocks at the end for successive distinct windows.
            blocks = n+STEP*(volume-1)
            key = (seed << 16) + volume
            data = random.Random((key << 24)+32*n)
            amounts = array("Q", (int(x) for x in array("H", data.randbytes(blocks*128))))
            digest = pin(amounts)
            order = list(SHAPES)
            rng.shuffle(order)
            for shape in order:
                masks = prior.masks_for(key, blocks, shape)
                answers = rolling_oracle(masks, amounts, n, volume)
                s = rng.getrandbits(48)
                yield masks, amounts, answers, dict(shape=shape, blocks=n, calls=volume,
                    masks=pin(masks), amounts=digest, answer_sha256=pin(wire(answers)), schedule_seed=s)


def measure(seed, calls, policy):
    cpu = C.CDLL(None).sched_getcpu
    cpu.argtypes, cpu.restype = [], C.c_int
    rows = []
    for masks, amounts, answers, record in windows(seed):
        n, volume = record["blocks"], record["calls"]
        m, p = prior.allocate(masks), prior.allocate(amounts)
        # Same input and pointer setup for all four calls. Classification
        # has no access to 'shape', future answers, or any test timing.
        begin = clock()
        decision = dispatch(policy, m, n, volume)
        route = calls[PLANS.index(decision["choice"])]
        record["selection_ns"] = clock()-begin
        record["decision"] = decision
        seq = schedule(record["schedule_seed"], volume)
        elapsed, cpus = [], []
        for j, order in enumerate(seq):
            bm = C.cast(C.byref(m, STEP*j*8), PTR)
            values = C.cast(C.byref(p, STEP*j*512), PTR)
            times, edges = [None]*4, [None]*4
            for idx in order:
                first = cpu()
                start = clock()
                fn = route if idx == 3 else calls[idx]
                answer = fn(bm, values, n)
                dt = clock()-start
                last = cpu()
                need(answer == answers[j] and dt > 0 and min(first, last) >= 0, "holdout sum")
                times[idx], edges[idx] = dt, [first, last]
            elapsed.append(times)
            cpus.append(edges)
        need(pin(m) == record["masks"] and pin(p) == record["amounts"], "table mutation")
        record.update(ns=elapsed, cpus=cpus)
        rows.append(record)
    return rows


def identity():
    return dict(schema=SCHEMA, driver=pin(Path(__file__).read_bytes()), filter_driver=PRIOR,
                receipt_sha256=RECEIPT, compiler=loop.COMPILER, panel=[*PLANS, "routed"],
                train_blocks=list(TRAIN), holdout_blocks=list(TEST), calls=list(VOLUMES),
                scope="Sparse installed. Reuse prior verification. Include both new builds, loading, "
                      "all calibration and selection. One portfolio per volume. No input preparation.")


def metrics(report):
    total = report["setup_ns"]
    cells = report["training"]
    need(type(total) is int and 0 < report["activation_ns"] <= total, "startup")
    policy = policy_table(cells, report["column_setup_ns"], total)
    need(policy == report["policy"] and pin(wire(policy)) == report["frozen"], "training decision")
    observed, samples, ledgers, detail = 0, 0, {}, {}
    for volume in VOLUMES:
        selected = [r for r in report["windows"] if r["calls"] == volume]
        need(len(selected) == 12 and {(r["shape"], r["blocks"]) for r in selected} ==
             {(s, n) for s in SHAPES for n in TEST}, "portfolio")
        selection = 0
        totals = [0]*4
        choices = Counter()
        for row in selected:
            pairs = row["ns"]
            need(type(row["selection_ns"]) is int and row["selection_ns"] > 0 and
                 len(pairs) == volume, "selection and windows")
            for ns, cpus in zip(pairs, row["cpus"], strict=True):
                need(len(ns) == len(cpus) == 4 and all(type(t) is int and 0 < t < 1 << 63 for t in ns),
                     "window times")
                for a, b in cpus:
                    need(type(a) is type(b) is int and min(a, b) >= 0, "CPU observation")
                    observed += a != b
                    samples += 1
            timing = [sum(column) for column in zip(*pairs, strict=True)]
            selection += row["selection_ns"]
            for j in range(4):
                totals[j] += timing[j]
            route = row["decision"]["choice"]
            choices[route] += 1
            name = f"{volume}_{row['blocks']}_{row['shape']}"
            routed = timing[3]+row["selection_ns"]
            detail[name] = dict(choice=route, descriptor=row["decision"]["key"],
                                selection_ns=row["selection_ns"], sums_ns=timing,
                                routed_over={p: routed/timing[j] for j, p in enumerate(PLANS)},
                                adaptive_over_sparse=timing[2]/timing[0],
                                paired_medians={p: median(t[3]/t[j] for t in pairs)
                                                for j, p in enumerate(PLANS)})
        setup = total if volume >= 128 else 0
        cost = totals[3]+selection+setup
        ledgers[str(volume)] = dict(calls_per_cohort=volume, choices=dict(choices),
            setup_ns=setup, selection_ns=selection, routed_ns=totals[3], charged_ns=cost,
            against={p: dict(baseline_ns=totals[j], net_saving_ns=totals[j]-cost, ratio=cost/totals[j])
                     for j, p in enumerate(PLANS)})
    need(samples == 24960, "sample count")
    return dict(samples=samples, observed_cpu_changes=observed, calibration_calls=432,
                activation_ns=report["activation_ns"], setup_ns=total, volume=ledgers, cells=detail)


def replay(path):
    with path.open("rb") as f:
        raw = f.read((4 << 20)+1)
    need(0 < len(raw) <= 4 << 20, "record length")
    report = json.loads(raw)
    need(raw == wire(report)+b"\n" and type(report["seed"]) is int and 0 <= report["seed"] < 1 << 32,
         "canonical report or seed")
    receipt()
    need(all(report[k] == v for k, v in identity().items()), "run identity")
    expected, _ = calibrate()
    need(set(report["training"]) == set(expected), "training descriptors")
    for key, record in expected.items():
        need(all(report["training"][key][k] == v for k, v in record.items()), "calibration fixture")
    result = metrics(report)
    for row, (masks, _, _, expected) in zip(report["windows"], windows(report["seed"]), strict=True):
        need(all(row[k] == v for k, v in expected.items()), "window answers or layout")
        schedule(row["schedule_seed"], row["calls"])
        need(row["decision"] == dispatch(report["policy"], masks, row["blocks"], row["calls"]),
             "deployment route")
    need(result == report["metrics"], "cost replay")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--compiler", type=Path)
    action.add_argument("--replay", type=Path)
    cli.add_argument("--static-only", action="store_true")
    cli.add_argument("--seed", type=int, default=481703)
    opts = cli.parse_args()
    need(sys.byteorder == "little" and array("Q").itemsize == 8, "word layout")
    if opts.replay:
        sys.stdout.buffer.write(wire(replay(opts.replay))+b"\n")
        return
    need(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64")
    need(0 <= opts.seed < 1 << 32, "seed")
    compiler = loop.fixed(opts.compiler.resolve(strict=True), loop.COMPILER, 2 << 20)
    report = identity()
    with TemporaryDirectory(prefix="hia-mask-policy-") as cwd, ExitStack() as stack:
        work = Path(cwd)
        if opts.static_only:
            prepare(compiler, work, None, prior.CUTS)
            report["calibration_fixtures"] = calibrate()[0]
            sys.stdout.buffer.write(wire(report)+b"\n")
            return
        flags = [set(line.split(":", 1)[1].split()) for line in
                 Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("flags")]
        need(flags and all({"bmi1", "popcnt", "avx2", "avx512f", "avx512dq"} <= f for f in flags),
             "CPU capabilities")
        old, mapped = prepare(compiler, work, stack, [64])
        start = clock()
        extra, others = prepare(compiler, work, stack, [0, 8])
        calls = old + extra
        report["activation_ns"] = clock()-start
        report["training"], report["column_setup_ns"] = calibrate(calls)
        report["setup_ns"] = clock()-start
        # Fee allocation uses this measured total. Account for calculation
        # of the fee schedule by timing one complete construction.
        policy_table(report["training"], report["column_setup_ns"], report["setup_ns"])
        report["setup_ns"] = clock()-start
        policy = policy_table(report["training"], report["column_setup_ns"], report["setup_ns"])
        report["frozen"] = pin(wire(policy))
        report["policy"] = policy
        report["seed"] = opts.seed
        report["windows"] = measure(opts.seed, calls, policy)
        for binding in mapped+others:
            observe(*binding)
    report["metrics"] = metrics(report)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
