"""Select bitmap fold requests in HIA, verify the chosen packets, and measure cold use."""
from __future__ import annotations

import argparse
from array import array
from collections import Counter
from contextlib import ExitStack
import ctypes as C
from itertools import product
import json
from pathlib import Path
import platform
import random
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns as clock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bitmap_policy as policy
from bitmap_policy import prior, base, loop, pin, wire, need, observe, PLANS, STEP, PTR, FN

SCHEMA = "hepta.hia.bitmap-native.v1"
POLICY = "2f902d8255b96e03bc665c13c57f4555931e0436de3e8691f36eb3f8cb2ebd44"
SOURCE = "eeb5aff7531445f0c131d6509de435b9293040ac0f1d97918b80aa54dbec6ed4"
SELECTOR = "6aff9d2589e9aff7aba10e3a4b8796d41e18c04b7938bce329746eee0d6bd18c"
REASONS = ("short", "uncovered", "keep", "small_dense", "large_mixed")
FALLBACK = bytes([64])+b"sum_flags"
ADAPTIVE = bytes([8])+b"sum_flags"
VOLUMES = (8, 256)
EXTRA = ("alternating", "clumped", "variable", "drift")
OLD = tuple(product(policy.TEST, prior.SHAPES))
NEW = tuple(product((320, 114688), EXTRA))
CASES = OLD+NEW


def verify_inputs():
    loop.fixed(HERE/"bitmap_policy.py", POLICY, 1 << 17)
    return policy.receipt()


