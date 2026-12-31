"""Execute the complete native producer DAG with explicit bounded parallelism.

This product-construction owner has its own 3600/+3 budget and 3660-second
outer observation. It does not share a deadline or qualification with the
subsequent installation. Each producer retains its original 180/+3 owner and
570-second outer relation. A completed task failure blocks its dependants;
independent tasks are each attempted once while a complete window remains.
Scheduler metadata or custody failures abort the complete construction graph.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import hia_current_worker_production as production
from tools import hia_current_installation_inputs as preparation
from tools import hia_current_release_source_view as sv
from tools import hia_current_long_process_owner_binding as long_binding

DRIVER = "tools/hia_current_worker_production_graph.py"
OWNER = "tools/hia_current_installation_process_owner.py"
SCHEMA = "hepta.hia.current-worker-production-graph.v1"
SCOPE = {**production.SCOPE, "separate_product_construction_budget": True,
         "subsequent_installation_budget_consumed": False}
require = preparation.require
exact = preparation.exact


def shape(value):
    exact(value, {"schema", "common", "parallel_tasks"}, "closed current producer graph request required")
    require(value["schema"] == SCHEMA, "producer graph schema differs")
    preparation.checked_common_shape(value["common"])
    require(type(value["parallel_tasks"]) is int and 1 <= value["parallel_tasks"] <= 4,
            "explicit one-to-four independent producer tasks required")
    return value


def command(common, input_path, output, request):
    return [common["tools"]["python"]["path"], "-I", "-B", str(ROOT / DRIVER),
            "--child", "--input", str(input_path), "--output", str(output),
            "--owner-request", str(request)]


def new_log(path):
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW | os.O_CLOEXEC, 0o600)
    return os.fdopen(fd, "wb", buffering=0)


def execute_dag(binding, spec, output, deadline_ns):
    """Launch each selected original producer at most once and retain all results."""
    directory = output / "tasks"
    directory.mkdir(mode=0o700)
    records = {name: {"task": name, "status": "PENDING",
                      "dependencies": list(production.DEPENDENCIES[name])}
               for name in production.TASKS}
    active = {}
    references = {}
    attempted = []
    failure = None
    observations = 0

    def record_finish(task, process):
        row = records[task]
        code = process.wait()
        row.update(returncode=code, completed_ns=time.monotonic_ns(), status="FAILED")
        base = Path(row["directory"])
        for key, name in (("stdout", "stdout.bin"), ("stderr", "stderr.bin")):
            path = base / name
            raw = binding.capture.read(path, limit=64 << 20)
            row[key] = sv.pin(raw, path)
        path = base / "owned" / "REPORT.json"
        if path.is_file():
            raw = binding.capture.read(path, limit=64 << 20)
            row["original_task_report"] = sv.pin(raw, path)
            if code == 0 and "launch_error" not in row:
                try:
                    admitted = production.admit_task(binding, row["original_task_report"], task)
                    require(sv.same(admitted["spec"], row["input"]),
                            "actual completed task used another explicit request")
                    row["status"] = "PASS"
                    references[task] = row["original_task_report"]
                except BaseException as error:
                    row["admission_error"] = repr(error)
        elif code == 0:
            row["admission_error"] = "successful launcher has no original completed task report"

    try:
        while active or any(row["status"] == "PENDING" for row in records.values()):
            require(time.monotonic_ns() < deadline_ns, "shared construction deadline expired")
            progressed = False
            for task, process in tuple(active.items()):
                if process.poll() is not None:
                    del active[task]
                    try:
                        record_finish(task, process)
                    except BaseException as error:
                        records[task].update(status="FAILED", observation_error=repr(error),
                                             completed_ns=time.monotonic_ns())
                    progressed = True
            for task in production.TASKS:
                row = records[task]
                if row["status"] != "PENDING":
                    continue
                dependencies = production.DEPENDENCIES[task]
                failed = {name: records[name]["status"] for name in dependencies
                          if records[name]["status"] not in ("PENDING", "RUNNING", "PASS")}
                if failed:
                    row.update(status="BLOCKED_BY_FAILED_DEPENDENCY", failed_dependencies=failed)
                    progressed = True
                    continue
                if len(active) >= spec["parallel_tasks"] or any(
                        records[name]["status"] != "PASS" for name in dependencies):
                    continue
                if deadline_ns - time.monotonic_ns() < 573_000_000_000:
                    row.update(status="NOT_STARTED_INSUFFICIENT_SHARED_BUDGET",
                               required_remaining_seconds=573)
                    progressed = True
                    continue
                base = directory / task
                base.mkdir(mode=0o700)
                task_input = {"schema": production.SCHEMA, "task": task,
                              "common": spec["common"],
                              "dependencies": {name: references[name] for name in dependencies}}
                production.task_shape(task_input)
                input_ref = sv.new_file(base / "INPUT.json", sv.wire(task_input), mode=0o600)
                binding.capture.pinned(input_ref)
                argv = [spec["common"]["tools"]["python"]["path"], "-I", "-B",
                        str(ROOT / production.DRIVER), "--input", input_ref["path"],
                        "--output", str(base / "owned")]
                row.update(status="LAUNCHING", directory=str(base), input=task_input,
                           input_reference=input_ref, command=argv, started_ns=time.monotonic_ns())
                attempted.append(task)
                process = None
                try:
                    with new_log(base / "stdout.bin") as stdout, new_log(base / "stderr.bin") as stderr:
                        process = subprocess.Popen(argv, cwd=ROOT, env=spec["common"]["environment"],
                            stdin=subprocess.DEVNULL, stdout=stdout, stderr=stderr, close_fds=True)
                        active[task] = process
                        row.update(status="RUNNING", wrapper_pid=process.pid)
                except BaseException as error:
                    row.update(status="LAUNCH_FAILED_RUNNING" if process is not None else "LAUNCH_FAILED",
                               launch_error=repr(error), completed_ns=time.monotonic_ns())
                progressed = True
            if progressed:
                sv.new_file(output / ("SCHEDULER-%04d.json" % observations),
                    sv.wire({"observed_ns": time.monotonic_ns(), "active_tasks": list(active),
                             "statuses": {task: row["status"] for task, row in records.items()}}), mode=0o600)
                observations += 1
            else:
                time.sleep(min(0.05, max(0, deadline_ns - time.monotonic_ns()) / 1e9))
    except BaseException as error:
        failure = repr(error)
    finally:
        # A wrapper's death activates its original owner's parent-death guard.
        # The enclosing subreaper remains the final ECHILD authority.
        for task, process in active.items():
            try:
                if process.poll() is None:
                    process.terminate()
                    records[task]["termination_requested"] = True
            except BaseException as error:
                records[task]["termination_error"] = repr(error)
        for task, process in active.items():
            remaining = min(1.0, max(0, deadline_ns - time.monotonic_ns()) / 1e9)
            try:
                if process.poll() is None and remaining > 0:
                    process.wait(timeout=remaining)
                records[task].update(status="INTERRUPTED",
                    wrapper_returncode=process.poll(), original_owner_cleanup_claimed=False)
            except BaseException as error:
                records[task].update(status="INTERRUPTED", wait_error=repr(error),
                                     original_owner_cleanup_claimed=False)
    result = {"records": records, "attempted": attempted, "completed_task_reports": references,
              "scheduler_error": failure, "parallel_tasks": spec["parallel_tasks"],
              "all_fifteen_completed": len(references) == len(production.TASKS) == 15,
              "prepared8_input": None, "collection": None}
    sv.new_file(output / "TASKS.json", sv.wire(result), mode=0o600)
    require(failure is None and not active and result["all_fifteen_completed"]
            and len(attempted) == len(set(attempted)) == 15
            and all(row["status"] == "PASS" for row in records.values()),
            "original native producer graph is incomplete")
    collection_input = {"schema": production.COLLECT_SCHEMA, "common": spec["common"],
                        "task_reports": references}
    reference = sv.new_file(output / "COLLECTION_INPUT.json", sv.wire(collection_input), mode=0o600)
    binding.capture.pinned(reference)
    require(production.collect(Path(reference["path"]), output / "collection") == 0,
            "complete canonical eight-product readmission failed")
    path = output / "collection" / "COLLECTION.json"
    raw = binding.capture.read(path, limit=64 << 20)
    collection = sv.document(raw)
    require(collection["status"] == "PASS_CURRENT_EIGHT_PRODUCERS" and collection["error"] is None
            and collection["closure"] == [] and production.scope_is_closed(collection)
            and set(collection["original_admissions"]) == set(production.GROUPS)
            and sv.same(collection["original_tasks"], references),
            "actual complete original eight-product collection differs")
    # Keep canonical readers alive in this graph's final closure as well.
    old = binding.module("tools.hia_current_worker_prepared_inputs")
    new = binding.module("tools.hia_current_worker_remaining_inputs")
    configs = collection["producer_configurations"]
    exact(configs, production.GROUPS, "complete eight-product reader inputs required")
    for kind in production.GROUPS:
        selected = (old if kind in old.KINDS else new).select(kind, binding.context, configs[kind])
        binding.observe("graph complete producer " + kind, selected)
        selected.recheck()
        require(sv.same(selected.report, collection["original_admissions"][kind]),
                "original product admission changed before graph closure")
    result["collection"] = sv.pin(raw, path)
    result["prepared8_input"] = collection["prepared8_input"]
    result["prepared8_reference"] = sv.new_file(output / "PREPARED8_INPUT.json",
                                               sv.wire(collection["prepared8_input"]), mode=0o600)
    binding.capture.pinned(result["prepared8_reference"])
    return result


def graph_child(spec, input_path, output, owner_request):
    started = time.monotonic_ns()
    shape(spec)
    cap = sv.Capture()
    binding = preparation.Binding(spec["common"])
    created = False
    deadline_ns = None
    report = {"schema": SCHEMA, "status": "FAIL", "input": spec, "result": None,
              "child_pid": os.getpid(), "supervisor_pid": os.getppid(), "deadline_ns": None,
              "error": None, "closure": [], **SCOPE}
    try:
        output = preparation.independent_output(output)
        output.mkdir(mode=0o700)
        created = True
        request = sv.document(cap.read(owner_request, limit=4 << 20))
        require(request["schema"] == "hepta.hia.current-installation-process-owner.v1"
                and request["qualification_seconds"] == 3600 and request["cleanup_seconds"] == 3
                and type(request["started_ns"]) is int and request["started_ns"] > 0
                and request["deadline_ns"] == request["started_ns"] + 3600_000_000_000
                and request["command"] == command(spec["common"], input_path, output, owner_request)
                and sys.argv == request["command"][3:]
                and request["cwd"] == str(ROOT) and sv.same(request["env"], spec["common"]["environment"])
                and request["implementation_sha256"] == sv.digest(cap.read(ROOT / OWNER)),
                "actual separate construction owner request required")
        deadline_ns = request["deadline_ns"]
        report["deadline_ns"] = deadline_ns
        require(time.monotonic_ns() < deadline_ns, "construction owner already expired")
        binding.admit()
        for name in ("tools.hia_current_worker_production_graph", "tools.hia_current_worker_production",
                     "tools.hia_current_installation_inputs", "tools.hia_current_long_process_owner_binding",
                     "tools.hia_current_installation_process_owner"):
            binding.module(name)
        report["result"] = execute_dag(binding, spec, output, deadline_ns)
        report["status"] = "CURRENT_NATIVE_PRODUCER_GRAPH_COMPLETED"
    except BaseException as error:
        report["error"] = repr(error)
    finally:
        report["closure"].extend(binding.close())
        try:
            cap.close()
        except BaseException as error:
            report["closure"].append({"domain": "original shared construction request", "error": repr(error)})
        if report["closure"]:
            report["status"] = "FAIL"
    report["elapsed_seconds"] = (time.monotonic_ns() - started) / 1e9
    if deadline_ns is None or time.monotonic_ns() >= deadline_ns:
        report["status"] = "FAIL"
        report["closure"].append({"domain": "shared construction deadline", "error": "absent or exhausted"})
    if created:
        reference = sv.new_file(output / "GRAPH.json", sv.wire(report), mode=0o600)
        print(json.dumps({"graph": reference, "status": report["status"], **SCOPE}, sort_keys=True))
    else:
        print(json.dumps({"graph_preflight": report}, sort_keys=True))
    return 0 if report["status"] == "CURRENT_NATIVE_PRODUCER_GRAPH_COMPLETED" else 1


def run_graph(input_path, output):
    started_ns = time.monotonic_ns()
    whole_deadline = started_ns + 3660_000_000_000
    cap = sv.Capture()
    binding = None
    created = False
    original_paths = {}
    report = {"schema": SCHEMA, "status": "FAIL", "input": None,
              "qualification_seconds": 3600, "cleanup_seconds": 3, "outer_seconds": 3660,
              "started_ns": started_ns, "whole_deadline_ns": whole_deadline,
              "owner_returned": None, "owner_files": {}, "graph": None,
              "error": None, "closure": [], **SCOPE}
    try:
        input_path = sv.canonical(input_path)
        raw = cap.read(input_path, limit=64 << 20)
        report["input"] = sv.pin(raw, input_path)
        spec = shape(sv.document(raw))
        output = preparation.independent_output(output)
        output.mkdir(mode=0o700)
        created = True
        binding = preparation.Binding(spec["common"])
        binding.admit()
        for name in ("tools.hia_current_worker_production_graph", "tools.hia_current_worker_production",
                     "tools.hia_current_installation_inputs", "tools.hia_current_long_process_owner_binding"):
            binding.module(name)
        process_owner = binding.module("tools.hia_current_installation_process_owner")
        require(process_owner.QUALIFICATION_SECONDS == 3600 and process_owner.CLEANUP_SECONDS == 3,
                "separate construction owner profile differs")
        implementation = sv.digest(binding.capture.read(ROOT / OWNER))
        paths = {key: str(output / name) for key, name in (
            ("stdout_path", "stdout.bin"), ("stderr_path", "stderr.bin"), ("receipt_path", "owner.json"))}
        request_path = Path(paths["receipt_path"] + ".request.json")
        original_paths = {**paths, "request": str(request_path),
                          "owner_stdout": paths["receipt_path"] + ".stdout.log",
                          "owner_stderr": paths["receipt_path"] + ".stderr.log"}
        child_output = output / "graph"
        argv = command(spec["common"], input_path, child_output, request_path)
        report["core_capture"] = sv.new_file(output / "CORE_CAPTURE.json", sv.wire({
            "context": binding.context, "source_before": binding.core.snapshot,
            "git_before": binding.core.git, "cold_selected_source_relation": binding.cold_relation}),
            mode=0o600)
        require(whole_deadline - time.monotonic_ns() >= 3605_000_000_000,
                "complete independent construction budget does not fit original outer3660")
        returned = process_owner.run_owned(argv, cwd=ROOT, env=spec["common"]["environment"], **paths,
                                          qualification_seconds=3600, cleanup_seconds=3)
        report["owner_returned"] = returned
        for name, path in original_paths.items():
            raw = cap.read(path, limit=64 << 20)
            report["owner_files"][name] = sv.pin(raw, path)
        request, receipt = long_binding.installation_owner_relation(returned,
            cap.pinned(report["owner_files"]["request"]),
            cap.pinned(report["owner_files"]["receipt_path"]),
            cwd=ROOT, command=argv, environment=spec["common"]["environment"],
            paths=paths, implementation=implementation)
        require(request["started_ns"] >= started_ns
                and request["deadline_ns"] + 3_000_000_000 <= whole_deadline,
                "construction owner and complete outer deadline differ")
        long_binding.require_completed_installation_owner(returned, receipt)
        raw = cap.read(child_output / "GRAPH.json", limit=64 << 20)
        child = sv.document(raw)
        require(child["schema"] == SCHEMA and child["status"] == "CURRENT_NATIVE_PRODUCER_GRAPH_COMPLETED"
                and sv.same(child["input"], spec) and child["error"] is None and child["closure"] == []
                and set(SCOPE) <= set(child) and all(sv.same(child[k], v) for k, v in SCOPE.items())
                and child["child_pid"] == receipt["qualification_pid"]
                and child["supervisor_pid"] == receipt["supervisor_pid"]
                and child["deadline_ns"] == request["deadline_ns"],
                "actual complete construction graph child differs")
        report["graph"] = sv.pin(raw, child_output / "GRAPH.json")
        prepared = child["result"]["prepared8_reference"]
        require(sv.same(sv.document(cap.pinned(prepared)), child["result"]["prepared8_input"]),
                "complete prepared8 input publication differs")
        report["prepared8_input"] = prepared
        report["status"] = "PASS_CURRENT_NATIVE_PRODUCER_GRAPH"
    except BaseException as error:
        report["error"] = repr(error)
    finally:
        for name, path in original_paths.items():
            try:
                if Path(path).exists():
                    raw = cap.read(path, limit=64 << 20)
                    report["owner_files"][name] = sv.pin(raw, path)
            except BaseException as error:
                report["closure"].append({"domain": "original construction owner " + name, "error": repr(error)})
        if binding is not None:
            report["closure"].extend(binding.close())
        try:
            cap.close()
        except BaseException as error:
            report["closure"].append({"domain": "whole construction input capture", "error": repr(error)})
        if report["closure"]:
            report["status"] = "FAIL"
    captured = {"outer": cap.records,
                "common": binding.capture.records if binding is not None else {}}
    if created:
        try:
            report["captured_inputs"] = sv.new_file(output / "CAPTURED_INPUTS.json",
                                                   sv.wire(captured), mode=0o600)
        except BaseException as error:
            report["status"] = "FAIL"
            report["closure"].append({"domain": "construction capture evidence", "error": repr(error)})
    else:
        report["captured_inputs"] = captured
    report["elapsed_seconds"] = (time.monotonic_ns() - started_ns) / 1e9
    if time.monotonic_ns() > whole_deadline:
        report["status"] = "FAIL"
        report["closure"].append({"domain": "whole3660", "error": "construction transport expired"})
    if created:
        reference = sv.new_file(output / "REPORT.json", sv.wire(report), mode=0o600)
        print(json.dumps({"report": reference, "status": report["status"], **SCOPE}, sort_keys=True))
    else:
        print(json.dumps({"preflight_report": report}, sort_keys=True))
    return 0 if (report["status"] == "PASS_CURRENT_NATIVE_PRODUCER_GRAPH"
                 and time.monotonic_ns() < whole_deadline) else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--child", action="store_true")
    parser.add_argument("--owner-request", type=Path)
    args = parser.parse_args(argv)
    if not args.child:
        require(args.owner_request is None, "only the actual owner selects a child request")
        return run_graph(args.input, args.output)
    require(args.owner_request is not None, "actual shared construction owner request required")
    cap = sv.Capture()
    try:
        input_path = sv.canonical(args.input)
        spec = shape(sv.document(cap.read(input_path, limit=64 << 20)))
        return graph_child(spec, input_path, args.output, sv.canonical(args.owner_request))
    finally:
        cap.close()


if __name__ == "__main__":
    raise SystemExit(main())
