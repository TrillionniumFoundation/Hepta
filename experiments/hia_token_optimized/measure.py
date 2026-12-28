"""Rebuild the pinned P1 corpus and run a matched six-counter experiment."""
import argparse
import itertools
import json
import os
from pathlib import Path
import platform
import shutil
from statistics import median
import sys
import tempfile

HERE = Path(__file__).resolve().parent
BASELINE = HERE.parent / "hia_token_corpus"
sys.path[:0] = [str(HERE), str(BASELINE)]
import run
from plan import plan

NAMES = ("baseline", "lanes", "plain", "swar", "rust", "cpp")
SYMBOLS = ("count_tokens", "lanes_tokens", "swar_plain_tokens", "swar_tokens",
           "rust_count_tokens", "cpp_count_tokens")
SEED = (0, 1, 5, 2, 4, 3)
GUARDS = [0, 2 << 32, 1 << 32, 1 << 32, 3 << 32, 3 << 32]
require = run.require


def extra_controls():
    # Every two-byte string. Test all possible bytes in every position of
    # both fast paths, including high bytes that alias ASCII modulo 128.
    for a in range(256):
        for b in range(256):
            yield bytes((a, b))
    for i in range(16):
        for b in range(256):
            byte = bytes([b])
            yield b"a" * (i+1) + byte + b"00_,xyz.30xy:done"
            yield b'"' + b"a" * i + byte + b'123456789abc" z'
            yield b'"' + b"x" * i + b"\\" + byte + b'abcde12345" x'
            yield b"7" * (i+1) + byte + b"0abcde:f123456"
    # Examine all truncation points across name, quote and escape transitions.
    for parts in itertools.product((b"ab.Cd", b"1A", b"u97", b'"x\\n"', b'"\"', b".", b"\t"), repeat=3):
        full = b"".join(parts)
        for length in range(len(full)+1):
            yield full[:length]
    for lead in (b'a', b'"'):
        for pad in range(8):
            yield b" " * pad + lead + b"w" * (run.LIMIT-pad-2) + b"\x80"
    yield b'"' + b"x" * (run.LIMIT-2) + b'"'


def build(tree, tmp, rustc):
    frozen = json.loads((BASELINE / "results/measurements.json").read_bytes())
    require(frozen["revision"] == run.REV, "baseline Git identity changed")
    baseline = run.build(tree, tmp, rustc)
    require(json.loads(run.json_bytes(baseline)) == frozen["build"],
            "rebuild the frozen P1 toolchain before comparing")
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_native import emit_program_machine
    candidates, plans = {}, {}
    for name, symbol in zip(NAMES[1:4], SYMBOLS[1:4]):
        src = (HERE / ("lanes.hepta" if name == "lanes" else "swar.hepta")).read_text()
        if name == "plain":
            require(src.count("swar_tokens") == 1, "only rename the public declaration")
            src = src.replace("swar_tokens", "swar_plain_tokens")
        program = assemble_program(src)
        function, = program.as_dict()["functions"]
        require(function["name"] == symbol and function["effects"] == ["read", "trap"] and
                function["returns"] == ["u32"] and [v["type"] for v in function["params"]] == ["readbuf"],
                "wrong candidate contract")
        controls = None if name == "plain" else plan(program)
        image = emit_program_machine(program, foreign_buffer_exports=((symbol, run.LIMIT),), machine_plan=controls)
        require(image.profile == baseline["hia"]["abi"] and image.exports == (symbol,)
                and image.implementation_sha256 == baseline["hia"]["implementation_sha256"],
                "candidate producer differs")
        (tmp / (name + ".o")).write_bytes(image.object_bytes)
        undefined = run.command("nm", "-u", name + ".o", cwd=tmp).decode().split()
        require(undefined == ["U", "abort"], "external kernel in HIA candidate")
        candidates[name] = {"entry": symbol, "source_sha256": run.digest(src.encode()),
                            "core_sha256": program.sha256, "plan_sha256": image.machine_plan_sha256,
                            "text_bytes": len(image.text_bytes), "text_sha256": run.digest(image.text_bytes),
                            "frame_bytes": dict(image.function_frames)[symbol],
                            "object_sha256": run.digest(image.object_bytes)}
        if controls:
            plans[name] = controls
            require(run.digest(run.json_bytes(controls).rstrip(b"\n")) == image.machine_plan_sha256,
                    "mismatched plan hash")
    shutil.copyfile(HERE / "runner.c", tmp / "runner.c")
    commands = [baseline["commands"][2], ["gcc", "-no-pie", "-Wl,-z,noexecstack", "-o", "runner",
                "runner.o", "hia.o", "lanes.o", "plain.o", "swar.o", "rust.o", "cpp.o"]]
    for argv in commands:
        run.command(*argv, cwd=tmp)
    symbols = {}
    for line in run.command("nm", "-S", "runner", cwd=tmp).decode().splitlines():
        parts = line.split()
        if len(parts) == 4 and parts[3] in SYMBOLS:
            symbols[parts[3]] = parts[0]
    require(len(set(symbols.values())) == 6, "expected six distinct linked entries")
    return frozen, {
        "baseline_objects": {k: baseline["binary_sha256"][k] for k in ("hia.o", "rust.o", "cpp.o")},
        "baseline_measurements_sha256": run.digest((BASELINE / "results/measurements.json").read_bytes()),
        "versions": baseline["versions"], "commands": commands, "candidates": candidates,
        "sources_sha256": {n: run.digest((HERE / n).read_bytes()) for n in
                           ("measure.py", "runner.c", "plan.py", "lanes.hepta", "swar.hepta")},
        "symbols": symbols, "runner_sha256": run.digest((tmp / "runner").read_bytes()),
    }, plans


