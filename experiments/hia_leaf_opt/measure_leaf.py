"""Paired workload timings, static body counts and exact oracle comparisons."""
import argparse
import json
import os
from pathlib import Path
import platform
import random
import re
import subprocess
import sys
import tempfile

HERE = Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
PREVIOUS = HERE.parent / "hia_state_workloads"
sys.path[:0] = [str(PROJECT), str(PREVIOUS)]
import measure as base
from cases import LIMIT, STRIDES, datasets, digest, require
from hepta.hia_agent_assembly import assemble_program
from hepta.hia_leaf_native import build_leaf
from hepta.hia_program_native import emit_program_machine

MODES = ("registers", "ranges", "compact")
ARMS = ("hia", *MODES, "cpp", "rust")
EXPORTS = tuple((name, LIMIT) for name in STRIDES)
PRIOR = "f7fcf356636910824e94932a78687709c3b9ea521f19acd5f7c9a3c77352e17a"


def sources():
    names = ("hia_leaf_facts.py", "hia_leaf_registers.py", "hia_leaf_native.py", "hia_program_native.py")
    return {name: digest((PROJECT / "hepta" / name).read_bytes()) for name in names}


def order():
    # 24 rounds. Each arm precedes each other arm four times.
    rng = random.Random(41165)
    rows = []
    for _ in range(4):
        batch = [[ARMS[(n+shift) % 6] for n in (0, 1, 5, 2, 4, 3)] for shift in range(6)]
        rng.shuffle(batch)
        rows.extend(batch)
    return rows


def counts(lib):
    summary = {}
    for i, task in enumerate(STRIDES):
        output = subprocess.check_output(["objdump", "--no-show-raw-insn", "-d",
                                          "--disassemble=__hia_native_fn_"+str(i), lib], text=True)
        rows = re.findall(r"^\s+[0-9a-f]+:\s+([^\n]+)", output, re.M)
        require(rows and rows[-1].startswith("ud2"), "complete private function")
        summary[task] = dict(instructions=len(rows), frame_references=sum("(%rbp)" in s for s in rows),
                             conditional_branches=sum(s.startswith("j") and not s.startswith("jmp") for s in rows),
                             jumps=sum(s.startswith("jmp") for s in rows))
    return summary


def artifacts(folder):
    result = base.artifacts(folder)
    for mode in MODES:
        result[mode+".so"] = digest((folder / (mode+".so")).read_bytes())
    return result


def verify_environment(prior, root):
    require(prior["sources"] == base.sources() and len(base.snapshot(root)) == 4644, "repository inputs")
    require(prior["cpu_affinity"] == sorted(os.sched_getaffinity(0)) and
            prior["nice"] == os.getpriority(os.PRIO_PROCESS, 0) and prior["kernel"] == platform.release()
            and prior["python"] == platform.python_version(), "host configuration")
    model = next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                 if line.startswith("model name"))
    require(model == prior["cpu"], "CPU model")


def measure(root, output):
    raw = (PREVIOUS / "results.json").read_bytes()
    require(digest(raw) == PRIOR, "prior baseline")
    prior = json.loads(raw)
    verify_environment(prior, root)
    require(not output.is_relative_to(root), "external outputs")
    output.mkdir(mode=0o700, exist_ok=False)
    program = assemble_program((PREVIOUS / "tasks.hepta").read_text(), source_name="tasks.hepta")
    data = dict(schema="hepta.leaf.workloads.v1", baseline_sha256=PRIOR, sources=sources(),
                driver_sha256=digest(Path(__file__).read_bytes()), rounds=order(), samples=[],
                arms=ARMS, fields=base.FIELDS, failures=0, cpu=prior["cpu"], kernel=prior["kernel"],
                nice=prior["nice"], affinity=prior["cpu_affinity"], images={})

    def save():
        raw = (json.dumps(data, separators=(",", ":"), sort_keys=True) + "\n").encode()
        (output / "results.json").write_bytes(raw)
        return digest(raw)

    with tempfile.TemporaryDirectory(dir=output) as stage:
        tmp = Path(stage)
        baseline = base.build(PROJECT, tmp)
        require(baseline == prior["build"] and base.artifacts(tmp) == prior["artifacts"],
                "original HIA, C++, Rust and observer artifact identity")
        data["build"] = baseline
        for mode in MODES:
            receipt = build_leaf(program, tmp / (mode+".so"), foreign_buffer_exports=EXPORTS, mode=mode)
            data["images"][mode] = receipt
        data["artifacts"] = artifacts(tmp)
        data["counts"] = {mode: counts(tmp / (mode+".so")) for mode in ("hia", *MODES)}
        data["controls"] = {arm: base.controls(tmp, arm) for arm in ARMS}
        save()
        require(all(data["controls"][a] == prior["controls"]["hia"] for a in ARMS), "native controls")
        files = base.snapshot(root)
        data["datasets"] = datasets(root, files, tmp)
        require(data["datasets"] == prior["datasets"], "independent full oracles")
        print("All controls and artifact checks passed", flush=True)
        for r, order_row in enumerate([ARMS, *data["rounds"]], start=-1):
            for task in list(STRIDES)[::(-1 if r % 2 else 1)]:
                for arm in order_row:
                    observed = base.sample(tmp, task, arm)
                    data["samples"].append([r, task, arm, observed])
                    data["failures"] += int(isinstance(observed, dict))
                    save()
            if r in (-1, 5, 11, 17, 23):
                print("completed round", r, "failures", data["failures"], flush=True)
        for mode in MODES:
            rebuilt = build_leaf(program, tmp / (mode+".repeat"), foreign_buffer_exports=EXPORTS, mode=mode)
            require(rebuilt == data["images"][mode] and
                    (tmp / (mode+".repeat")).read_bytes() == (tmp / (mode+".so")).read_bytes(),
                    "independent re-emission")
        require(artifacts(tmp) == data["artifacts"] and data["sources"] == sources() and
                data["driver_sha256"] == digest(Path(__file__).read_bytes()) and base.snapshot(root) == files
                and base.sources() == prior["sources"], "rechecked runs")
        for task, info in data["datasets"].items():
            require(digest((tmp / (task+".in")).read_bytes()) == info["sha256"] and
                    digest((tmp / (task+".ref")).read_bytes()) == info["reference_sha256"], "inputs")
        require(emit_program_machine(program, foreign_buffer_exports=EXPORTS).sha256 ==
                baseline["direct"]["object_sha256"], "ordinary profile unchanged")
        data["post_run_verified"] = True
    print("results.json", save(), flush=True)
    require(data["failures"] == 0, "native failure retained")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("source", "out"):
        parser.add_argument("--"+key, type=Path, required=True)
    args = parser.parse_args()
    measure(args.source.resolve(), args.out.resolve())
