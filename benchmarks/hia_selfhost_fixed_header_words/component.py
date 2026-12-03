"""Frozen component comparison; this does not admit a native cold release.

Both arms compile the same two complete compiler sources. Every measurement
uses the unchanged selfhost child and validates the entire emitted image.
"""
from __future__ import annotations

import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import statistics
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT))


def pin(path):
    path = Path(path)
    raw = path.read_bytes()
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def write(path, value):
    Path(path).write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--baseline-source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    args.output.mkdir(parents=True, exist_ok=False)
    began = time.monotonic_ns()
    report = {"schema": "hia.selfhost.fixed-header-words.component-observation.v1",
              "status": "HOLD", "rows": [], "preparation": [],
              "whole_cold_qualification_claimed": False,
              "deployment": "not-executed", "model_calls": "not-executed",
              "authoring_cost": "unknown; not recorded as zero"}
    try:
        from tools.qualify_hia_selfhost import build_seed, compile_stage

        plan_path = ROOT / "docs/HIA_SELFHOST_FIXED_HEADER_WORDS_COMPONENT_PLAN_20261203.json"
        plan = json.loads(plan_path.read_bytes())
        if plan["blocks"] != 8 or plan["order"] != ["baseline", "candidate", "candidate", "baseline"]:
            raise ValueError("unregistered schedule")
        if pin(__file__) != plan["driver"]:
            raise ValueError("measurement driver differs from its frozen plan")
        for rel, expected in plan["unchanged_observers"].items():
            if pin(ROOT / rel) != expected:
                raise ValueError("original observer bytes changed: " + rel)
        inputs = {"baseline-source": args.baseline_source.read_bytes(),
                  "candidate-source": (ROOT / "examples/hia_bootstrap/selfhost.hepta").read_bytes()}
        for name, raw in inputs.items():
            if {"bytes": len(raw), "sha256": sha256(raw).hexdigest()} != plan["inputs"][name]["source"]:
                raise ValueError("unregistered input: " + name)
        report["plan"] = {"path": str(plan_path), **pin(plan_path)}
        report["host"] = {"hostname": platform.node(), "uname": list(platform.uname()),
                          "python": sys.version, "python_path": str(Path(sys.executable).resolve()),
                          "python_executable": pin(Path(sys.executable).resolve()),
                          "affinity": sorted(os.sched_getaffinity(0)),
                          "loadavg_start": list(os.getloadavg()),
                          "physical_hardware_identity_asserted": False}
        cpuinfo = Path("/proc/cpuinfo").read_text()
        report["host"]["cpu_models"] = sorted({line.split(":", 1)[1].strip() for line in cpuinfo.splitlines()
                                                 if line.startswith("model name")})
        for name in ("cpu.max", "cpu.stat"):
            path = Path("/sys/fs/cgroup") / name
            report["host"]["cgroup_" + name] = path.read_text() if path.is_file() else None
        for rel, expected in plan["candidate_source_files"].items():
            if pin(ROOT / rel) != expected:
                raise ValueError("frozen candidate source differs: " + rel)
        source_before = {rel: pin(ROOT / rel) for rel in plan["source_files"]}
        images = {}
        for arm in ("baseline", "candidate"):
            folder = args.output / ("prepare-" + arm)
            folder.mkdir()
            before = time.monotonic_ns()
            raw = inputs[arm + "-source"]
            seed, seed_receipt = build_seed(folder, source=raw)
            first, first_receipt = compile_stage(folder, "B1", seed, raw, image_format="seed-shared")
            second, second_receipt = compile_stage(folder, "B2", first, raw)
            expected = plan["inputs"][arm + "-source"]["expected_image"]
            if first.read_bytes() != second.read_bytes() or pin(second) != expected:
                raise ValueError("native fixed point differs: " + arm)
            images[arm] = second
            report["preparation"].append({"arm": arm, "wall_ns": time.monotonic_ns() - before,
                "image": {"path": str(second), **pin(second)},
                "seed": {"path": str(seed), **pin(seed)},
                "B1_native_elapsed_ns": first_receipt["native_elapsed_ns"],
                "B2_native_elapsed_ns": second_receipt["native_elapsed_ns"],
                "seed_receipt": pin(folder / "B0.receipt.json"),
                "whole_cold_qualification_claimed": False})
        # These complete-output checks are separate from the 64 timed rows.
        # Nonzero initial workspace bytes exercise the private zero-high-word
        # invariant under exactly the same public workspace and child limits.
        report["workspace_controls"] = []
        dirty_cases = args.output / "workspace-controls"
        dirty_cases.mkdir()
        for fill in plan["workspace_preflight"]["fills"]:
            for arm in ("baseline", "candidate"):
                for name in plan["input_order"]:
                    case = f"workspace-{fill:02x}-{arm}-{name}"
                    image, receipt = compile_stage(dirty_cases, case, images[arm],
                                                   inputs[name], workspace_fill=fill)
                    if (pin(image) != plan["inputs"][name]["expected_image"]
                            or image.read_bytes() != images[name.split("-", 1)[0]].read_bytes()
                            or receipt["limits"] != plan["original_child_limits"]):
                        raise ValueError("nonzero workspace result differs: " + case)
                    report["workspace_controls"].append({"case": case, "arm": arm,
                        "input": name, "workspace_fill": fill, "image": pin(image),
                        "receipt": pin(dirty_cases / (case + ".receipt.json"))})
        if len(report["workspace_controls"]) != plan["workspace_preflight"]["calls"]:
            raise ValueError("incomplete nonzero workspace controls")
        measurement_started = time.monotonic_ns()
        cases = args.output / "measurements"
        cases.mkdir()
        for block in range(plan["blocks"]):
            for position, arm in enumerate(plan["order"]):
                for name in plan["input_order"]:
                    case = f"block-{block:02d}-position-{position}-{arm}-{name}"
                    started = time.monotonic_ns()
                    image, receipt = compile_stage(cases, case, images[arm], inputs[name])
                    if (pin(image) != plan["inputs"][name]["expected_image"]
                            or image.read_bytes() != images[name.split("-", 1)[0]].read_bytes()):
                        raise ValueError("compiled bytes differ: " + case)
                    if receipt["limits"] != plan["original_child_limits"]:
                        raise ValueError("original child limits differ: " + case)
                    row = {"block": block, "position": position, "arm": arm, "input": name,
                           "case": case, "native_elapsed_ns": receipt["native_elapsed_ns"],
                           "child_wall_elapsed_ns": receipt["wall_elapsed_ns"],
                           "observed_call_wall_ns": time.monotonic_ns() - started,
                           "image": pin(image), "receipt": pin(cases / (case + ".receipt.json"))}
                    report["rows"].append(row)
                    with (args.output / "ROWS.jsonl").open("a") as stream:
                        stream.write(json.dumps(row, sort_keys=True) + "\n")
                    print(json.dumps({"case": case, "native_elapsed_ns": row["native_elapsed_ns"],
                                      "full_output_match": True}), flush=True)
        report["measurement_wall_ns"] = time.monotonic_ns() - measurement_started
        expected_count = plan["blocks"] * len(plan["order"]) * len(plan["input_order"])
        if len(report["rows"]) != expected_count:
            raise ValueError("incomplete original measurement schedule")
        if source_before != {rel: pin(ROOT / rel) for rel in plan["source_files"]}:
            raise ValueError("source bytes changed during measurement")
        if (pin(plan_path) != {k: report["plan"][k] for k in ("bytes", "sha256")}
                or pin(args.baseline_source) != plan["inputs"]["baseline-source"]["source"]):
            raise ValueError("frozen plan or baseline input changed during measurement")
        for arm, path in images.items():
            if pin(path) != plan["inputs"][arm + "-source"]["expected_image"]:
                raise ValueError("compiler changed during measurement")
        report["source_before_and_after"] = source_before
        report["aggregates"] = {}
        for name in plan["input_order"]:
            values = {arm: [row["native_elapsed_ns"] for row in report["rows"]
                            if row["arm"] == arm and row["input"] == name]
                      for arm in ("baseline", "candidate")}
            report["aggregates"][name] = {
                arm: {"count": len(v), "mean_ns": statistics.mean(v),
                      "median_ns": statistics.median(v), "min_ns": min(v), "max_ns": max(v)}
                for arm, v in values.items()}
            report["aggregates"][name]["candidate_to_baseline_mean_ratio"] = (
                statistics.mean(values["candidate"]) / statistics.mean(values["baseline"]))
        report["host"]["loadavg_end"] = list(os.getloadavg())
        report["status"] = "ALL_FROZEN_COMPONENT_CALLS_AND_COMPLETE_OUTPUTS_PASS"
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error),
                           "traceback": traceback.format_exc()}
        raise
    finally:
        report["total_observed_wall_ns"] = time.monotonic_ns() - began
        write(args.output / "REPORT.json", report)


if __name__ == "__main__":
    main()
