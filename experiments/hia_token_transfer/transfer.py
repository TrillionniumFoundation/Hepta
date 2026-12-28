"""One corrected grammar on historical and held-out cross-repository HIA."""
import argparse
from collections import Counter
import json
import os
from pathlib import Path
import platform
import re
from statistics import median
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import attribute
import benchmark as V
from benchmark import old, require, run, measure
from vector import replace

RUNTIME = "307a80fbe5daf7090cdd1d656255973f863c90c6"
CORRECTION = "93bea8ccc50e7114404e6299920811e754cd39bd"
NAMES = ("direct", "context", "mixed_rs", "mixed_cpp", "rust", "cpp")
SYMS = ("direct_tokens", "context_tokens", "mixed_rs_tokens", "mixed_cpp_tokens",
        "rust_count_tokens", "cpp_count_tokens")
# Exact earlier grammar with '*' added to the punctuation alternative.
TOKEN = re.compile(rb'[A-Za-z_][A-Za-z_.0-9]*|[0-9]+|[(){}\[\],:=>*-]|"(?:[ !#-\[\]-~]|\\["\\/bfnrt])*"')


def oracle(data):
    i = n = 0
    while i < len(data):
        match = TOKEN.match(data, i)
        if match:
            n += 1
        else:
            match = run.SPACE.match(data, i)
            if not match:
                return run.INVALID, i
        i = match.end()
    return n, None


def corrected_sources():
    rs = replace((run.HERE / "count.rs").read_text(), "b'>' => (),", "b'>' | b'*' => (),")
    cpp = replace((run.HERE / "count.cpp").read_text(), "case '>': break;", "case '>': case '*': break;")
    mixed_rs = replace(rs, "rust_count_tokens", "mixed_rs_tokens")
    mixed_rs = replace(mixed_rs, "    while let Some((&c, rest)) = bytes.split_first() {",
                       "    loop {\n" + (HERE / "mixed.rs").read_text().rstrip())
    mixed_cpp = "#include <cstring>\n" + replace(cpp, "cpp_count_tokens", "mixed_cpp_tokens")
    mixed_cpp = replace(mixed_cpp, "    while (p != end) {", "    while (p != end) {\n" +
                        (HERE / "mixed.cpp").read_text().rstrip())
    return {"rust": rs, "cpp": cpp, "mixed_rs": mixed_rs, "mixed_cpp": mixed_cpp}


