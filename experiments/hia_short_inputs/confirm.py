"""Fresh registered-image selection test. Run from a single Linux x86-64 CPU."""
import ctypes as ct
from dataclasses import replace
import gc
import json
import os
from pathlib import Path
import random
import resource
import subprocess
import sys
from tempfile import TemporaryDirectory
from time import perf_counter_ns as now

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import measure as m
from measure import require, digest
from experiments.hia_leaf_context_warm import frozen as prior

old = prior.old
CLANG = tuple("clang_"+name for name in ("table", "pair", "loop", "short"))
FLAGS = ["-std=c++17", "-O3", "-march=native", "-fno-semantic-interposition",
         "-flto", "-fuse-ld=lld", "-shared", "-fPIC"]
ARMS = m.ARMS + CLANG + ("prior_dispatch", "dispatch")
ROUNDS = 18


def choose(ctx, raw):
    """Selector for a registered pair of resident images. No input probing."""
    if (ctx.core != old.CORE or ctx.target != old.TARGET or ctx.cpu != old.CPU
            or type(ctx.page_size) is not int or ctx.page_size != 4096 or ctx.task != "json_marks"
            or type(ctx.chunk) is not int or not 1 <= ctx.chunk <= 1048576
            or type(raw) is not bytes or not 0 < len(raw) <= 1 << 26
            or type(ctx.private_frame) is not int or ctx.private_frame < 48
            or type(ctx.extra_pages) is not int or ctx.extra_pages < 0):
        return "blocked"
    # Budget for both optional images at 22 mapped pages each, over tables.
    if ctx.allow_experiment is not True or ctx.resident is not True or ctx.extra_pages < 44:
        return "hia_table"
    return "hia_short" if ctx.chunk <= 15 else "hia_store16"


def probes(ctx):
    for k, x in (("core", ""), ("target", "arm"), ("cpu", ""), ("page_size", 8192),
                 ("task", "histogram"), ("chunk", True), ("chunk", 0), ("chunk", 1048577),
                 ("private_frame", 47), ("extra_pages", -1)):
        require(choose(replace(ctx, **{k:x}), b"abc") == "blocked", k)
    for k, x in (("allow_experiment", False), ("resident", False), ("extra_pages", 43)):
        require(choose(replace(ctx, **{k:x}), b"abc") == "hia_table", k)
    require(choose(ctx, b"") == choose(ctx, bytearray(b'x')) == "blocked", "data")
    for width, target in [(1, "hia_short"), (15, "hia_short"), (16, "hia_store16"),
                          (1048576, "hia_store16")]:
        require(choose(replace(ctx, chunk=width), b"abc") == target, "boundary")