def prepare(tree, paths, tmp, cpu, frozen):
    rows = [json.loads(line) for line in (BASELINE / "results/files.jsonl").read_bytes().splitlines()]
    require([row["path"] for row in rows] == paths, "corpus paths changed")
    cases, valid = [], []
    for row in rows:
        raw = (tree / row["path"]).read_bytes()
        count, offset = run.oracle(raw)
        require(len(raw) == row["bytes"] and run.digest(raw) == row["sha256"] and
                count == row["oracle"] and offset == row.get("invalid_token_start"), "changed file judgment")
        cases.append((raw, count))
        if count != run.INVALID:
            valid.append((raw, count))
    stream = run.pack(valid)
    old_controls = list(run.controls())
    pop = frozen["population"]
    require(run.digest(run.pack(old_controls)) == pop["controls_sha256"] and
            run.digest(stream) == pop["timed_stream_sha256"], "original workloads changed")
    cases.extend(old_controls)
    cases.extend((raw, run.oracle(raw)[0]) for raw in extra_controls())
    check_stream = run.pack(cases)
    outputs = run.command("./runner", str(cpu), "check", cwd=tmp, data=check_stream)
    lines = outputs.splitlines()
    expected = [count for _, count in cases] + GUARDS
    require(len(lines) == len(expected), "missing checks")
    files = []
    for i, (line, want) in enumerate(zip(lines, expected)):
        index, *values = map(int, line.split())
        require(index == i and values == [want] * 6, f"case mismatch at {i}")
        if i < len(rows):
            files.append(run.json_bytes({"path": paths[i], "sha256": rows[i]["sha256"],
                        "bytes": rows[i]["bytes"], "oracle": want, **dict(zip(NAMES, values))}))
    files = b"".join(files)
    controls = cases[len(rows):]
    return files, stream, {
        **{k: pop[k] for k in ("tracked_files", "tracked_bytes", "timed_files", "timed_bytes",
                                "tokens", "rejected_files", "rejected_bytes", "timed_stream_sha256")},
        "guards": GUARDS, "controls": len(controls), "original_controls": len(old_controls),
        "invalid_controls": sum(expected == run.INVALID for _, expected in controls),
        "outputs_sha256": run.digest(outputs), "check_stream_sha256": run.digest(check_stream),
        "files_sha256": run.digest(files),
    }


def measure(tmp, cpu, stream):
    samples = []
    for rotation in range(6):
        raw = run.command("./runner", str(cpu), str(rotation), cwd=tmp, data=stream)
        require(len(raw.splitlines()) == 36, "incomplete process")
        for line in raw.decode().splitlines():
            pid, core, block, position, name, elapsed, thread, count = line.split()
            samples.append({"rotation": rotation, "pid": int(pid), "cpu": int(core), "block": int(block),
                            "position": int(position), "counter": name, "elapsed_ns": int(elapsed),
                            "thread_ns": int(thread), "tokens": int(count)})
        print("Measured process", rotation+1, "of 6", file=sys.stderr, flush=True)
    return samples


