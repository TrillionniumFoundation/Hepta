"""Compare the registered HIA loop with a two-word profile and two pairs of native controls."""
import argparse
import json
import os
from pathlib import Path
import platform
import re
from statistics import median
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path[:0] = [str(HERE), str(HERE.parent/"hia_read_leaf")]
import compare as prev
from compare import T, V, run, require, measure, agent_plan, PRIOR
import controls as lane
import source
import schedule

NAMES = ("register", "advanced", "mixed_rs", "mixed_cpp", "lane_rs", "lane_cpp")
LOCKED = ("source.py", "guard.py", "packed.py", "wide.py", "bounded.py", "schedule.py",
          "controls.py", "lane.cpp", "lane.rs", "measure_next.py", "../hia_read_leaf/compare.py",
          "../hia_read_leaf/agent_plan.py", "../hia_read_leaf/canary.c", "../hia_read_leaf/results/measurements.json",
          "../../hepta/hia_read_leaf_machine.py", "../hia_token_transfer/results/measurements.json")


def freeze():
    return {p: run.digest((HERE/p).read_bytes()) for p in LOCKED}


def replacement(text, table):
    return re.sub(r"\b(?:"+"|".join(table)+r")\b", lambda m: table[m[0]], text)


def candidate():
    from hepta import hia_read_leaf_machine as leaf
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_native import emit_program_machine
    import bounded
    src = source.advanced()
    program = assemble_program(src)
    initial = T.old.placement.tuned(program, measure.plan)
    plan = schedule.schedule(program, agent_plan.plan_for(program, initial, leaf), leaf)
    exports = (("context_tokens", run.LIMIT),)
    image = bounded.emit(program, plan=plan, foreign_buffer_exports=exports)
    ordinary = emit_program_machine(program, machine_plan=plan["base"], foreign_buffer_exports=exports)
    require(ordinary.sha256 == image.canonical_object_sha256 and ordinary.core_sha256 == image.core_sha256
            and image.machine_plan_sha256 == run.digest(run.json_bytes(plan).rstrip(b"\n")), "wrong baseline")
    return src, image, ordinary, plan


def build(tree, tmp, repo, rustc, prior):
    prior_plan, old = prev.build(tree, tmp, repo, rustc, prior)
    prior_leaf = json.loads((prev.HERE/"results/measurements.json").read_bytes())
    require(old == prior_leaf["identity"]["build"]
            and run.json_bytes(prior_plan) == (prev.HERE/"results/plan.json").read_bytes(), "register build drift")
    src, image, ordinary, plan = candidate()
    (tmp/"advanced.o").write_bytes(image.object_bytes)
    (tmp/"ordinary.o").write_bytes(ordinary.object_bytes)
    require(run.command("nm", "-u", "advanced.o", cwd=tmp).split() == [b"U", b"abort"], "unexpected helper")
    asm = run.command("objdump", "-M", "intel", "-d", "--no-show-raw-insn", "advanced.o", cwd=tmp).decode()
    require(all(k in asm for k in ("movdqu", "pmovmskb", "bsf", "pcmpgtb", "pandn")), "missing op")
    commands = []
    replacements = {"context.o": "advanced.o", "rust.o": "lane_rs.o", "cpp.o": "lane_cpp.o"}
    canary = replacement((tmp/"canary.c").read_text(),
                         {"register_tokens": "context_tokens", "context_tokens": "register_tokens"})
    (tmp/"nextcanary.c").write_text(canary)
    newfiles = {"canary.c":"nextcanary.c", "canary":"nextcanary", **replacements}
    commands.append([newfiles.get(a,a) for a in old["commands"][-1]])
    run.command(*commands[-1], cwd=tmp)
    canaries = int(run.command("./nextcanary", cwd=tmp))
    require(canaries == 1545, "bad guard/callee-saved check")
    sources = lane.sources(T)
    for name, fragment in sources.items():
        rust = name == "lane_rs"
        path = name + (".rs" if rust else ".cpp")
        (tmp/path).write_text(fragment)
        argv = prior["identity"]["build"]["commands"][0 if rust else 1][:-3] + [path,"-o",name+".o"]
        run.command(rustc if rust else "g++", *argv[1:], cwd=tmp)
        commands.append(argv)
    rename = {"rust_count_tokens": "lane_rs_tokens", "cpp_count_tokens": "lane_cpp_tokens",
              "rust":"lane_rs", "cpp":"lane_cpp", "context":"advanced"}
    runner = replacement((tmp/"runner.c").read_text(), rename)
    (tmp/"runner.c").write_text(runner)
    link = [replacements.get(k,k) for k in old["commands"][-2]]
    alt = {"runner":"ordinary", "advanced.o":"ordinary.o"}
    for cmd in (old["commands"][-3], link, [alt.get(k,k) for k in link]):
        run.command(*cmd, cwd=tmp)
        commands.append(cmd)
    linked = {}
    for line in run.command("nm", "-S", "runner", cwd=tmp).decode().splitlines():
        bits = line.split()
        if len(bits) == 4 and bits[3] in ("register_tokens", *T.SYMS[1:4], "count_tokens",
                                        "lane_rs_tokens", "lane_cpp_tokens"):
            linked[bits[3]] = {"address": bits[0], "bytes": int(bits[1], 16)}
    require(len(set(v["address"] for v in linked.values())) == 7, "overlapping entries")
    files = ("runner", "ordinary", "nextcanary", "lexer.o", "ordinary.o", *(n+".o" for n in NAMES))
    return plan, {
        "profile": image.profile, "commands": commands, "linked": linked, "versions": prior["identity"]["build"]["versions"],
        "core_sha256": image.core_sha256, "implementation_sha256": image.implementation_sha256,
        "plan_sha256": image.machine_plan_sha256, "canonical_sha256": image.canonical_object_sha256,
        "candidate_sha256": image.sha256, "text_sha256": run.digest(image.text_bytes),
        "frame_bytes": image.function_frames[0][1], "text_bytes": len(image.text_bytes),
        "transients": len(plan["transient_registers"]), "ties": len(plan["in_place"]),
        "canary_calls": canaries, "runner_source_sha256": run.digest(runner.encode()),
        "sources": {k:run.digest(v.encode()) for k,v in dict(advanced=src, **sources).items()},
        "binary_sha256": {n: run.digest((tmp/n).read_bytes()) for n in files}}