def build(tree, tmp, repo, rustc):
    previous = json.loads((V.OLD / "results/measurements.json").read_bytes())
    _, _, identity = V.build(tree, tmp, rustc, previous)
    baseline = json.loads((V.HERE / "results/measurements.json").read_bytes())
    require(identity == baseline["build"], "unreproduced direct baseline")
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_native import emit_program_machine
    lexer = run.command("git", "show", CORRECTION+":"+run.COMPONENTS, cwd=repo)
    part = lexer[:lexer.index(b"fn lex_assembly(")]
    require(run.digest(part) == "aa5beafa790e27fd6c89ff5ec61fd4151ed7624d57167873833a6a6b79527638",
            "unexpected original lexer")
    hia = {"lexer": part.decode(), "direct": attribute.source(False), "context": attribute.source(True)}
    variants, plans = {}, {}
    for key, sym in zip(("lexer", "direct", "context"), ("count_tokens", *SYMS[:2]), strict=True):
        text = hia[key]
        checked = assemble_program(text)
        plan = None if key == "lexer" else old.placement.tuned(checked, measure.plan)
        image = emit_program_machine(checked, machine_plan=plan, foreign_buffer_exports=((sym, run.LIMIT),))
        require((sym in image.exports if key == "lexer" else image.exports == (sym,))
                and image.foreign_buffer_exports == ((sym, run.LIMIT),),
                "wrong native entry")
        if plan:
            plans[key] = plan
            require(run.digest(run.json_bytes(plan).rstrip(b"\n")) == image.machine_plan_sha256, "plan mismatch")
        (tmp / (key+".o")).write_bytes(image.object_bytes)
        require(run.command("nm", "-u", key+".o", cwd=tmp).split() == [b"U", b"abort"], "external helper")
        variants[key] = {"entry": sym, "core_sha256": checked.sha256, "text_bytes": len(image.text_bytes),
                         "frame_bytes": dict(image.function_frames).get(sym),
                         "text_sha256": run.digest(image.text_bytes), "source_sha256": run.digest(text.encode()),
                         "implementation_sha256": image.implementation_sha256, "plan_sha256": image.machine_plan_sha256}
    tools = json.loads((run.HERE / "results/measurements.json").read_bytes())["build"]["commands"]
    commands = []
    sources = corrected_sources()
    for label, source in sources.items():
        rust = label in ("mixed_rs", "rust")
        filename = label + (".rs" if rust else ".cpp")
        (tmp / filename).write_text(source)
        command = tools[0 if rust else 1][:-3]+[filename, "-o", label+".o"]
        run.command(rustc if rust else "g++", *command[1:], cwd=tmp)
        commands.append(command)
    # Keep the Williams schedule and ABI tests. Run the actual corrected
    # historical lexer once per case, outside the six timing slots.
    rename = dict(zip(measure.SYMBOLS, SYMS, strict=True))
    rename.update(zip(measure.NAMES, NAMES, strict=True))
    pattern = r"\b(?:" + "|".join(rename) + r")\b"
    c = re.sub(pattern, lambda m: rename[m.group()], (old.PREV / "runner.c").read_text())
    c = replace(c, "extern Counter direct_tokens", "extern Counter count_tokens;\nextern Counter direct_tokens")
    c = replace(c, '    printf("%" PRIu32, i);',
                '    require(count_tokens(data, n) == expected, "original lexer disagrees");\n'
                '    printf("%" PRIu32, i);')
    (tmp / "runner.c").write_text(c)
    commands.extend([tools[2], ["gcc", "-no-pie", "-Wl,-z,noexecstack", "-o", "runner",
                               "runner.o", "lexer.o", *(n+".o" for n in NAMES)]])
    for argv in commands[-2:]:
        run.command(*argv, cwd=tmp)
    linked = {}
    for line in run.command("nm", "-S", "runner", cwd=tmp).decode().splitlines():
        bits = line.split()
        if len(bits) == 4 and bits[3] in (*SYMS, "count_tokens"):
            linked[bits[3]] = bits[0]
    require(len(set(linked.values())) == 7, "expected seven distinct symbols")
    return plans, {"versions": identity["versions"], "commands": commands, "variants": variants,
                   "linked": linked, "native_sources_sha256": {k: run.digest(v.encode()) for k, v in sources.items()},
                   "runner_c_sha256": run.digest(c.encode()), "runner_sha256": run.digest((tmp/"runner").read_bytes()),
                   "objects": {k: run.digest((tmp/(k+".o")).read_bytes()) for k in ("lexer", *NAMES)}}


def runtime_files(root):
    listing = run.command("git", "ls-tree", "-rz", "--full-tree", RUNTIME, cwd=root)
    files = []
    for row in listing.split(b"\0"):
        if row.endswith(b".hepta"):
            obj, name = row.split(b"\t", 1)
            mode, kind, sha = obj.split()
            require(kind == b"blob" and mode.startswith(b"100"), "unexpected runtime path")
            files.append((name.decode(), sha))
    require(len(files) == 787, "wrong runtime snapshot")
    with subprocess.Popen(["git", "cat-file", "--batch"], cwd=root, stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE) as git:
        for name, sha in sorted(files):
            git.stdin.write(sha+b"\n")
            git.stdin.flush()
            actual, kind, length = git.stdout.readline().split()
            require(actual == sha and kind == b"blob", "unexpected blob")
            raw = git.stdout.read(int(length))
            require(len(raw) == int(length) and git.stdout.read(1) == b"\n", "short blob")
            yield name, raw
        git.stdin.close()
        require(git.wait() == 0, "runtime checkout failed")