def sample(blocks, calls, masks):
    """Stratified adjacent pairs from the first window. No timing or shape arguments."""
    need(192 <= blocks <= 131072 and len(masks) >= blocks, "sampling extent")
    rng = random.Random(0x7200+blocks)
    pairs = []
    for j in range(64):
        first = rng.randrange(j*blocks//64, (j+1)*blocks//64-1)
        pairs.extend((masks[first], masks[first+1]))
    return dict(blocks=blocks, calls=calls, sample=pairs)


def encode(contexts):
    need(type(contexts) is list and 1 <= len(contexts) <= 32, "batch size")
    data = array("Q", [len(contexts)])
    for row in contexts:
        need(type(row) is dict and set(row) == {"blocks", "calls", "sample"} and
             type(row["sample"]) is list and len(row["sample"]) == 128, "sample shape")
        words = [row["blocks"], row["calls"], *row["sample"]]
        need(all(type(v) is int and 0 <= v <= base.FULL for v in words), "u64 value")
        data.extend(words)
    return data.tobytes()


def audit(contexts, response):
    """Independent verifier. The returned packet is sliced from the HIA response."""
    need(len(response) == 11*len(contexts), "reply length")
    checked = []
    for i, context in enumerate(contexts):
        n, v = context["blocks"], context["calls"]
        counts = [m.bit_count() for m in context["sample"]]
        light = sum(1 <= x <= 4 for x in counts)
        heavy = sum(x >= 16 for x in counts)
        if v < 128:
            expected = 0
        elif 192 <= n <= 320:
            expected = 3 if heavy >= 32 else 2
        elif 98304 <= n <= 131072:
            expected = 4 if min(light, heavy) >= 32 else 2
        else:
            expected = 1
        reason = response[11*i]
        packet = response[11*i+1:11*i+11]
        need(reason == expected and packet == (ADAPTIVE if expected >= 3 else FALLBACK),
             "HIA selector and independent audit disagree")
        checked.append(dict(blocks=n, calls=v, light=light, heavy=heavy,
                            retained=packet == FALLBACK, reason=REASONS[reason],
                            choice="sparse" if packet == FALLBACK else "adaptive",
                            request_hex=packet.hex(), fallback_hex=FALLBACK.hex()))
    return checked


def build(compiler, work, *, canonical=False):
    source = loop.fixed(HERE/"bitmap_select.hepta", SOURCE, 1 << 17)
    tool = loop.invoke(compiler, source, work)
    need(pin(tool) == SELECTOR, "selector product")
    if canonical:
        core = loop.assemble_program(source)
        text = loop.render_assembly(core).encode()
        need(loop.assemble_program(text).canonical_bytes == core.canonical_bytes and
             loop.invoke(compiler, text, work) == tool, "selector normalization")
    return tool


def select(compiler, work, contexts):
    request = encode(contexts)
    selector = build(compiler, work)
    response = loop.invoke(selector, request, work)
    return dict(schema=SCHEMA, selector=SELECTOR, request_sha256=pin(request),
                response_hex=response.hex(), decisions=audit(contexts, response))


def fixtures(selector, work):
    tests = []
    rng = random.Random(80403)
    for n, v, (light, heavy) in product(
            (0, 191, 192, 320, 321, 98303, 98304, 131072, 131073, base.FULL),
            (0, 127, 128, base.FULL), ((0, 0), (0, 128), (31, 32), (32, 31), (32, 32), (64, 64))):
        words = [1, 15]*64
        words = words[:light] + [65535, base.FULL]*64
        words = words[:light+heavy] + ([0, 31, 32767]*43)[:128-light-heavy]
        rng.shuffle(words)
        tests.append(dict(blocks=n, calls=v, sample=words))
    for i in range(65):
        tests.append(dict(blocks=256, calls=256, sample=[(1 << i)-1]*128))
    for _ in range(48):
        tests.append(dict(blocks=rng.choice((256, 131072)), calls=rng.randrange(256),
                          sample=[rng.getrandbits(64) for _ in range(128)]))
    cases = Counter()
    for i in range(0, len(tests), 32):
        contexts = tests[i:i+32]
        response = loop.invoke(selector, encode(contexts), work)
        cases.update(row["reason"] for row in audit(contexts, response))
    req = encode(tests[:1])
    audit(tests[:1], loop.invoke(selector, req, work))
    malformed = [b"", req[:7], req[:8], req[:-1], req+b"x", bytes(8), bytes([255])*8,
                 array("Q", [33]).tobytes()+bytes(1040*33)]
    for raw in malformed:
        loop.invoke(selector, raw, work, True)
    need(set(cases) == set(REASONS), "coverage")
    return dict(batch_contexts=dict(cases), single=True, refused=len(malformed))


def activate(compiler, work, stack, packet):
    """Pass the chosen adaptive packet to the existing HIA emitter verbatim."""
    receipt = verify_inputs()
    core = loop.assemble_program(prior.FILTER)
    need(receipt["core"] == core.sha256 and
         packet == prior.request(core, 8, contract="sum_u64_over_bitmap64"), "adaptive request")
    emit = loop.invoke(compiler, loop.fixed(HERE/"filter_loop.hepta", prior.SOURCE, 1 << 17), work)
    source = HERE.parent/"hia_multi_leaf/native/link.hepta"
    link = loop.invoke(compiler, loop.fixed(source, loop.LINK_SRC, 1 << 17), work)
    need(pin(emit) == prior.EMITTER and pin(link) == loop.LINKER, "HIA producers")
    obj = loop.invoke(emit, packet, work)
    image = loop.invoke(link, obj, work)
    bound = loop.bind_scalar_leaf_artifact(obj, image, "sum_flags")
    text = bound["text"]
    record = [8, packet.hex(), pin(obj), pin(image), pin(text), len(text)]
    need(record == receipt["checked"]["records"][8] and text == prior.reference(8)
         and bound["text_vaddr"] == 4096 and bound["entry"] == 0, "adaptive product")
    lib, fd = stack.enter_context(base.loaded(image))
    entry = base.pointer(lib, "sum_flags", text)
    observe(fd, entry, text)
    return FN(entry), (fd, entry, text)


def layouts(seed, volume):
    key = (seed << 16)+volume
    rng = random.Random(key)
    order = list(CASES)
    rng.shuffle(order)
    result = []
    for n, shape in order:
        count = n+STEP*(volume-1)
        if shape in prior.SHAPES:
            masks = prior.masks_for(key, count, shape)
        else:
            sample_rng = random.Random((key << 24)+16*count+EXTRA.index(shape))
            masks = array("Q")
            heavy = False
            for j in range(count):
                if shape == "alternating":
                    k = 2 if j % 2 else 24
                elif shape == "clumped":
                    k = sample_rng.randint(7, 9)
                elif shape == "variable":
                    if sample_rng.randrange(11) == 0:
                        heavy = not heavy
                    k = sample_rng.randint(44, 56) if heavy else sample_rng.randint(1, 4)
                else:
                    k = 48 if j < n else 1
                masks.append(((1 << k)-1) << sample_rng.randrange(65-k))
        result.append((n, shape, masks, rng.getrandbits(48)))
    return result


def inputs(key, volume, data):
    # Grouping by size would favor a fixed measurement order. Regenerate the
    # column deterministically at a size change instead of retaining 4 tables.
    previous = None
    for n, shape, masks, schedule_seed in data:
        if n != previous:
            rng = random.Random((key << 24)+32*n)
            values = array("H", rng.randbytes(128*len(masks)))
            amounts = array("Q", values)
            digest = pin(amounts)
            previous = n
        answers = policy.rolling_oracle(masks, amounts, n, volume)
        yield masks, amounts, answers, dict(blocks=n, shape=shape, masks=pin(masks), amounts=digest,
             answer_sha256=pin(wire(answers)), schedule_seed=schedule_seed)


def observe_windows(seed, volume, data, calls, routes):
    cpu = C.CDLL(None).sched_getcpu
    cpu.argtypes, cpu.restype = [], C.c_int
    results = []
    stream = inputs((seed << 16)+volume, volume, data)
    for (masks, amounts, answers, row), route in zip(stream, routes, strict=True):
        n, seq = row["blocks"], policy.schedule(row["schedule_seed"], volume)
        m, p = prior.allocate(masks), prior.allocate(amounts)
        panel = [*calls, route]
        elapsed, cpus = [], []
        for j, order in enumerate(seq):
            bm = C.cast(C.byref(m, STEP*j*8), PTR)
            values = C.cast(C.byref(p, STEP*j*512), PTR)
            times, edges = [None]*4, [None]*4
            for idx in order:
                fn = panel[idx]
                first = cpu()
                start = clock()
                result = fn(bm, values, n)
                duration = clock()-start
                last = cpu()
                need(result == answers[j] and duration > 0 and min(first, last) >= 0, "query")
                times[idx], edges[idx] = duration, [first, last]
            elapsed.append(times)
            cpus.append(edges)
        need(pin(m) == row["masks"] and pin(p) == row["amounts"], "input mutation")
        row.update(ns=elapsed, cpus=cpus)
        results.append(row)
    return results


def experiment(seed, volume, compiler, work):
    data = layouts(seed, volume)
    with ExitStack() as stack:
        old, mapped = policy.prepare(compiler, work, stack, [64])
        # Charge the full selector build to each independent portfolio.
        start = clock()
        contexts = [sample(n, volume, masks) for n, _, masks, _ in data]
        sampled = clock()
        selection = select(compiler, work, contexts)
        selected = clock()
        choices = selection["decisions"]
        requests = [bytes.fromhex(row["request_hex"]) for row in choices]
        installed = {FALLBACK: old[0]}
        if ADAPTIVE in requests:
            adaptive, binding = activate(compiler, work, stack, requests[requests.index(ADAPTIVE)])
            installed[ADAPTIVE] = adaptive
            mapped.append(binding)
        loaded = clock()
        routes = [installed[request] for request in requests]
        end = clock()
        costs = dict(sampling_ns=sampled-start, selector_ns=selected-sampled,
                     activation_ns=loaded-selected, binding_ns=end-loaded, setup_ns=end-start)
        # Controls have no startup charge. Reuse the activated version when present.
        cuts = [0] if ADAPTIVE in installed else [0, 8]
        controls, others = policy.prepare(compiler, work, stack, cuts)
        calls = [old[0], controls[0], installed[ADAPTIVE] if ADAPTIVE in installed else controls[1]]
        rows = observe_windows(seed, volume, data, calls, routes)
        for binding in mapped+others:
            observe(*binding)
    return dict(selection=selection, costs=costs, observations=rows)


def identity():
    return dict(schema=SCHEMA, driver=pin(Path(__file__).read_bytes()), policy=POLICY,
                pinned_receipt=policy.RECEIPT, selector_source=SOURCE, selector=SELECTOR,
                compiler=loop.COMPILER, volumes=list(VOLUMES), panel=[*PLANS, "routed"],
                scope="Sparse installed. Cold selection and optional adaptive activation, one batch "
                      "per volume. Controls already available. No input, oracle or log costs.")


def metrics(report):
    samples, changes = 0, 0
    detail, batches = {}, {}
    for volume in VOLUMES:
        run = report["runs"][str(volume)]
        rows, decisions = run["observations"], run["selection"]["decisions"]
        need(len(rows) == len(CASES) and {(r["blocks"], r["shape"]) for r in rows} == set(CASES),
             "portfolio")
        costs = run["costs"]
        charges = [costs[k] for k in ("sampling_ns", "selector_ns", "activation_ns", "binding_ns")]
        need(all(type(x) is int and x >= 0 for x in charges) and
             type(costs["setup_ns"]) is int and sum(charges) == costs["setup_ns"] > 0, "startup")
        totals = [[0]*4 for _ in range(2)]
        for row, decision in zip(rows, decisions, strict=True):
            n, shape = row["blocks"], row["shape"]
            need(len(row["ns"]) == volume, "window count")
            for ns, cpus in zip(row["ns"], row["cpus"], strict=True):
                need(len(ns) == len(cpus) == 4 and all(type(x) is int and 0 < x < 1 << 63 for x in ns),
                     "observation")
                for first, last in cpus:
                    need(type(first) is type(last) is int and min(first, last) >= 0, "processor")
                    changes += first != last
                    samples += 1
            times = [sum(series) for series in zip(*row["ns"], strict=True)]
            group = totals[int((n, shape) in NEW)]
            for j in range(4):
                group[j] += times[j]
            detail[f"{volume}_{n}_{shape}"] = dict(choice=decision["choice"], reason=decision["reason"],
                sums_ns=times, routed_over={p: times[3]/times[j] for j, p in enumerate(PLANS)},
                adaptive_over_sparse=times[2]/times[0])
        all_ns = [a+b for a, b in zip(*totals, strict=True)]
        cost = all_ns[3]+costs["setup_ns"]
        batches[str(volume)] = dict(costs=costs, charged_ns=cost, sums_ns=all_ns,
            choices=dict(Counter(r["choice"] for r in decisions)),
            against={p: dict(ratio=cost/all_ns[j], net_saving_ns=all_ns[j]-cost)
                     for j, p in enumerate(PLANS)},
            subgroup_calls_only={label: {p: data[3]/data[j] for j, p in enumerate(PLANS)}
                                 for label, data in zip(("old", "new"), totals, strict=True)})
    need(samples == 21120, "sample count")
    return dict(samples=samples, observed_cpu_changes=changes, volume=batches, cells=detail)


def replay(path):
    with path.open("rb") as f:
        raw = f.read((4 << 20)+1)
    need(0 < len(raw) <= 4 << 20, "record length")
    report = json.loads(raw)
    seed = report["seed"]
    need(raw == wire(report)+b"\n" and type(seed) is int and 0 <= seed < 1 << 32, "canonical record")
    verify_inputs()
    loop.fixed(HERE/"bitmap_select.hepta", SOURCE, 1 << 17)
    need(all(report[k] == v for k, v in identity().items()), "driver identity")
    for volume in VOLUMES:
        run = report["runs"][str(volume)]
        data = layouts(seed, volume)
        contexts = [sample(n, volume, masks) for n, _, masks, _ in data]
        selected = run["selection"]
        reply = bytes.fromhex(selected["response_hex"])
        need(selected == dict(schema=SCHEMA, selector=SELECTOR, request_sha256=pin(encode(contexts)),
             response_hex=reply.hex(), decisions=audit(contexts, reply)), "selection replay")
        expected = inputs((seed << 16)+volume, volume, data)
        for row, (_, _, _, meta) in zip(run["observations"], expected, strict=True):
            need(all(row[k] == v for k, v in meta.items()), "queries and results")
            policy.schedule(row["schedule_seed"], volume)
    check = metrics(report)
    need(check == report["metrics"], "statistics")
    return check


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--compiler", type=Path)
    action.add_argument("--replay", type=Path)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--static-only", action="store_true")
    mode.add_argument("--select", action="store_true", help="read JSON contexts on stdin")
    cli.add_argument("--seed", type=int, default=481805)
    opts = cli.parse_args()
    need(sys.byteorder == "little" and array("Q").itemsize == 8 and array("H").itemsize == 2,
         "word layout")
    if opts.replay:
        need(not (opts.static_only or opts.select), "replay mode")
        sys.stdout.buffer.write(wire(replay(opts.replay))+b"\n")
        return
    need(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64")
    compiler = loop.fixed(opts.compiler.resolve(strict=True), loop.COMPILER, 2 << 20)
    verify_inputs()
    with TemporaryDirectory(prefix="hia-policy-") as cwd:
        work = Path(cwd)
        report = identity()
        if opts.select:
            raw = sys.stdin.buffer.read(131073)
            need(0 < len(raw) <= 131072, "input length")
            request = json.loads(raw)
            need(type(request) is dict and set(request) == {"contexts"}, "client request")
            report = select(compiler, work, request["contexts"])
        elif opts.static_only:
            report["checks"] = fixtures(build(compiler, work, canonical=True), work)
        else:
            flags = [set(line.split(":", 1)[1].split()) for line in
                     Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("flags")]
            need(flags and all({"bmi1", "popcnt", "avx2", "avx512f", "avx512dq"} <= f for f in flags),
                 "CPU capabilities")
            need(0 <= opts.seed < 1 << 32, "seed")
            report["seed"] = opts.seed
            report["runs"] = {str(v): experiment(opts.seed, v, compiler, work) for v in VOLUMES}
            report["metrics"] = metrics(report)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
