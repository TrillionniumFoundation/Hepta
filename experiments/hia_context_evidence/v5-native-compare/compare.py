"""Two-process, seven-workload x86-64 comparison of four fixed implementations."""

import argparse
import csv
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import re
import statistics
import struct
import subprocess
import tempfile

HERE = Path(__file__).resolve().parent
MANIFEST = "fce461d4d01c90444257f1edcf0e7058f6f69c423a1d0c455ce17a2a93bfd7e4"
COMMIT = "1f4cca1f35bd5ee2b93d5c3d8b9e92b676192636"
WORKLOADS = (
    "left8",
    "helper8",
    "mixed8",
    "mixed1",
    "loop0_7",
    "loop24_63",
    "loop128_191",
)
METHODS = ("base", "changed", "rust", "cpp")
INTERFACES = {"FLOW": "choose", "LOOP": "fold"}
ROUNDS, N, REPS = 16, 8192, [128, 128, 128, 128, 32, 4, 1]
ORDER = [[0, 1, 3, 2], [1, 2, 0, 3], [2, 3, 1, 0], [3, 0, 2, 1]]
SEEDS = (0x6A09E667F3BCC909, 0xBB67AE8584CAA73B)
U32 = 2**32 - 1
U64 = 2**64 - 1
HEADER = "trial,round,task,rank,method,calls,wall_ns,cpu_ns,lane0,lane1,lane2,lane3,lane4,lane5,lane6,lane7"


def guard(test, label):
    if not test:
        raise ValueError(label)


def sha(x):
    return hashlib.sha256(x).hexdigest()


def dump(o):
    return json.dumps(o, sort_keys=True, indent=2) + "\n"


def frozen():
    manifest = (HERE / "INPUTS.sha256").read_bytes()
    guard(sha(manifest) == MANIFEST, "manifest")
    snapshot = {}
    for line in manifest.decode().splitlines():
        checksum, name = line.split("  ")
        path = HERE / name
        guard(path.is_file() and not path.is_symlink() and path.resolve() == path, name)
        data = path.read_bytes()
        guard(sha(data) == checksum, "digest: " + name)
        snapshot[name] = data
    return snapshot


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


def mappings(files):
    result = {}
    for case, name in INTERFACES.items():
        prefix = "cases/" + case + "/"
        core = set()
        for method in METHODS[:2]:
            key = prefix + method
            m = json.loads(files[key + ".json"])
            i = m["identity"]
            obj = files[key + ".o"]
            guard(
                i["commit"] == COMMIT
                and sha(obj) == i["object_sha256"]
                and i["source_sha256"] == sha(files[prefix + "source.hepta"])
                and i["sidecar_sha256"] == sha(files[key + ".plan"]),
                "object identity",
            )
            core.add(i["core_sha256"])
            addr, text = text_section(obj, 1)
            guard(
                addr == 0
                and sha(text) == i["machine_text_sha256"]
                and text
                == b"".join(bytes.fromhex(it["hex"]) for it in m["instructions"]),
                "byte map",
            )
            exports = {f["name"]: f for f in m["functions"] if f["public"]}
            guard(list(exports) == [name], "public entry")
            result[method + "_" + name] = m, text, exports[name]
        guard(len(core) == 1, "different Core")
    return result


def splitmix(seed):
    state = seed
    while True:
        state = (state + 0x9E3779B97F4A7C15) & U64
        z = ((state ^ (state >> 30)) * 0xBF58476D1CE4E5B9) & U64
        z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & U64
        yield z ^ (z >> 31)


