"""Frozen immutable-request x86-64 HIA rebuild suite. No execution of the requested products."""
from __future__ import annotations
import argparse
from collections import Counter
import ctypes as C
from itertools import permutations
import json
import os
from pathlib import Path
import platform
import random
import resource
from statistics import median
import sys
from tempfile import TemporaryDirectory
import time

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import qualify_repeat as kit
from qualify_repeat import BACKENDS, PRODUCTS, digest, need, wire

SCHEMA = "hepta.hia.agent-repeated-emission.session.v1"
QUALIFY = "42edc9dbcad2cf164b95ec14b72039d6038b2786152edf6974335ea9d8b143f7"
QUALIFIED = "475806a98e247694db7374d0b80996c00007af7b7715a114d3ee1238364ca254"
MANIFESTS = {"small":"dd33e27939c9f01cdc9dc4378dbd9db9e2b61b1f81217eafc6cec20641f3b25b","self":"d29d7d42112b1594d307ea3a4453a59b859f146af4968bd7ae4ba2670ac6a000"}
SEEDS = {"small":722301,"self":722302}
METHODS = ("shipped", "complete", "reuse")
PHASES = ("input", "lookup", "framing", "compilation", "check")
CLOCK = time.CLOCK_MONOTONIC_RAW
CPU = C.CDLL(None).sched_getcpu
CPU.argtypes = []
CPU.restype = C.c_int


def ns():
    return time.clock_gettime_ns(CLOCK)


def spent():
    def usage(kind):
        r = resource.getrusage(kind)
        return round((r.ru_utime+r.ru_stime)*1_000_000_000)
    return usage(resource.RUSAGE_SELF)+usage(resource.RUSAGE_CHILDREN)


def host():
    description = Path("/proc/cpuinfo").read_text()
    name = next(x.split(":",1)[1].strip() for x in description.splitlines() if x.startswith("model name"))
    return dict(model=name, abi=platform.machine(), system=platform.system(), release=platform.release(),
                python=platform.python_version(), processor=CPU(), affinity=sorted(os.sched_getaffinity(0)))


def fixed(suite):
    kit.checked(HERE/"qualify_repeat.py", QUALIFY)
    kit.checked(HERE/"material.py", kit.MATERIAL)
    kit.checked(HERE/"repeat.hia.inc", kit.REPEAT)
    kit.checked(HERE/"repeat-qualified.json", QUALIFIED)
    raw = kit.checked(HERE/("repeat-"+suite+"-inputs.json"), MANIFESTS[suite])
    files = json.loads(raw)
    need(wire(files)+b"\n" == raw, "manifest")
    return files


def identity(suite, roles):
    need(roles in (["full"],["shape"],["full","shape"]), "selected profiles")
    return dict(schema=SCHEMA, seed=SEEDS[suite], profiles=roles, suite=suite, qualification=QUALIFIED,
                driver=digest(Path(__file__).read_bytes()), manifest=MANIFESTS[suite], phases=list(PHASES),
                input="One immutable request. All arms return one verified image after K emissions.",
                output="Prepared x86-64 compiler products only. No fixture outputs are executed.",
                clock="CLOCK_MONOTONIC_RAW", methods=list(METHODS), candidates=PRODUCTS, shipped=BACKENDS)


def schedule(suite, roles, files):
    rng = random.Random(SEEDS[suite])
    if suite == "small":
        groups = []
        for name in sorted(files):
            for spelling in ("v1", "v2", "core"):
                for k in (1, 4):
                    for role in ("full", "shape"):
                        orders = [list(x) for x in permutations(METHODS)]
                        rng.shuffle(orders)
                        groups.append((name, spelling, k, role, orders))
        rng.shuffle(groups)
        for i in range(6):
            rng.shuffle(groups)
            for name, spelling, k, role, orders in groups:
                if role in roles:
                    yield [role,name,spelling,k,i,orders[i]]
    else:
        # Every arm occupies each position once per profile. The opposite rotations
        # in the other profile balance all ordered adjacencies over the two profiles.
        first = list(METHODS)
        rng.shuffle(first)
        for i in range(3):
            seq = first[i:]+first[:i]
            pair = [("full",seq), ("shape",seq[::-1])]
            if i % 2:
                pair.reverse()
            for role, order in pair:
                if role in roles:
                    yield [role,"full","v1",2,i,order]


