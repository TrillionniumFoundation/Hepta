"""Repeat the neighboring WSP protocol with a sixth, fully bound leaf method."""

import argparse
import collections
import csv
import gzip
import hashlib
import io
import json
import os
import platform
import re
import statistics
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = "e28ecd98b03061fa552ff863c16d595f892c3e29f1a7301b3ed8fc356129547b"


def sha(blob):
    return hashlib.sha256(blob).hexdigest()


def guard(test, reason):
    if not test:
        raise ValueError(reason)


def frozen():
    m = (HERE / "INPUTS.sha256").read_bytes()
    guard(sha(m) == MANIFEST, "timing inventory")
    data = {}
    for row in m.decode().splitlines():
        digest, name = row.split("  ")
        path = HERE / name
        guard(path.resolve() == path and path.is_file(), "path")
        data[name] = path.read_bytes()
        guard(sha(data[name]) == digest, name)
    return data


FIX = frozen()
sys.path.insert(0, str(HERE))
from shared import old  # noqa:E402

FILES = {**old.FILES, "runner.c": FIX["runner.c"]}
MODES = (*old.MODES, "fast")
RULES, SEEDS, STREAMS, HEADER = old.RULES, old.SEEDS, old.STREAMS, old.HEADER
prepare, dump, text_section = old.prepare, old.dump, old.text_section
PROOFS = json.loads(FIX["proof.json"])["objects"]
ROUNDS = 18


def unpack():
    files = old.unpack()
    for name in RULES:
        proof = PROOFS[name]
        raw = FIX["objects/" + name + ".o"]
        guard(
            sha(raw) == proof["object_sha256"]
            and proof["rule"]["result"] == "unsat"
            and proof["equivalence"]["result"] == "unsat"
            and proof["core_sha256"] == old.OLD[name]["outputs"]["baseline"]["core"]
            and proof["plan_sha256"] == sha(FIX["plans/" + name + ".plan"])
            and proof["source_sha256"] == sha(files[name]["assembly"].encode())
            and sha(text_section(raw, 1)[1]) == proof["text_sha256"],
            "proof chain",
        )
        files[name]["modes"]["fast"] = {"object": raw}
    return files


def verify_link(bench, files, symtext, assembly):
    report = old.verify_link(bench, files, symtext, assembly)
    start, code = old.disassembled_text(assembly)
    for name in RULES:
        entry = "fast_" + name
        obj = files[name]["modes"]["fast"]["object"]
        proof = PROOFS[name]
        (found,) = re.findall(
            r"^([0-9a-f]+) ([0-9a-f]+) T " + entry + "$", symtext, re.M
        )
        addr, size = [int(v, 16) for v in found]
        blob = text_section(obj, 1)[1]
        guard(
            addr >= start
            and len(blob) == size == proof["text_bytes"]
            and code[addr - start : addr - start + size] == blob
            and sha(blob) == proof["text_sha256"]
            and addr % proof["alignment"] == 0,
            "new linked text",
        )
        report["entries_bytes"][entry] = size
        report["hia"][entry] = {
            "export": addr,
            "text_bytes": size,
            "linked_text_sha256": sha(blob),
            "original_object_sha256": sha(obj),
            "calls": [],
        }
    return report


