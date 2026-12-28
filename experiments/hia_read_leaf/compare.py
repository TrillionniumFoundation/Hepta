"""Rebuild the locked external experiment and change just the HIA emitter."""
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
PRIOR = HERE.parent / "hia_token_transfer"
BACKEND = HERE.parents[1] / "hepta/hia_read_leaf_machine.py"
sys.path[:0] = [str(HERE), str(PRIOR)]
import agent_plan
import transfer as T
from transfer import V, run, require, measure
from loop import classify

NAMES = ("register", *T.NAMES[1:])


def build(tree, tmp, repo, rustc, previous):
    plans, identity = T.build(tree, tmp, repo, rustc)
    require(identity == previous["identity"]["build"], "prior build changed")
    require(run.json_bytes(plans) == (PRIOR/"results/plans.json").read_bytes(), "wrong source plans")
    # Import the new module beside the exact historical producer.
    (tree/"hepta"/BACKEND.name).write_bytes(BACKEND.read_bytes())
    from hepta import hia_read_leaf_machine as leaf
    from hepta.hia_agent_assembly import assemble_program
    checked = assemble_program(T.attribute.source())
    plan = agent_plan.plan_for(checked, plans["context"], leaf)
    image = leaf.emit_read_leaf_machine(checked, plan=plan, foreign_buffer_exports=(("context_tokens", run.LIMIT),))
    require(image.canonical_object_sha256 == identity["objects"]["context"]
            and image.core_sha256 == identity["variants"]["context"]["core_sha256"]
            and image.machine_plan_sha256 == run.digest(run.json_bytes(plan).rstrip(b"\n")), "different baseline")
    obj = tmp/"candidate.o"
    obj.write_bytes(image.object_bytes)
    require(run.command("nm", "-u", obj.name, cwd=tmp).split() == [b"U", b"abort"], "unknown helper")
    # Both emitters consumed byte-identical source and Core. Rename just the
    # candidate symbol for linking, and bind its final text again.
    alias = ["objcopy", "--redefine-sym", "context_tokens=register_tokens", "candidate.o", "register.o"]
    extract = ["objcopy", "-O", "binary", "--only-section=.text", "register.o", "text.bin"]
    for command in (alias, extract):
        run.command(*command, cwd=tmp)
    require((tmp/"text.bin").read_bytes() == image.text_bytes, "linked symbol alias changed code")
    rename = {"direct": "register", "direct_tokens": "register_tokens"}
    c = re.sub(r"\b(direct|direct_tokens)\b", lambda m: rename[m.group()], (tmp/"runner.c").read_text())
    (tmp/"runner.c").write_text(c)
    (tmp/"canary.c").write_bytes((HERE/"canary.c").read_bytes())
    commands = [identity["commands"][-2],
                ["register.o" if a == "direct.o" else a for a in identity["commands"][-1]],
                ["gcc", "-O2", "-Wall", "-Wextra", "-Werror", "-fno-omit-frame-pointer",
                 "-no-pie", "-Wl,-z,noexecstack", "canary.c", "context.o", "register.o", "-o", "canary"]]
    for command in commands:
        run.command(*command, cwd=tmp)
    count = int(run.command("./canary", cwd=tmp))
    require(count == 1545, "incomplete read-only and callee-saved canaries")
    linked = {}
    for line in run.command("nm", "-S", "runner", cwd=tmp).decode().splitlines():
        bits = line.split()
        if len(bits) == 4 and bits[3] in ("register_tokens", *T.SYMS[1:], "count_tokens"):
            linked[bits[3]] = bits[0]
    require(len(set(linked.values())) == 7, "overlapping counter addresses")
    return plan, {
        "prior_measurements_sha256": run.digest((PRIOR/"results/measurements.json").read_bytes()),
        "profile": image.profile, "commands": [alias, extract, *commands], "linked": linked,
        "core_sha256": image.core_sha256, "implementation_sha256": image.implementation_sha256,
        "plan_sha256": image.machine_plan_sha256, "canonical_sha256": image.canonical_object_sha256,
        "candidate_sha256": image.sha256, "text_sha256": run.digest(image.text_bytes),
        "frame_bytes": image.function_frames[0][1], "text_bytes": len(image.text_bytes),
        "transients": len(plan["transient_registers"]), "ties": len(plan["in_place"]),
        "canary_calls": count, "runner_source_sha256": run.digest(c.encode()),
        "objcopy": run.command("objcopy", "--version").decode().splitlines()[0],
        "binary_sha256": {n: run.digest((tmp/n).read_bytes()) for n in
                          ("canary", "runner", "register.o", "context.o", "mixed_rs.o", "mixed_cpp.o",
                           "rust.o", "cpp.o", "lexer.o")},
        "clean_word_loop": {"context": classify(tmp/"context.o"), "register": classify(obj)}}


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
        for x, y in (("context","register"), ("register","rust"), ("register","cpp"),
                     ("register","mixed_rs"), ("register","mixed_cpp"),
                     ("context","rust"), ("context","cpp"), ("context","mixed_rs"), ("context","mixed_cpp")):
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
    require(lock == {p.name: run.digest(p.read_bytes()) for p in
                     (BACKEND, HERE/"agent_plan.py", HERE/"compare.py", HERE/"canary.c", PRIOR/"loop.py")},
            "backend or measurement code changed")
    prior = json.loads((PRIOR/"results/measurements.json").read_bytes())
    require(prior["identity"]["freeze"] == {n: run.digest((PRIOR/n).read_bytes())
            for n in ("attribute.py", "mixed.cpp", "mixed.rs", "transfer.py")}, "external protocol changed")
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".register-") as temp:
        tmp = Path(temp)
        tree, paths = V.snapshot(tmp)
        plan, identity = build(tree, tmp, args.hepta.resolve(), args.rustc, prior)
        controls = T.verify_batch(tmp, cpu, [(s, T.oracle(s)[0]) for s in T.controls()])
        require(controls == prior["identity"]["control"], "control drift")
        expected = {"freeze": lock, "build": identity, "controls": controls}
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
                    and T.verify_batch(tmp, cpu, cases) == previous["checks"], "changed workload or native output")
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
        if not args.replay:
            out.mkdir()
            (out/"measurements.json").write_text(json.dumps(report, sort_keys=True, indent=2)+"\n")
            (out/"plan.json").write_bytes(run.json_bytes(plan))


if __name__ == "__main__":
    main()