def check(tmp, cpu, cases):
    # Both executables call the official lexer and all native controls. Only the
    # temporary runner for the second pass uses the unmodified direct emitter.
    seen = T.verify_batch(tmp, cpu, cases)
    (tmp/"runner").rename(tmp/"timed")
    (tmp/"ordinary").rename(tmp/"runner")
    try:
        require(T.verify_batch(tmp,cpu,cases) == seen, "canonical emitter disagreement")
    finally:
        (tmp/"runner").rename(tmp/"ordinary")
        (tmp/"timed").rename(tmp/"runner")
    return seen


def summarize(samples, pop, cpu):
    require(len(samples) == 216 and len({s["pid"] for s in samples}) == 6, "missing process")
    processes = []
    for r in range(6):
        proc = samples[36*r:36*r+36]
        require(len({s["pid"] for s in proc}) == 1, "bad process")
        blocks = []
        for b in range(6):
            rows = proc[b*6:b*6+6]
            for j, row in enumerate(rows):
                require((row["rotation"], row["block"], row["position"]) == (r,b,j)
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
        for x,y in (("register","advanced"), ("advanced","mixed_rs"), ("advanced","mixed_cpp"),
                    ("advanced","lane_rs"), ("advanced","lane_cpp"), ("register","mixed_rs"),
                    ("register","mixed_cpp")):
            per = [median(b[x][clock]/b[y][clock] for b in proc) for proc in processes]
            ratios[x+"_over_"+y] = {"process_ratios": per, "median": median(per),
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
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".next-") as temp:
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
                    and (out/"plan.json").read_bytes() == run.json_bytes(plan), "rebuild mismatch")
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
                raw = measure.measure(tmp, cpu, stream)
                report["workloads"][label] = {"population": meta, "raw": raw, "checks": previous["checks"],
                                              "summary": summarize(raw, meta, cpu)}
            print(label, {k: round(v["median"], 4) for k, v in
                  report["workloads"][label]["summary"]["elapsed_ns"]["ratios"].items()}, flush=True)
        require(lock == freeze(), "input changed during measurement")
        if not args.replay:
            out.mkdir()
            (out/"measurements.json").write_text(json.dumps(report, sort_keys=True, indent=2)+"\n")
            (out/"plan.json").write_bytes(run.json_bytes(plan))


if __name__ == "__main__":
    main()
