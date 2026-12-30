"""Finite Linux x86-64 behavior check. Only execute the four pinned benchmark objects.

Run with python -IB numeric.py CHECKOUT TRUSTED_BIN > observed.json
Then compare observed.json with numeric.json. TRUSTED_BIN contains hia-x64.
"""
from hashlib import sha256
import json
from pathlib import Path
import platform
import re
import resource
import struct
import subprocess
import sys
from tempfile import TemporaryDirectory

HERE = Path(__file__).resolve().parent
REPORT = "cbf168034e91f6f50acdc38c074d7285bd8682824c2093d2ba8803a8289775a1"
LAUNCHER = "f7cf410f37e742b1597c956464b2ee1c65693f922b8a02d30afa981e5db09c74"
COMMANDS = "79d13246c5427d28287f90e875a3dfa1304964f620b377e202b97846a2335e02"
# Each tuple gives the mathematical operation and whether to add large boundary cases.
SUBJECTS = {
    "c_stb_div_floor-before.hepta": ("floor", False),
    "floor_reference.hepta": ("floor", True),
    "c_stb_mod_eucl-before.hepta": ("mod", False),
    "c_stb_mod_eucl-after.hepta": ("mod", True),
}
MIN, MAX = -(1 << 31), (1 << 31) - 1
EDGES = (MIN, MIN + 1, -(1 << 30), -65537, -256, -65, -3, -2, -1, 0, 1, 2, 3,
         65, 256, 65537, 1 << 30, MAX - 1, MAX)
SMALL = [(a, b) for a in range(-64, 65) for b in range(-64, 65) if b]
EXTRA = [(a, b) for a in EDGES for b in EDGES if b and (a, b) != (MIN, -1)
         and (abs(a) > 64 or abs(b) > 64)]

# The child takes no input. It emits (actual, independent widened C reference)
# pairs in a fixed order. All potentially large intermediate values use int64_t.
CALLER = r'''
#include <stdint.h>
#include <stdio.h>
extern int32_t target(int32_t a, int32_t b);

static int one(int32_t a, int32_t b) {
    if (!b || (a == INT32_MIN && b == -1)) return 1;
    int64_t x = a, y = b, r = x % y;
#if FLOOR
    int64_t expected = x / y;
    if (r && ((x < 0) != (y < 0))) --expected;
#else
    int64_t expected = r < 0 ? r + (y < 0 ? -y : y) : r;
#endif
    if (expected < INT32_MIN || expected > INT32_MAX) return 2;
    int32_t values[2] = {target(a, b), (int32_t)expected};
    return fwrite(values, sizeof(values), 1, stdout) != 1;
}

int main(void) {
    for (int a = -64; a <= 64; ++a)
        for (int b = -64; b <= 64; ++b)
            if (b && one(a, b)) return 3;
#if EXTENDED
    const int32_t extra[][2] = { @EXTRA@ };
    for (size_t i = 0; i < sizeof(extra) / sizeof(*extra); ++i)
        if (one(extra[i][0], extra[i][1])) return 4;
#endif
    return fflush(stdout) != 0;
}
'''


def require(cond, detail):
    if not cond:
        raise ValueError(detail)


def digest(raw):
    return sha256(raw).hexdigest()


def pinned(path, want):
    require(path.is_file() and not path.is_symlink(), path)
    raw = path.read_bytes()
    require(digest(raw) == want, ("input digest", path))
    return raw


def source_pair(folder, row):
    raw = pinned(folder / row["name"], row["v1_sha256"])
    short = raw.replace(b"hia-asm.v1 ", b"hia-asm.v2 ", 1)
    short = re.sub(rb"block b0\([^)]*\)", b"block b0(*)", short)
    short = re.sub(rb'const\(\) \{"value":([0-9]+)\}', rb'const \1', short)
    require(digest(short) == row["v2_sha256"], "short spelling digest")
    return raw, short


def run(work, argv, data=b"", timeout=20):
    proc = subprocess.run(argv, input=data, capture_output=True, cwd=work, timeout=timeout,
                          env={"PATH": "/usr/bin:/bin", "LC_ALL": "C", "TMPDIR": str(work)})
    require(proc.returncode == 0 and not proc.stderr, (argv, proc.returncode, proc.stderr[:180]))
    return proc.stdout


