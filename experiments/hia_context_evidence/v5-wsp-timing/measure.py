"""Native x86-64 benchmarks restricted to the fixed WSP input bundle."""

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
import struct
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
MANIFEST = "e3ad8b15156f042fa71518841865fe5cca81084f6261b0f2c1735eab8169d591"


def guard(condition, reason):
    if not condition:
        raise ValueError(reason)


def sha(data):
    return hashlib.sha256(data).hexdigest()


def dump(obj):
    return json.dumps(obj, sort_keys=True, indent=2) + "\n"


def freeze():
    m = (HERE / "INPUTS.sha256").read_bytes()
    guard(sha(m) == MANIFEST, "inventory")
    files = {}
    for line in m.decode().splitlines():
        digest, name = line.split("  ")
        p = HERE / name
        guard(p.resolve() == p and p.is_file(), "file")
        blob = p.read_bytes()
        guard(sha(blob) == digest, "digest " + name)
        files[name] = blob
    return files


FILES = freeze()
sys.path.insert(0, str(HERE))
from inputs import MODES, RULES, SEEDS, prepare, unpack, OLD  # noqa:E402

HEADER = "trial,round,task,rank,method,calls,wall_ns,cpu_ns,sum"
ROUNDS = 20
STREAMS = [
    "b79eecb630a9ce3b44cb2987c0d41613472cc7ace2b72ac6ee50ed218025a035",
    "043dc2f82569957d489f3166dc29deb1b18b82d0f8ddab0d54c767a3e6392a01",
]


def text_section(data, kind):
    guard(
        data[:7] == b"\x7fELF\x02\x01\x01"
        and struct.unpack_from("<HH", data, 16) == (kind, 62),
        "ELF type/ISA",
    )
    (offset,) = struct.unpack_from("<Q", data, 40)
    stride, count, names = struct.unpack_from("<HHH", data, 58)
    guard(stride == 64, "ELF sections")
    table = [
        struct.unpack_from("<IIQQQQIIQQ", data, offset + i * stride)
        for i in range(count)
    ]

    def section(s):
        guard(s[4] + s[5] <= len(data), "ELF bounds")
        return data[s[4] : s[4] + s[5]]

    labels = section(table[names])
    (row,) = [r for r in table if labels[r[0] :].split(b"\0", 1)[0] == b".text"]
    guard(row[1:3] == (1, 6), "text type/permissions")
    return row[3], section(row)


def disassembled_text(assembly):
    part = assembly.split("Disassembly of section .text:\n")[1].split(
        "Disassembly of section ", 1
    )[0]
    decoded = bytearray()
    start = None
    for row in part.splitlines():
        if not row.strip() or re.fullmatch(r"[0-9a-f]+ <[^>]+>:", row):
            continue
        addr, raw, asm = row.split("\t", 2)
        guard(addr.endswith(":") and raw.strip() and asm.strip(), "objdump row")
        position = int(addr[:-1], 16)
        if start is None:
            start = position
        guard(position == start + len(decoded), "objdump discontinuity")
        decoded += bytes.fromhex(raw)
    guard(decoded, "empty .text")
    return start, bytes(decoded)


def verify_link(bench, files, symtext, assembly):
    report = {"hia": {}, "entries_bytes": {}}
    start, code = disassembled_text(assembly)
    if bench is not None:
        guard(text_section(bench, 2) == (start, code), "linked ELF")
        report["sha256"] = sha(bench)
    (abort,) = re.findall(r"^([a-f0-9]+) <abort@plt>:$", assembly, re.M)
    defs = {
        name: (int(addr, 16), int(size, 16))
        for addr, size, name in re.findall(
            r"^([a-f0-9]+) ([a-f0-9]+) T (\w+)$", symtext, re.M
        )
    }
    for entry in RULES:
        for method in MODES:
            key = method + "_" + entry
            addr, size = defs[key]
            report["entries_bytes"][key] = size
            if method not in MODES[:3]:
                continue
            obj = files[entry]["modes"][method]["object"]
            new = bytearray(text_section(obj, 1)[1])
            (shoff,) = struct.unpack_from("<Q", obj, 40)

            def section(i):
                header = struct.unpack_from("<IIQQQQIIQQ", obj, shoff + 64 * i)
                return obj[header[4] : header[4] + header[5]]

            rela, sym, names = map(section, [2, 3, 4])
            guard(len(rela) == 48 and len(sym) == 120, "fixed ELF structure")

            def symbol(i):
                name, info, vis, section, value, length = struct.unpack_from(
                    "<IBBHQQ", sym, 24 * i
                )
                return (
                    names[name:].split(b"\0", 1)[0].decode(),
                    info,
                    vis,
                    section,
                    value,
                    length,
                )

            offset = len(new) - size
            guard(
                symbol(3) == (entry, 18, 0, 1, offset, size)
                and symbol(2) == ("__hia_native_fn_0", 2, 2, 1, 0, offset)
                and symbol(4) == ("abort", 16, 0, 0, 0, 0),
                "entry",
            )
            base = addr - offset
            for i, (loc, info, addend) in enumerate(struct.iter_unpack("<QQq", rela)):
                target = [int(abort, 16), base][i]
                guard(
                    (loc < offset) == (i == 0)
                    and info == ([4, 2][i] << 32) | 4
                    and addend == -4
                    and new[loc - 1 : loc + 4] == b"\xe8\0\0\0\0",
                    "PLT32",
                )
                struct.pack_into("<i", new, loc, target - (base + loc + 4))
            guard(
                start <= base and code[base - start : base - start + len(new)] == new,
                "new linked text",
            )
            report["hia"][key] = {
                "base": base,
                "export": addr,
                "text_bytes": len(new),
                "linked_text_sha256": sha(new),
                "original_object_sha256": sha(obj),
                "calls": ["abort", "__hia_native_fn_0"],
            }
    for work in ["run_quality", "run_clock", "run_fosd"]:
        body = assembly.split("<" + work + ">:\n")[1].split("\n\n", 1)[0]
        calls = re.findall(r"\bcall\s+([^\n]+)", body)
        guard(
            len(calls) == 1 and re.fullmatch(r"r[a-z0-9]+", calls[0]),
            "indirect call " + work,
        )
    return report


