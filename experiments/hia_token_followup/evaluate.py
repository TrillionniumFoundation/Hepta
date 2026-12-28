"""Measure frozen register and HIA edits on the historical and two fresh populations."""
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
PREV = HERE.parent / "hia_token_optimized"
sys.path[:0] = [str(HERE), str(PREV)]
import candidate
import fresh
import measure
import placement
from measure import run, require

# The source and plan were chosen only on every eighth historical input.
# Keep the two holdout workloads out of that choice.
FROZEN = {"candidate.py": "582ddc2582f3e04803f7deae254f87cf286344f3bcbd4c5784da49d840e4cd6d",
          "placement.py": "b1b4e4f6e6f2bc82ff7b3b52c46a2c60f45dbdd8ffcd7e08e3f76cf3317c9109"}
NAMES = ("prior", "placement", "extended", "combined", "rust", "cpp")
SYMBOLS = ("swar_tokens", "placed_tokens", "extended_tokens", "both_tokens", "rust_count_tokens", "cpp_count_tokens")


def build(tree, tmp, rustc):
    orig, identity, _ = measure.build(tree, tmp, rustc)
    previous = json.loads((PREV / "results/measurements.json").read_bytes())
    require(identity == previous["build"], "the prior counters did not reproduce")
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_native import emit_program_machine
    variants = {}
    plans = {}
    for index, (name, sym) in enumerate(zip(NAMES[:4], SYMBOLS[:4])):
        raw = (PREV / "swar.hepta").read_text() if index < 2 else candidate.source()
        old = "swar_tokens" if index < 2 else "extended_tokens"
        text = candidate.replace(raw, "fn " + old + "(", "fn " + sym + "(")
        program = assemble_program(text)
        plan = placement.tuned(program, measure.plan) if index % 2 else measure.plan(program)
        image = emit_program_machine(program, machine_plan=plan, foreign_buffer_exports=((sym, run.LIMIT),))
        require(image.profile == orig["build"]["hia"]["abi"] and image.exports == (sym,)
                and image.implementation_sha256 == orig["build"]["hia"]["implementation_sha256"],
                "candidate implementation changed")
        if index == 0:
            require(image.object_bytes == (tmp / "swar.o").read_bytes(), "wrong initial object")
        obj = name + ".o"
        (tmp / obj).write_bytes(image.object_bytes)
        require(run.command("nm", "-u", obj, cwd=tmp).split() == [b"U", b"abort"], "unexpected dependency")
        require(run.digest(run.json_bytes(plan).rstrip(b"\n")) == image.machine_plan_sha256, "plan identity")
        variants[name] = {"entry": sym, "source_sha256": run.digest(text.encode()),
                          "core_sha256": program.sha256, "plan_sha256": image.machine_plan_sha256,
                          "text_bytes": len(image.text_bytes), "text_sha256": run.digest(image.text_bytes),
                          "frame_bytes": dict(image.function_frames)[sym],
                          "object_sha256": run.digest(image.object_bytes)}
        plans[name] = plan
    # The timing loop, Williams schedule, guards and ABI of the prior runner
    # are byte-for-byte unchanged. Substitute its first four symbol/name pairs.
    renames = dict(zip(measure.SYMBOLS[:4], SYMBOLS[:4]))
    renames.update(zip(measure.NAMES[:4], NAMES[:4]))
    pattern = r"\b(?:" + "|".join(renames) + r")\b"
    harness = re.sub(pattern, lambda match: renames[match.group()], (PREV / "runner.c").read_text())
    (tmp / "runner.c").write_text(harness)
    commands = [identity["commands"][0], ["gcc", "-no-pie", "-Wl,-z,noexecstack", "-o", "runner",
                "runner.o", *(n+".o" for n in NAMES)]]
    for argv in commands:
        run.command(*argv, cwd=tmp)
    linked = {}
    for line in run.command("nm", "-S", "runner", cwd=tmp).decode().splitlines():
        row = line.split()
        if len(row) == 4 and row[3] in SYMBOLS:
            linked[row[3]] = row[0]
    require(len(set(linked.values())) == 6, "expected six distinct entry points")
    return orig, previous, plans, {
        "previous_measurements_sha256": run.digest((PREV / "results/measurements.json").read_bytes()),
        "versions": identity["versions"], "commands": commands, "variants": variants,
        "sources_sha256": {n: run.digest((HERE / n).read_bytes()) for n in
                           ("evaluate.py", "fresh.py", *FROZEN)},
        "entry_addresses": linked, "harness_sha256": run.digest(harness.encode()),
        "objects": {n: run.digest((tmp / (n+".o")).read_bytes()) for n in NAMES},
        "runner_sha256": run.digest((tmp / "runner").read_bytes())}


