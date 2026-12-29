"""Compare the same bitmap query and installed batch application across four toolchains."""
from __future__ import annotations

import argparse
from array import array
from collections import Counter
from contextlib import ExitStack
import ctypes as C
import json
import os
from pathlib import Path
import platform
import random
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns as clock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import bitmap_native as native
from bitmap_native import (policy, prior, base, loop, pin, wire, need, observe, STEP, PTR, FN,
                           ADAPTIVE, FALLBACK, CASES, VOLUMES)

SCHEMA = "hepta.hia.bitmap-application.v1"
DRIVER = "ed9b3ddcff41478af63b6027b6964ce5ccebebcc443bb7f714e393d864546d77"
FAMILIES = ("hia", *base.COMPILERS)
STRATEGIES = ("sparse", "adaptive", "routed")
PANEL = [k+"_"+p for k in FAMILIES for p in STRATEGIES]
U = C.c_uint64
SELECT = C.CFUNCTYPE(U, PTR, C.c_void_p)
HOST = C.CFUNCTYPE(U, FN, PTR, PTR, U, U, PTR)
MODES = ("query", "application")
COSTS = ("installed", "incremental", "source")

# Every application, including HIA, uses this exact installed host, the same
# per-window function pointer ABI, and a distinct u64 output for every query.
HOST_SRC = b"""using u64=unsigned long long;
using Query=u64(*)(const u64*,const u64*,u64);
extern "C" u64 run_queries(Query query,const u64* masks,const u64* values,
                            u64 blocks,u64 calls,u64* outputs){
    if(!blocks || blocks>131072 || !calls || calls>256)return 0;
    for(u64 j=0;j<calls;++j)
        outputs[j]=query(masks+8*j, values+512*j, blocks);
    return calls;
}
"""

CPP_ROUTE = b"""
extern "C" u64 select_masks(const u64* batch,unsigned char* output){
    const u64 count=batch[0];
    if(!count || count>32)return 0;
    for(u64 i=0;i<count;++i){
        const u64* sample=batch+1+130*i;
        const auto n=sample[0],v=sample[1];
        unsigned heavy=0,light=0;
        for(u64 j=2;j<130;++j){
            const auto bits=__builtin_popcountll(sample[j]);
            heavy+=bits>=16;
            light+=bits>=1 && bits<=4;
        }
        const unsigned reason =
            v<128 ? 0 :
            192<=n && n<=320 ? (heavy>=32 ? 3 : 2) :
            98304<=n && n<=131072 ? (heavy>=32 && light>=32 ? 4 : 2) : 1;
        auto p=output+11*i;
        p[0]=reason;
        p[1]=reason>2 ? 8 : 64;
        for(unsigned j=0;j<9;++j)p[2+j]="sum_flags"[j];
    }
    return count*11;
}
"""

RUST_ROUTE = b"""
#[no_mangle]
pub unsafe extern "C" fn select_masks(batch:*const u64,output:*mut u8)->u64{
    let count=*batch;
    if count==0 || count>32{return 0;}
    for i in 0..count as usize{
        let sample=batch.add(1+130*i);
        let (n,v)=(*sample,*sample.add(1));
        let (mut heavy,mut light)=(0u32,0u32);
        for j in 2..130{
            let bits=(*sample.add(j)).count_ones();
            heavy+=(bits>=16) as u32;
            light+=(bits>=1 && bits<=4) as u32;
        }
        let reason=if v<128{0}
            else if (192..=320).contains(&n){if heavy>=32{3}else{2}}
            else if (98304..=131072).contains(&n){if heavy>=32 && light>=32{4}else{2}}
            else{1};
        let p=output.add(11*i);
        *p=reason;
        *p.add(1)=if reason>2{8}else{64};
        core::ptr::copy_nonoverlapping(b"sum_flags".as_ptr(),p.add(2),9);
    }
    count*11
}
"""


def source(family):
    if family == "host":
        return HOST_SRC
    rust = family == "rustc"
    body = b"\n".join(row for row in prior.controls(rust).splitlines() if b" masked(" not in row)
    return body + (RUST_ROUTE if rust else CPP_ROUTE)


def verify():
    loop.fixed(HERE/"bitmap_native.py", DRIVER, 1 << 17)
    loop.fixed(HERE/"bitmap_select.hepta", native.SOURCE, 1 << 17)
    native.verify_inputs()


