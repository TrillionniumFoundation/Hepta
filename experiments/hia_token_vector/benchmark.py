"""Compare mixed-token HIA to the exact historical native baselines and inputs."""
import argparse
import itertools
import json
import os
from pathlib import Path
import platform
import re
from statistics import median
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
OLD = HERE.parent / "hia_token_followup"
sys.path[:0] = [str(HERE), str(OLD)]
import vector
import evaluate as old
from evaluate import run, require, measure

NAMES = ("prior", "combined", "compact", "direct", "rust", "cpp")
SYMBOLS = ("swar_tokens", "both_tokens", "compact_tokens", "direct_tokens",
           "rust_count_tokens", "cpp_count_tokens")


def snapshot(tmp, core_only=False):
    """Stream the fixed checkout, reading just the producer and two real populations."""
    tree = tmp / "tree"
    paths = []
    with subprocess.Popen(["git", "archive", "--format=tar", run.REV],
                          cwd=HERE.parents[1], stdout=subprocess.PIPE) as git:
        with tarfile.open(fileobj=git.stdout, mode="r|") as tar:
            for entry in tar:
                if not entry.isfile():
                    continue
                if entry.name.endswith(".hepta"):
                    paths.append(entry.name)
                if entry.name == "pyproject.toml" or entry.name.startswith("hepta/") or (
                        entry.name.endswith(".json")) or (
                        not core_only and entry.name.endswith(".hepta")):
                    tar.extract(entry, tree, filter="data")
        git.stdout.read()
        require(git.wait() == 0, "archive failed")
    require(len(paths) == 411, "wrong source population")
    if not core_only:
        require(sum((tree / p).stat().st_size for p in paths) == 50109325, "wrong corpus bytes")
    return tree, sorted(paths)


def build(tree, tmp, rustc, followup):
    original, _, _, previous = old.build(tree, tmp, rustc)
    require(previous == followup["build"] and run.REV == followup["revision"],
            "frozen follow-up build was not reproduced")
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_native import emit_program_machine
    variants = {name: previous["variants"][name] for name in NAMES[:2]}
    plans = {}
    for name, sym in zip(NAMES[2:4], SYMBOLS[2:4], strict=True):
        src = vector.source(direct=name == "direct")
        program = assemble_program(src)
        plan = old.placement.tuned(program, measure.plan)
        image = emit_program_machine(program, machine_plan=plan, foreign_buffer_exports=((sym, run.LIMIT),))
        require(image.profile == original["build"]["hia"]["abi"] and image.exports == (sym,)
                and image.implementation_sha256 == original["build"]["hia"]["implementation_sha256"]
                and image.foreign_buffer_exports == ((sym, run.LIMIT),), "unexpected producer or ABI")
        obj = name + ".o"
        (tmp / obj).write_bytes(image.object_bytes)
        require(run.command("nm", "-u", obj, cwd=tmp).split() == [b"U", b"abort"], "external dependency")
        require(run.digest(run.json_bytes(plan).rstrip(b"\n")) == image.machine_plan_sha256, "plan identity")
        variants[name] = {"entry": sym, "source_sha256": run.digest(src.encode()),
                          "core_sha256": program.sha256, "plan_sha256": image.machine_plan_sha256,
                          "text_bytes": len(image.text_bytes), "text_sha256": run.digest(image.text_bytes),
                          "frame_bytes": dict(image.function_frames)[sym],
                          "object_sha256": run.digest(image.object_bytes)}
        plans[name] = plan

    # Same C program, identical timing, ABI, negative checks and order.
    renames = dict(zip(measure.SYMBOLS[:4], SYMBOLS[:4]))
    renames.update(zip(measure.NAMES[:4], NAMES[:4]))
    pattern = r"\b(?:" + "|".join(renames) + r")\b"
    harness = re.sub(pattern, lambda m: renames[m.group()], (old.PREV / "runner.c").read_text())
    (tmp / "runner.c").write_text(harness)
    commands = [previous["commands"][0], ["gcc", "-no-pie", "-Wl,-z,noexecstack", "-o", "runner",
                "runner.o", *(n+".o" for n in NAMES)]]
    for argv in commands:
        run.command(*argv, cwd=tmp)
    linked = {}
    for line in run.command("nm", "-S", "runner", cwd=tmp).decode().splitlines():
        row = line.split()
        if len(row) == 4 and row[3] in SYMBOLS:
            linked[row[3]] = row[0]
    require(len(set(linked.values())) == 6 and set(linked) == set(SYMBOLS), "need six distinct entries")
    return original, plans, {
        "previous_measurements_sha256": run.digest((OLD / "results/measurements.json").read_bytes()),
        "versions": previous["versions"], "commands": commands, "variants": variants,
        "sources_sha256": {n: run.digest((HERE / n).read_bytes())
                           for n in ("benchmark.py", "vector.py", "compact.hepta")},
        "entry_addresses": linked, "harness_sha256": run.digest(harness.encode()),
        "objects": {n: run.digest((tmp / (n+".o")).read_bytes()) for n in NAMES},
        "runner_sha256": run.digest((tmp / "runner").read_bytes())}


