"""Paired versus fused scans, compared with separately measured cold routes on new Git blobs."""
from __future__ import annotations

import argparse
from contextlib import ExitStack
import json
from pathlib import Path
import random
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import source_fusion as candidate
import time_source_stats as data
from source_stats import CPU, ns, prior, ref, git_id, digest, wire, need, observe

SCHEMA = "hepta.hia.source-fusion.session.v1"
QUALIFIED = "938202858515968033ae112972ebcc95b5b5927df23737f1125ce0053bb01183"
SIZES = {"tests": [724, 10499219, 104662], "json": [1998, 44363338, 1455479]}
SEEDS = (721101, 721102)
VOLUME = 4 << 30
JOBS = {"tests_short": ("tests", 1, 16), "tests_long": ("tests", 448, 1),
        "json_short": ("json", 1, 16), "json_long": ("json", 112, 1)}
TOOLS = ("hia", *prior.COMPILERS)
ENTRIES = tuple(c+"_"+style for c in TOOLS for style in candidate.STYLES)
ARMS = [*ENTRIES, *("route_"+s for s in ENTRIES)]


def identity(seed):
    need(seed in SEEDS and type(seed) is int, "predeclared seed")
    need(git_id((HERE/"time_source_stats.py").read_bytes()) == "2ff7696edfb08fcb5782ed64584539cc13d761d6" and
         git_id((HERE/"source_fusion.py").read_bytes()) == "60a2df1dd536988192830fc99cb91176be3c73df", "driver identity")
    return dict(schema=SCHEMA, driver=digest(Path(__file__).read_bytes()), tree=data.TREE, seed=seed,
                qualified=QUALIFIED, jobs={k: list(v) for k, v in JOBS.items()}, sizes=SIZES,
                minimum_bytes=VOLUME, arms=ARMS, clock="CLOCK_MONOTONIC_RAW",
                scope="No profiling. One cold build measured and charged in full to each selected "
                      "alternative. All in-memory invocations use one identical SysV aggregate ABI. "
                      "Offline design, qualification and model costs unknown.")


def manifest(root):
    old = data.manifest(root)
    seen = {oid for rows in old.values() for _, oid, _ in rows}
    tree = data.git(root, ["ls-tree", "-lr", "-z", data.TREE]).split(b"\0")
    rows = {k: [] for k in SIZES}
    for group in rows:
        for line in tree:
            if not line:
                continue
            meta, path = line.split(b"\t", 1)
            if group == "tests":
                if not (path.startswith(b"tests/") and path.endswith(b".py")):
                    continue
            elif not path.endswith(b".json"):
                continue
            mode, kind, oid, size = meta.split()
            oid = oid.decode("ascii")
            if kind != b"blob" or mode not in (b"100644", b"100755") or oid in seen or not int(size):
                continue
            rows[group].append([path.hex(), oid, int(size)])
            seen.add(oid)
        sizes = [n for _, _, n in rows[group]]
        need([len(sizes), sum(sizes), max(sizes)] == SIZES[group] and max(sizes) <= candidate.kit.LIMIT,
             "deduplicated membership "+group)
    return rows


def qualification():
    raw = (HERE/"fusion-qualified.json").read_bytes()
    report = json.loads(raw)
    need(digest(raw) == QUALIFIED and wire(report)+b"\n" == raw and
         all(report[k] == v for k, v in candidate.identity().items()), "qualified set")
    return report


def offer(entry, byte_count, *, final_only, immutable, same_range, both):
    if not all(x is True for x in (final_only, immutable, same_range, both)):
        return False
    return (type(byte_count) is int and VOLUME <= byte_count < 2**64 and
            entry in ENTRIES and entry.endswith("_paired"))