def build(tmp, files, rustc, reverse=False, align32=False):
    guard(
        platform.system() == "Linux" and platform.machine() == "x86_64",
        "Linux x86-64 only",
    )
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "TMPDIR": str(tmp), "HOME": str(tmp)}
    commands = []
    for name in ["rules.cpp", "rules.rs", "runner.c"]:
        data = FILES[name]
        dest = tmp / name
        dest.parent.mkdir(exist_ok=True, parents=True)
        dest.write_bytes(data)

    def tool(name, *args):
        commands.append([name, *args])
        exe = str(rustc.resolve(strict=True)) if name == "rustc" and rustc else name
        return subprocess.run(
            [exe, *args],
            check=True,
            stdout=subprocess.PIPE,
            cwd=tmp,
            env=env,
            timeout=60,
        ).stdout.decode()

    versions = {
        k: tool(k, "--version").splitlines()[0]
        for k in ["gcc", "g++", "ld", "objcopy", "objdump", "nm"]
    }
    versions["rustc"] = tool("rustc", "-vV").splitlines()
    tool(
        "gcc",
        *"-O3 -std=c11 -fno-lto -fno-pie -march=x86-64 -mtune=generic -Wall -Wextra -Werror -c runner.c -o runner.o".split(),
    )
    tool(
        "g++",
        *(["-ffunction-sections"] if align32 else []),
        *"-O3 -std=c++17 -march=native -fno-lto -c rules.cpp -o cpp.o".split(),
    )
    tool(
        "rustc",
        *"--edition=2021 --crate-name rules --crate-type lib --emit=obj -C opt-level=3 -C target-cpu=native -C panic=abort -C codegen-units=1 -C overflow-checks=no rules.rs -o rust.o".split(),
    )
    if align32:
        for provider in ("cpp", "rust"):
            tool(
                "objcopy",
                *(f"--set-section-alignment=.text.{provider}_{r}=32" for r in RULES),
                provider + ".o",
            )
    objects = []
    for entry in RULES:
        for method in (*MODES[:3], "fast"):
            obj = files[entry]["modes"][method]["object"]
            guard(
                sha(obj)
                == (
                    PROOFS[entry]["object_sha256"]
                    if method == "fast"
                    else old.OLD[entry]["outputs"][method]["object"]
                ),
                "pinned object",
            )
            key = method + "_" + entry
            (tmp / "temp.o").write_bytes(obj)
            out = key + ".o"
            tool("objcopy", "--redefine-sym", entry + "=" + key, "temp.o", out)
            guard(
                text_section((tmp / out).read_bytes(), 1) == text_section(obj, 1),
                "renamed section",
            )
            objects.append(out)
    tool(
        "gcc",
        "-no-pie",
        "-Wl,-z,noexecstack,-z,now,-z,relro,--build-id=none",
        "-o",
        "bench",
        "runner.o",
        *(
            [*reversed(objects), "rust.o", "cpp.o"]
            if reverse
            else ["cpp.o", "rust.o", *objects]
        ),
    )
    assembly = tool("objdump", "-dw", "-Mintel", "bench")
    symbols = tool("nm", "-Sn", "--defined-only", "bench")
    linked = verify_link((tmp / "bench").read_bytes(), files, symbols, assembly)
    if align32:

        def bodies(asm, syms, aligned):
            start, blob = old.disassembled_text(asm)
            entries = {}
            for method in ("fast", "cpp", "rust"):
                for name in RULES:
                    entry = method + "_" + name
                    (found,) = re.findall(
                        r"^([0-9a-f]+) ([0-9a-f]+) T " + entry + "$", syms, re.M
                    )
                    addr, n = [int(v, 16) for v in found]
                    guard(not aligned or addr % 32 == 0, "entry alignment")
                    entries[entry] = blob[addr - start : addr - start + n]
            return entries

        src = HERE / "measurements"
        reference = bodies(
            gzip.decompress((src / "disassembly.txt.gz").read_bytes()).decode(),
            (src / "symbols.txt").read_text(),
            False,
        )
        guard(bodies(assembly, symbols, True) == reference, "different code")
    info = {
        "commands": commands,
        "versions": versions,
        "linked": linked,
        "symbols_sha256": sha(symbols.encode()),
        "asm_sha256": sha(assembly.encode()),
        "input_bundle_sha256": sha(FILES["bundle.json.gz"]),
        "inputs_manifest": MANIFEST,
    }
    return info, assembly, symbols, env


