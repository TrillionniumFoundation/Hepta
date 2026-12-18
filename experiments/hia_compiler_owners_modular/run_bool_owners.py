#!/usr/bin/env python3
"""Build two complete current HIA bool owners using the original admitted G3 chain.

Each owner retains its own original 20/10/3 process and 256 MiB address-space
budget. Source generation, source admission and aggregate request observation
remain explicit. The newly produced compiler images are not executed here.
"""
from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import time
import traceback

ROOT = Path(__file__).resolve().parents[2]


def run(chain_folder, chain_sha, output):
    start, cpu_start = time.monotonic_ns(), time.process_time_ns()
    child_start = resource.getrusage(resource.RUSAGE_CHILDREN)
    output = output.resolve()
    if output == ROOT or ROOT in output.parents:
        raise ValueError("bool owner output must be outside the repository")
    output.mkdir(parents=True, mode=0o700, exist_ok=False)
    sys.path.insert(0, str(ROOT))
    from experiments.hia_compiler_owners_modular import run_chain, boolean_selection
    observer, _transport, selection, _pipeline = run_chain.bootstrap(output)
    sources, captures = boolean_selection.current_sources(observer, selection, regenerate=True)
    pins, source_captures = run_chain.snapshot(observer, selection)
    observer.save(output / "source-map.json", pins)
    report = {"schema": boolean_selection.BUILD_SCHEMA, "status": "HOLD",
        "profile": boolean_selection.PROFILE, "source_map_sha256": observer.digest(pins),
        "chain_report_sha256": chain_sha, "baseline_selection_sha256": None,
        "components": [], "completed_native_calls": 0, "budgets_per_owned_process": run_chain.BUDGETS,
        "target_images_executed": False, "full_cold_qualification_passed": False,
        "ordinary_compiler_profile_changed": False}
    failure = None
    try:
        for role, (source, facts, source_metadata) in sources.items():
            command = [sys.executable, "-I", "-B", str(ROOT / "experiments/hia_compiler_owners_modular/run_consumer.py"),
                "--chain", str(chain_folder.resolve(strict=True)), "--chain-report-sha256", chain_sha,
                "--source", str(source.path), "--source-sha256", observer.digest(source.raw),
                "--namespace", "compiler_bool_" + role, "--parts", "4", "--output", str(output / role)]
            # The original bootstrap forbids switching an existing experiment
            # output selection. A fresh interpreter retains that guard instead
            # of overwriting the parent's environment or any cached module HERE.
            process = subprocess.run(command, cwd=ROOT,
                env={"PATH": os.defpath, "PYTHONDONTWRITEBYTECODE": "1"}, capture_output=True)
            observer.save(output / (role + "-driver.stdout.raw"), process.stdout)
            observer.save(output / (role + "-driver.stderr.raw"), process.stderr)
            observer.require(process.returncode == 0, "independent bool source consumer process failed")
            original = selection.capture_file(output / role / "report.json", 2 << 20)
            observed = json.loads(original.raw)
            observer.require(observed["status"] == "COMPLETE_CONSUMER_COMPILED_UNEXECUTED"
                    and observed["source_map_sha256"] == observer.digest(pins)
                    and observed["source_sha256"] == observer.digest(source.raw)
                    and observed["completed_native_calls"] == 10,
                    "complete current bool owner source compilation required")
            if report["baseline_selection_sha256"] is None:
                report["baseline_selection_sha256"] = observed["selection_sha256"]
            observer.require(observed["selection_sha256"] == report["baseline_selection_sha256"],
                             "bool source owners used different original compiler chains")
            row = boolean_selection.component(role, source, facts, source_metadata, original.raw)
            report["components"].append(row)
            report["completed_native_calls"] += observed["completed_native_calls"]
            observer.save(output / (role + "-complete.json"), observer.canonical(row))
            print(json.dumps(row, sort_keys=True), flush=True)
        for item in (*captures, *source_captures):
            item.recheck()
        observer.require(run_chain.snapshot(observer, selection)[0] == pins,
                         "bool source closure changed during actual compilation")
        report["status"] = boolean_selection.BUILD_STATUS
        boolean_selection.check_build(report, report["baseline_selection_sha256"], chain_sha,
                                      observer, run_chain)
    except BaseException as error:
        failure = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
        raise
    finally:
        child_end = resource.getrusage(resource.RUSAGE_CHILDREN)
        cpu = time.process_time_ns() - cpu_start
        user = child_end.ru_utime - child_start.ru_utime
        system = child_end.ru_stime - child_start.ru_stime
        observation = {"schema": "hepta.audit.bool-owner-build-request-observation.v1",
            "scope": "run entry before source admission through final reconciliation; excludes interpreter and CLI startup",
            "wall_ns": time.monotonic_ns() - start, "parent_CPU_ns": cpu,
            "waited_children_user_seconds": user, "waited_children_system_seconds": system,
            "parent_plus_waited_children_CPU_seconds": cpu / 1e9 + user + system,
            "same_as_original_native_owner_budget": False, "error": failure}
        observer.save(output / "owners.json", observer.canonical(report))
        observer.save(output / "request-observation.json", observer.canonical(observation))
    return report


def main():
    if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
        raise ValueError("isolated Python without bytecode writes required")
    if any(name.startswith("HEPTA_HIA_") for name in os.environ):
        raise ValueError("bool source builder refuses ambient native selectors")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--chain", type=Path, required=True)
    parser.add_argument("--chain-report-sha256", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    value = run(args.chain, args.chain_report_sha256, args.output)
    print(json.dumps({key: value[key] for key in ("status", "components", "completed_native_calls")},
                     sort_keys=True), flush=True)


if __name__ == "__main__":
    main()