def identity():
    return dict(schema=SCHEMA, driver=pin(Path(__file__).read_bytes()), native=DRIVER,
                selector=native.SELECTOR, compiler=loop.COMPILER, helpers=policy.PRIOR,
                receipt=policy.RECEIPT, panel=PANEL, volumes=list(VOLUMES),
                source={k: pin(source(k)) for k in ("host", *base.COMPILERS)},
                cpp=prior.CPP, rust=prior.RUST, link=base.LD,
                abi="One query per complete window. Host writes every result through the same ABI.",
                scope="Inputs ready. Include measured selection. No external model cost available. "
                      "Installed common host, trusted compilers and existing HIA receipt.")


def run(path, options, cwd):
    env = dict(PATH=os.environ.get("PATH", "/usr/bin:/bin"), LC_ALL="C",
               TMPDIR=str(cwd), HOME=str(cwd), SOURCE_DATE_EPOCH="1")
    p = subprocess.run([path, *options], cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                       capture_output=True, timeout=100)
    need(p.returncode == 0, path.name+": "+p.stderr.decode("utf-8", "replace")[:1600])
    return p.stdout


def package(paths, work, stack, family):
    rust = family == "rustc"
    compiler = "gxx" if family == "host" else family
    raw = source(family)
    directory = work/family
    directory.mkdir()
    start = clock()
    (directory/("compare.rs" if rust else "compare.cc")).write_bytes(raw)
    run(paths[compiler], prior.RUST if rust else prior.CPP, directory)
    compiled = clock()
    run(paths["ld"], base.LD, directory)
    image = (directory/"compare.so").read_bytes()
    linked = clock()
    symbols = base.symbols(image, 3)
    lib, _ = stack.enter_context(base.loaded(image))
    functions = {"run_queries": HOST} if family == "host" else dict(
        sparse=FN, adaptive=FN, select_masks=SELECT)
    bound = {key: kind(base.pointer(lib, key, symbols[key][1])) for key, kind in functions.items()}
    loaded = clock()
    result = dict(compile_ns=compiled-start, link_ns=linked-compiled, load_ns=loaded-linked,
                  package_ns=loaded-start, image=pin(image),
                  sizes={key: len(symbols[key][1]) for key in functions})
    return bound, result