def collect(dest, rustc, data, files, reverse, align32):
    cpus = sorted(os.sched_getaffinity(0))
    guard(len(cpus) >= 2, "requires two available CPUs")
    model = [
        line.split(":", 1)[1].strip()
        for line in Path("/proc/cpuinfo").read_text().splitlines()
        if line.startswith("model name")
    ]
    dest.mkdir()
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        info, assembly, symbols, env = build(Path(tmp), files, rustc, reverse, align32)
        info["host"] = {
            "cpu": sorted(set(model)),
            "logical_available": len(cpus),
            "python": platform.python_version(),
            "system": "Linux x86_64",
        }
        (dest / "disassembly.txt.gz").write_bytes(
            gzip.compress(assembly.encode(), mtime=0)
        )
        (dest / "symbols.txt").write_text(symbols)
        info["trials"] = []
        with (dest / "raw.csv").open("x") as raw:
            print(HEADER, file=raw)
            for trial, cpu in enumerate((cpus[0], cpus[-1])):
                guard(
                    sha((Path(tmp) / "bench").read_bytes()) == info["linked"]["sha256"],
                    "changed executable",
                )
                before = os.getloadavg()
                result = subprocess.run(
                    ["./bench", str(cpu), str(trial)],
                    cwd=tmp,
                    env=env,
                    input=data[trial][0],
                    stdout=subprocess.PIPE,
                    check=True,
                    timeout=120,
                )
                after = os.getloadavg()
                records = result.stdout.decode("ascii").splitlines()
                for line in records:
                    print(str(trial) + "," + line, file=raw)
                raw.flush()
                info["trials"].append(
                    {
                        "trial": trial,
                        "pinned_cpu": cpu,
                        "load_before": before,
                        "load_after": after,
                        "stream_sha256": data[trial][1]["sha256"],
                        "stdout_sha256": sha(result.stdout),
                        "exit": result.returncode,
                    }
                )
        info["csv_sha256"] = sha((dest / "raw.csv").read_bytes())
        (dest / "raw.csv.gz").write_bytes(
            gzip.compress((dest / "raw.csv").read_bytes(), mtime=0)
        )
        (dest / "raw.csv").unlink()
        (dest / "build.json").write_text(dump(info))


def schedule(trial, task, round_no):
    row = (round_no + task + trial * 3) % 6
    return [(row + x) % 6 for x in (0, 1, 5, 2, 4, 3)]


def validate(raw, data):
    lines = iter(csv.reader(io.StringIO(raw)))
    guard(next(lines) == HEADER.split(","), "CSV header")
    records = {}
    receipts = []
    for trial, (_, profile) in enumerate(data):
        rank_counts = [collections.Counter() for _ in range(9)]
        prior_counts = [collections.Counter() for _ in range(9)]
        stdout = []
        for r in range(ROUNDS):
            for offset in range(9):
                t = (offset + r + 3 * trial) % 9
                order = schedule(trial, t, r)
                expected = profile["tasks"][t]
                for rank, method in enumerate(order):
                    row = next(lines, None)
                    guard(row and len(row) == 9, "missing row")
                    guard(
                        row[:6]
                        == list(
                            map(str, (trial, r, t, rank, method, expected["calls"]))
                        ),
                        "schedule or calls",
                    )
                    guard(row[8] == expected["sum"], "output sum")
                    wall, cpu = map(int, row[6:8])
                    guard(min(wall, cpu) > 0, "time")
                    records[trial, r, t, method] = (wall, cpu, rank)
                    stdout.append(",".join(row[1:]) + "\n")
                    rank_counts[t][method, rank] += 1
                    if rank:
                        prior_counts[t][order[rank - 1], method] += 1
        for rank, pair in zip(rank_counts, prior_counts):
            guard(len(rank) == 36 and set(rank.values()) == {3}, "unbalanced ranks")
            guard(
                len(pair) == 30
                and set(pair.values()) == {3}
                and all(a != b for a, b in pair),
                "unbalanced predecessors",
            )
        receipts.append(sha("".join(stdout).encode()))
    guard(next(lines, None) is None, "trailing row")
    return records, receipts


