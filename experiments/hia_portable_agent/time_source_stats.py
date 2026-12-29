"""Fixed cold selection and paired scans of immutable Hepta tree objects. No installation."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import ctypes as C
import json
import os
from pathlib import Path
import random
from struct import pack
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import source_stats as kit
from source_stats import CPU, ns, prior, ref, git_id, digest, wire, need, ordered

SCHEMA = "hepta.hia.source-scans.session.v1"
TREE = "23b69e6a46105c3ea88e4c7c2d635ca41656e84c"
QUALIFIED = "869912e6b824707cc4e2b8f7c270a28083527267a529e52bdbec5e13075c5297"
SIZES = {"python": [329, 5100416], "docs": [433, 3231790], "hepta": [611, 67322122]}
SEEDS = (721001, 721002)
ARMS = ["direct", "vector", "forced", "route_direct", "route_vector"]
JOBS = {"short": ("docs", 1, 10), "small": ("docs", 60, 1), "large": ("hepta", 60, 1)}
RESERVE = 5_000_000
TARGET = "AMD Ryzen AI MAX+ 395"
COMPILERS = prior.COMPILERS
KEYS = [(task, c, style) for task in kit.TEXT for c in COMPILERS for style in kit.STYLES]


def duration(t):
    need(type(t) is int and 0 < t < 2**52, "duration")
    return t


def identity(seed):
    need(seed in SEEDS and type(seed) is int, "frozen seeds")
    return dict(schema=SCHEMA, driver=digest(Path(__file__).read_bytes()), tree=TREE, seed=seed,
                qualified=QUALIFIED, jobs={k: list(v) for k, v in JOBS.items()}, sizes=SIZES,
                reserve_ns=RESERVE, arms=ARMS, clock="CLOCK_MONOTONIC_RAW",
                scope="Each cold ledger pays full setup and its own calibration even on retention. "
                      "One-pass jobs bypass them. Inputs resident. No persistent changes or LLM calls. "
                      "Offline authoring, qualification and model cost unknown.")


def git(root, args, data=b""):
    options = dict(GIT_NO_LAZY_FETCH="1", GIT_ALLOW_PROTOCOL="", GIT_OPTIONAL_LOCKS="0",
                   GIT_NO_REPLACE_OBJECTS="1", LC_ALL="C")
    result = subprocess.run(["git", "-C", root, *args], env={**os.environ, **options}, input=data,
                            capture_output=True, timeout=90, check=True)
    return result.stdout


def manifest(root):
    entries = {k: [] for k in SIZES}
    for row in git(root, ["ls-tree", "-lr", "-z", TREE]).split(b"\0"):
        if not row:
            continue
        header, path = row.split(b"\t", 1)
        if path.startswith(b"hepta/") and path.endswith(b".py"):
            key = "python"
        elif path.startswith(b"docs/") and path.endswith(b".md"):
            key = "docs"
        elif path.endswith(b".hepta"):
            key = "hepta"
        else:
            continue
        mode, kind, oid, size = header.split()
        need(mode in (b"100644", b"100755") and kind == b"blob" and int(size) <= kit.LIMIT, "regular blob")
        entries[key].append([path.hex(), oid.decode("ascii"), int(size)])
    for key, rows in entries.items():
        need([len(rows), sum(r[2] for r in rows)] == SIZES[key], "tree content "+key)
    examples = [e for e in entries["hepta"] if bytes.fromhex(e[0]).startswith(b"examples/")]
    need(len(examples) == 420 and sum(r[2] for r in examples) == 47333965, "example subpopulation")
    ids = {k: {oid for _, oid, n in rows if n} for k, rows in entries.items()}
    need(ids["python"].isdisjoint(ids["docs"] | ids["hepta"]), "nonempty training overlap")
    return entries


def corpus(root, entries):
    blobs = []
    for begin in range(0, len(entries), 48):
        rows = entries[begin:begin+48]
        payload = b"".join(oid.encode()+b"\n" for _, oid, _ in rows)
        raw = git(root, ["cat-file", "--batch"], payload)
        pos = 0
        for _, oid, n in rows:
            end = raw.index(b"\n", pos)
            need(raw[pos:end] == f"{oid} blob {n}".encode(), "object header")
            data = raw[end+1:end+1+n]
            pos = end+2+n
            need(len(data) == n and git_id(data) == oid and raw[pos-1] == 10, "object content")
            blobs.append(data)
        need(pos == len(raw), "batch size")
    expected = {task: [kit.oracle(task, data) for data in blobs] for task in kit.TEXT}
    summary = dict(manifest=digest(wire(entries)), maximum=max(map(len, blobs)),
                   outputs={task: dict(digest=digest(wire(values)), high=sum(x >> 32 for x in values),
                           low=sum(x & 0xffffffff for x in values)) for task, values in expected.items()})
    args = [(C.cast(C.c_char_p(data), C.c_void_p).value, len(data)) for data in blobs]
    return (blobs, args, expected), summary


def verify(catalogue, entries):
    blobs, _, _ = catalogue
    need(all(git_id(data) == oid for data, (_, oid, _) in zip(blobs, entries, strict=True)), "immutable")


def qualification():
    raw = (HERE/"source-qualified.json").read_bytes()
    report = json.loads(raw)
    need(digest(raw) == QUALIFIED and wire(report)+b"\n" == raw and
         all(report[k] == v for k, v in kit.identity().items()), "qualification identity")
    return report


def scan(fn, task, catalogue):
    blobs, args, expected = catalogue
    cpu = CPU()
    t = ns()
    out = [fn(ptr, n) for ptr, n in args]
    elapsed = ns()-t
    same = CPU() == cpu == 1
    need(out == expected[task] and len(out) == len(blobs), "all file outputs")
    return [elapsed, int(not same)]


def training_order(seed):
    rng = random.Random(seed)
    items = list(KEYS)
    rng.shuffle(items)
    for task, c, style in items:
        order = [pair for _ in range(16) for pair in prior.schedule(rng, 2)]
        yield task, c, style, order


def evaluation_order(seed):
    rng = random.Random(seed+10000)
    items = [(task, c, job) for task in kit.TEXT for c in COMPILERS for job in JOBS]
    rng.shuffle(items)
    for task, c, job in items:
        corpus_name, passes, repetitions = JOBS[job]
        rows = [row for _ in range(passes*repetitions//10) for row in prior.schedule(rng, len(ARMS))]
        need(len(rows) == passes*repetitions, "complete design")
        yield task, c, job, corpus_name, rows


def volume(job):
    group, passes, _ = JOBS[job]
    return passes*SIZES[group][1]//SIZES["python"][1]


def packet(job, training, setup_ns):
    scale = volume(job)
    extra = setup_ns+training["wall_ns"]
    pairs = []
    for rank, values in zip(training["order"], training["values"], strict=True):
        old, new = [values[rank.index(i)][0]*scale for i in (0, 1)]
        pairs.extend((old, new))
    need(len(pairs) == 64 and scale > 0, "32 valid projected pairs")
    credit = min(max(0, a-b) for a, b in zip(pairs[::2], pairs[1::2], strict=True))
    data = pack("<68Q", 63, 0, extra, RESERVE, *pairs)
    return data, dict(packet=digest(data), credit_ns=credit, extra_ns=extra,
                      reserve_ns=RESERVE, scale=scale, selected=credit > extra+RESERVE)


def key(*parts):
    return "/".join(parts)


def decide(work, gate, job, training, setup):
    t = ns()
    if volume(job) == 0:
        choice = dict(selected=False, scale=0)
    else:
        data, choice = packet(job, training, setup)
        answer = ordered.invoke(gate, data, work)
        need(answer == bytes([int(choice["selected"])]), "fixed gate vs integer oracle")
    choice["wall_ns"] = ns()-t
    return choice


def run(opts, work, stack):
    report = identity(opts.seed)
    report["before"] = prior.host()
    # Ten separate short jobs pay their actual volume guards and need no product.
    choices = report["choices"] = {}
    for task, c, style in KEYS:
        choices[key(task, c, style, "short")] = [
            decide(work, None, "short", None, None) for _ in range(JOBS["short"][2])]
    t = ns()
    qualified = qualification()
    ref.load_main(opts.source_root.resolve(strict=True))
    hia, bindings, gate, products = kit.build(opts, work, stack, expected=qualified["products"])
    build_ns = ns()-t
    t = ns()
    entries = manifest(opts.tree_root)
    training, summary = corpus(opts.tree_root, entries["python"])
    train_inputs_ns = ns()-t
    report["setup"] = dict(build_ns=build_ns, training_inputs_ns=train_inputs_ns)
    report["corpora"] = {"python": summary}
    setup_ns = sum(report["setup"].values())
    t = ns()
    foreign, libraries, controls = kit.controls(opts, work)
    need(controls == qualified["controls"], "frozen installed controls")
    report["control_fixture_ns"] = ns()-t
    # All nontrivial decisions end before retrieval of any held-out blob.
    report["training"] = {}
    for task, c, style, order in training_order(opts.seed):
        t = ns()
        pair = [foreign[task, c, style], hia[task]]
        values = [[scan(pair[i], task, training) for i in seq] for seq in order]
        item = dict(values=values, order=order, wall_ns=ns()-t)
        report["training"][key(task, c, style)] = item
        for job in ("small", "large"):
            choices[key(task, c, style, job)] = [decide(work, gate, job, item, setup_ns)]
    verify(training, entries["python"])
    holdout = {}
    t = ns()
    for group in ("docs", "hepta"):
        holdout[group], report["corpora"][group] = corpus(opts.tree_root, entries[group])
    report["holdout_fixture_ns"] = ns()-t
    report["panels"] = []
    for task, c, job, group, order in evaluation_order(opts.seed):
        fn = {style: foreign[task, c, style] for style in kit.STYLES}
        fn["forced"] = hia[task]
        values = []
        for row, seq in enumerate(order):
            for style in kit.STYLES:
                choice = choices[key(task, c, style, job)][row//JOBS[job][1]]
                fn["route_"+style] = hia[task] if choice["selected"] else fn[style]
            values.append([scan(fn[ARMS[i]], task, holdout[group]) for i in seq])
        report["panels"].append(dict(task=task, compiler=c, job=job, order=order, values=values))
    t = ns()
    for fd, ptr, code, library in bindings:
        kit.observe(fd, ptr, code)
    report["postcheck_ns"] = ns()-t
    for group in holdout:
        verify(holdout[group], entries[group])
    report["after"] = prior.host()
    return report


def score(report):
    seed = report["seed"]
    need(all(report[k] == v for k, v in identity(seed).items()), "frozen protocol")
    for phase in ("before", "after"):
        host = report[phase]
        need(host["affinity"] == [1] and host["processor"] == 1 and TARGET.lower() in host["model"].lower(),
             "CPU identity and affinity")
    need(set(report["setup"]) == {"build_ns", "training_inputs_ns"}, "setup keys")
    setup_ns = sum(duration(x) for x in report["setup"].values())
    build = report["setup"]["build_ns"]
    post = duration(report["postcheck_ns"])
    for k in ("control_fixture_ns", "holdout_fixture_ns", "experiment_ns"):
        duration(report[k])
    changes = training_calls = holdout_calls = 0
    def totals(values, order, width):
        nonlocal changes
        total = [0]*width
        for seq, row in zip(order, values, strict=True):
            for i, (elapsed, moved) in zip(seq, row, strict=True):
                need(type(moved) is int and moved in (0, 1), "CPU sample")
                changes += moved
                total[i] += duration(elapsed)
        return total
    need(len(report["training"]) == len(KEYS) and len(report["choices"]) == len(KEYS)*len(JOBS), "coverage")
    for task, c, style, order in training_order(seed):
        item = report["training"][key(task, c, style)]
        need(item["order"] == order and duration(item["wall_ns"]) >= sum(totals(item["values"], order, 2)),
             "calibration order and charge")
        training_calls += 2*len(order)
        for job, (_, passes, repetitions) in JOBS.items():
            choices = report["choices"][key(task, c, style, job)]
            expect = packet(job, item, setup_ns)[1] if volume(job) else dict(selected=False, scale=0)
            need(len(choices) == repetitions, "job repetitions")
            for dec in choices:
                expect["wall_ns"] = duration(dec["wall_ns"])
                need(wire(dec) == wire(expect), "replayed selection")
    cells = {}
    for panel, (task, c, job, group, order) in zip(report["panels"], evaluation_order(seed), strict=True):
        need([panel[k] for k in ("task", "compiler", "job", "order")] == [task, c, job, order],
             "holdout order")
        held = dict(zip(ARMS, totals(panel["values"], order, len(ARMS)), strict=True))
        holdout_calls += len(order)*len(ARMS)
        forced = held["forced"]+(build+post)*JOBS[job][2]
        for style in kit.STYLES:
            choices = report["choices"][key(task, c, style, job)]
            selected = choices[0]["selected"]
            need(all(row["selected"] == selected for row in choices), "stable decision")
            decision = sum(row["wall_ns"] for row in choices)
            train = report["training"][key(task, c, style)]["wall_ns"]
            charges = decision+(setup_ns+train+post if volume(job) else 0)
            incumbent = held[style]
            routed = held["route_"+style]
            total_ns = routed+charges
            cells[key(job, task, c, style)] = dict(selected=selected, incumbent_ns=incumbent,
                routed_ns=routed, forced_ns=held["forced"], selection_cost_ns=charges,
                decision_ns=decision, net_ns=incumbent-total_ns, forced_net_ns=incumbent-forced,
                vs_vector_ns=held["vector"]-total_ns, vs_forced_ns=forced-total_ns,
                installed_ratio=held["forced"]/incumbent, total_ratio=total_ns/incumbent,
                net_if_retained_same_ns=incumbent-total_ns if selected else -charges)
    summaries = {}
    for job in JOBS:
        for style in kit.STYLES:
            rows = [cells[key(job, task, c, style)] for task in kit.TEXT for c in COMPILERS]
            summaries[key(job, style)] = dict(selected=sum(r["selected"] for r in rows),
                positive=sum(r["net_ns"] > 0 for r in rows),
                net_ns=sum(r["net_ns"] for r in rows),
                worst_ns=min(r["net_ns"] for r in rows),
                vs_vector_ns=sum(r["vs_vector_ns"] for r in rows),
                vs_forced_ns=sum(r["vs_forced_ns"] for r in rows))
    need(training_calls == 768 and holdout_calls == 3900, "complete panels")
    direct = summaries["large/direct"]
    return dict(seed=seed, setup=report["setup"], postcheck_ns=post, experiment_ns=report["experiment_ns"],
                training_scans=training_calls, holdout_scans=holdout_calls, cpu_changes=changes,
                large_direct_pass=changes == 0 and direct["selected"] == direct["positive"] == 6,
                large_vector_pass=changes == 0 and summaries["large/vector"]["positive"] == 6,
                universal_pass=changes == 0 and all(r["net_ns"] > 0 for r in cells.values()),
                cells=cells, summaries=summaries)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--source-root", type=Path)
    action.add_argument("--replay", type=Path)
    cli.add_argument("--tree-root", type=Path, required=True)
    cli.add_argument("--seed", type=int)
    kit.configure(cli)
    opts = cli.parse_args()
    if opts.replay:
        qualification()
        raw = opts.replay.read_bytes()
        report = json.loads(raw)
        need(raw == wire(report)+b"\n", "canonical evidence")
        entries = manifest(opts.tree_root)
        for group in SIZES:
            _, expected = corpus(opts.tree_root, entries[group])
            need(expected == report["corpora"][group], "independent corpus oracle "+group)
        result = score(report)
        need(wire(report["score"]) == wire(result), "recomputed score")
        sys.stdout.buffer.write(wire(result)+b"\n")
        return
    need(opts.compiler is not None and opts.seed in SEEDS, "fixed compiler and seed required")
    t = ns()
    with TemporaryDirectory(prefix="source-session-") as directory, ExitStack() as stack:
        report = run(opts, Path(directory), stack)
    report["experiment_ns"] = ns()-t
    report["score"] = score(report)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