def select(family, selector, data, volume, work):
    begin = clock()
    contexts = [native.sample(n, volume, masks) for n, _, masks, _ in data]
    request = native.encode(contexts)
    sampled = clock()
    if family == "hia":
        response = loop.invoke(selector, request, work)
    else:
        raw = (U*(len(request)//8)).from_buffer_copy(request)
        output = C.create_string_buffer(11*len(contexts))
        need(selector(raw, output) == len(output), "native selector length")
        response = output.raw
    audit = native.audit(contexts, response)
    packets = [bytes.fromhex(row["request_hex"]) for row in audit]
    end = clock()
    result = dict(request_sha256=pin(request), response_hex=response.hex(),
                  sample_ns=sampled-begin, choose_ns=end-sampled)
    return packets, result


def bind(fns, packets, timing):
    start = clock()
    lookup = {FALLBACK: fns["sparse"], ADAPTIVE: fns["adaptive"]}
    routed = [lookup[p] for p in packets]
    timing["bind_ns"] = clock()-start
    return [(fns["sparse"], fns["adaptive"], route) for route in routed]


def probe(families=None, work=None):
    # Check boundary comparisons in all four selectors separately from timings.
    contexts = []
    for n in (191, 192, 320, 321, 98303, 98304, 131072, 131073):
        for count, low, high in ((127, 32, 32), (128, 31, 32), (128, 32, 31), (128, 32, 32)):
            words = [15]*low + [65535]*high + [32767]*(128-low-high)
            contexts.append(dict(blocks=n, calls=count, sample=words))
    if families is None:
        rows = [0, 1, 1, 1, 0, 3, 2, 3, 0, 3, 2, 3, 0, 1, 1, 1,
                0, 1, 1, 1, 0, 2, 2, 4, 0, 2, 2, 4, 0, 1, 1, 1]
        reply = b"".join(bytes([r])+(ADAPTIVE if r > 2 else FALLBACK) for r in rows)
        native.audit(contexts, reply)
        return pin(reply)
    raw = native.encode(contexts)
    reply = loop.invoke(families["hia"], raw, work)
    native.audit(contexts, reply)
    for k in base.COMPILERS:
        inputs = (U*(len(raw)//8)).from_buffer_copy(raw)
        output = C.create_string_buffer(len(reply))
        need(families[k](inputs, output) == len(reply) and output.raw == reply, "selector boundary")
    return pin(reply)


def order(seed, volume):
    names = list(FAMILIES)
    random.Random(seed ^ (volume << 10)).shuffle(names)
    return names


def permutations(seed, volume, count):
    rng = random.Random((seed << 24)+(volume << 12)+count)
    width = len(PANEL)
    base_order = [0, 1, 11, 2, 10, 3, 9, 4, 8, 5, 7, 6]
    result = []
    while len(result) < count:
        labels = list(range(width))
        rng.shuffle(labels)
        rows = [[labels[(i+offset) % width] for i in base_order] for offset in range(width)]
        rng.shuffle(rows)
        result.extend(rows)
    rows = result[:count]
    positions = Counter((i, j) for row in rows for i, j in enumerate(row))
    pairs = Counter((a, b) for row in rows for a, b in zip(row, row[1:]))
    for counts, target in ((positions, width*width), (pairs, width*(width-1))):
        need(len(counts) == target and max(counts.values())-min(counts.values()) <= 1, "order balance")
    return rows


def measure(seed, volume, data, panels, host):
    cpu = C.CDLL(None).sched_getcpu
    cpu.argtypes, cpu.restype = [], C.c_int
    rows = []
    query_order = permutations(seed, volume, len(CASES)*volume)
    app_order = permutations(seed, volume, len(CASES))
    result = (U*volume)()
    stream = native.inputs((seed << 16)+volume, volume, data)
    for index, ((masks, values, expected, row), panel) in enumerate(zip(stream, panels, strict=True)):
        n = row["blocks"]
        m, p = prior.allocate(masks), prior.allocate(values)
        need(len(panel) == len(PANEL), "panel")
        first_app = app_order[index]
        times, cpus = [], []
        # A whole application round, each individual query, then the same
        # whole application in reverse order. All use the same code pointers.
        for j in range(-1, volume+1):
            app = j in (-1, volume)
            if app:
                sequence = first_app if j < 0 else list(reversed(first_app))
            else:
                sequence = query_order[index*volume+j]
                bits = C.cast(C.byref(m, STEP*j*8), PTR)
                amounts = C.cast(C.byref(p, STEP*j*512), PTR)
            elapsed, edges = [None]*len(PANEL), [None]*len(PANEL)
            for k in sequence:
                fn = panel[k]
                if app:
                    C.memset(result, 255, C.sizeof(result))
                    first = cpu()
                    start = clock()
                    completed = host(fn, m, p, n, volume, result)
                    dt = clock()-start
                    last = cpu()
                    need(completed == volume and list(result) == expected, "batch outputs")
                else:
                    first = cpu()
                    start = clock()
                    answer = fn(bits, amounts, n)
                    dt = clock()-start
                    last = cpu()
                    need(answer == expected[j], "single output")
                need(min(first, last) >= 0 and dt > 0, "clock or processor")
                elapsed[k], edges[k] = dt, [first, last]
            times.append(elapsed)
            cpus.append(edges)
        need(pin(m) == row["masks"] and pin(p) == row["amounts"], "immutable tables")
        row.update(ns=times, cpus=cpus)
        rows.append(row)
    return rows


def experiment(compiler, paths, root, seed, volume, host):
    work = root/str(volume)
    work.mkdir()
    data = native.layouts(seed, volume)
    sequence = order(seed, volume)
    by_family, choices, products, selectors = {}, {}, {}, {}
    with ExitStack() as stack:
        for family in sequence:
            if family == "hia":
                start = clock()
                incumbents, bindings = policy.prepare(compiler, work, stack, [64])
                ready = clock()
                selector = native.build(compiler, work)
                built = clock()
                packets, timing = select(family, selector, data, volume, work)
                # If the whole batch declines, still build the standalone
                # adaptive control. Only the full-package ledger pays for it.
                chosen = next((p for p in packets if p == ADAPTIVE), ADAPTIVE)
                begin = clock()
                adaptive, binding = native.activate(compiler, work, stack, chosen)
                finished = clock()
                bindings.append(binding)
                product = dict(sparse_ns=ready-start, selector_ns=built-ready,
                               adaptive_ns=finished-begin, package_ns=built-start+finished-begin)
                fns = dict(sparse=incumbents[0], adaptive=adaptive)
            else:
                fns, product = package(paths, work, stack, family)
                selector = fns["select_masks"]
                packets, timing = select(family, selector, data, volume, work)
            selectors[family] = selector
            choices[family] = timing
            products[family] = product
            by_family[family] = bind(fns, packets, timing)
        need(len({row["response_hex"] for row in choices.values()}) == 1, "same routes")
        panels = [[fn for k in FAMILIES for fn in by_family[k][j]] for j in range(len(data))]
        probe_hash = probe(selectors, work)
        need(probe_hash == probe(), "known selector responses")
        observations = measure(seed, volume, data, panels, host)
        for binding in bindings:
            observe(*binding)
    return dict(order=sequence, products=products, selection=choices, probe=probe_hash,
                query_order=pin(wire(permutations(seed, volume, len(data)*volume))),
                batch_order=pin(wire(permutations(seed, volume, len(data)))), observations=observations)


def startup(run, active):
    build, selectors = run["products"], run["selection"]
    setup = {name: {} for name in COSTS}
    for k in FAMILIES:
        compiled, measured = build[k], selectors[k]
        keys = ("sparse_ns", "selector_ns", "adaptive_ns") if k == "hia" else (
                "compile_ns", "link_ns", "load_ns")
        need(all(type(compiled[key]) is int and compiled[key] > 0 for key in keys)
             and sum(compiled[key] for key in keys) == compiled["package_ns"], "package costs")
        keys = ("sample_ns", "choose_ns", "bind_ns")
        need(all(type(measured[key]) is int and measured[key] >= 0 for key in keys), "selection costs")
        cost = sum(measured[key] for key in keys)
        for p in STRATEGIES:
            key = k+"_"+p
            warm = cost if p == "routed" else 0
            setup["installed"][key] = warm
            setup["source"][key] = warm + compiled["package_ns"]
            extra = 0
            if k == "hia" and p == "routed":
                extra = compiled["selector_ns"]+(compiled["adaptive_ns"] if active else 0)
            setup["incremental"][key] = warm+extra
    return setup


def tally(records, setup, mode):
    totals = [sum(r[mode][j] for r in records) for j in range(len(PANEL))]
    detail = {}
    for ledger in COSTS:
        costs = {key: totals[j]+setup[ledger][key] for j, key in enumerate(PANEL)}
        hia = costs["hia_routed"]
        ratios = {key: dict(ratio=hia/value, net_saving_ns=value-hia)
                  for key, value in costs.items() if key != "hia_routed"}
        # The best recorded alternative is a descriptive lower envelope.
        # No selection or CPU execution is based on these comparisons.
        fastest = min((k for k in costs if not k.startswith("hia_")), key=costs.get)
        detail[ledger] = dict(charged_ns=costs, against=ratios, fastest_foreign=fastest)
    cells = {}
    for j, name in enumerate(PANEL):
        values = [r[mode][2]/r[mode][j] for r in records]
        cells[name] = dict(faster_2pct=sum(x < 0.98 for x in values),
                           slower_2pct=sum(x > 1.02 for x in values))
    return dict(call_ns=dict(zip(PANEL, totals, strict=True)), comparisons=detail,
                cells_calls_only=cells)


def metrics(report):
    batches = {}
    query_count = applications = changes = 0
    for volume in VOLUMES:
        run = report["runs"][str(volume)]
        rows = run["observations"]
        need({(r["blocks"], r["shape"]) for r in rows} == set(CASES) and len(rows) == len(CASES),
             "portfolio")
        reply = bytes.fromhex(run["selection"]["hia"]["response_hex"])
        active = sum(byte > 2 for byte in reply[::11])
        setup = startup(run, active)
        records = []
        for row in rows:
            need(len(row["ns"]) == volume+2, "rounds")
            for i, (times, cpus) in enumerate(zip(row["ns"], row["cpus"], strict=True)):
                need(len(times) == len(PANEL) == len(cpus) and all(
                     type(v) is int and 0 < v < 1 << 63 for v in times), "durations")
                for first, last in cpus:
                    need(type(first) is type(last) is int and min(first, last) >= 0, "CPU")
                    changes += first != last
                if i in (0, volume+1):
                    applications += len(times)
                else:
                    query_count += len(times)
            timing = row["ns"]
            query = [sum(series) for series in zip(*timing[1:-1], strict=True)]
            application = [(x+y+1)//2 for x, y in zip(timing[0], timing[-1], strict=True)]
            records.append(dict(blocks=row["blocks"], shape=row["shape"], query=query,
                                application=application))
        batches[str(volume)] = dict(activated=active, setup_ns=setup, cells=records,
            modes={mode: tally(records, setup, mode) for mode in MODES})
    need(query_count == 63360 and applications == 960, "complete sample panel")
    return dict(query_samples=query_count, application_samples=applications,
                checked_results=3*query_count, observed_cpu_changes=changes,
                external_model_cost_ns=None, volume=batches)


def replay(path):
    with path.open("rb") as f:
        raw = f.read((8 << 20)+1)
    need(0 < len(raw) <= 8 << 20, "record length")
    report = json.loads(raw)
    seed = report["seed"]
    need(raw == wire(report)+b"\n" and type(seed) is int and 0 <= seed < 1 << 32, "canonical record")
    verify()
    need(all(report[k] == v for k, v in identity().items()), "source or ABI")
    for volume in VOLUMES:
        run = report["runs"][str(volume)]
        data = native.layouts(seed, volume)
        contexts = [native.sample(n, volume, masks) for n, _, masks, _ in data]
        digest = pin(native.encode(contexts))
        for k in FAMILIES:
            item = run["selection"][k]
            need(item["request_sha256"] == digest, "context")
            native.audit(contexts, bytes.fromhex(item["response_hex"]))
        need(run["probe"] == probe() and run["order"] == order(seed, volume) and
             run["query_order"] == pin(wire(permutations(seed, volume, len(CASES)*volume))) and
             run["batch_order"] == pin(wire(permutations(seed, volume, len(CASES)))), "order")
        stream = native.inputs((seed << 16)+volume, volume, data)
        for row, (_, _, _, expected) in zip(run["observations"], stream, strict=True):
            need(all(row[k] == v for k, v in expected.items()), "reference result")
    result = metrics(report)
    need(result == report["metrics"], "ledger")
    return result


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--compiler", type=Path)
    action.add_argument("--replay", type=Path)
    cli.add_argument("--seed", type=int, default=482011)
    for key, name in zip((*base.COMPILERS, "ld", "objdump"),
                        ("g++", "clang++", "rustc", "ld", "objdump"), strict=True):
        cli.add_argument("--"+key, default=name)
    opts = cli.parse_args()
    need(sys.byteorder == "little" and array("Q").itemsize == 8 and array("H").itemsize == 2,
         "word layout")
    if opts.replay:
        sys.stdout.buffer.write(wire(replay(opts.replay))+b"\n")
        return
    need(platform.system() == "Linux" and platform.machine() == "x86_64", "Linux x86-64")
    flags = [set(line.split(":", 1)[1].split()) for line in
             Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("flags")]
    need(flags and all({"bmi1", "popcnt", "avx2", "avx512f", "avx512dq"} <= f for f in flags),
         "CPU capabilities")
    need(0 <= opts.seed < 1 << 32, "seed")
    compiler = loop.fixed(opts.compiler.resolve(strict=True), loop.COMPILER, 2 << 20)
    paths = base.tool_names(opts)
    verify()
    report = identity()
    with TemporaryDirectory(prefix="hia-application-") as cwd, ExitStack() as stack:
        work = Path(cwd)
        report["tools"] = {k: dict(sha256=pin(path.read_bytes()), version=run(
            path, ["--version"], work).decode("ascii", "replace").splitlines()[0])
            for k, path in paths.items()}
        functions, report["host"] = package(paths, work, stack, "host")
        report["seed"] = opts.seed
        report["runs"] = {str(v): experiment(compiler, paths, work, opts.seed, v,
                          functions["run_queries"]) for v in VOLUMES}
    report["metrics"] = metrics(report)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
