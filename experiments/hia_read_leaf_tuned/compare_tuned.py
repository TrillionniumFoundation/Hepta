"""Rebuild the two-word comparison unchanged and measure one opt-in loop profile."""
import argparse
from math import comb
import json
import os
from pathlib import Path
import platform
from statistics import median
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0,str(HERE))
from common import OLD, trial, checked, T, V, run, require, measure
from measure_next import PRIOR, lane, check

CHOSEN = ("loop","indexed","ranges","narrow","fall","carry","align")
NAMES = ("tuned", *trial.NAMES[1:])
ROUNDS = 3


def freeze():
    names = ("common.py","compare_tuned.py","tuned.py","layout.json",
             "../hia_read_leaf_next/results/measurements.json","../hia_read_leaf_next/results/plan.json")
    return {name: run.digest((HERE/name).read_bytes()) for name in names}


def selected():
    import tuned
    program,plan = checked()
    profile = tuned.emit(program,plan=plan,foreign_buffer_exports=(("context_tokens",run.LIMIT),),choices=CHOSEN)
    options = json.loads((HERE/"layout.json").read_bytes())["variants"]
    best = min(options,key=lambda x:x["paired_to_first"])
    require(tuple(best["choices"])==CHOSEN and best["object_sha256"]==profile.sha256,"changed selected candidate")
    return profile


def build(tree, tmp, repo, rustc, prior):
    plan,base = trial.build(tree,tmp,repo,rustc,prior)
    earlier = json.loads((OLD/"results/measurements.json").read_bytes())["identity"]
    require(base==earlier["build"] and trial.freeze()==earlier["freeze"],"changed old emitter or native control")
    obj = selected()
    require(obj.core_sha256==base["core_sha256"] and obj.machine_plan_sha256==base["plan_sha256"]
            and obj.canonical_object_sha256==base["canonical_sha256"],"changed source, plan or baseline")
    (tmp/"raw.o").write_bytes(obj.object_bytes)
    require(run.command("nm","-u","raw.o",cwd=tmp).split()==[b"U",b"abort"],"unexpected helper")
    # Rebind only the register slot to the new entry. Keep every other object,
    # the dormant register image and all prior entry addresses unchanged.
    alias = ["objcopy","--redefine-sym","context_tokens=tuned_tokens","raw.o","tuned.o"]
    dispatch = ["objcopy","--redefine-sym","register_tokens=tuned_tokens","runner.o","timed.o"]
    extract = ["objcopy","-O","binary","--only-section=.text","tuned.o","tuned.bin"]
    link = ["timed.o" if k=="runner.o" else k for k in base["commands"][-2]]+["tuned.o"]
    canary = ["objcopy","--redefine-sym","register_tokens=tuned_tokens","canary-baseline.o","canary.o"]
    cc = base["commands"][0]
    flags = cc[:cc.index("-no-pie")]
    test_commands = [[*flags,"-c","canary.c","-o","canary-baseline.o"],canary,
                     ["gcc","-no-pie","-Wl,-z,noexecstack","canary.o","advanced.o","tuned.o","-o","check_tuned"]]
    commands = [alias,dispatch,extract,link,*test_commands]
    for command in commands:
        run.command(*command,cwd=tmp)
    require((tmp/"tuned.bin").read_bytes()==obj.text_bytes,"symbol rename changed code")
    count = int(run.command("./check_tuned",cwd=tmp))
    require(count==1545,"bad ABI or guard page")
    entries = {}
    for line in run.command("nm","-S","runner",cwd=tmp).decode().splitlines():
        fields = line.split()
        if len(fields)==4 and fields[3] in ("tuned_tokens",*base["linked"]):
            entries[fields[3]] = {"address":fields[0],"bytes":int(fields[1],16)}
    require(len({v["address"] for v in entries.values()})==8 and all(entries[k]==v for k,v in base["linked"].items()),
            "prior entry moved or aliased")
    for name,digest in base["binary_sha256"].items():
        if name!="runner":
            require(run.digest((tmp/name).read_bytes())==digest,"changed "+name)
    files = ("runner","raw.o","tuned.o","timed.o","check_tuned")
    return plan, {"commands":commands, "linked":entries, "profile":obj.profile,"choices":list(CHOSEN),
                  "object_sha256":obj.sha256,"text_sha256":run.digest(obj.text_bytes),
                  "implementation_sha256":obj.implementation_sha256,"core_sha256":obj.core_sha256,
                  "plan_sha256":obj.machine_plan_sha256,"text_bytes":len(obj.text_bytes),
                  "frame_bytes":obj.function_frames[0][1],"canary_calls":count,
                  "previous_binary_sha256":base["binary_sha256"],
                  "binary_sha256":{n:run.digest((tmp/n).read_bytes()) for n in files}}


