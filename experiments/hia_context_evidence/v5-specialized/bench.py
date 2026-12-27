"""Two independent trials and identical runtime vectors for eight fixed methods."""

import argparse
import csv
import gzip
import io
import json
import os
from pathlib import Path
import platform
import re
import struct
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from frozen import MANIFEST, dump, guard, old, inputs, old_maps, sha  # noqa: E402

INTERFACES = old.INTERFACES
METHODS = (*old.METHODS, "pure", "special", "rustfast", "cppfast")
HIA = ("base", "changed", "pure", "special")
ROUNDS, REPS, N, SEEDS, HEADER, WORKLOADS, COMMIT = (
    old.ROUNDS,
    old.REPS,
    old.N,
    old.SEEDS,
    old.HEADER,
    old.WORKLOADS,
    old.COMMIT,
)
ORDER = [
    [(index + shift) % 8 for index in [0, 1, 7, 2, 6, 3, 5, 4]] for shift in range(8)
]
STREAMS = [
    "a6b94f6fe90b06e473ad2e90a8183e817e2fb2aac0518bc90a35a835caeea59b",
    "83d4bb14d6a8badba6e40b1d6831e2067f16bae436a2dd66692e01576ac36ac5",
]


def verify_link(bench, files, symtext, assembly):
    report = old.verify_link(bench, old_maps, symtext, assembly)
    start, code = old.disassembled_text(assembly)
    (abort,) = re.findall(r"^([a-f0-9]+) <abort@plt>:$", assembly, re.M)
    defs = {
        name: (int(addr, 16), int(size, 16))
        for addr, size, name in re.findall(
            r"^([a-f0-9]+) ([a-f0-9]+) T (\w+)$", symtext, re.M
        )
    }
    for case, entry in INTERFACES.items():
        for method in METHODS[4:]:
            key = method + "_" + entry
            addr, size = defs[key]
            report["entries_bytes"][key] = size
            if method not in HIA:
                continue
            obj = files[f"cases/{case}.{method}.o"]
            new = bytearray(old.text_section(obj, 1)[1])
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
    return report


