"""One Linux x86-64 public-ABI comparison. Never chooses a plan or deploys code."""
import argparse
import ctypes as c
from contextlib import ExitStack
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import random
import statistics
import subprocess
import sys
import tempfile
import time

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_core_api import build_optimized_core_direct
from hepta.hia_native_differential import _pin_native_artifact
from hepta.hia_program_native import emit_program_machine
from hepta.hia_safe_core_loaded import bind_loaded_safe_core_artifact
from hepta.hia_safe_core_leaf_elf import PAIR_LAYOUT
from tools.qualify_hia_pair_select import build_pair

SOURCE = ROOT / "benchmarks/hia_checked_plan"
N, REPEAT, ROUNDS = 65536, 16, 20
U32 = c.c_uint32
Array = U32 * N


def run(*args):
    return subprocess.run(args, cwd=SOURCE, check=True, text=True, capture_output=True).stdout


def build_references(directory):
    # Standalone objects and identical shared-library link flags for the
    # reference kernels. Neither reference sees the timed loop.
    cmds = [
        ["gcc", "-std=c11", "-O3", "-fPIC", "-shared", "driver.c", "-o", "driver.so"],
        ["g++", "-std=c++17", "-O3", "-fPIC", "-c", "minimum.cpp", "-o", "cpp.o"],
        ["rustc", "--crate-type=lib", "--edition=2021", "-Copt-level=3", "-Cpanic=abort",
         "-Crelocation-model=pic", "--emit=obj", "minimum.rs", "-o", "rust.o"],
    ]
    for name in ("cpp", "rust"):
        cmds.append(["ld", "-shared", "-z", "noexecstack", name + ".o", "-o", name + ".so"])
    for cmd in cmds:
        run(*(str(directory / arg) if arg.endswith((".so", ".o")) else arg for arg in cmd))
    return cmds


def measure(directory, stack):
    commands = build_references(directory)
    program = assemble_program((SOURCE / "minimum.hepta").read_bytes())
    plan = json.loads((SOURCE / "plan.json").read_bytes())
    driver = c.CDLL(str(directory / "driver.so")).measure
    driver.argtypes = [c.c_void_p, c.POINTER(U32), c.POINTER(U32), c.c_size_t, c.c_size_t]
    driver.restype = c.c_uint64
    kernels, proofs, live, binaries, bindings = {}, {}, {}, {}, {}
    for name, choices in (("canonical", None), ("planned", plan), ("hia_pair", None)):
        path = directory / (name + ".so")
        start = time.monotonic()
        if name == "hia_pair":
            obj, result = build_pair(program, path)
            proof = result["validation"]
            extra = {k: v for k, v in result.items() if k != "validation"}
        else:
            receipt = build_optimized_core_direct(program, program, path, kind="shared",
                machine_validation="safe-core", machine_plan=choices)
            image = emit_program_machine(program, machine_plan=choices)
            obj = image.object_bytes
            proof = receipt["machine_validation"]
            extra = {"binding": receipt["binding"], "text_bytes": len(image.text_bytes),
                     "frames": dict(image.function_frames)}
        elapsed = time.monotonic() - start
        raw, _, fd = _pin_native_artifact(path)
        stack.callback(os.close, fd)
        bindings[name] = proof["image_binding"]
        if (sha256(obj).hexdigest() != proof["subject"]["object_sha256"]
                or sha256(raw).hexdigest() != proof["subject"]["final_image_sha256"]):
            raise RuntimeError("build and pinned snapshot differ")
        fn = c.CDLL("/proc/self/fd/" + str(fd), mode=os.RTLD_LOCAL | os.RTLD_NOW).calculate
        kernels[name] = fn
        live[name] = (obj, raw, "calculate", fd, fn)
        proofs[name] = {**extra, "profile": proof["profile"], "subject": proof["subject"],
                        "queries": [row["result"] for row in proof["obligations"]],
                        "build_and_check_seconds": elapsed}
        binaries[name] = sha256(raw).hexdigest()
    for name in ("cpp", "rust"):
        path = directory / (name + ".so")
        kernels[name] = c.CDLL(str(path)).calculate
        binaries[name] = sha256(path.read_bytes()).hexdigest()

    def observe():
        for name, args in live.items():
            layout = PAIR_LAYOUT if name == "hia_pair" else None
            observation = bind_loaded_safe_core_artifact(*args, artifact_layout=layout)
            if (observation["image_binding"] != bindings[name]
                    or not observation["exact_live_executable_bytes_observed"]):
                raise RuntimeError("loaded mapping differs from validated ELF")

    rng = random.Random(19311)
    x = Array(*(rng.getrandbits(32) for _ in range(N)))
    y = Array(*(rng.getrandbits(32) for _ in range(N)))
    a, b = Array(*(min(u, v) for u, v in zip(x, y))), Array(*(max(u, v) for u, v in zip(x, y)))
    rows = {}
    observe()
    for case, left, right in (("ordered", a, b), ("mixed", x, y)):
        samples = {name: [] for name in kernels}
        orders = []
        for turn in range(ROUNDS):
            if turn % len(kernels) == 0:
                names = list(kernels)
                rng.shuffle(names)
            order = names[turn % len(kernels):] + names[:turn % len(kernels)]
            orders.append(order)
            for name in order:
                elapsed = driver(kernels[name], left, right, N, REPEAT)
                if not elapsed:
                    raise RuntimeError("incorrect result or invalid clock: " + name)
                samples[name].append(elapsed / (N * REPEAT))
        rows[case] = {"ns_per_call": samples, "orders": orders,
                      "median_ns": {name: statistics.median(values) for name, values in samples.items()}}
    observe()
    return {"schema": "hepta.hia.checked-plan-minimum-observation.v2",
            "scope": "Out-of-line unsigned minimum, public C ABI, Linux x86-64. No adoption authority.",
            "checked_hia_live_rx_before_after": True, "reference_binaries_formally_verified": False,
            "proofs": proofs, "binary_sha256": binaries, "reference_commands": commands,
            "references": {tool: run(tool, "--version").splitlines()[0] for tool in ("rustc", "g++", "gcc", "ld")},
            "source_sha256": {p.name: sha256(p.read_bytes()).hexdigest() for p in
                              [SOURCE / n for n in ("minimum.hepta", "plan.json", "minimum.rs", "minimum.cpp", "driver.c")]},
            "machine": platform.machine(), "cpu": next((line.split(":", 1)[1].strip() for line in
                Path("/proc/cpuinfo").read_text().splitlines() if line.startswith("model name")), "unreported"),
            "pairs": N, "repetitions": REPEAT, "rounds": ROUNDS, "seed": 19311, "results": rows}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, required=True)
    options = parser.parse_args()
    with tempfile.TemporaryDirectory() as tmp, ExitStack() as cleanup:
        report = measure(Path(tmp).resolve(), cleanup)
    with options.output.open("x", encoding="utf-8") as stream:
        json.dump(report, stream, indent=2, sort_keys=True)
        stream.write("\n")
    print(json.dumps({case: data["median_ns"] for case, data in report["results"].items()}))
