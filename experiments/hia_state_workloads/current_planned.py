"""Compare one explicit checked v5 plan with the unchanged ordinary workloads."""
from collections import Counter
from itertools import permutations
import json
from math import ceil
import os
from pathlib import Path
import platform
import random
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
sys.path.insert(0, str(HERE))
import current
import plan as explicit_plan
from cases import LIMIT, STRIDES, datasets, digest, require

ARMS = ("hia", "hia_plan", "rust", "cpp")


def order():
    """All 24 permutations, once each, with no timing-dependent selection."""
    rows = list(permutations(ARMS))
    random.Random(20261228).shuffle(rows)
    return [list(row) for row in rows]


def schedule():
    return [(r, task, arm) for r, row in enumerate([list(ARMS), *order()], start=-1)
            for task in list(STRIDES)[::(-1 if r % 2 else 1)] for arm in row]


def sources():
    require(current.HERE == HERE and current.measure.HERE == HERE and
            Path(explicit_plan.__file__).resolve() == HERE / "plan.py", "driver provenance")
    result = current.measure.sources()
    result.update({name: digest((HERE / name).read_bytes())
                   for name in ("current.py", "current_planned.py", "plan.py")})
    require(result["tasks.hepta"] == explicit_plan.TASKS_SHA256, "unchanged original tasks required")
    return result


def planned_build(root, filename):
    from hepta.hia_agent_assembly import assemble_program
    from hepta.hia_machine_plan import preservation_checks
    from hepta import hia_program_native as native
    require(Path(native.__file__).resolve().parent == root / "hepta", "pinned compiler")
    raw = (HERE / "tasks.hepta").read_bytes()
    require(digest(raw) == explicit_plan.TASKS_SHA256, "unchanged original tasks required")
    checked = assemble_program(raw.decode("utf-8"), source_name="tasks.hepta")
    selected = explicit_plan.plan_for(checked)
    encoded = json.dumps(selected, sort_keys=True, separators=(",", ":"), ensure_ascii=False).encode()
    filename.with_suffix(".plan.json").write_bytes(encoded)
    checks = preservation_checks(selected, checked)
    result = native.build_program_machine(checked, filename, machine_plan=selected,
                                         foreign_buffer_exports=tuple((name, LIMIT) for name in STRIDES))
    filename.with_suffix(".receipt.json").write_text(json.dumps(result, sort_keys=True) + "\n")
    require(result["artifact_sha256"] == digest(filename.read_bytes()) and
            result["core_sha256"] == explicit_plan.CORE_SHA256 and
            result["machine_plan_sha256"] == digest(encoded) and
            result["implicit_profitability_optimizer_used"] is False, "planned result identity")
    require(all(check["checked"] is True for check in checks), "independent plan checks")
    direct = {key: result[key] for key in (
        "profile", "target", "kind", "artifact_bytes", "artifact_sha256", "core_sha256", "object_sha256",
        "implementation_sha256", "machine_text_sha256", "machine_text_bytes", "foreign_buffer_exports",
        "exports", "machine_plan_sha256", "claims", "function_frames")}
    return dict(direct=direct, machine_plan=selected, preservation_checks=checks)


def artifacts(stage):
    return {name: digest((stage / name).read_bytes()) for name in
            ["observe", *(arm + ".so" for arm in ARMS)]}


def check_controls(stage, logs):
    # Execute the original three-arm controls without changing their semantics.
    controls, negatives = current.check_controls(stage, logs)
    code, out, err = current.retained_command(
        [sys.executable, "-IB", HERE / "cases.py", stage / "hia_plan.so"],
        stage, logs, "controls-hia_plan", 45)
    controls["hia_plan"] = dict(exit=code, calls=int(out) if code == 0 else None,
                                stderr_sha256=digest(err), stderr_bytes=len(err))
    require(controls["hia_plan"] == dict(exit=0, calls=1068, stderr_bytes=0, stderr_sha256=digest(b"")),
            "planned borrowed ABI controls")
    for task in STRIDES:
        wrong = "wrong-" + task
        (stage / wrong).write_bytes(b"\0" * (2056 if task == "histogram" else 9))
        code, out, err = current.retained_command(
            ["./observe", task, "./hia_plan.so", "sample", wrong],
            stage, logs, "negative-" + task + "-hia_plan", 30)
        expected = "MISMATCH 984 0 1" if task == "histogram" else "MISMATCH 0 0 123"
        negatives.append([task, "hia_plan", code, err.decode("ascii").strip()])
        require(code == 71 and not out and negatives[-1][-1] == expected,
                "planned incorrect reference must fail with original diagnostic")
    return controls, negatives