def build(tmp, files, rustc):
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
    tool("g++", *"-O3 -std=c++17 -march=native -fno-lto -c rules.cpp -o cpp.o".split())
    tool(
        "rustc",
        *"--edition=2021 --crate-name rules --crate-type lib --emit=obj -C opt-level=3 -C target-cpu=native -C panic=abort -C codegen-units=1 -C overflow-checks=no rules.rs -o rust.o".split(),
    )
    objects = []
    for entry in RULES:
        for method in MODES[:3]:
            obj = files[entry]["modes"][method]["object"]
            guard(sha(obj) == OLD[entry]["outputs"][method]["object"], "pin")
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
        "cpp.o",
        "rust.o",
        *objects,
    )
    assembly = tool("objdump", "-dw", "-Mintel", "bench")
    symbols = tool("nm", "-Sn", "--defined-only", "bench")
    linked = verify_link((tmp / "bench").read_bytes(), files, symbols, assembly)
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


def collect(dest, rustc, data, files):
    cpus = sorted(os.sched_getaffinity(0))
    guard(len(cpus) >= 2, "requires two available CPUs")
    model = [
        line.split(":", 1)[1].strip()
        for line in Path("/proc/cpuinfo").read_text().splitlines()
        if line.startswith("model name")
    ]
    dest.mkdir()
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        info, assembly, symbols, env = build(Path(tmp), files, rustc)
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
    row = (round_no + task + trial * 3) % 10
    order = [0, 1, 4, 2, 3]
    if row >= 5:
        order.reverse()
    return [(row + x) % 5 for x in order]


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
            guard(len(rank) == 25 and set(rank.values()) == {4}, "unbalanced ranks")
            guard(
                len(pair) == 20
                and set(pair.values()) == {4}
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
            for m in range(5)
        ]
        result = {}
        for name, values in zip(MODES, groups):
            by_rank = [
                round(
                    statistics.median(w / calls for w, c, pos in values if pos == k), 6
                )
                for k in range(5)
            ]
            result[name] = {
                "n": len(values),
                "wall": stats([w / calls for w, c, k in values]),
                "cpu": stats([c / calls for w, c, k in values]),
                "wall_by_rank": by_rank,
                "rank_spread_max_over_min": round(max(by_rank) / min(by_rank), 6),
            }
        ratios = {}
        for a, b in [(1, 0), (2, 0), (2, 1)] + [
            (x, y) for x in range(3) for y in (3, 4)
        ]:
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
        for mode in MODES[:3]:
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
        "schema": "v5-wsp-fixed-five-way-v1",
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
            "each_method_at_each_rank": 4,
            "each_ordered_adjacent_pair": 4,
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
    args = p.parse_args()
    name = (
        "measurements"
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
            info, *_ = build(Path(tmp), files, args.rustc)
        guard(all(prior[k] == v for k, v in info.items()), "rebuild drift")
        print(info["linked"]["sha256"])
        return
    data = [prepare(files, s) for s in SEEDS]
    guard([d[1]["sha256"] for d in data] == STREAMS, "input generation")
    if args.run:
        guard(not dest.exists(), "refuse overwrite")
        collect(dest, args.rustc, data, files)
    else:
        guard(args.rustc is None, "no compiler on verification")
    observed = dump(verify(dest, data, files)).encode()
    out = dest / "observed.json.gz"
    if args.run:
        out.write_bytes(gzip.compress(observed, mtime=0))
    else:
        guard(gzip.decompress(out.read_bytes()) == observed, "analysis")
    sys.stdout.buffer.write(observed)


if __name__ == "__main__":
    main()