def stats(values):
    q = statistics.quantiles(values, n=4, method="inclusive")
    return dict(
        zip(
            ("min", "q25", "median", "q75", "max"),
            [round(x, 6) for x in (min(values), *q, max(values))],
        )
    )


def report(records, profile, trials):
    tasks = []
    for t, table in enumerate(profile["tasks"]):
        calls = table["calls"]
        groups = [
            [records[i, r, t, m] for i in trials for r in range(ROUNDS)]
            for m in range(6)
        ]
        result = {}
        for name, values in zip(MODES, groups):
            by_rank = [
                round(
                    statistics.median(w / calls for w, c, pos in values if pos == k), 6
                )
                for k in range(6)
            ]
            result[name] = {
                "n": len(values),
                "wall": stats([w / calls for w, c, k in values]),
                "cpu": stats([c / calls for w, c, k in values]),
                "wall_by_rank": by_rank,
                "rank_spread_max_over_min": round(max(by_rank) / min(by_rank), 6),
            }
        ratios = {}
        for a, b in (
            [(5, k) for k in range(5)]
            + [(1, 0), (2, 0), (2, 1)]
            + [(x, y) for x in range(3) for y in (3, 4)]
        ):
            pair = list(zip(groups[a], groups[b]))
            key = MODES[a] + "_over_" + MODES[b]
            ratios[key] = {
                label: {
                    "n_faster": sum(x[col] < y[col] for x, y in pair),
                    **stats([x[col] / y[col] for x, y in pair]),
                }
                for col, label in enumerate(("wall", "cpu"))
            }
            ratios[key]["wall_median_numerator_first"] = round(
                statistics.median(x[0] / y[0] for x, y in pair if x[2] < y[2]), 6
            )
            ratios[key]["wall_median_denominator_first"] = round(
                statistics.median(x[0] / y[0] for x, y in pair if x[2] > y[2]), 6
            )
        tasks.append(
            {
                "task": t,
                "rule": table["rule"],
                "profile": table["profile"],
                "ns_per_call": result,
                "paired_ratios": ratios,
            }
        )
    return tasks


def controls(files, raw, data, syms, asm):
    checks = {}

    def reject(label, func, reason):
        try:
            func()
        except ValueError as e:
            guard(str(e) == reason, "unexpected negative control")
            checks[label] = reason
        else:
            raise ValueError("negative control accepted")

    lines = raw.splitlines()
    for column, bad, reason in [
        (3, "1", "schedule or calls"),
        (4, "1", "schedule or calls"),
        (5, "0", "schedule or calls"),
        (6, "0", "time"),
        (8, "bad", "output sum"),
    ]:
        fields = lines[1].split(",")
        fields[column] = bad
        reject(
            HEADER.split(",")[column],
            lambda: validate(raw.replace(lines[1], ",".join(fields), 1), data),
            reason,
        )
    reject("drop", lambda: validate("\n".join(lines[:-1]), data), "missing row")
    reject("duplicate", lambda: validate(raw + lines[-1] + "\n", data), "trailing row")
    for rule in RULES:
        for mode in (*MODES[:3], "fast"):
            corrupt = bytearray(files[rule]["modes"][mode]["object"])
            corrupt[64] ^= 1
            altered = {
                **files,
                rule: {
                    "modes": {**files[rule]["modes"], mode: {"object": bytes(corrupt)}}
                },
            }
            reject(
                rule + "." + mode,
                lambda: verify_link(None, altered, syms, asm),
                "new linked text",
            )
    return checks