def sample(stage, logs, round_id, task, arm):
    try:
        return current.sample(stage, logs, round_id, task, arm)
    except OSError:
        # retained_command has already kept the original launch failure receipt.
        return dict(failure="process launch", log=f"sample-{round_id + 1:02d}-{task}-{arm}")


def summarize(report):
    require(report["failures"] == 0 and report["post_run_verified"], "failed or incomplete run")
    require(tuple(report["arms"]) == ARMS and tuple(report["fields"]) == current.measure.FIELDS,
            "original observation fields and all four arms")
    require(report["order"] == order() and Counter(map(tuple, report["order"])) ==
            {row: 1 for row in permutations(ARMS)}, "all 24 balanced permutations")
    cells = {task: {arm: [] for arm in ARMS} for task in STRIDES}
    for row, expected in zip(report["runs"], schedule(), strict=True):
        r, task, arm, values = row
        require((r, task, arm) == expected and type(values) is list and
                all(type(value) is int and value >= 0 for value in values), "native observation")
        fields = dict(zip(current.measure.FIELDS, values, strict=True))
        data = report["datasets"][task]
        require(fields["chunks"] == data["chunks"] and fields["checked_bytes"] == data["reference_bytes"],
                "complete result comparison")
        require(fields["elapsed_ns"] > 0 and fields["peak_hwm_kib"] >= fields["ready_hwm_kib"] > 0 and
                fields["user_us"] + fields["system_us"] > 0, "time and resource observations")
        if r >= 0:
            cells[task][arm].append(fields)
    result = {}
    for task, arms in cells.items():
        result[task] = {}
        for arm, rows in arms.items():
            require(len(rows) == 24, "24 measured samples per arm")
            elapsed = sorted(row["elapsed_ns"] for row in rows)
            result[task][arm] = dict(samples=len(rows), median_ms=median(elapsed) / 1e6,
                p95_ms=elapsed[ceil(.95 * len(rows)) - 1] / 1e6,
                median_cpu_ms=median(row["user_us"] + row["system_us"] for row in rows) / 1e3,
                peak_hwm_kib=max(row["peak_hwm_kib"] for row in rows),
                major_faults=sum(row["major_faults"] for row in rows))
        ordinary = result[task]["hia"]["median_ms"]
        planned = result[task]["hia_plan"]["median_ms"]
        pairs = list(zip(arms["hia"], arms["hia_plan"], strict=True))
        result[task]["plan_effect"] = dict(median_time_ratio=planned / ordinary,
            median_reduction_percent=100 * (1 - planned / ordinary),
            paired_speedup_median=median(a["elapsed_ns"] / b["elapsed_ns"] for a, b in pairs),
            paired_plan_faster_rounds=sum(b["elapsed_ns"] < a["elapsed_ns"] for a, b in pairs),
            paired_rounds=len(pairs))
        for arm in ("rust", "cpp"):
            denominator = result[task][arm]["median_ms"]
            result[task][arm].update(hia_time_ratio=ordinary / denominator,
                                      planned_hia_time_ratio=planned / denominator)
    return result


