"""Compare count_tokens over the frozen source corpus. Run with python -I -B."""
import argparse
import hashlib
import itertools
import json
import os
from pathlib import Path
import platform
import re
import shutil
from statistics import median
import struct
import subprocess
import sys
import tarfile
import tempfile

HERE = Path(__file__).resolve().parent
REV = "8476a26e6890ff57d5525af0154adc89d94c57b6"
COMPONENTS = "examples/hia_bootstrap/components.hepta"
LIMIT = 1 << 20
INVALID = 0xffffffff
LANGS = ("hia", "rust", "cpp")
# A token grammar, independent of next_token's control flow. Plain strings
# exclude double quote and backslash. A dotted name must start with [A-Za-z_].
TOKEN = re.compile(rb'[A-Za-z_][A-Za-z_.0-9]*|[0-9]+|[(){}\[\],:=>-]|"(?:[ !#-\[\]-~]|\\["\\/bfnrt])*"')
SPACE = re.compile(rb'[ \r\t\n]+')


def require(ok, reason):
    if not ok:
        raise ValueError(reason)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def json_bytes(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=True, separators=(",", ":")) + "\n").encode()


def oracle(data):
    """Return the ABI word, plus the start offset of any unrecognized token."""
    p = count = 0
    while p < len(data):
        match = TOKEN.match(data, p)
        if match:
            count += 1
        else:
            match = SPACE.match(data, p)
            if match is None:
                return INVALID, p
        p = match.end()
    return count, None


def controls():
    hand = [
        (b"", 0), (b"\t\n\r ", 0), (b"(){}[],:=->", 11),
        (b"ab._..1 19abc", 3), (b'""', 1), (b'" ~"', 1),
        (br'"\"\\\/\b\f\n\r\t"', 1), (b'abc"12"(19)', 5),
        (b'9.1', INVALID), (b'.name', INVALID), (b'abc\x00', INVALID),
        (br'"\u0020"', INVALID), (b'"unterminated', INVALID), (b'"abc\\', INVALID),
        (b'"a\nb"', INVALID), (b'\x0b', INVALID), (b'\x0c', INVALID),
        (b"(" * LIMIT, LIMIT), (b"0" * LIMIT, 1), (b"x" * LIMIT, 1),
        (b" " * (LIMIT - 1) + b"!", INVALID),
    ]
    for raw, expected in hand:
        require(oracle(raw)[0] == expected, f"oracle control failed for {raw[:30]!r}")
        yield raw, expected
    for byte in range(256):
        b = bytes([byte])
        for raw in (b, b'a' + b, b'1' + b, b'"' + b + b'"', b'"\\' + b + b'"'):
            yield raw, oracle(raw)[0]


def command(*argv, cwd=HERE, data=None):
    return subprocess.run(argv, cwd=cwd, input=data, check=True, stdout=subprocess.PIPE,
                          timeout=300).stdout


def snapshot(tmp):
    """Use one Git tree even when this experiment is checked out at a later commit."""
    paths = sorted(name.decode() for name in command("git", "ls-tree", "--full-tree", "-r", "-z", "--name-only",
                   REV).split(b"\0") if name.endswith(b".hepta"))
    require(len(paths) == 411, "wrong source population")
    archive = tmp / "tree.tar"
    command("git", "archive", "--format=tar", "-o", str(archive), REV, cwd=HERE.parents[1])
    tree = tmp / "tree"
    with tarfile.open(archive) as tar:
        for entry in tar:
            if entry.isfile():
                tar.extract(entry, tree, filter="data")
    archive.unlink()
    require(sum((tree / name).stat().st_size for name in paths) == 50109325, "wrong source bytes")
    return tree, paths


