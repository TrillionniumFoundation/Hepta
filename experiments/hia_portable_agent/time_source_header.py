"""Immutable header-index batches with original, Python shortcuts, caching and HIA/foreign probes."""
from __future__ import annotations

import argparse
from collections import Counter
from contextlib import ExitStack
import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import source_header as probe
import time_source_stats as data
from source_stats import CPU, ns, prior, git_id, digest, wire, need, observe

SCHEMA = "hepta.hia.header-probe.session.v1"
QUALIFIED = "15cd8ea3f59a2672423139a0143ddb140c9703d3ac1734f4ad866e9f79fa7fe2"
SEEDS = (721201, 721202)
FILES = 611
SIZE = 67322122
# (requests, requests per cache lifetime, objects replaced after the first request)
JOBS = {"one": (20, 1, 0), "stable": (60, 60, 0), "edits": (60, 60, 40), "refresh": (60, 60, FILES)}
PYTHON = ["original", "find", "fast", "content", "prefix", "identity"]
NATIVE = ["hia"]+[c+"_"+s for c in prior.COMPILERS for s in probe.STYLES]
ARMS = PYTHON+NATIVE+["context"]+[n+"_reuse" for n in NATIVE[1:]]


def identity(seed):
    need(type(seed) is int and seed in SEEDS, "seed")
    need(git_id((HERE/"time_source_stats.py").read_bytes()) == "2ff7696edfb08fcb5782ed64584539cc13d761d6" and
         git_id((HERE/"source_header.py").read_bytes()) == "a45432b34f520c9bf5fffe8b844d365ff67b1c85", "source pins")
    return dict(schema=SCHEMA, tree=data.TREE, seed=seed, qualified=QUALIFIED, arms=ARMS,
                driver=digest(Path(__file__).read_bytes()), jobs={k: list(v) for k, v in JOBS.items()},
                clock="CLOCK_MONOTONIC_RAW", scope="Header discovery only. Edited inputs are synthetic "
                "byte snapshots, never admitted or run. Application and original frontend already loaded. "
                "Offline authoring, qualification and model expenses unknown.")


def qualification():
    raw = (HERE/"header-qualified.json").read_bytes()
    receipt = json.loads(raw)
    need(digest(raw) == QUALIFIED and wire(receipt)+b"\n" == raw and
         all(receipt[k] == v for k, v in probe.identity().items()), "certified probe")
    return receipt


def choose(job):
    """One decision per session on caller-declared object reuse, without reading file contents."""
    n, lifetime, changed = JOBS[job]
    return "hia_reuse" if lifetime > 1 and changed < FILES else "hia"


def loader(root):
    entries = data.manifest(root)["hepta"]
    (blobs, _, _), _ = data.corpus(root, entries)
    need(len(blobs) == FILES and sum(map(len, blobs)) == SIZE, "corpus")
    return tuple(blobs), digest(wire(entries))


def edited(raw, version, i):
    # Rebuild from the source snapshot, so growth is bounded independently of history.
    suffix = b"\n# snapshot "+str(version).encode()+b" file "+str(i).encode()+b"\n"
    kind = (version+i) % 8
    if kind == 0:
        return b"# edited\n"+raw+suffix
    if kind == 1:
        return b"hia-asm.v3 future\n"+raw+suffix
    if kind == 2:
        return b"hia-asm.v2 "+b"x"*72+b"\n"+raw+suffix
    if kind == 3:
        return b"hia-asm.v1 \xff\n"+raw+suffix
    return raw+suffix