def fixtures(opts, directory, files):
    result = {}
    if opts.suite == "small":
        kit.build(opts, "reader", directory)
    for name, fixed in files.items():
        source = (opts.profile/"full.hepta" if opts.suite=="self" else
                  opts.root/"examples/hia_bootstrap"/(name+".hepta"))
        original = kit.checked(source,fixed["inputs"]["v1"]["sha256"])
        variants = ({"v1":original} if opts.suite=="self" else kit.spellings(directory/"reader", original))
        need(set(variants) == set(fixed["inputs"]), "spellings")
        for version, data in variants.items():
            item = fixed["inputs"][version]
            need(len(data) == item["bytes"] and digest(data)==item["sha256"], "fixed wire")
            path = directory/(name+"."+version)
            with path.open("xb") as stream:
                stream.write(data)
            result[name, version] = path
    return result


def timed(arm, job, paths, shipped, directory, files, cpu):
    role, name, version, k, _, _ = job
    first = CPU()
    start = ns()
    settings = files[name]
    data = kit.checked(paths[name,version],settings["inputs"][version]["sha256"])
    read = ns()
    if arm=="shipped":
        image, expected = shipped[role], BACKENDS[role]
    else:
        image, expected = directory/role, PRODUCTS[role]
    kit.checked(image, expected)
    reference = settings["outputs"][role]
    lookup = ns()
    if arm == "shipped":
        payload, processes = data, k
    else:
        payload, processes = kit.envelope(data, int(arm=="reuse"), k), 1
    framed = ns()
    product = None
    for _ in range(processes):
        status, current = kit.run(image,payload)
        need(status == 0, "rejected valid workload")
        if product is None:
            product = current
        else:
            need(current == product, "independently emitted image mismatch")
        del current
    compiled = ns()
    stamp = digest(product)
    need(stamp == reference["sha256"] and len(product) == reference["bytes"], "product differs")
    del data, payload, product
    stop = ns()
    return dict(arm=arm, ns=stop-start, output=stamp, moved=int(first!=cpu or CPU()!=cpu),
                phases=[read-start,lookup-read,framed-lookup,compiled-framed,stop-compiled])


def interval(x):
    need(type(x) is int and 0 <= x < 2**60, "bounded clocks")
    return x


def pair(rows, baseline):
    ref = [r[baseline]["ns"] for r in rows]
    policy = [r["reuse"]["ns"] for r in rows]
    ratios = [b/a for a,b in zip(ref,policy,strict=True)]
    return dict(pairs=len(rows), baseline_ns=sum(ref), reuse_ns=sum(policy), net_ns=sum(ref)-sum(policy),
                faster=sum(x<1 for x in ratios), median=median(ratios), ratios=ratios)


def passes(item):
    return item["median"] < .95 and item["net_ns"] > 0 and 3*item["faster"] >= 2*item["pairs"]