def verify(dest, data, files):
    info = json.loads((dest / "build.json").read_bytes())
    raw = gzip.decompress((dest / "raw.csv.gz").read_bytes())
    asm = gzip.decompress((dest / "disassembly.txt.gz").read_bytes())
    syms = (dest / "symbols.txt").read_bytes()
    guard(
        info["inputs_manifest"] == MANIFEST
        and info["input_bundle_sha256"] == sha(FILES["bundle.json.gz"]),
        "inputs",
    )
    guard(
        info["csv_sha256"] == sha(raw)
        and info["asm_sha256"] == sha(asm)
        and info["symbols_sha256"] == sha(syms),
        "receipts",
    )
    linked = verify_link(None, files, syms.decode(), asm.decode())
    guard(
        linked == {k: v for k, v in info["linked"].items() if k != "sha256"},
        "linked image",
    )
    records, outputs = validate(raw.decode(), data)
    runs = info["trials"]
    guard(len(runs) == 2 and len({r["pinned_cpu"] for r in runs}) == 2, "trials")
    for i, x in enumerate(runs):
        guard(
            x["trial"] == i
            and x["exit"] == 0
            and x["stream_sha256"] == STREAMS[i]
            and x["stdout_sha256"] == outputs[i],
            "process",
        )
    calls = sum(data[i][1]["tasks"][t]["calls"] for i, r, t, m in records)
    return {
        "schema": "v5-wsp-fixed-six-way-v1",
        "build": sha((dest / "build.json").read_bytes()),
        "methods": MODES,
        "trials": [log for _, log in data],
        "blocks": len(records),
        "calls": calls,
        "preflight_calls": calls // ROUNDS,
        "all_timed_outputs_checked": True,
        "wall_gt_110pct_cpu": sum(w * 10 > c * 11 for w, c, k in records.values()),
        "per_trial_task": {
            "rounds": ROUNDS,
            "each_method_at_each_rank": 3,
            "each_ordered_adjacent_pair": 3,
        },
        "controls": controls(files, raw.decode(), data, syms.decode(), asm.decode()),
        "pooled": report(records, data[0][1], [0, 1]),
        "by_trial": [report(records, data[i][1], [i]) for i in range(2)],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    action = p.add_mutually_exclusive_group(required=True)
    action.add_argument("--run", metavar="NEW_SUBDIR")
    action.add_argument("--verify", nargs="?", const="measurements", metavar="SUBDIR")
    action.add_argument("--check-build", action="store_true")
    p.add_argument("--rustc", type=Path)
    option = p.add_mutually_exclusive_group()
    option.add_argument("--reverse", action="store_true")
    option.add_argument("--align32", action="store_true")
    args = p.parse_args()
    name = (
        ("aligned" if args.align32 else "reversed" if args.reverse else "measurements")
        if args.check_build
        else args.run
        if args.run is not None
        else args.verify
    )
    guard(re.fullmatch("[A-Za-z0-9_-]+", name), "subdirectory")
    dest = HERE / name
    guard(not dest.is_symlink(), "symlink")
    files = unpack()
    if args.check_build:
        prior = json.loads((dest / "build.json").read_bytes())
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            info, *_ = build(Path(tmp), files, args.rustc, args.reverse, args.align32)
        guard(all(prior[k] == v for k, v in info.items()), "rebuild drift")
        print(info["linked"]["sha256"])
        return
    data = [prepare(files, s) for s in SEEDS]
    guard([d[1]["sha256"] for d in data] == STREAMS, "input generation")
    if args.run:
        guard(not dest.exists(), "refuse overwrite")
        collect(dest, args.rustc, data, files, args.reverse, args.align32)
    else:
        guard(
            args.rustc is None and not args.reverse and not args.align32,
            "no compiler or link options on verification",
        )
    observed = dump(verify(dest, data, files)).encode()
    out = dest / "observed.json.gz"
    if args.run:
        out.write_bytes(gzip.compress(observed, mtime=0))
    else:
        guard(gzip.decompress(out.read_bytes()) == observed, "analysis")
    sys.stdout.buffer.write(observed)


if __name__ == "__main__":
    main()