def execute(root, output, commit, cpu, cpp):
    identity = current.admit(root, output, commit)
    require(ROOT == root, "planned producer's own checkout required")
    from benchmarks.hia_source_scan import run as base
    files, tree = base.snapshot(root, commit)
    source_hashes = sources()
    require(tree == identity["tree"], "source provenance")
    output.mkdir(mode=0o700, exist_ok=False)
    logs, stage = output / "logs", output / "stage"
    logs.mkdir(mode=0o700)
    stage.mkdir(mode=0o700)
    # Retain the stage on both success and failure, including exact corpus bytes.
    manifest = output / "source-files.json"
    manifest.write_text(json.dumps(files, sort_keys=True, separators=(",", ":")) + "\n")
    os.sched_setaffinity(0, {cpu})
    report = dict(schema="hepta.workloads.direct.current-planned.v1", commit=commit, tree=tree,
        source_checkout=identity, sources=source_hashes, source_files_sha256=digest(manifest.read_bytes()),
        cpu=next(line.split(":", 1)[1].strip() for line in Path("/proc/cpuinfo").read_text().splitlines()
                 if line.startswith("model name")), cpu_affinity=sorted(os.sched_getaffinity(0)),
        nice=os.getpriority(os.PRIO_PROCESS, 0), python=platform.python_version(), kernel=platform.release(),
        order=order(), fields=current.measure.FIELDS, arms=ARMS, runs=[], failures=0,
        status="RUNNING", post_run_verified=False, retained_stage="stage")

    def save():
        temporary = output / "results.next.json"
        with temporary.open("w") as stream:
            stream.write(json.dumps(report, sort_keys=True, separators=(",", ":")) + "\n")
            stream.flush()
            os.fsync(stream.fileno())
        temporary.replace(output / "results.json")

    save()
    try:
        report["build"] = current.build(root, stage, logs, cpp)
        report["build"]["planned"] = planned_build(root, stage / "hia_plan.so")
        require(report["build"]["direct"]["core_sha256"] == explicit_plan.CORE_SHA256,
                "ordinary and planned builds must have the same unchanged Core")
        report["artifacts"] = artifacts(stage)
        report["controls"], report["negative_controls"] = check_controls(stage, logs)
        report["datasets"] = datasets(root, files, stage)
        save()
        print("All four original ABI controls and complete current-corpus references passed", flush=True)
        for round_id, task, arm in schedule():
            value = sample(stage, logs, round_id, task, arm)
            report["runs"].append([round_id, task, arm, value])
            report["failures"] += int(isinstance(value, dict))
            save()
            if len(report["runs"]) % 8 == 0 and round_id in (-1, 5, 11, 17, 23):
                print("completed round", round_id, "failures", report["failures"], flush=True)
        for task, info in report["datasets"].items():
            for suffix, key in ((".in", "sha256"), (".ref", "reference_sha256")):
                require(digest((stage / (task + suffix)).read_bytes()) == info[key], "corpus changed")
        require(artifacts(stage) == report["artifacts"], "timed binaries changed")
        ordinary = current.measure.direct_build(root, stage / "repeat-hia.so")
        planned = planned_build(root, stage / "repeat-hia_plan.so")
        require(ordinary == report["build"]["direct"] and planned == report["build"]["planned"] and
                (stage / "repeat-hia.so").read_bytes() == (stage / "hia.so").read_bytes() and
                (stage / "repeat-hia_plan.so").read_bytes() == (stage / "hia_plan.so").read_bytes(),
                "both HIA builds must repeat byte for byte")
        require(digest((stage / "hia_plan.plan.json").read_bytes()) == planned["direct"]["machine_plan_sha256"],
                "emitted plan changed")
        require(base.snapshot(root, commit) == (files, tree) and current.admit(root, output, commit) == identity and
                sources() == source_hashes and os.sched_getaffinity(0) == {cpu} and
                digest(manifest.read_bytes()) == report["source_files_sha256"], "source, driver or affinity changed")
        report["post_run_verified"] = True
        report["summary"] = summarize(report)
        report["status"] = "PASS"
        save()
    except BaseException as error:
        report.update(status="FAIL", failure_type=type(error).__name__, failure=str(error))
        save()
        raise
    print(json.dumps(report["summary"], sort_keys=True), flush=True)


if __name__ == "__main__":
    args = current.arguments()
    execute(args.source.resolve(), args.out.resolve(), args.commit, args.cpu, args.cpp)