def vectors(seed):
    stream = bytearray()
    rand = splitmix(seed)
    checks = [
        (x | hi, b)
        for hi in [0, 0xFFFFFFFF00000000, 0x5555555500000000]
        for x in [0, 1, 2, 2**31 - 1, 2**31, U32 - 1, U32]
        for b in [0, 1, 2, 3, U64 - 1, U64]
    ]
    checks.extend((next(rand), next(rand)) for _ in range(N - len(checks)))
    for x, b in checks:
        ans = x + 1 if b & 1 else 2 * x + 2
        stream.extend(struct.pack("<QQQ", x, b, ans & U32))
    for n in list(range(1024)) + [
        65535,
        65536,
        92680,
        92681,
        92682,
        92683,
        100000,
        131071,
    ]:
        total = 0
        for k in range(n, 0, -1):
            if total + k <= U32:
                total += k
        stream.extend(struct.pack("<QQQ", (next(rand) & ~U32) | n, 0, total))
    flow = [(next(rand), next(rand)) for _ in range(N)]
    loop = [next(rand) for _ in range(N)]
    details, endings = [], bytearray()
    for task, reps in enumerate(REPS):
        output = [0] * 8
        row = {"task": WORKLOADS[task], "calls": N * reps}
        if task < 4:
            table = [
                (x, f | 1 if task == 0 else f & ~1 if task == 1 else f) for x, f in flow
            ]
            mask = 0 if task == 3 else 7
            row.update(left_per_table=sum(f & 1 for x, f in table), chains=mask + 1)
            for _ in range(reps):
                for j, (x, f) in enumerate(table):
                    slot = j & mask
                    v = x ^ output[slot]
                    output[slot] = (v + 1 if f & 1 else 2 * v + 2) & U32
        else:
            sizes = [(x & 7, 24 + x % 40, 128 + (x & 63))[task - 4] for x in loop]
            table = [((x & ~U32) | n, 0) for x, n in zip(loop, sizes)]
            row.update(loop_iterations=sum(sizes) * reps, accumulators=8)
            for j, n in enumerate(sizes):
                output[j & 7] += reps * (n * (n + 1) // 2)
        row["terminal"] = [f"{v:016x}" for v in output]
        details.append(row)
        for x, b in table:
            stream.extend(struct.pack("<QQ", x, b))
        endings.extend(struct.pack("<8Q", *output))
    stream.extend(endings)
    return bytes(stream), {
        "seed": f"{seed:016x}",
        "stream_sha256": sha(stream),
        "tasks": details,
    }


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


def verify_link(bench, maps, symtext, assembly):
    syms = {}
    for line in symtext.splitlines():
        match = re.fullmatch(r"([a-f0-9]+) ([a-f0-9]+) T (\w+)", line)
        if match:
            addr, size, name = match.groups()
            guard(name not in syms, "duplicate export")
            syms[name] = (int(addr, 16), int(size, 16))
    start, code = disassembled_text(assembly)
    if bench is not None:
        guard((start, code) == text_section(bench, 2), "objdump vs ELF")
    (abort,) = re.findall(r"^([a-f0-9]+) <abort@plt>:$", assembly, re.M)
    linked = {}
    for name, (m, blob, public) in maps.items():
        entry, size = syms[name]
        base = entry - public["offset"]
        locations = {f["name"]: base + f["offset"] for f in m["functions"]}
        locations["abort"] = int(abort, 16)
        new = bytearray(blob)
        targets = []
        for insn in m["instructions"]:
            if not (rel := insn.get("relocation")):
                continue
            offset, target = rel["offset"], rel["symbol"]
            guard(
                rel["addend"] == -4
                and rel["type"] == 4
                and offset == insn["pc"] + 1
                and new[offset - 1 : offset + 4] == b"\xe8\0\0\0\0",
                "unexpected call",
            )
            struct.pack_into("<i", new, offset, locations[target] - (base + offset + 4))
            targets.append(target)
        guard(
            sorted(targets)
            == ["__hia_native_fn_0", "__hia_native_fn_1", "abort", "abort"],
            "call set",
        )
        guard(
            start <= base
            and size == public["size"]
            and code[base - start : base - start + len(new)] == new,
            "linked text " + name,
        )
        linked[name] = {
            "calls": targets,
            "text_bytes": len(blob),
            "linked_text_sha256": sha(new),
            "original_object_sha256": m["identity"]["object_sha256"],
        }
    for work in ["work_flow", "work_loop"]:
        body = assembly.split("<" + work + ">:\n")[1].split("\n\n", 1)[0]
        calls = re.findall(r"\bcall\s+([^\n]+)", body)
        guard(
            len(calls) == 1 and re.fullmatch(r"r(?:[a-z0-9]+)", calls[0]),
            "indirect call: " + work,
        )
    sizes = {
        k: syms[k][1]
        for k in [m + "_" + f for m in METHODS for f in INTERFACES.values()]
    }
    return {
        **({"sha256": sha(bench)} if bench is not None else {}),
        "entries_bytes": sizes,
        "hia": linked,
        "indirect_calls_per_driver": 1,
    }


def build(tmp, files, maps, rustc):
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
    objects = []
    for case, entry in INTERFACES.items():
        for variant in METHODS[:2]:
            key = variant + "_" + entry
            out = key + ".o"
            tool(
                "objcopy",
                "--redefine-sym",
                entry + "=" + key,
                "cases/" + case + "/" + variant + ".o",
                out,
            )
            guard(
                text_section((tmp / out).read_bytes(), 1)[1] == maps[key][1],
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
    linked = verify_link((tmp / "bench").read_bytes(), maps, symbols, assembly)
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


def collect(dest, rustc, data, files, maps):
    cpus = sorted(os.sched_getaffinity(0))
    guard(len(cpus) >= 2, "requires two available CPUs")
    model = [
        line.split(":", 1)[1].strip()
        for line in Path("/proc/cpuinfo").read_text().splitlines()
        if line.startswith("model name")
    ]
    dest.mkdir()
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        info, assembly, symbols, env = build(Path(tmp), files, maps, rustc)
        info["host"] = {
            "cpu": sorted(set(model)),
            "logical_available": len(cpus),
            "python": platform.python_version(),
            "system": "Linux x86_64",
        }
        (dest / "disassembly.txt").write_text(assembly)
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
                for rank, method in enumerate(ORDER[(r + t + trial) % 4]):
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


def describe(values):
    p25, med, p75 = statistics.quantiles(values, n=4, method="inclusive")
    return {
        k: round(v, 6)
        for k, v in zip(
            ["p25", "median", "p75", "min", "max"],
            [p25, med, p75, min(values), max(values)],
        )
    }


def summarize(records, trials):
    out = {}
    for t, task in enumerate(WORKLOADS):
        n = N * REPS[t]
        groups = [
            [records[s, r, t, m] for s in trials for r in range(ROUNDS)]
            for m in range(4)
        ]
        stats = {}
        for m, values in zip(METHODS, groups):
            stats[m] = {
                "n": len(values),
                "wall_ns_per_call": describe([wall / n for wall, cpu in values]),
                "thread_ns_per_call": describe([cpu / n for wall, cpu in values]),
                "wall_gt_110pct_cpu": sum(w * 10 > c * 11 for w, c in values),
            }
        ratios = {}
        for a, b in ((1, 0), (0, 2), (0, 3), (1, 2), (1, 3)):
            key = METHODS[a] + "_over_" + METHODS[b]
            aligned = list(zip(groups[a], groups[b]))
            ratios[key] = {
                label: {
                    "n_faster": sum(x[i] < y[i] for x, y in aligned),
                    **describe([x[i] / y[i] for x, y in aligned]),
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
        "object_byte", lambda: mappings({**files, key: bytes(bad)}), "object identity"
    )
    reject(
        "plan_swap",
        lambda: mappings(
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
    raw = (dest / "raw.csv").read_bytes()
    evidence = json.loads((dest / "build.json").read_text())
    guard(
        evidence["inputs_manifest"] == MANIFEST and evidence["commit"] == COMMIT,
        "inputs",
    )
    guard(
        sha(raw) == evidence["csv_sha256"]
        and sha((dest / "symbols.txt").read_bytes()) == evidence["symbols_sha256"]
        and sha((dest / "disassembly.txt").read_bytes()) == evidence["asm_sha256"],
        "observed file",
    )
    linked = verify_link(
        None,
        mappings(files),
        (dest / "symbols.txt").read_text(),
        (dest / "disassembly.txt").read_text(),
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
        "schema": "v5-fixed-native-four-way-v1",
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
    files = frozen()
    maps = mappings(files)
    if args.check_build:
        recorded = json.loads((dest / "build.json").read_text())
        with tempfile.TemporaryDirectory(dir=HERE) as tmp:
            built, _, _, _ = build(Path(tmp), files, maps, args.rustc)
        guard(
            all(recorded[k] == v for k, v in built.items()),
            "compiler or binary differs",
        )
        print(dump(built["linked"]), end="")
        return
    data = [vectors(s) for s in SEEDS]
    if args.run:
        collect(dest, args.rustc, data, files, maps)
    result = dump(verify(dest, files, data))
    if args.run:
        (dest / "observed.json").write_text(result)
    else:
        guard((dest / "observed.json").read_text() == result, "recomputed analysis")
    print(result, end="")


if __name__ == "__main__":
    main()