def build(tree, tmp, rustc):
    sys.path.insert(0, str(tree))
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_program_native import emit_program_machine
    source = (tree / COMPONENTS).read_bytes()
    require(source.count(b"fn lex_assembly(") == 1, "missing unique lexer boundary")
    prefix = source[:source.index(b"fn lex_assembly(")]
    require(prefix.endswith(b"end\n"), "prefix does not end at a function boundary")
    checked = assemble_program(prefix.decode("ascii"))
    image = emit_program_machine(checked, foreign_buffer_exports=(("count_tokens", LIMIT),))
    require(image.target == "x86_64-unknown-linux-gnu" and
            image.foreign_buffer_exports == (("count_tokens", LIMIT),), "wrong HIA ABI")
    (tmp / "hia.o").write_bytes(image.object_bytes)
    sources = ("run.py", "runner.c", "count.rs", "count.cpp")
    for name in sources[1:]:
        shutil.copyfile(HERE / name, tmp / name)
    commands = [
        ["rustc", "--edition=2021", "--crate-type=lib", "--emit=obj", "-C", "target-cpu=x86-64",
         "-C", "opt-level=3", "-C", "panic=abort", "count.rs", "-o", "rust.o"],
        ["g++", "-std=c++17", "-O3", "-march=x86-64", "-mtune=generic", "-c", "count.cpp", "-o", "cpp.o"],
        ["gcc", "-std=c11", "-Wall", "-Wextra", "-Werror", "-O3", "-march=x86-64", "-mtune=generic",
         "-c", "runner.c", "-o", "runner.o"],
        ["gcc", "-no-pie", "-Wl,-z,noexecstack", "-o", "runner", "runner.o", "hia.o", "rust.o", "cpp.o"],
    ]
    versions = {}
    tools = {"rustc": rustc, "gcc": "gcc", "g++": "g++", "ld": "ld"}
    for name, exe in tools.items():
        path = Path(shutil.which(str(exe))).resolve()
        version = command(str(path), "--version", *(["--verbose"] if name == "rustc" else []))
        versions[name] = {"version": version.decode().strip().splitlines() if name == "rustc"
                          else version.decode().splitlines()[0], "sha256": digest(path.read_bytes())}
    for name, *args in commands:
        command(tools[name], *args, cwd=tmp)
    symbols = {}
    for row in command("nm", "-S", "runner", cwd=tmp).decode().splitlines():
        fields = row.split()
        if len(fields) == 4 and fields[3] in ("count_tokens", "cpp_count_tokens", "rust_count_tokens"):
            symbols[fields[3]] = {"address": fields[0], "entry_bytes": int(fields[1], 16)}
    require(len({v["address"] for v in symbols.values()}) == 3, "missing independent entry points")
    return {
        "sources_sha256": {name: digest((HERE / name).read_bytes()) for name in sources},
        "commands": commands, "versions": versions, "symbols": symbols,
        "binary_sha256": {name: digest((tmp / name).read_bytes())
                          for name in ("hia.o", "rust.o", "cpp.o", "runner.o", "runner")},
        "hia": {"file": COMPONENTS, "prefix_bytes": len(prefix), "prefix_sha256": digest(prefix),
                "core_sha256": checked.sha256, "text_bytes": len(image.text_bytes),
                "text_sha256": digest(image.text_bytes), "implementation_sha256": image.implementation_sha256,
                "abi": image.profile, "foreign_buffer_exports": image.foreign_buffer_exports},
    }


def pack(cases):
    return struct.pack("<I", len(cases)) + b"".join(
        struct.pack("<II", len(raw), expected) + raw for raw, expected in cases)


def prepare(tree, paths, tmp, cpu):
    rows, cases = [], []
    for path in paths:
        raw = (tree / path).read_bytes()
        require(len(raw) <= LIMIT, f"outside ABI extent: {path}")
        count, offset = oracle(raw)
        row = {"path": path, "bytes": len(raw), "sha256": digest(raw), "oracle": count}
        if offset is not None:
            row.update(invalid_token_start=offset, first_byte=raw[offset])
        rows.append(row)
        cases.append((raw, count))
    extra = list(controls())
    actual = command("./runner", str(cpu), "check", cwd=tmp, data=pack(cases + extra))
    lines = actual.splitlines()
    guards = [0, 2 << 32, 1 << 32, 1 << 32, 3 << 32, 3 << 32]
    expected = [count for _, count in cases + extra] + guards
    require(len(lines) == len(expected), "incomplete comparisons")
    for i, (line, want) in enumerate(zip(lines, expected)):
        require(list(map(int, line.split())) == [i, want, want, want], f"check mismatch {i}")
        if i < len(rows):
            rows[i].update(zip(LANGS, map(int, line.split()[1:])))
    valid = [(raw, count) for raw, count in cases if count != INVALID]
    data = pack(valid)
    files = b"".join(json_bytes(row) for row in rows)
    return files, data, {
        "tracked_files": len(cases), "tracked_bytes": sum(len(raw) for raw, _ in cases),
        "timed_files": len(valid), "timed_bytes": sum(len(raw) for raw, _ in valid),
        "tokens": sum(count for _, count in valid),
        "rejected_files": len(cases) - len(valid),
        "rejected_bytes": sum(len(raw) for raw, count in cases if count == INVALID),
        "max_file_bytes": max(len(raw) for raw, _ in cases),
        "control_cases": len(extra), "abi_guard_outputs": guards,
        "all_outputs_sha256": digest(actual), "controls_sha256": digest(pack(extra)),
        "files_jsonl_sha256": digest(files), "timed_stream_sha256": digest(data),
    }