def cases():
    # A regression group compares the same five batches as the earlier policy.
    for c in prior.CASES:
        if c.task == "json_marks" and c.resident and c.pages >= 22:
            yield c.name, "regression", c.chunk, 0, prior.generate(c)
    for i, width in enumerate((5, 7, 10, 11, 13, 15, 17, 63, 255, 1024)):
        rng = random.Random(200119 + i)
        rows = []
        for k in range(131):
            label = rng.choice(['\t\n', '雪"\\', ':[]{}', '😀', '', 'a'*90])
            reading = [rng.randint(-32768, 32767) for _ in range(k%9)]
            rows.append([label, reading] if i%2 else {"name": label, "sensor": k, "data": reading})
        block = json.dumps(rows, ensure_ascii=(i%3==1), separators=(",", ":")).encode()
        raw = b'["x\\\"z",' + b",".join([block]*(790000//len(block))) + b"]"
        require(json.loads(raw), "invalid data")
        seed = i % 3
        yield f"fresh{width}", "short" if width < 16 else "long", width, seed, raw[(0,2,4)[seed]:]


def schedule(count):
    rng = random.Random(17037)
    shifts = list(range(ROUNDS))
    rng.shuffle(shifts)
    for r, k in enumerate(shifts):
        first = [0,1,17,2,16,3,15,4,14,5,13,6,12,7,11,8,10,9]
        order = [(k+i)%18 for i in first]
        tasks = list(range(count))
        rng.shuffle(tasks)
        for task in tasks:
            yield r, task, order


def pin():
    m.frozen()
    data = (HERE/"confirm.sha256").read_bytes()
    for line in data.decode().splitlines():
        expected, name = line.split("  ")
        file = (m.ROOT if "/" in name else HERE) / name
        require(digest(file.read_bytes()) == expected, ("source changed", name))
    return digest(data)


def add_clang(batch, work, libs, info, host):
    tool = os.environ.get("CLANGXX", "clang++")
    host["tools"]["clang++"] = subprocess.check_output([tool, "--version"], text=True).splitlines()[0]
    for name in CLANG:
        kind = name.split("_")[1]
        source = ("matched" if kind == "table" else kind)+".cpp"
        path = work/(name+".so")
        start = now()
        m.run(work, [tool, *FLAGS, source, "-o", path.name])
        info["compile_link_ns"][name] = now()-start
        info["generated_controls"][name] = digest((work/source).read_bytes())
        require(info["generated_controls"][name] == info["generated_controls"]["cpp_"+kind], "control")
        info["images"][name] = digest(path.read_bytes())
        start = now()
        lib = ct.CDLL(str(path))
        fn = ct.cast(lib.json_marks, ct.c_void_p)
        info["loads_ns"][name] = now()-start
        info["preflight_calls"][name] = batch.validate(fn)
        require(info["preflight_calls"][name] == 3*(65536+65*256)+80, name)
        libs.append((lib, fn))


def setup(host, model, previous):
    probes(old.Context("json_marks", 7, 44, 48, True, m.lower.CORE, host["model"], old.TARGET,
                       os.sysconf("SC_PAGE_SIZE"), True))
    data = []
    seen = {c["source"] for c in previous["cases"]}
    for name, group, width, seed, raw in cases():
        b = m.Batch(name, group, width, seed, raw)
        if group != "regression":
            require(b.info["source"] not in seen, "reused trial input")
        seen.add(b.info["source"])
        ctx = old.Context("json_marks", width, 44, 48, True, m.lower.CORE, host["model"],
                          old.TARGET, os.sysconf("SC_PAGE_SIZE"), True)
        selected = choose(ctx, raw)
        old_name, why = prior.propose(ctx, raw, model, {})
        prior_name = {"paired":"hia_pair", "tables":"hia_table"}[old_name]
        require(selected in ("hia_short", "hia_store16"), "ineligible host")
        b.info.update(name=name, prior=prior_name, reason=why, choice=selected)
        data.append((b,ctx,raw))
    require(len(data)==15 and len({b.info["source"] for b,_,_ in data})==15, "cases")
    return data


def timed(task, arm, calls, batch, model):
    b, ctx, raw = task
    ct.memset(b.storage, 0xa5, len(b.expected))
    start = now()
    if arm == "dispatch":
        name = choose(ctx, raw)
    elif arm == "prior_dispatch":
        key, _ = prior.propose(ctx, raw, model, {})
        name = {"paired":"hia_pair", "tables":"hia_table"}[key]
    else:
        name = arm
    call = calls[name]
    elapsed = now()-start
    result = batch(call, *b.args)
    total = now()-start
    expected = {"dispatch":b.info["choice"], "prior_dispatch":b.info["prior"]}.get(arm, arm)
    require(name == expected and result == 0 and b.storage.raw == b.expected, (arm, b.name))
    return total, elapsed


def main():
    frozen = pin()
    previous = json.loads((HERE/"results.json").read_bytes())
    host = m.machine()
    model = old.fit()
    with TemporaryDirectory() as tmp:
        work = Path(tmp)
        batch, libs, info = m.build(work)
        for arm in m.ARMS[:4]:
            for key in ("images", "objects"):
                require(info[key][arm] == previous["build"][key][arm], (arm, "registration drift"))
        add_clang(batch, work, libs, info, host)
        calls = {arm:fn for arm, (_,fn) in zip(ARMS[:-2], libs, strict=True)}
        data = setup(host, model, previous)
        print("Verified images. Starting warmup.", file=sys.stderr, flush=True)
        for task in data:
            for arm in ARMS:
                for _ in range(2):
                    timed(task, arm, calls, batch.batch, model)
        times = [[[0]*18 for _ in data] for _ in range(18)]
        latency = [[[0]*18 for _ in data] for _ in range(18)]
        events = []
        gc.collect()
        gc.disable()
        for r, pos, order in schedule(len(data)):
            for i in order:
                before = resource.getrusage(resource.RUSAGE_SELF)
                times[r][pos][i], latency[r][pos][i] = timed(data[pos], ARMS[i], calls, batch.batch, model)
                after = resource.getrusage(resource.RUSAGE_SELF)
                delta = [getattr(after,k)-getattr(before,k) for k in
                         ("ru_nivcsw","ru_nvcsw","ru_minflt","ru_majflt")]
                if any(delta):
                    events.append([r,pos,i,*delta])
        gc.enable()
        require(all(ns > 0 for row in times for task in row for ns in task), "missing sample")
        require(all(digest(b.input.raw) == b.info["source"] for b,_,_ in data), "input changed")
        require(all(digest((work/(arm+".so")).read_bytes()) == info["images"][arm] for arm in calls),
                "image changed")
        require(frozen == pin(), "design changed")
        report = dict(schema="hepta.hia.experiment.short-dispatch.v1", frozen_sha256=frozen, host=host,
                      flags=dict(m.FLAGS, clang=["clang++",*FLAGS]), build=info, cases=[b.info for b,_,_ in data],
                      rounds=ROUNDS, arms=ARMS, warmups_per_arm_and_case=2, elapsed_ns=times,
                      choice_ns=latency, events=events, extra_pages=44, private_frame=48,
                      event_fields=["round","case","arm","involuntary","voluntary","minor","major"],
                      verified=True, production_qualified=False, formal_proof=False)
        print(json.dumps(report, sort_keys=True, separators=(",",":")))


if __name__ == "__main__":
    main()