def interval(ratios):
    # Invert the two-sided sign test on independent process summaries.
    values = sorted(ratios)
    n = len(values)
    def coverage(rank):
        return 1-2*sum(comb(n,i) for i in range(rank))/(1<<n)
    rank = max(r for r in range(1,n//2+1) if coverage(r)>=0.95)
    return {"nominal_coverage":coverage(rank),"lower_rank":rank,"upper_rank":n+1-rank,
            "lower":values[rank-1],"upper":values[-rank]}


def collect(tmp,cpu,stream):
    samples=[]
    for trial_index in range(ROUNDS):
        for row in measure.measure(tmp,cpu,stream):
            if row["counter"]=="register":
                row["counter"]="tuned"
            samples.append(dict(row,round=trial_index))
    return samples


def summarize(samples, pop, cpu):
    require(len(samples) == 216*ROUNDS and len({s["pid"] for s in samples}) == 6*ROUNDS, "missing process")
    processes = []
    for i in range(6*ROUNDS):
        r = i%6
        proc = samples[36*i:36*i+36]
        require(len({s["pid"] for s in proc}) == 1, "bad process")
        blocks = []
        for b in range(6):
            rows = proc[b*6:b*6+6]
            for j, row in enumerate(rows):
                require(row["round"] == i//6 and (row["rotation"], row["block"], row["position"]) == (r,b,j)
                        and row["counter"] == NAMES[(measure.SEED[j]+r+b) % 6]
                        and row["cpu"] == cpu and row["tokens"] == pop["tokens"]
                        and row["elapsed_ns"] > 0 and row["thread_ns"] > 0, "bad timing row")
            blocks.append({s["counter"]:s for s in rows})
        processes.append(blocks)
    result = {}
    for clock in ("elapsed_ns", "thread_ns"):
        clocks = {}
        for name in NAMES:
            med = [median(b[name][clock] for b in proc) for proc in processes]
            clocks[name] = {"process_ns": med, "median_ns": median(med),
                            "MB_per_s": 1000*pop["timed_bytes"]/median(med)}
        ratios = {}
        for x,y in (("advanced","tuned"), ("tuned","lane_rs"), ("tuned","lane_cpp"),
                    ("advanced","lane_rs"), ("advanced","lane_cpp"), ("tuned","mixed_rs"), ("tuned","mixed_cpp")):
            per = [median(b[x][clock]/b[y][clock] for b in proc) for proc in processes]
            ratios[x+"_over_"+y] = {"process_ratios":per, "median":median(per),
                                    "sign_interval":interval(per),
                                    "first_slower": sum(b[x][clock] > b[y][clock]
                                                        for proc in processes for b in proc)}
        result[clock] = {"timings": clocks, "ratios": ratios}
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--hepta", type=Path, default=HERE.parents[1])
    p.add_argument("--runtime", type=Path, required=True)
    p.add_argument("--rustc", default="rustc")
    p.add_argument("--cpu", type=int)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--replay", action="store_true")
    args = p.parse_args()
    out = args.output.resolve()
    require(args.replay or (not out.exists() and out.parent.is_dir()), "need a fresh directory")
    require(not any(k.startswith("HEPTA_") for k in os.environ), "unset HEPTA selectors")
    allowed = sorted(os.sched_getaffinity(0))
    cpu = max(allowed) if args.cpu is None else args.cpu
    require(cpu in allowed, "unavailable CPU")
    lock = json.loads((HERE/"freeze.json").read_bytes())
    require(lock == freeze(), "changed backend or protocol")
    prior = json.loads((PRIOR/"results/measurements.json").read_bytes())
    require(prior["identity"]["freeze"] == {n: run.digest((PRIOR/n).read_bytes())
            for n in ("attribute.py", "mixed.cpp", "mixed.rs", "transfer.py")}, "external protocol changed")
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".tuned-") as temp:
        tmp = Path(temp)
        tree, paths = V.snapshot(tmp)
        plan, identity = build(tree, tmp, args.hepta.resolve(), args.rustc, prior)
        controls = check(tmp, cpu, [(s, T.oracle(s)[0]) for s in T.controls()])
        require(controls == prior["identity"]["control"], "control drift")
        extra = check(tmp, cpu, [(s, T.oracle(s)[0]) for s in lane.cases()])
        expected = {"freeze": lock, "build": identity, "controls": controls, "lane_cases": extra}
        print("Lane checks", extra, flush=True)
        print("Checks", controls, flush=True)
        if args.replay:
            report = json.loads((out/"measurements.json").read_bytes())
            require(report["identity"] == expected and set(report["workloads"]) == {"historical", "runtime"}
                    and (OLD/"results/plan.json").read_bytes() == run.json_bytes(plan), "rebuild mismatch")
        else:
            model = next(s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                         if s.startswith("model name"))
            report = {"identity": expected, "cpu": cpu, "allowed_cpus": allowed, "cpu_model": model,
                      "kernel": platform.release(), "python": platform.python_version(), "workloads": {}}
        for label, meta, rows, cases, stream in T.populations(tree, paths, args.runtime.resolve()):
            previous = prior["workloads"][label]
            require(previous["population"] == meta and rows == (PRIOR/"results"/(label+".jsonl")).read_bytes()
                    and check(tmp, cpu, cases) == previous["checks"], "changed workload or native output")
            if args.replay:
                saved = report["workloads"][label]
                require(saved["population"] == meta and saved["checks"] == previous["checks"]
                        and summarize(saved["raw"], meta, report["cpu"]) == saved["summary"], "bad samples")
            else:
                raw = collect(tmp, cpu, stream)
                report["workloads"][label] = {"population": meta, "raw": raw, "checks": previous["checks"],
                                              "summary": summarize(raw, meta, cpu)}
            print(label, {k: round(v["median"], 4) for k, v in
                  report["workloads"][label]["summary"]["elapsed_ns"]["ratios"].items()}, flush=True)
        require(lock == freeze(), "input changed during measurement")
        if not args.replay:
            out.mkdir()
            (out/"measurements.json").write_text(json.dumps(report, sort_keys=True, indent=2)+"\n")



if __name__ == "__main__":
    main()