def build(tmp, files, rustc):
    guard(
        platform.system() == "Linux" and platform.machine() == "x86_64",
        "Linux x86-64 only",
    )
    env = {"PATH": "/usr/bin:/bin", "LC_ALL": "C", "TMPDIR": str(tmp), "HOME": str(tmp)}
    commands = []
    for name, data in files.items():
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
        "g++", *"-O3 -std=c++17 -march=native -fno-lto -c kernels.cpp -o cpp.o".split()
    )
    tool(
        "rustc",
        *"--edition=2021 --crate-name kernels --crate-type lib --emit=obj -C opt-level=3 -C target-cpu=native -C panic=abort -C codegen-units=1 -C overflow-checks=no kernels.rs -o rust.o".split(),
    )
    tool(
        "g++", *"-O3 -std=c++17 -march=native -fno-lto -c same.cpp -o cppfast.o".split()
    )
    tool(
        "rustc",
        *"--edition=2021 --crate-name same --crate-type lib --emit=obj -C opt-level=3 -C target-cpu=native -C panic=abort -C codegen-units=1 -C overflow-checks=no same.rs -o rustfast.o".split(),
    )
    objects = ["cppfast.o", "rustfast.o"]
    for case, entry in INTERFACES.items():
        for variant in HIA:
            key = variant + "_" + entry
            out = key + ".o"
            source = (
                f"cases/{case}/{variant}.o"
                if variant in METHODS[:2]
                else f"cases/{case}.{variant}.o"
            )
            tool(
                "objcopy",
                "--redefine-sym",
                entry + "=" + key,
                source,
                out,
            )
            guard(
                old.text_section((tmp / out).read_bytes(), 1)[1]
                == old.text_section(files[source], 1)[1],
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
        "commit": COMMIT,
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
                info["trials"].append(
                    {
                        "trial": trial,
                        "pinned_cpu": cpu,
                        "load_before": before,
                        "load_after": after,
                        "stream_sha256": data[trial][1]["stream_sha256"],
                        "stdout_sha256": sha(result.stdout),
                        "exit": result.returncode,
                    }
                )
                for line in records:
                    print(str(trial) + "," + line, file=raw)
                raw.flush()
        info["csv_sha256"] = sha((dest / "raw.csv").read_bytes())
        (dest / "raw.csv.gz").write_bytes(
            gzip.compress((dest / "raw.csv").read_bytes(), mtime=0)
        )
        (dest / "raw.csv").unlink()
        (dest / "build.json").write_text(dump(info))


def validate_rows(raw, data):
    guard(raw.startswith(HEADER + "\n"), "CSV header")
    lines = iter(csv.reader(io.StringIO(raw.split("\n", 1)[1])))
    records, outputs = {}, []
    for trial, (_, batch) in enumerate(data):
        contents = []
        for r in range(ROUNDS):
            for j in range(len(REPS)):
                t = (j + r + 3 * trial) % len(REPS)
                spec = batch["tasks"][t]
                for rank, method in enumerate(ORDER[(r + t + trial) % 8]):
                    row = next(lines, None)
                    guard(row and len(row) == 16, "missing or malformed row")
                    guard(
                        row[:6]
                        == list(map(str, (trial, r, t, rank, method, spec["calls"]))),
                        "schedule",
                    )
                    guard(row[8:] == spec["terminal"], "terminal")
                    wall, cpu = map(int, row[6:8])
                    guard(wall > 0 and cpu > 0, "invalid time")
                    records[trial, r, t, method] = wall, cpu
                    contents.append(",".join(row[1:]) + "\n")
        outputs.append(sha("".join(contents).encode()))
    guard(next(lines, None) is None, "trailing data")
    return records, outputs


def summarize(records, trials):
    out = {}
    for t, task in enumerate(WORKLOADS):
        n = N * REPS[t]
        groups = [
            [records[s, r, t, m] for s in trials for r in range(ROUNDS)]
            for m in range(8)
        ]
        stats = {}
        for m, values in zip(METHODS, groups):
            stats[m] = {
                "n": len(values),
                "wall_ns_per_call": old.describe([wall / n for wall, cpu in values]),
                "thread_ns_per_call": old.describe([cpu / n for wall, cpu in values]),
                "wall_gt_110pct_cpu": sum(w * 10 > c * 11 for w, c in values),
            }
        ratios = {}
        for a, b in [(x, y) for x in (4, 5) for y in (0, 1, 2, 3, 6, 7)] + [(5, 4)]:
            key = METHODS[a] + "_over_" + METHODS[b]
            aligned = list(zip(groups[a], groups[b]))
            ratios[key] = {
                label: {
                    "n_faster": sum(x[i] < y[i] for x, y in aligned),
                    **old.describe([x[i] / y[i] for x, y in aligned]),
                }
                for i, label in enumerate(("wall", "thread"))
            }
        out[task] = {"per_method": stats, "paired_ratios": ratios, "calls_per_block": n}
    return out


def negative_checks(files, raw, data):
    controls = {}

    def reject(name, func, reason):
        try:
            func()
        except ValueError as e:
            guard(str(e) == reason, "unexpected rejection")
            controls[name] = reason
            return
        raise ValueError("negative control accepted " + name)

    key = "cases/LOOP/changed.o"
    bad = bytearray(files[key])
    bad[64] ^= 1
    reject(
        "object_byte",
        lambda: old.mappings({**files, key: bytes(bad)}),
        "object identity",
    )
    reject(
        "plan_swap",
        lambda: old.mappings(
            {**files, "cases/FLOW/base.plan": files["cases/FLOW/changed.plan"]}
        ),
        "object identity",
    )
    lines = raw.splitlines()
    for col, replacement, reason in (
        (3, "1", "schedule"),
        (4, "1", "schedule"),
        (6, "0", "invalid time"),
        (8, "bad", "terminal"),
    ):
        row = lines[1].split(",")
        row[col] = replacement
        reject(
            "changed_" + HEADER.split(",")[col],
            lambda: validate_rows(raw.replace(lines[1], ",".join(row), 1), data),
            reason,
        )
    reject(
        "dropped_last_block",
        lambda: validate_rows("\n".join(lines[:-1]), data),
        "missing or malformed row",
    )
    reject(
        "duplicated_last_block",
        lambda: validate_rows(raw + lines[-1] + "\n", data),
        "trailing data",
    )
    return controls


def verify(dest, files, data):
    guard([batch["stream_sha256"] for _, batch in data] == STREAMS, "matched inputs")
    raw = gzip.decompress((dest / "raw.csv.gz").read_bytes())
    evidence = json.loads((dest / "build.json").read_text())
    guard(
        evidence["inputs_manifest"] == MANIFEST and evidence["commit"] == COMMIT,
        "inputs",
    )
    guard(
        sha(raw) == evidence["csv_sha256"]
        and sha((dest / "symbols.txt").read_bytes()) == evidence["symbols_sha256"]
        and sha(gzip.decompress((dest / "disassembly.txt.gz").read_bytes()))
        == evidence["asm_sha256"],
        "observed file",
    )
    linked = verify_link(
        None,
        files,
        (dest / "symbols.txt").read_text(),
        gzip.decompress((dest / "disassembly.txt.gz").read_bytes()).decode(),
    )
    guard(
        linked == {k: v for k, v in evidence["linked"].items() if k != "sha256"},
        "recorded relocation analysis",
    )
    records, outputs = validate_rows(raw.decode(), data)
    guard(
        len(evidence["trials"]) == 2
        and len({t["pinned_cpu"] for t in evidence["trials"]}) == 2,
        "two CPUs",
    )
    for t, x in enumerate(evidence["trials"]):
        guard(
            x["trial"] == t
            and x["exit"] == 0
            and x["stream_sha256"] == data[t][1]["stream_sha256"]
            and x["stdout_sha256"] == outputs[t],
            "trial receipts",
        )
    return {
        "schema": "v5-fixed-native-eight-way-v1",
        "commit": COMMIT,
        "build_sha256": sha((dest / "build.json").read_bytes()),
        "tasks_by_id": WORKLOADS,
        "methods_by_id": METHODS,
        "blocks": len(records),
        "timed_calls": sum(REPS) * N * len(METHODS) * ROUNDS * len(SEEDS),
        "wall_gt_110pct_cpu": sum(w * 10 > c * 11 for w, c in records.values()),
        "preflight_per_method_per_process": {
            "flow_edges": N,
            "loop_edges": 1032,
            "extra_only_rewritten": 8,
            "individual_workload_checks": sum(REPS) * N,
        },
        "negative_controls": negative_checks(files, raw.decode(), data),
        "batches": [batch for _, batch in data],
        "pooled": summarize(records, [0, 1]),
        "by_trial": [summarize(records, [s]) for s in range(2)],
    }


def main():
    p = argparse.ArgumentParser(description=__doc__)
    action = p.add_mutually_exclusive_group(required=True)
    action.add_argument("--verify", nargs="?", const="measurements", metavar="SUBDIR")
    action.add_argument("--run", metavar="NEW_SUBDIR")
    action.add_argument(
        "--check-build",
        action="store_true",
        help="rebuild only, compare hashes with original run",
    )
    p.add_argument(
        "--rustc",
        type=Path,
        help="trusted local rustc executable if outside /usr/bin or /bin",
    )
    args = p.parse_args()
    name = (
        "measurements"
        if args.check_build
        else args.run
        if args.run is not None
        else args.verify
    )
    guard(re.fullmatch(r"[A-Za-z0-9_-]+", name), "must use a subdirectory name here")
    dest = HERE / name
    guard(not dest.is_symlink(), "symlink")
    if args.run:
        guard(not dest.exists(), "output exists")
    elif not args.check_build:
        guard(args.rustc is None, "no compiler for verification")
    files = inputs()
    if args.check_build:
        recorded = json.loads((dest / "build.json").read_text())
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            built, _, _, _ = build(Path(tmp), files, args.rustc)
        guard(
            all(recorded[k] == v for k, v in built.items()),
            "compiler or binary differs",
        )
        print(dump(built["linked"]), end="")
        return
    data = [old.vectors(s) for s in SEEDS]
    guard([batch["stream_sha256"] for _, batch in data] == STREAMS, "input identity")
    if args.run:
        collect(dest, args.rustc, data, files)
    result = dump(verify(dest, files, data))
    if args.run:
        (dest / "observed.json.gz").write_bytes(gzip.compress(result.encode(), mtime=0))
    else:
        guard(
            gzip.decompress((dest / "observed.json.gz").read_bytes()).decode()
            == result,
            "recomputed analysis",
        )
    print(result, end="")


if __name__ == "__main__":
    main()