def check_offer():
    flags = dict(final_only=True, immutable=True, same_range=True, both=True)
    for entry in (*ENTRIES, "unknown_paired"):
        for n in (None, True, -1, VOLUME-1, VOLUME, 2**64-1, 2**64):
            yes = offer(entry, n, **flags)
            need(yes == (entry in tuple(c+"_paired" for c in TOOLS) and n in (VOLUME, 2**64-1)),
                 "offer limits")
    for k in flags:
        for bad in (False, None, 1):
            need(not offer("hia_paired", VOLUME, **{**flags, k: bad}), "missing eligibility")


def plans(seed):
    rng = random.Random(seed)
    jobs = list(JOBS)
    rng.shuffle(jobs)
    for job in jobs:
        group, passes, repeats = JOBS[job]
        rows = [seq for _ in range(passes*repeats//len(ARMS)) for seq in prior.schedule(rng, len(ARMS))]
        need(len(rows) == passes*repeats, "complete Williams blocks")
        yield job, group, rows


def scan(fn, catalogue):
    blobs, args, expected = catalogue
    before = CPU()
    t = ns()
    result = [fn(ptr, n) for ptr, n in args]
    elapsed = ns()-t
    stayed = before == CPU() == 1
    need(all((r.wc, r.lint) == (w, l)
             for r, w, l in zip(result, expected["wc"], expected["lint"], strict=True)), "all result pairs")
    return [elapsed, int(not stayed)]


def run(opts, work, stack):
    report = identity(opts.seed)
    report["before"] = prior.host()
    check_offer()
    choices = report["choices"] = {}
    # The caller supplies volume and the paired contract. No held-out file has been read.
    for job, (group, passes, repeats) in JOBS.items():
        for entry in ENTRIES:
            items = choices[job+"/"+entry] = []
            for _ in range(repeats):
                t = ns()
                selected = offer(entry, SIZES[group][1]*passes,
                                 final_only=True, immutable=True, same_range=True, both=True)
                items.append([selected, ns()-t])
    t = ns()
    qualified = qualification()
    ref.load_main(opts.source_root.resolve(strict=True))
    hia, bindings, products = candidate.build(opts, work, stack, expected=qualified["products"])
    report["build_ns"] = ns()-t
    t = ns()
    foreign, libraries, controls = candidate.controls(opts, work)
    need(controls == qualified["controls"], "installed controls")
    report["controls_fixture_ns"] = ns()-t
    t = ns()
    entries = manifest(opts.tree_root)
    datasets = {}
    report["corpora"] = {}
    for group in SIZES:
        datasets[group], report["corpora"][group] = data.corpus(opts.tree_root, entries[group])
    report["inputs_fixture_ns"] = ns()-t
    fns = {c+"_"+style: fn for (c, style), fn in foreign.items()}
    for style in candidate.STYLES:
        fns["hia_"+style] = hia[style]
    report["panels"] = []
    for job, group, order in plans(opts.seed):
        values = []
        for row, seq in enumerate(order):
            if row % JOBS[job][1] == 0:
                for entry in ENTRIES:
                    selected, _ = choices[job+"/"+entry][row//JOBS[job][1]]
                    fns["route_"+entry] = hia["fused"] if selected else fns[entry]
            values.append([scan(fns[ARMS[i]], datasets[group]) for i in seq])
        report["panels"].append(dict(job=job, order=order, values=values))
    t = ns()
    for fd, address, code, library in bindings:
        observe(fd, address, code)
    report["postcheck_ns"] = ns()-t
    for group in SIZES:
        data.verify(datasets[group], entries[group])
    report["after"] = prior.host()
    return report


def score(report):
    check_offer()
    need(all(report[k] == v for k, v in identity(report["seed"]).items()), "session identity")
    for phase in ("before", "after"):
        host = report[phase]
        need(host["affinity"] == [1] and host["processor"] == 1 and data.TARGET.lower() in host["model"].lower(),
             "target and affinity")
    for k in ("inputs_fixture_ns", "controls_fixture_ns", "experiment_ns", "build_ns", "postcheck_ns"):
        data.duration(report[k])
    setup = report["build_ns"]+report["postcheck_ns"]
    need(len(report["choices"]) == len(JOBS)*len(ENTRIES), "entry coverage")
    moves = scans = calls = 0
    ledgers, ratios = {}, {}
    for panel, (job, group, order) in zip(report["panels"], plans(report["seed"]), strict=True):
        need(panel["job"] == job and panel["order"] == order, "orders")
        total = {a: 0 for a in ARMS}
        for seq, row in zip(order, panel["values"], strict=True):
            for i, (elapsed, moved) in zip(seq, row, strict=True):
                need(type(moved) is int and moved in (0, 1), "CPU monitor")
                total[ARMS[i]] += data.duration(elapsed)
                moves += moved
                scans += 1
                calls += SIZES[group][0]
        ratios[job] = {entry: total["hia_fused"]/total[entry] for entry in ENTRIES}
        for c in TOOLS:
            for style in candidate.STYLES:
                entry = c+"_"+style
                key = job+"/"+entry
                decisions = report["choices"][key]
                # Independent reconstruction on this closed set of immutable two-result contexts.
                expected = style == "paired" and SIZES[group][1]*JOBS[job][1] >= VOLUME
                need(len(decisions) == JOBS[job][2] and all(x is expected for x, _ in decisions), "choices")
                guard = sum(data.duration(t) for _, t in decisions)
                charge = guard+(setup if expected else 0)
                incumbent, route = total[entry], total["route_"+entry]
                net = incumbent-route-charge
                ledgers[key] = dict(selected=expected, incumbent_ns=incumbent, route_ns=route,
                    guard_ns=guard, charge_ns=charge, net_ns=net, net_same_retention_ns=net if expected else -guard,
                    vs_fused_ns=total[c+"_fused"]-route-charge,
                    forced_net_ns=incumbent-total["hia_fused"]-setup*len(decisions))
    need(scans == 9472, "all 16 arms")
    long = [k for k in JOBS if k.endswith("_long")]
    own = [ledgers[job+"/hia_paired"] for job in long]
    others = [ledgers[job+"/"+c+"_paired"] for c in prior.COMPILERS for job in long]
    return dict(seed=report["seed"], cpu_changes=moves, scans=scans, file_calls=calls,
                experiment_ns=report["experiment_ns"], build_ns=report["build_ns"],
                postcheck_ns=report["postcheck_ns"], ledgers=ledgers, installed_ratios=ratios,
                same_hia_pass=moves == 0 and all(r["net_ns"] > 0 for r in own),
                auto_pass=moves == 0 and all(r["net_ns"] > 0 for r in others),
                matched_pass=moves == 0 and all(r["vs_fused_ns"] > 0 for r in others))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    action = cli.add_mutually_exclusive_group(required=True)
    action.add_argument("--source-root", type=Path)
    action.add_argument("--replay", type=Path)
    cli.add_argument("--tree-root", type=Path, required=True)
    cli.add_argument("--seed", type=int)
    candidate.kit.configure(cli)
    opts = cli.parse_args()
    if opts.replay:
        qualification()
        raw = opts.replay.read_bytes()
        report = json.loads(raw)
        need(raw == wire(report)+b"\n", "canonical evidence")
        entries = manifest(opts.tree_root)
        for group in SIZES:
            _, expected = data.corpus(opts.tree_root, entries[group])
            need(expected == report["corpora"][group], "independent corpus oracle "+group)
        result = score(report)
        need(wire(report["score"]) == wire(result), "recomputed score")
        sys.stdout.buffer.write(wire(result)+b"\n")
        return
    need(opts.compiler is not None and opts.seed in SEEDS, "fixed compiler and seed")
    t = ns()
    with TemporaryDirectory(prefix="fusion-session-") as directory, ExitStack() as stack:
        report = run(opts, Path(directory), stack)
    report["experiment_ns"] = ns()-t
    report["score"] = score(report)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__ == "__main__":
    main()