def assemble_all(folder, tools, work):
    # Bind the report, all trusted commands, all source spellings and all object
    # bytes before the first native subject can run. No arbitrary file argument.
    rows = json.loads(pinned(HERE / "result.json", REPORT))["programs"]
    require(len(rows) == len(SUBJECTS) and {r["name"] for r in rows} == set(SUBJECTS), "inventory")
    pinned(tools / "hia-x64", LAUNCHER)
    for line in pinned(tools / "commands.sha256", COMMANDS).decode().splitlines():
        expected, name = line.split("  ")
        pinned(tools / name, expected)
    products = {}
    for row in rows:
        name = row["name"]
        pair = [run(work, [tools / "hia-x64", "v6-elf"], raw, 200)
                for raw in source_pair(folder, row)]
        require(pair[0] == pair[1] and len(pair[0]) == row["native_bytes"]
                and digest(pair[0]) == row["native_v1_v2_same_sha256"], ("object identity", name))
        products[name] = pair
    return products


def numeric(work, products):
    # Historical versions see a deliberately small overflow-free grid. No
    # historical intermediate-overflow control is executed in this experiment.
    require(len(set(SMALL + EXTRA)) == len(SMALL + EXTRA), "case overlap")
    require(all(b and (a, b) != (MIN, -1) for a, b in SMALL + EXTRA), "excluded case")
    extra = ",".join(f"{{{a},{b}}}" for a, b in EXTRA)
    caller = CALLER.replace("@EXTRA@", extra).encode("ascii")
    (work / "caller.c").write_bytes(caller)
    cc = "/usr/bin/gcc"
    rows, common = [], {}
    for name, (op, extended) in SUBJECTS.items():
        cases = SMALL + EXTRA if extended else SMALL
        truth = [a // b if op == "floor" else a % abs(b) for a, b in cases]
        outputs = []
        for spelling, obj in zip(("v1", "v2"), products[name], strict=True):
            (work / "subject.o").write_bytes(obj)
            run(work, [cc, "-std=c11", "-O2", "-Wall", "-Wextra", "-Werror",
                       "-fno-optimize-sibling-calls", "-fPIE", "-pie",
                       "-Wl,-z,noexecstack,-z,relro,-z,now,--build-id=none",
                       f"-DFLOOR={int(op == 'floor')}", f"-DEXTENDED={int(extended)}",
                       "caller.c", "subject.o", "-o", "caller"])
            raw = run(work, [work / "caller"], timeout=10)
            require(len(raw) == 8 * len(cases), "complete child output")
            outputs.append(raw)
            for i, (actual, reference) in enumerate(struct.iter_unpack("<ii", raw)):
                require(actual == reference == truth[i],
                        (name, spelling, cases[i], actual, reference, truth[i]))
        require(outputs[0] == outputs[1], "spelling mismatch")
        same = outputs[0][:8 * len(SMALL)]
        require(common.setdefault(op, same) == same, "before and repaired disagree on safe grid")
        rows.append({"name": name, "op": op, "object_sha256": digest(products[name][0]),
                     "cases_per_spelling": len(cases), "calls": len(cases) * 2,
                     "v1_v2_actual_and_c_reference_le_i32_sha256": digest(outputs[0])})
    return {"schema": "hepta.hia.experiment.v6-numeric.v1", "bridge_report_sha256": REPORT,
            "integrated_command_sha256": LAUNCHER, "commands_manifest_sha256": COMMANDS,
            "caller_source_sha256": digest(caller), "cpu_abi": "Linux x86-64 SysV",
            "caller_compiler": run(work, [cc, "--version"]).decode().splitlines()[0],
            "linker": run(work, ["/usr/bin/ld", "--version"]).decode().splitlines()[0],
            "safe_grid_per_spelling": len(SMALL), "extra_repaired_only_per_spelling": len(EXTRA),
            "ordered_cases_le_i32_sha256": digest(b"".join(struct.pack("<ii", *v) for v in SMALL + EXTRA)),
            "objects_matched_before_execution": 8, "native_children": 8,
            "total_target_calls": sum(row["calls"] for row in rows), "mismatches": 0,
            "full_domain_proved": False, "trapping_paths_tested": False, "programs": rows}


def main():
    require(len(sys.argv) == 3 and sys.platform == "linux" and platform.machine() == "x86_64",
            "usage on Linux x86-64: numeric.py CHECKOUT TRUSTED_BIN")
    resource.setrlimit(resource.RLIMIT_CORE, (0, 0))
    root, tools = (Path(value).resolve(strict=True) for value in sys.argv[1:])
    with TemporaryDirectory(dir=HERE) as tmp:
        work = Path(tmp)
        images = assemble_all(root / "benchmarks/hia_upstream_factorial", tools, work)
        print(json.dumps(numeric(work, images), indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
