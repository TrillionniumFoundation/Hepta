"""Keep the actual baseline source-history failure while admitting diagnostics."""
from __future__ import annotations
import argparse
import json
from pathlib import Path
import sys
import time
import traceback

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from profile_owner import read, save, pin

FAILURE = ("test_explicit_observer_view_requires_complete_current_source_and_fixture "
           "(tests.test_hia_program_runtime_dispatch.RuntimeDispatchAdmissionTests."
           "test_explicit_observer_view_requires_complete_current_source_and_fixture)")
MESSAGE = "ValueError: unknown observer whole-file version"

def classify(child, arm, count):
    if (child["status"] != "HOLD" or child["execution_arm"] != arm
            or child["test_count"] != count or child["expected_count"] != count
            or child["failures"] != [] or child["skipped"] != []
            or len(child["errors"]) != 1 or child["errors"][0][0] != FAILURE
            or child["errors"][0][1].strip().splitlines()[-1] != MESSAGE
            or child["source_before"] != child["source_after"]
            or child["execution_source"]["whole_files"] != child["execution_after"]["whole_files"]):
        raise ValueError("control outcome differs from the exact unrelated source-history HOLD")
    return child["errors"][0][1]

def natural_failure(value):
    cleanup = value.get("owned_cleanup", {})
    if (type(value.get("exit_code")) is not int or value["exit_code"] != 1
            or value.get("timed_out") is not False or value.get("interruption") is not None
            or cleanup.get("reaped") is not True or cleanup.get("after") != []
            or cleanup.get("signals") != []):
        raise ValueError("original control did not naturally finish with its actual source-history failure")

def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    root = args.root.resolve(strict=True)
    output = args.output.resolve()
    output.mkdir(parents=True, mode=0o700, exist_ok=False)
    sys.path.insert(0, str(root))
    from tests.hia_slot_operations_qualification_support import run_owned
    from profile_worker import closure
    start = time.monotonic()
    deadline = start + 300
    report = {"schema":"hepta.vm.original-source-history-boundary.v1","status":"HOLD",
              "original_source_history":"HOLD","whole_qualification":False,
              "original_42_all_pass":False,"candidate_changes_source_history_reader":False,
              "original_gate_reclassified":False,"budget_seconds":300,"child_budget_seconds":120,
              "cleanup_seconds":5,"children":[]}
    def remaining():
        if time.monotonic() >= deadline:
            raise TimeoutError("original diagnostic control observer deadline expired")
    try:
        before = closure(root)
        report["source_before"] = before
        traces = []
        for arm, count in (("baseline",26),("candidate",42)):
            remaining()
            command = [sys.executable,"-I","-B",str(HERE/"candidate_controls.py"),
                       "--root",str(root),"--output",str(output/arm),"--execution-arm",arm]
            row = {"execution_arm":arm,"planned_command":command}
            report["children"].append(row)
            save(output/"report.json",report)
            result = run_owned(command,cwd=root,directory=output/(arm+"-owner"),
                               timeout_seconds=120,deadline=deadline)
            row["owner"] = result
            save(output/"report.json",report)
            natural_failure(result)
            raw = read(output/arm/"report.json")
            child = json.loads(raw)
            row["complete_report_pin"] = pin(raw)
            row["complete_report"] = child
            traces.append(classify(child,arm,count))
            if child["source_before"] != before:
                raise ValueError("control child full source differs from its owner")
            remaining()
            save(output/"report.json",report)
        if traces[0] != traces[1]:
            raise ValueError("complete original source-history traceback differs between arms")
        after = closure(root)
        if before != after:
            raise ValueError("complete physical D93 source changed")
        report["source_after"] = after
        report["identical_original_history_traceback"] = traces[0]
        report["other_actual_controls"] = {"baseline":25,"candidate":41}
        report["status"] = "DIAGNOSTIC_READY_WITH_ORIGINAL_SOURCE_HISTORY_HOLD"
        remaining()
    except BaseException as error:
        report["error"] = {"type":type(error).__name__,"message":str(error),
                           "traceback":traceback.format_exc()}
    finally:
        report["seconds"] = time.monotonic()-start
        save(output/"report.json",report)
    if time.monotonic() >= deadline:
        first = read(output/"report.json")
        (output/"first-terminal-report.json").write_bytes(first)
        report["status"] = "HOLD"
        report["late_terminal"] = pin(first)
        save(output/"report.json",report)
    print(json.dumps({"status":report["status"],"original_source_history":"HOLD",
                      "other_actual_controls":report.get("other_actual_controls"),
                      "seconds":time.monotonic()-start}),flush=True)
    if time.monotonic() >= deadline:
        report["status"] = "HOLD"
        report["late_stdout"] = True
        save(output/"report.json",report)
    return 0 if report["status"] == "DIAGNOSTIC_READY_WITH_ORIGINAL_SOURCE_HISTORY_HOLD" else 1

if __name__ == "__main__":
    raise SystemExit(main())