def score(raw, files):
    suite, roles = raw["suite"], raw["profiles"]
    need(all(wire(raw[k]) == wire(v) for k,v in identity(suite,roles).items()), "report identity")
    cpu = raw["cpu"]
    for key in ("before","after"):
        info = raw[key]
        need(info["abi"] == "x86_64" and info["system"] == "Linux" and info["processor"]==cpu and
             info["affinity"]==[cpu] and info["model"]==raw["before"]["model"], "same pinned host")
    need(set(raw["preparation"]) == set(roles), "prepared profiles")
    prep = {}
    for role in roles:
        detail = raw["preparation"][role]
        billed = interval(detail["wall_ns"])
        fee = detail["stages"]
        need(set(fee)=={"material","compile","verify_write"} and
             sum(interval(t) for t in fee.values()) <= billed and min(fee.values())>0, "build fees")
        prep[role] = billed
    moves = calls = elapsed = 0
    groups, stages = {}, {}
    for job, block in zip(schedule(suite,roles,files), raw["samples"], strict=True):
        need(job == block["schedule"], "schedule")
        role,name,version,k,_,order=job
        label = "/".join((role,name,version,str(k)))
        rows, totals = groups.setdefault(label,[]), stages.setdefault(label,{})
        by_arm = {}
        for arm, row in zip(order,block["arms"],strict=True):
            parts = dict(zip(PHASES,row["phases"],strict=True))
            need(arm == row["arm"] and type(row["moved"]) is int and row["moved"] in (0,1) and
                 row["output"]==files[name]["outputs"][role]["sha256"] and
                 sum(interval(x) for x in parts.values())==interval(row["ns"]) and
                 parts["compilation"]>0 and parts["lookup"]>0, "observations")
            elapsed += row["ns"]
            moves += row["moved"]
            calls += k
            by_arm[arm] = row
            totals.setdefault(arm,Counter()).update(parts)
        rows.append(by_arm)
    fixed_cost = sum(interval(raw[key]) for key in ("verification_ns","fixtures_ns","cleanup_ns"))
    need(elapsed+sum(prep.values())+fixed_cost <= interval(raw["wall_ns"]), "nonoverlap")
    interval(raw["cpu_ns"])
    cells, ledgers = {}, {}
    for label, rows in groups.items():
        contrasts = {key:pair(rows,key) for key in ("shipped","complete")}
        cells[label] = dict(contrasts=contrasts, stages=stages[label],
                            gain=all(passes(v) for v in contrasts.values()) and not moves)
    for role in roles:
        ledgers[role]={}
        for k in ([1,4] if suite=="small" else [2]):
            subset = [v for label,v in cells.items() if label.startswith(role+"/") and label.endswith("/"+str(k))]
            need(len(subset)==(6 if suite=="small" else 1),"full workload coverage")
            warm = {key:sum(v["contrasts"][key]["net_ns"] for v in subset) for key in ("shipped","complete")}
            source = warm["shipped"]-prep[role]
            ledgers[role][str(k)] = dict(net_ns=warm, preparation_ns=prep[role],
                from_source_ns=source, including_shared_ns=source-fixed_cost,
                all_cells=all(v["gain"] for v in subset))
    k = "4" if suite=="small" else "2"
    return dict(suite=suite, roles=roles, cells=cells, ledgers=ledgers, requested_emissions=calls,
                observations=3*len(raw["samples"]), cpu_changes=moves, action_ns=elapsed,
                common_preparation_ns=fixed_cost, wall_ns=raw["wall_ns"], cpu_ns=raw["cpu_ns"],
                primary=all(x[k]["all_cells"] for x in ledgers.values()),
                cold=not moves and all(x[k]["from_source_ns"]>0 for x in ledgers.values()),
                including_shared=not moves and all(x[k]["including_shared_ns"]>0 for x in ledgers.values()))


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--suite",choices=SEEDS,required=True)
    cli.add_argument("--profile",type=Path)
    cli.add_argument("--standalone",type=Path)
    cli.add_argument("--root",type=Path)
    cli.add_argument("--work",type=Path)
    cli.add_argument("--only",choices=("full","shape"))
    cli.add_argument("--cpu",type=int)
    cli.add_argument("--replay",type=Path)
    opts=cli.parse_args()
    kit.ns = ns  # Build subintervals use the same monotonic raw clock.
    started = ns()
    cpu_start = spent()
    files = fixed(opts.suite)
    if opts.replay:
        data = opts.replay.read_bytes()
        raw = json.loads(data)
        need(raw["suite"]==opts.suite and wire(raw)+b"\n"==data, "canonical matching record")
        result = score(raw,files)
        need(wire(result) == wire(raw["score"]), "recomputed all ledgers")
        sys.stdout.buffer.write(wire(result)+b"\n")
        return
    need(opts.cpu is not None and os.sched_getaffinity(0)=={opts.cpu} and CPU()==opts.cpu, "use taskset")
    need(opts.work and opts.work.is_dir() and opts.profile and opts.standalone and
         (opts.root or opts.suite=="self"), "required inputs")
    roles = [opts.only] if opts.only else ["full","shape"]
    report=identity(opts.suite,roles)
    native=kit.regular(opts)
    for key in roles:
        kit.checked(native[key],BACKENDS[key])
    report.update(before=host(),cpu=opts.cpu,preparation={},samples=[])
    report["verification_ns"]=ns()-started
    with TemporaryDirectory(prefix="repeat-",dir=opts.work) as tmp:
        directory=Path(tmp)
        t=ns()
        paths=fixtures(opts,directory,files)
        report["fixtures_ns"]=ns()-t
        for role in roles:
            t=ns()
            stages=kit.build(opts,role,directory)
            report["preparation"][role]=dict(stages=stages,wall_ns=ns()-t)
            print("built",role,report["preparation"][role],file=sys.stderr,flush=True)
        for i,job in enumerate(schedule(opts.suite,roles,files)):
            arms=[timed(arm,job,paths,native,directory,files,opts.cpu) for arm in job[-1]]
            report["samples"].append(dict(schedule=job,arms=arms))
            print("complete",i+1,job[:5],spent()-cpu_start,file=sys.stderr,flush=True)
        report["after"]=host()
        t=ns()
    report["cleanup_ns"]=ns()-t
    report["wall_ns"]=ns()-started
    report["cpu_ns"]=spent()-cpu_start
    report["score"]=score(report,files)
    sys.stdout.buffer.write(wire(report)+b"\n")


if __name__=="__main__":
    main()