def check_cases(tmp, workload, entries, cpu):
    valid, checks, files = [], [], []
    excluded = refused = 0
    for path, raw, core in entries:
        info = {"workload": workload, "path": path, "bytes": len(raw), "sha256": run.digest(raw)}
        if core is not None:
            info["admitted_core_sha256"] = core
        if len(raw) > run.LIMIT:
            info["excluded"] = "over_extent"
            excluded += 1
        else:
            count, where = run.oracle(raw)
            info["oracle"] = count
            checks.append((raw, count))
            if count == run.INVALID:
                info["invalid_token_start"] = where
                refused += 1
            else:
                valid.append((raw, count))
        files.append(info)
    actual = run.command("./runner", str(cpu), "check", cwd=tmp, data=run.pack(checks))
    lines = actual.splitlines()
    require(len(lines) == len(checks)+len(measure.GUARDS), "incomplete correctness pass")
    for i, (line, expected) in enumerate(zip(lines, [v for _, v in checks]+measure.GUARDS, strict=True)):
        require(list(map(int, line.split())) == [i] + [expected]*6, "differential mismatch")
    stream = run.pack(valid)
    return b"".join(run.json_bytes(f) for f in files), stream, {
        "input_files": len(entries), "input_bytes": sum(len(raw) for _, raw, _ in entries),
        "oversize_files": excluded, "oversize_bytes": sum(v["bytes"] for v in files if "excluded" in v),
        "rejected_files": refused, "rejected_bytes": sum(len(raw) for raw, c in checks if c == run.INVALID),
        "timed_files": len(valid), "timed_bytes": sum(len(raw) for raw, _ in valid),
        "tokens": sum(c for raw, c in valid), "timed_stream_sha256": run.digest(stream),
        "outputs_sha256": run.digest(actual)}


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
        for x, y in (("prior","placement"), ("prior","extended"), ("prior","combined"),
                     ("extended","combined"), ("combined","rust"), ("combined","cpp")):
            per = [median(b[x][clock]/b[y][clock] for b in proc) for proc in processes]
            ratios[x+"_over_"+y] = {"process_ratios": per, "median": median(per),
                                    "first_slower": sum(b[x][clock] > b[y][clock]
                                                        for proc in processes for b in proc)}
        result[clock] = {"timings": clocks, "ratios": ratios}
    return result


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--rustc", default="rustc")
    p.add_argument("--cpu", type=int)
    p.add_argument("--output", type=Path, required=True)
    p.add_argument("--replay", action="store_true")
    args = p.parse_args()
    out = args.output.resolve()
    require(args.replay or (not out.exists() and out.parent.is_dir()), "need a fresh directory")
    require(all(run.digest((HERE / n).read_bytes()) == h for n,h in FROZEN.items()), "unfrozen candidate")
    require(not any(name.startswith("HEPTA_") for name in os.environ), "unset HEPTA selectors")
    allowed = sorted(os.sched_getaffinity(0))
    cpu = max(allowed) if args.cpu is None else args.cpu
    require(cpu in allowed, "unavailable CPU")
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".followup-") as temp:
        tmp = Path(temp)
        tree, paths = run.snapshot(tmp)
        baseline, prev, plans, built = build(tree, tmp, args.rustc)
        _, stream, size = measure.prepare(tree, paths, tmp, cpu, baseline)
        require(size == prev["population"], "historical six-way judgments changed")
        tests = {"historical": (stream, size)}
        manifest = b""
        for name, corpus in fresh.workloads(tree, run):
            rows, data, population = check_cases(tmp, name, corpus, cpu)
            manifest += rows
            tests[name] = (data, population)
            print(name, population, file=sys.stderr, flush=True)
        if args.replay:
            report = json.loads((out / "measurements.json").read_bytes())
            require(report["revision"] == run.REV and report["build"] == built
                    and manifest == (out / "fresh.jsonl").read_bytes()
                    and run.json_bytes(plans) == (out / "plans.json").read_bytes()
                    and report["fresh_manifest_sha256"] == run.digest(manifest), "identity mismatch")
        else:
            model = next(s.split(":",1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                         if s.startswith("model name"))
            report = {"revision": run.REV, "cpu": cpu, "allowed_cpus": allowed, "cpu_model": model,
                      "kernel": platform.release(), "python": platform.python_version(), "build": built,
                      "fresh_manifest_sha256": run.digest(manifest), "workloads": {}}
        for workload, (data, population) in tests.items():
            if args.replay:
                old = report["workloads"][workload]
                require(old["population"] == population and
                        old["summary"] == summarize(old["raw"], population, report["cpu"]), "wrong summary")
            else:
                samples = measure.measure(tmp, cpu, data)
                report["workloads"][workload] = {"population": population, "raw": samples,
                                                  "summary": summarize(samples, population, cpu)}
            print(workload, {k: round(v["median"], 3) for k,v in
                  report["workloads"][workload]["summary"]["elapsed_ns"]["ratios"].items()}, flush=True)
        if not args.replay:
            out.mkdir()
            (out / "measurements.json").write_text(json.dumps(report, sort_keys=True, indent=2)+"\n")
            (out / "plans.json").write_bytes(run.json_bytes(plans))
            (out / "fresh.jsonl").write_bytes(manifest)


if __name__ == "__main__":
    main()