def plans(seed):
    rng = random.Random(seed)
    jobs = list(JOBS)
    rng.shuffle(jobs)
    for job in jobs:
        n, lifetime, changed = JOBS[job]
        rows = [seq for _ in range(n//20) for seq in prior.schedule(rng, 20)]
        need(len(rows) == n, "balanced rows")
        edits = random.Random(seed+JOBS[job][2]+9000)
        steps = [sorted(edits.sample(range(FILES), changed)) if j % lifetime else [] for j in range(n)]
        yield job, rows, steps


def snapshots(base, job, steps):
    size, lifetime, changed = JOBS[job]
    previous = None
    for j, indexes in enumerate(steps):
        if not j % lifetime:
            # Fresh bytes prevent a previous content cache from donating cached Python hashes.
            current = tuple(bytes(bytearray(b)) for b in base)
        elif indexes:
            buf = list(previous)
            for i in indexes:
                buf[i] = edited(base[i], j, i)
            current = tuple(buf)
            del buf
        else:
            current = previous
        delta = FILES if not j % lifetime else changed
        need(all(type(b) is bytes for b in current), "exact input domain")
        if previous is not None and j % lifetime:
            need(sum(x is not y for x, y in zip(current, previous, strict=True)) == delta, "object turnover")
        tags = bytes(probe.find_tag(b) for b in current)
        statuses = [probe.prefix_tag(probe.packed(b)) for b in current]
        counts = Counter(statuses)
        fallback = counts[0] if delta == FILES else sum(not statuses[i] for i in indexes)
        row = dict(changed=delta, fallback=fallback, size=sum(map(len, current)), tags=digest(tags),
                   histogram=[counts[i] for i in range(4)], edits=digest(wire(indexes)))
        expected = [probe.TEMPLATES[t] for t in tags]
        yield current, expected, row
        previous = current


class Strategy:
    """All optimized paths return fresh dictionaries. Only integer tags are retained."""

    def __init__(self, key, original, functions):
        self.key = key
        self.original = original
        self.fn = functions.get(key.removesuffix("_reuse"))
        self.prev = None
        self.tags = None
        self.cache = {}

    def fresh(self, items):
        if self.fn is None:
            return [probe.fast_tag(raw) for raw in items]
        return probe.native(self.fn, items)

    def reuse(self, items):
        if self.prev is None or len(items) != len(self.prev):
            self.tags = self.fresh(items)
        elif self.prev is not items:
            changed = [i for i, (a, b) in enumerate(zip(self.prev, items, strict=True)) if a is not b]
            if changed:
                if len(changed) == len(items):
                    self.tags = self.fresh(items)
                else:
                    updates = self.fresh([items[i] for i in changed])
                    for i, tag in zip(changed, updates, strict=True):
                        self.tags[i] = tag
        self.prev = items
        return self.tags

    def memo(self, items, prefix):
        # Retain at most one snapshot. A zero is an instruction to consult the full current input.
        store, tags = {}, []
        for raw in items:
            k = probe.packed(raw) if prefix else raw
            value = self.cache.get(k)
            if value is None:
                value = probe.prefix_tag(k) if prefix else probe.fast_tag(raw)
            store[k] = value
            tags.append(value or probe.find_tag(raw))
        self.cache = store
        return tags

    def scan(self, items):
        key = self.key
        if key == "original" or not 0 < len(items) <= 4096 or any(type(b) is not bytes for b in items):
            return [self.original(raw) for raw in items]
        if key == "find":
            tags = [probe.find_tag(b) for b in items]
        elif key in ("content", "prefix"):
            tags = self.memo(items, key == "prefix")
        elif key == "identity" or key.endswith("_reuse"):
            tags = self.reuse(items)
        else:
            tags = self.fresh(items)
        return [probe.TEMPLATES[t].copy() for t in tags]


def check_cache(original, functions):
    # Special cases exercise changes after byte 64, a mutable caller result and typed fallback.
    common = b"hia-asm.v1 "+b" "*80
    initial = (common+b"A", b"hia-asm.v2 data\n", b"x", b"# hi\nhia-asm.v1 Q")
    changed = (common+b"\xff", initial[1], b"hia-asm.v1 V", b"# hi\nhia-asm.v2 Z")
    for k in ARMS:
        actor = Strategy('hia_reuse' if k == 'context' else k, original, functions)
        for items in (initial, initial, changed, changed, initial, ("hia-asm.v2 x",), (None,), ()):
            answers = actor.scan(items)
            need(answers == list(map(original, items)) and len(set(map(id, answers))) == len(items),
                 "state and result ownership "+k)
            if answers:
                answers[0].clear()


def observe_session(report, job, order, steps, base, original, functions):
    n, lifetime, changed = JOBS[job]
    times, metadata, guards = [], [], []
    state = {}
    for j, (seq, (items, expected, meta)) in enumerate(zip(order, snapshots(base, job, steps), strict=True)):
        first, last = not j % lifetime, (j+1) % lifetime == 0
        if first:
            t = ns()
            selected = choose(job)
            guards.append([selected, ns()-t])
        metadata.append(meta)
        row = []
        for i in seq:
            key = ARMS[i]
            cpu = CPU()
            t = ns()
            if first:
                state[key] = Strategy(selected if key == "context" else key, original, functions)
            out = state[key].scan(items)
            if last:
                del state[key]
            elapsed = ns()-t
            moved = int(CPU() != 1 or cpu != 1)
            need(out == expected, "every header "+job+" "+key)
            if out:
                out[0].clear()
            del out
            row.append([elapsed, moved])
        times.append(row)
    need(not state, "closed actor sessions")
    report["panels"].append(dict(job=job, rows=metadata, values=times, order=order, decisions=guards))


def run(opts, work, stack):
    report = identity(opts.seed)
    report["before"] = prior.host()
    original = probe.load_main(opts.source_root.resolve(strict=True))
    t = ns()
    receipt = qualification()
    hia, binding, product = probe.build(opts, work, stack, expected=receipt["product"])
    report["build_ns"] = ns()-t
    t = ns()
    foreign, libraries, controls = probe.controls(opts, work)
    need(controls == receipt["controls"], "installed compilers")
    functions = {"hia": hia, **{c+"_"+style: fn for (c, style), fn in foreign.items()}}
    check_cache(original, functions)
    report["controls_fixture_ns"] = ns()-t
    t = ns()
    base, report["manifest"] = loader(opts.tree_root)
    report["tree_fixture_ns"] = ns()-t
    report["panels"] = []
    for job, order, steps in plans(opts.seed):
        observe_session(report, job, order, steps, base, original, functions)
    t = ns()
    observe(*binding[:3])
    report["postcheck_ns"] = ns()-t
    report["after"] = prior.host()
    return report


def score(report, base=None):
    need(all(report[k] == v for k, v in identity(report["seed"]).items()), "frozen session")
    for phase in ("before", "after"):
        host = report[phase]
        need(host["affinity"] == [1] and host["processor"] == 1 and data.TARGET.lower() in host["model"].lower(),
             "target and affinity")
    for k in ("tree_fixture_ns", "controls_fixture_ns", "experiment_ns", "build_ns", "postcheck_ns"):
        data.duration(report[k])
    setup = report["build_ns"]+report["postcheck_ns"]
    changes = batches = 0
    jobs = {}
    for panel, (job, order, steps) in zip(report["panels"], plans(report["seed"]), strict=True):
        n, lifetime, edits = JOBS[job]
        need(panel["job"] == job and panel["order"] == order and len(panel["rows"]) == n, "schedule")
        expected_key = "hia_reuse" if job in ("edits", "stable") else "hia"
        decisions = panel["decisions"]
        need(len(decisions) == n//lifetime and all(k == expected_key for k, _ in decisions), "strategy")
        guard = sum(data.duration(t) for _, t in decisions)
        if base is not None:
            for (_, _, meta), other in zip(snapshots(base, job, steps), panel["rows"], strict=True):
                need(meta == other, "reconstructed metadata")
        elapsed = dict.fromkeys(ARMS, 0)
        for seq, row in zip(order, panel["values"], strict=True):
            for i, (duration, moved) in zip(seq, row, strict=True):
                need(type(moved) is int and moved in (0, 1), "CPU monitor")
                elapsed[ARMS[i]] += data.duration(duration)
                batches += 1
                changes += moved
        warm = elapsed["context"]+guard
        cold = warm+setup*len(decisions)
        matching = [k+("_reuse" if expected_key.endswith("_reuse") else "") for k in NATIVE[1:]]
        vs_warm = {k: t-warm for k, t in elapsed.items() if k != "context"}
        vs_cold = {k: t-cold for k, t in elapsed.items() if k != "context"}
        rows = panel["rows"]
        need(sum(r["changed"] for r in rows) == len(decisions)*(FILES+(lifetime-1)*edits), "object changes")
        jobs[job] = dict(selected=expected_key, elapsed_ns=elapsed, decision_ns=guard, warm_ns=warm,
                         cold_ns=cold, warm_net_ns=vs_warm, cold_net_ns=vs_cold, matching=matching,
                         requests=n, source_bytes=sum(r["size"] for r in rows),
                         native_rows=sum(r["changed"] for r in rows),
                         fallback_rows=sum(r["fallback"] for r in rows),
                         native_batches=n if edits else len(decisions), original_ratio=warm/elapsed["original"])
    need(batches == 4000, "complete timing")
    long = [jobs[j] for j in ("edits", "refresh", "stable")]
    all_cold = all(job["cold_net_ns"]["original"] > 0 for job in long)
    all_py = all(job["warm_net_ns"][name] > 0 for job in long for name in PYTHON[1:])
    all_matched = all(job["warm_net_ns"][name] > 0 for job in long for name in job["matching"])
    shared = {name: sum(job["warm_net_ns"][name] for job in long)-setup
              for name in ARMS if name != "context"}
    return dict(seed=report["seed"], cpu_changes=changes, batches=batches, file_results=batches*FILES,
                setup_ns=setup, experiment_ns=report["experiment_ns"], jobs=jobs, shared_long_net_ns=shared,
                cold_original_pass=changes == 0 and all_cold, warm_python_pass=changes == 0 and all_py,
                warm_matched_pass=changes == 0 and all_matched)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--source-root", type=Path)
    action.add_argument("--replay", type=Path)
    cli.add_argument("--tree-root", type=Path, required=True)
    cli.add_argument("--seed", type=int)
    probe.kit.configure(cli)
    opts = cli.parse_args()
    if opts.replay:
        qualification()
        raw = opts.replay.read_bytes()
        report = json.loads(raw)
        need(raw == wire(report)+b"\n", "canonical evidence")
        base, manifest = loader(opts.tree_root)
        need(manifest == report["manifest"], "tree metadata")
        result = score(report, base)
        need(wire(report["score"]) == wire(result), "recomputed score")
        sys.stdout.buffer.write(wire(result)+b"\n")
        return
    need(opts.compiler is not None and opts.seed in SEEDS, "pinned compiler and seed")
    t = ns()
    with TemporaryDirectory(prefix="header-session-") as directory, ExitStack() as stack:
        report = run(opts, Path(directory), stack)
    report["experiment_ns"] = ns()-t
    report["score"] = score(report)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