def shape(raw):
    # Conservative decontamination only. Retain original bytes for every call.
    lines = [re.sub(rb"\d+", b"#", b"".join(line.split())) for line in raw.splitlines() if line.strip()]
    if len(lines) > 1 and lines[0].startswith(b"hia-asm"):
        lines = lines[1:]
    windows = [run.digest(b"\n".join(lines[i:i+8])) for i in range(max(1, len(lines)-7))]
    return run.digest(b"\n".join(lines)), windows


def controls():
    for data, _ in run.controls():
        yield data
    yield from measure.extra_controls()
    yield from V.controls()
    for key in (b'{"value":', b'{"function":"', b'{"mode":"'):
        for offset in range(len(key)):
            for byte in range(256):
                yield key[:offset] + bytes([byte]) + key[offset+1:] + b'12345"} :u64 = const() {"value":12345}'
        for i in range(8):
            for end in range(40):
                yield b"x"*i + (key+b'123456789abcdef"} ()  {\t * } ident.name '*2)[:end]
    for n in range(10):
        for suffix in (b"", b"}", b"0}", b".", b"X9", b'"x"', b"\xff"):
            yield b'{"value":' + b'1'*n + suffix + b" "*32
    yield b"*"
    yield b"a*b"
    yield b"* "*(run.LIMIT//2)


def verify_batch(tmp, cpu, cases):
    stream = run.pack(cases)
    out = run.command("./runner", str(cpu), "check", cwd=tmp, data=stream)
    expected = [value for _, value in cases]+measure.GUARDS
    for i, (line, want) in enumerate(zip(out.splitlines(), expected, strict=True)):
        require(list(map(int, line.split())) == [i]+[want]*6, f"case {i} disagreement")
    return {"input_sha256": run.digest(stream), "outputs_sha256": run.digest(out),
            "checked": len(cases), "rejected": sum(value == run.INVALID for _, value in cases),
            "guards": measure.GUARDS}


def populations(tree, paths, runtime):
    from hepta.hia_agent_assembly import assemble_program, HIAAssemblyRejected
    historical, seen, structures, train_windows = set(), set(), set(), set()
    for name, inputs in (("historical", ((p, (tree/p).read_bytes()) for p in paths)),
                         ("runtime", runtime_files(runtime))):
        rows, all_cases, timed = [], [], []
        for path, raw in inputs:
            digest = run.digest(raw)
            entry = {"path": path, "bytes": len(raw), "sha256": digest}
            rows.append(entry)
            if len(raw) > run.LIMIT:
                entry["decision"] = "over_extent"
                continue
            count, invalid = oracle(raw)
            entry["tokens"] = count
            all_cases.append((raw, count))
            if count == run.INVALID:
                entry["decision"] = "lexical_failure"
                entry["invalid_offset"] = invalid
                continue
            if name == "historical":
                body, windows = shape(raw)
                historical.add(digest)
                structures.add(body)
                train_windows.update(windows)
            else:
                if digest in historical:
                    entry["decision"] = "historical_bytes"
                    continue
                if digest in seen:
                    entry["decision"] = "runtime_duplicate"
                    continue
                seen.add(digest)
                body, windows = shape(raw)
                entry["shape_sha256"] = body
                entry["windows"] = len(windows)
                entry["historical_windows"] = sum(x in train_windows for x in windows)
                if body in structures:
                    entry["decision"] = "same_normalized_body"
                    continue
                if 2*entry["historical_windows"] > len(windows):
                    entry["decision"] = "historical_window_majority"
                    continue
                try:
                    admitted = assemble_program(raw)
                except HIAAssemblyRejected as exc:
                    entry["decision"] = "not_admitted_by_pinned_core"
                    entry["reason"] = exc.code
                    continue
                entry["core_sha256"] = admitted.sha256
                structures.add(body)
            entry["decision"] = "timed"
            timed.append((raw, count))
        if name == "historical":
            require(len(timed) == 411 and sum(len(r) for r, _ in timed) == 50109325, "historical drift")
        else:
            require(sum(r["bytes"] for r in rows) == 121086400, "runtime byte count changed")
        require(timed, "empty cohort")
        manifest = b"".join(run.json_bytes(r) for r in rows)
        stream = run.pack(timed)
        meta = {"files": len(rows), "bytes": sum(r["bytes"] for r in rows),
                "decisions": dict(Counter(r["decision"] for r in rows)), "timed_files": len(timed),
                "timed_bytes": sum(len(data) for data, _ in timed), "tokens": sum(v for _, v in timed),
                "manifest_sha256": run.digest(manifest), "timed_sha256": run.digest(stream)}
        yield name, meta, manifest, all_cases, stream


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
        for x, y in (("direct","context"), ("direct","rust"), ("direct","cpp"),
                     ("context","rust"), ("context","cpp"), ("context","mixed_rs"),
                     ("context","mixed_cpp"), ("rust","mixed_rs"), ("cpp","mixed_cpp")):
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
    require(not any(name.startswith("HEPTA_") for name in os.environ), "unset HEPTA selectors")
    allowed = sorted(os.sched_getaffinity(0))
    cpu = max(allowed) if args.cpu is None else args.cpu
    require(cpu in allowed, "unavailable CPU")
    lock = json.loads((HERE/"freeze.json").read_bytes())
    require(lock == {n: run.digest((HERE/n).read_bytes()) for n in
                     ("attribute.py", "mixed.cpp", "mixed.rs", "transfer.py")}, "frozen source changed")
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".transfer-") as temp:
        tmp = Path(temp)
        tree, paths = V.snapshot(tmp)
        plans, built = build(tree, tmp, args.hepta.resolve(), args.rustc)
        control = verify_batch(tmp, cpu, [(raw, oracle(raw)[0]) for raw in controls()])
        print("Controls", control, file=sys.stderr, flush=True)
        expected = {"snapshot": run.REV, "lexer": CORRECTION, "runtime": RUNTIME,
                    "build": built, "freeze": lock, "control": control}
        if args.replay:
            report = json.loads((out/"measurements.json").read_bytes())
            require(report["identity"] == expected and set(report["workloads"]) == {"historical", "runtime"}
                    and (out/"plans.json").read_bytes() == run.json_bytes(plans), "build mismatch")
        else:
            model = next(s.split(":", 1)[1].strip() for s in Path("/proc/cpuinfo").read_text().splitlines()
                         if s.startswith("model name"))
            report = {"identity": expected, "cpu": cpu, "allowed_cpus": allowed, "cpu_model": model,
                      "kernel": platform.release(), "python": platform.python_version(), "workloads": {}}
        # Select both populations once with the locked source. Recheck every
        # in-extent file, including duplicates, nonadmitted and rejected inputs.
        manifests = {}
        for label, meta, rows, all_cases, stream in populations(tree, paths, args.runtime.resolve()):
            print(label, meta, file=sys.stderr, flush=True)
            checks = verify_batch(tmp, cpu, all_cases)
            manifests[label] = rows
            if args.replay:
                previous = report["workloads"][label]
                require(previous["population"] == meta and previous["checks"] == checks
                        and (out/(label+".jsonl")).read_bytes() == rows and
                        previous["summary"] == summarize(previous["raw"], meta, report["cpu"]),
                        "incorrect population or samples")
            else:
                samples = measure.measure(tmp, cpu, stream)
                report["workloads"][label] = {"population": meta, "checks": checks, "raw": samples,
                                              "summary": summarize(samples, meta, cpu)}
            print(label, {k: round(v["median"], 4) for k, v in
                  report["workloads"][label]["summary"]["elapsed_ns"]["ratios"].items()}, flush=True)
        if not args.replay:
            out.mkdir()
            (out/"measurements.json").write_text(json.dumps(report, sort_keys=True, indent=2)+"\n")
            (out/"plans.json").write_bytes(run.json_bytes(plans))
            for label, manifest in manifests.items():
                (out/(label+".jsonl")).write_bytes(manifest)


if __name__ == "__main__":
    main()