def summarize(report):
    samples = report["raw"]
    require(len(samples) == 216 and len({row["pid"] for row in samples}) == 6, "expected six processes")
    processes = []
    for r in range(6):
        rows = samples[36*r:36*r+36]
        require(len({row["pid"] for row in rows}) == 1, "unexpected PID change")
        blocks = []
        for b in range(6):
            group = rows[6*b:6*b+6]
            for p, row in enumerate(group):
                require((row["rotation"], row["block"], row["position"]) == (r, b, p) and
                        row["counter"] == NAMES[(SEED[p]+b+r) % 6] and row["cpu"] == report["cpu"]
                        and row["tokens"] == report["population"]["tokens"] and
                        row["elapsed_ns"] > 0 and row["thread_ns"] > 0, "bad measurement")
            blocks.append({row["counter"]: row for row in group})
        processes.append(blocks)
    stats = {}
    for clock in ("elapsed_ns", "thread_ns"):
        stats[clock] = {}
        for name in NAMES:
            times = [median(pair[name][clock] for pair in proc) for proc in processes]
            ratio = [median(pair[name][clock] / pair["swar"][clock] for pair in proc) for proc in processes]
            stats[clock][name] = {
                "process_medians_ns": times, "median_ns": median(times),
                "decimal_MB_per_s": report["population"]["timed_bytes"] * 1000 / median(times),
                "paired_over_swar_by_process": ratio, "median_paired_over_swar": median(ratio),
                "median_swar_over_counter": median(median(pair["swar"][clock] / pair[name][clock]
                                                        for pair in proc) for proc in processes),
                "swar_faster_blocks": sum(pair[name][clock] > pair["swar"][clock]
                                          for proc in processes for pair in proc),
            }
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--cpu", type=int)
    parser.add_argument("--rustc", default="rustc")
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--replay", action="store_true", help="rebuild, recheck all inputs and audit statistics")
    args = parser.parse_args()
    out = args.output.resolve()
    require(args.replay or (not out.exists() and out.parent.is_dir()), "choose a fresh results directory")
    require(not any(name.startswith("HEPTA_") for name in os.environ), "unset HEPTA selectors")
    allowed = sorted(os.sched_getaffinity(0))
    cpu = allowed[-1] if args.cpu is None else args.cpu
    require(cpu in allowed, "CPU unavailable")
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".token-eval-") as scratch:
        tmp = Path(scratch)
        tree, paths = run.snapshot(tmp)
        frozen, identity, plans = build(tree, tmp, args.rustc)
        files, stream, population = prepare(tree, paths, tmp, cpu, frozen)
        print(json.dumps(population), file=sys.stderr, flush=True)
        if args.replay:
            report = json.loads((out / "measurements.json").read_bytes())
            require(report["revision"] == run.REV and identity == report["build"]
                    and report["population"] == population and files == (out / "files.jsonl").read_bytes()
                    and run.json_bytes(plans) == (out / "plans.json").read_bytes()
                    and summarize(report) == report["summary"], "replay mismatch")
        else:
            model = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                         if line.startswith("model name"))
            report = {"revision": run.REV, "cpu": cpu, "allowed_cpus": allowed, "cpu_model": model,
                      "kernel": platform.release(), "python": platform.python_version(),
                      "build": identity, "population": population, "raw": measure(tmp, cpu, stream)}
            report["summary"] = summarize(report)
            out.mkdir()
            (out / "plans.json").write_bytes(run.json_bytes(plans))
            (out / "files.jsonl").write_bytes(files)
            (out / "measurements.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    for name, row in report["summary"]["elapsed_ns"].items():
        print(name, round(row["median_ns"]/1e6, 3), round(row["decimal_MB_per_s"], 2),
              round(row["median_paired_over_swar"], 4), round(row["median_swar_over_counter"], 4),
              row["swar_faster_blocks"])


if __name__ == "__main__":
    main()