def measure(tmp, cpu, valid, tokens):
    rows = []
    for rotation in range(6):
        output = command("./runner", str(cpu), str(rotation), cwd=tmp, data=valid)
        lines = output.decode().splitlines()
        require(len(lines) == 18, "missing timed sweep")
        for i, line in enumerate(lines):
            pid, actual_cpu, block, pos, name, wall_ns, cpu_ns, count = line.split()
            require(int(actual_cpu) == cpu and (int(block), int(pos)) == divmod(i, 3) and
                    int(count) == tokens and int(wall_ns) > 0 and int(cpu_ns) > 0, "bad measurement")
            rows.append({"rotation": rotation, "pid": int(pid), "cpu": int(actual_cpu), "block": int(block),
                         "position": int(pos), "counter": name, "elapsed_ns": int(wall_ns),
                         "thread_ns": int(cpu_ns), "tokens": int(count)})
        print(f"Completed pinned process {rotation + 1}/6.", file=sys.stderr, flush=True)
    return rows


def summarize(report):
    population = report["population"]
    samples = report["raw"]
    require(len(samples) == 108 and len({row["pid"] for row in samples}) == 6, "missing process")
    processes = []
    for r in range(6):
        process = [row for row in samples if row["rotation"] == r]
        orders, paired = [], []
        require(len(process) == 18 and len({row["pid"] for row in process}) == 1, "bad rotation")
        for block in range(6):
            group = process[3*block:3*block+3]
            require(all(row["block"] == block and row["position"] == i and row["cpu"] == report["cpu"]
                        and row["tokens"] == population["tokens"] and row["elapsed_ns"] > 0
                        and row["thread_ns"] > 0 for i, row in enumerate(group)), "damaged timing block")
            orders.append(tuple(row["counter"] for row in group))
            paired.append({row["counter"]: row for row in group})
        require(set(orders) == set(itertools.permutations(LANGS)), "unbalanced timing order")
        processes.append(paired)
    stats = {}
    for clock in ("elapsed_ns", "thread_ns"):
        stats[clock] = {}
        for language in LANGS:
            times = [median(pair[language][clock] for pair in proc) for proc in processes]
            ratios = [median(pair["hia"][clock] / pair[language][clock] for pair in proc) for proc in processes]
            stats[clock][language] = {
                "process_medians_ns": times, "median_ns": median(times),
                "decimal_MB_per_s": population["timed_bytes"] * 1000 / median(times),
                "paired_hia_over_language_by_process": ratios, "median_paired_hia_over_language": median(ratios),
            }
    return stats


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--rustc", default="rustc")
    parser.add_argument("--cpu", type=int)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--check-report", action="store_true")
    args = parser.parse_args()
    out = args.output.resolve()
    if args.check_report:
        report = json.loads((out / "measurements.json").read_bytes())
        files = (out / "files.jsonl").read_bytes()
        require(digest(files) == report["population"]["files_jsonl_sha256"], "file manifest differs")
        require(report["summary"] == summarize(report), "summary differs")
        require(report["revision"] == REV and all(digest((HERE / f).read_bytes()) == h
                for f, h in report["build"]["sources_sha256"].items()), "wrong source identity")
        print(json.dumps(report["summary"]["elapsed_ns"], indent=2))
        return
    require(not out.exists() and out.parent.is_dir(), "select a fresh output folder")
    require(sys.platform == "linux" and platform.machine() == "x86_64", "requires Linux x86-64")
    require(not any(name.startswith("HEPTA_") for name in os.environ), "unset HEPTA selectors")
    allowed = sorted(os.sched_getaffinity(0))
    cpu = args.cpu if args.cpu is not None else allowed[-1]
    require(cpu in allowed, "CPU not available")
    model = next(line.split(":", 1)[-1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                 if line.startswith("model name"))
    with tempfile.TemporaryDirectory(dir=out.parent, prefix=".token-run-") as scratch:
        tmp = Path(scratch)
        tree, paths = snapshot(tmp)
        built = build(tree, tmp, args.rustc)
        files, stream, population = prepare(tree, paths, tmp, cpu)
        print(json.dumps(population), file=sys.stderr, flush=True)
        report = {"revision": REV, "cpu": cpu, "allowed_cpus": allowed, "cpu_model": model,
                  "kernel": platform.release(), "python": platform.python_version(), "build": built,
                  "population": population, "raw": measure(tmp, cpu, stream, population["tokens"])}
        report["summary"] = summarize(report)
        out.mkdir()
        (out / "files.jsonl").write_bytes(files)
        (out / "measurements.json").write_text(json.dumps(report, sort_keys=True, indent=2) + "\n")
    print(json.dumps(report["summary"]["elapsed_ns"], indent=2))


if __name__ == "__main__":
    main()