def controls():
    # Every byte after a name or separator in all lanes, plus boundaries
    # with previously open or closed identifiers and quoted input.
    for head, lane, byte in itertools.product((b"abcdefgh", b"abcdef()"),
                                               range(8), range(256)):
        prefix = b"x" if head[-1:] == b"h" else b" "
        yield head + prefix*lane + bytes([byte]) + b"42.xA(abc) 9:z"
    for pad, span, tail, delimiter in itertools.product(range(8), range(17), range(10),
                                                       (b'"', b'\\"', b'\\n"', b"\x7f", b"\xff")):
        yield b" "*pad + b'"' + b"s"*span + delimiter + b"z"*tail
    for pad, runlen, tail in itertools.product(range(8), range(17), (b"0.1", b".", b"19Z", b"_", b"\t", b"]")):
        yield b" "*pad + b"v"*runlen + tail + b"(){}:=>-X2.3"


def extra_checks(tmp, cpu):
    cases = [(raw, run.oracle(raw)[0]) for raw in controls()]
    encoded = run.pack(cases)
    actual = run.command("./runner", str(cpu), "check", cwd=tmp, data=encoded)
    expected = [v for _, v in cases] + measure.GUARDS
    for i, (line, want) in enumerate(zip(actual.splitlines(), expected, strict=True)):
        require(list(map(int, line.split())) == [i]+[want]*6, f"vector control {i} mismatch")
    return {"cases": len(cases), "invalid": sum(v == run.INVALID for _, v in cases),
            "guards": measure.GUARDS, "inputs_sha256": run.digest(encoded), "outputs_sha256": run.digest(actual)}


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
        for x, y in (("prior","combined"), ("combined","rust"), ("combined","cpp"),
                     ("combined","compact"), ("combined","direct"), ("compact","direct"),
                     ("compact","rust"), ("compact","cpp"), ("direct","rust"), ("direct","cpp")):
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
    require(not any(name.startswith("HEPTA_") for name in os.environ), "unset HEPTA selectors")
    allowed = sorted(os.sched_getaffinity(0))
    cpu = max(allowed) if args.cpu is None else args.cpu
    require(cpu in allowed, "unavailable CPU")
    previous = json.loads((OLD / "results/measurements.json").read_bytes())
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".vector-") as temp:
        tmp = Path(temp)
        tree, paths = snapshot(tmp)
        original, plans, built = build(tree, tmp, args.rustc, previous)
        extra = extra_checks(tmp, cpu)
        print("Extra controls", extra, file=sys.stderr, flush=True)
        _, stream, size = measure.prepare(tree, paths, tmp, cpu, original)
        tests = {"historical": (stream, size)}
        manifest = b""
        for name, corpus in old.fresh.workloads(tree, run):
            rows, data, population = old.check_cases(tmp, name, corpus, cpu)
            manifest += rows
            tests[name] = (data, population)
        require(manifest == (OLD / "results/fresh.jsonl").read_bytes()
                and run.digest(manifest) == previous["fresh_manifest_sha256"], "fresh corpus mismatch")
        require(set(tests) == set(previous["workloads"]), "changed populations")
        for workload, (_, population) in tests.items():
            require(population == previous["workloads"][workload]["population"], "workload mismatch")
            print(workload, population, file=sys.stderr, flush=True)
        if args.replay:
            report = json.loads((out / "measurements.json").read_bytes())
            require(report["revision"] == run.REV and report["build"] == built
                    and report["extra"] == extra and set(report["workloads"]) == set(tests)
                    and run.json_bytes(plans) == (out / "plans.json").read_bytes()
                    and report["fresh_manifest_sha256"] == run.digest(manifest), "replay mismatch")
        else:
            model = next(s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                         if s.startswith("model name"))
            report = {"revision": run.REV, "cpu": cpu, "allowed_cpus": allowed, "cpu_model": model,
                      "kernel": platform.release(), "python": platform.python_version(), "build": built,
                      "fresh_manifest_sha256": run.digest(manifest), "extra": extra, "workloads": {}}
        for workload, (data, population) in tests.items():
            if args.replay:
                row = report["workloads"][workload]
                require(row["population"] == population and
                        row["summary"] == summarize(row["raw"], population, report["cpu"]), "wrong summary")
            else:
                samples = measure.measure(tmp, cpu, data)
                report["workloads"][workload] = {"population": population, "raw": samples,
                                                "summary": summarize(samples, population, cpu)}
            print(workload, {k: round(v["median"], 3) for k, v in
                  report["workloads"][workload]["summary"]["elapsed_ns"]["ratios"].items()}, flush=True)
        if not args.replay:
            out.mkdir()
            (out / "measurements.json").write_text(json.dumps(report, sort_keys=True, indent=2)+"\n")
            (out / "plans.json").write_bytes(run.json_bytes(plans))


if __name__ == "__main__":
    main()
