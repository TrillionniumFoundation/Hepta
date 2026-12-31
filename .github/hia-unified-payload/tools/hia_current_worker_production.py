"""Build the fifteen original native producers used by eight Worker input groups.

Each selected task runs under its own unchanged 180/+3 process owner and has a
570-second outer bound. The fifteen tasks are a dependency graph, not a claim
that all product construction shares a 570-second window. Independent tasks may
run concurrently in separate output directories. Native compile and pack
limits belong to the original builders and are never replaced here.

The final read-only collection requires every original task receipt and reruns
the canonical three-plus-five product readers. It emits the exact configuration
for prepared8; it does not qualify the native installation or a Runtime tuple.
"""
from __future__ import annotations
import argparse
import json
import os
from pathlib import Path
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import hia_current_installation_inputs as preparation
from tools import hia_current_release_source_view as sv

DRIVER = "tools/hia_current_worker_production.py"
SCHEMA = "hepta.hia.current-worker-production-task.v1"
COLLECT_SCHEMA = "hepta.hia.current-worker-production-collection.v1"
OWNER_PATH = "tools/hia_selfhost_process_owner.py"
GROUPS = preparation.GROUPS
PREREQUISITES = ("owned-reference", "read-carrier", "artifact-capture")
CONTROLLERS = ("bridge", "audit", "service")
FAMILIES = ("base", "current-jobs")
TASKS = (
    "store",
    *("prerequisite-" + role for role in PREREQUISITES),
    *("mcp-" + family + "-" + role for family in FAMILIES for role in CONTROLLERS),
    "nominal", "safe", "core", "typed", "service",
)
DEPENDENCIES = {
    **{task: () for task in TASKS},
    **{"mcp-" + family + "-service":
       ("mcp-" + family + "-bridge", "mcp-" + family + "-audit") for family in FAMILIES},
    "core": ("nominal", "safe"),
    "typed": ("nominal",),
}
MODULES = {
    "store": "tools.hia_current_store_prelude",
    "nominal": "tools.hia_current_worker_nominal",
    "safe": "tools.hia_current_worker_safe_proof",
    "core": "tools.hia_current_worker_core_products",
    "typed": "tools.hia_current_worker_typed",
    "service": "tools.hia_current_worker_service_products",
}
SCOPE = {
    "new_public_executor": True,
    "private_historical_runner_replayed": False,
    "normal_source19_qualified": False,
    "native_installation_executed": False,
    "complete_201_17_installation_qualified": False,
    "runtime_or_device_qualified": False,
    "original_receipts_rewritten": False,
    "final_tuple": None,
}
require = preparation.require
exact = preparation.exact


def task_shape(value):
    exact(value, {"schema", "task", "common", "dependencies"}, "closed production task required")
    require(value["schema"] == SCHEMA and type(value["task"]) is str
            and value["task"] in TASKS, "unknown native producer task")
    preparation.checked_common_shape(value["common"])
    exact(value["dependencies"], DEPENDENCIES[value["task"]],
          "exact original producer dependencies required")
    for ref in value["dependencies"].values():
        sv.checked_pin(ref, empty=False)
    return value


def original_path(task, root):
    root = Path(root)
    if task == "store":
        return root / "build.json"
    if task.startswith("prerequisite-"):
        return root / "native" / "BUILD.json"
    return root / "BUILD.json"


def child_command(common, input_path, output, request_path):
    return [common["tools"]["python"]["path"], "-I", "-B", str(ROOT / DRIVER),
            "--child", "--input", str(input_path), "--output", str(output),
            "--owner-request", str(request_path)]


def scope_is_closed(value):
    return set(SCOPE) <= set(value) and all(sv.same(value[k], v) for k, v in SCOPE.items())


def admit_task(binding, reference, task):
    """Read every original owner file and retain the actual native report."""
    require(task in TASKS, "explicit completed task required")
    raw = binding.capture.pinned(reference)
    report = sv.document(raw)
    require(type(report) is dict and report.get("schema") == SCHEMA
            and report.get("status") == "PASS_CURRENT_PRODUCTION_TASK"
            and report.get("task") == task and report.get("error") is None
            and report.get("closure") == [] and report.get("preflight_completed") is True
            and scope_is_closed(report), "actual completed native task required")
    base = sv.canonical(reference["path"]).parent
    require(Path(reference["path"]).name == "REPORT.json"
            and not base.is_relative_to(ROOT) and not ROOT.is_relative_to(base),
            "actual task report is outside its independent output")
    spec = task_shape(sv.document(binding.capture.pinned(report["input"])))
    require(spec["task"] == task and sv.same(spec["common"], binding.common),
            "completed task belongs to another current source or compiler")
    exact(report["owner_files"],
          {"stdout_path", "stderr_path", "receipt_path", "request", "owner_stdout", "owner_stderr"},
          "all six original process-owner files required")
    paths = {key: str(base / name) for key, name in (
        ("stdout_path", "stdout.bin"), ("stderr_path", "stderr.bin"), ("receipt_path", "owner.json"))}
    expected = {**paths, "request": paths["receipt_path"] + ".request.json",
                "owner_stdout": paths["receipt_path"] + ".stdout.log",
                "owner_stderr": paths["receipt_path"] + ".stderr.log"}
    originals = {}
    for key, path in expected.items():
        ref = report["owner_files"][key]
        require(ref["path"] == path, "original owner file location differs")
        originals[key] = binding.capture.pinned(ref)
    command = child_command(binding.common, report["input"]["path"], base / "production",
                            expected["request"])
    relation = sv.validate_owner(report["owner_returned"], originals["request"],
        originals["receipt_path"], argv=command, cwd=ROOT, env=binding.common["environment"],
        seconds=180, cleanup=3, implementation=sv.digest(binding.capture.read(ROOT / OWNER_PATH)),
        paths=paths)
    require(sv.same(report["owner_relation"], relation), "persisted full owner relation differs")
    request = sv.document(originals["request"])
    receipt = sv.document(originals["receipt_path"])
    require(type(report.get("task_started_ns")) is int and report["task_started_ns"] > 0
            and report.get("task_deadline_ns") == report["task_started_ns"] + 570_000_000_000
            and type(report.get("completed_ns")) is int
            and report["task_started_ns"] <= request["started_ns"]
            and request["deadline_ns"] + 3_000_000_000 <= report["task_deadline_ns"]
            and request["started_ns"] <= report["completed_ns"] <= report["task_deadline_ns"],
            "complete original task timing relation differs")
    child_ref = report["production"]
    require(child_ref["path"] == str(base / "production" / "PRODUCTION.json"),
            "original production result location differs")
    child = sv.document(binding.capture.pinned(child_ref))
    require(type(child) is dict and child.get("schema") == SCHEMA
            and child.get("status") == "CURRENT_NATIVE_PRODUCER_COMPLETED"
            and sv.same(child.get("input"), spec) and child.get("error") is None
            and child.get("closure") == [] and scope_is_closed(child)
            and child.get("child_pid") == receipt.get("qualification_pid")
            and child.get("supervisor_pid") == receipt.get("supervisor_pid")
            and child.get("deadline_ns") == request["deadline_ns"],
            "actual original production child differs")
    result = child.get("result")
    exact(result, {"task", "build_root", "original_report"}, "closed original native result required")
    root = sv.canonical(result["build_root"])
    require(result["task"] == task and root == base / "production" / "native"
            and result["original_report"]["path"] == str(original_path(task, root))
            and sv.same(report.get("result"), result), "native producer report/root relation differs")
    binding.capture.pinned(result["original_report"])
    for name in ("core_capture", "captured_inputs"):
        ref = report[name]
        require(Path(ref["path"]).parent == base, "task capture record left its output")
        binding.capture.pinned(ref)
    return {"reference": reference, "report": report, "spec": spec, "result": result}


def resolved_dependencies(binding, spec):
    return {name: admit_task(binding, ref, name) for name, ref in spec["dependencies"].items()}


def build_original(binding, spec, output, deadline_ns):
    """Dispatch only the canonical builders; their native children are unchanged."""
    task = spec["task"]
    dependencies = resolved_dependencies(binding, spec)
    preparation.deadline_remaining(deadline_ns)
    root = output / "native"
    args = (root, binding.context, binding.common["compiler"], binding.common["cold_report"])
    if task.startswith("prerequisite-"):
        role = task[len("prerequisite-"):]
        module = binding.module("tools.hia_current_worker_producer_prelude")
        require(tuple(module.PREREQUISITES) == PREREQUISITES, "original prerequisite domain changed")
        original, reference = module.build_one(role, *args)
        require(original.get("status") == "PASS_CURRENT_NATIVE_PRODUCTS"
                and original.get("complete") is True and original.get("selected") == [role],
                "original native prerequisite did not complete")
    elif task.startswith("mcp-"):
        family = next(f for f in FAMILIES if task.startswith("mcp-" + f + "-"))
        role = task[len("mcp-" + family + "-"):]
        module = binding.module("tools.hia_current_worker_controller_products" if family == "base"
                                else "tools.hia_current_worker_job_products")
        require(tuple(module.PRODUCTS) == CONTROLLERS, "original MCP controller domain changed")
        related = {name: dependencies["mcp-" + family + "-" + name]["result"]["original_report"]
                   for name in CONTROLLERS[:2]} if role == "service" else None
        kwargs = {("dependencies" if family == "base" else "embedded"): related}
        original, reference = module.build(*args, role, **kwargs)
        require(original.get("complete") is True and original.get("role") == role,
                "original current controller did not complete")
    else:
        module = binding.module(MODULES[task])
        options = {name + "_root": dependencies[name]["result"]["build_root"]
                   for name in DEPENDENCIES[task]}
        selected = module.build(*args, **options)
        binding.observe("actual built producer " + task, selected)
        selected.recheck()
        reference = selected.report["original_report"]
    require(reference["path"] == str(original_path(task, root)),
            "canonical original native report has another location")
    binding.capture.pinned(reference)
    preparation.deadline_remaining(deadline_ns)
    return {"task": task, "build_root": str(root), "original_report": reference}


def produce_child(spec, output, owner_request, input_path):
    started = time.monotonic_ns()
    task_shape(spec)
    request_cap = sv.Capture()
    binding = preparation.Binding(spec["common"])
    report = {"schema": SCHEMA, "status": "FAIL", "input": spec, "result": None,
              "child_pid": os.getpid(), "supervisor_pid": os.getppid(), "deadline_ns": None,
              "error": None, "closure": [], **SCOPE}
    deadline_ns = None
    output = preparation.independent_output(output)
    output.mkdir(mode=0o700)
    try:
        request = sv.document(request_cap.read(owner_request, limit=4 << 20))
        require(request.get("schema") == sv.OWNER_SCHEMA
                and request.get("qualification_seconds") == 180 and request.get("cleanup_seconds") == 3
                and type(request.get("started_ns")) is int and request["started_ns"] > 0
                and request.get("deadline_ns") == request["started_ns"] + 180_000_000_000
                and request.get("cwd") == str(ROOT)
                and sv.same(request.get("env"), spec["common"]["environment"])
                and request.get("command") == child_command(spec["common"], input_path, output, owner_request)
                and request.get("implementation_sha256") == sv.digest(request_cap.read(ROOT / OWNER_PATH)),
                "actual unchanged 180/+3 production owner request required")
        deadline_ns = request["deadline_ns"]
        report["deadline_ns"] = deadline_ns
        preparation.deadline_remaining(deadline_ns)
        binding.admit()
        binding.module("tools.hia_current_installation_inputs")
        binding.module("tools.hia_current_worker_production")
        report["result"] = build_original(binding, spec, output, deadline_ns)
        report["status"] = "CURRENT_NATIVE_PRODUCER_COMPLETED"
    except BaseException as error:
        report["error"] = repr(error)
    finally:
        report["closure"].extend(binding.close())
        try:
            request_cap.close()
        except BaseException as error:
            report["closure"].append({"domain": "owner request", "error": repr(error)})
        if report["closure"]:
            report["status"] = "FAIL"
    report["elapsed_seconds"] = (time.monotonic_ns() - started) / 1e9
    if deadline_ns is None or time.monotonic_ns() >= deadline_ns:
        report["status"] = "FAIL"
        report["closure"].append({"domain": "original180 deadline", "error": "deadline absent or expired"})
    reference = sv.new_file(output / "PRODUCTION.json", sv.wire(report), mode=0o600)
    if report["status"] != "CURRENT_NATIVE_PRODUCER_COMPLETED":
        raise ValueError({"failed_production": reference, "error": report["error"],
                          "closure": report["closure"]})
    return report, reference


def run_task(input_path, output):
    started_ns = time.monotonic_ns()
    whole_deadline_ns = started_ns + 570_000_000_000
    capture = sv.Capture()
    binding = None
    created = False
    paths, originals = {}, {}
    report = {"schema": SCHEMA, "task": None, "status": "FAIL", "input": None,
              "owner_seconds": 180, "cleanup_seconds": 3, "whole_seconds": 570,
              "task_started_ns": started_ns, "task_deadline_ns": whole_deadline_ns,
              "preflight_completed": False, "owner_returned": None, "owner_files": {},
              "owner_relation": None, "production": None, "result": None,
              "error": None, "closure": [], **SCOPE}
    try:
        input_path = sv.canonical(input_path)
        raw = capture.read(input_path, limit=64 << 20)
        report["input"] = sv.pin(raw, input_path)
        spec = task_shape(sv.document(raw))
        report["task"] = spec["task"]
        output = preparation.independent_output(output)
        output.mkdir(mode=0o700)
        created = True
        binding = preparation.Binding(spec["common"])
        binding.admit()
        binding.module("tools.hia_current_installation_inputs")
        binding.module("tools.hia_current_worker_production")
        resolved_dependencies(binding, spec)
        paths = {key: str(output / name) for key, name in (
            ("stdout_path", "stdout.bin"), ("stderr_path", "stderr.bin"), ("receipt_path", "owner.json"))}
        request_path = Path(paths["receipt_path"] + ".request.json")
        originals = {**paths, "request": str(request_path),
                     "owner_stdout": paths["receipt_path"] + ".stdout.log",
                     "owner_stderr": paths["receipt_path"] + ".stderr.log"}
        child_output = output / "production"
        command = child_command(spec["common"], input_path, child_output, request_path)
        owner = binding.module("tools.hia_selfhost_process_owner")
        implementation = sv.digest(binding.capture.read(ROOT / OWNER_PATH))
        require(owner.QUALIFICATION_SECONDS == 180 and owner.CLEANUP_SECONDS == 3,
                "original production process owner changed")
        report["core_capture"] = sv.new_file(output / "CORE_CAPTURE.json", sv.wire({
            "context": binding.context, "source_before": binding.core.snapshot,
            "git_before": binding.core.git, "cold_selected_source_relation": binding.cold_relation}),
            mode=0o600)
        require(whole_deadline_ns - time.monotonic_ns() >= 183_000_000_000,
                "full original180 plus cleanup3 does not fit the remaining task whole570")
        report["preflight_completed"] = True
        returned = owner.run_owned(command, cwd=ROOT, env=spec["common"]["environment"],
                                   **paths, qualification_seconds=180, cleanup_seconds=3)
        report["owner_returned"] = returned
        for key, path in originals.items():
            raw = capture.read(path, limit=64 << 20)
            report["owner_files"][key] = sv.pin(raw, path)
        request = sv.document(capture.pinned(report["owner_files"]["request"]))
        require(request["parent_pid"] == os.getpid() and request["started_ns"] >= started_ns
                and request["deadline_ns"] + 3_000_000_000 <= whole_deadline_ns,
                "actual task owner parent/start/deadline differs")
        report["owner_relation"] = sv.validate_owner(returned,
            capture.pinned(report["owner_files"]["request"]),
            capture.pinned(report["owner_files"]["receipt_path"]),
            argv=command, cwd=ROOT, env=spec["common"]["environment"],
            seconds=180, cleanup=3, implementation=implementation, paths=paths)
        child_raw = capture.read(child_output / "PRODUCTION.json", limit=64 << 20)
        child = sv.document(child_raw)
        require(child.get("schema") == SCHEMA
                and child.get("status") == "CURRENT_NATIVE_PRODUCER_COMPLETED"
                and sv.same(child.get("input"), spec) and child.get("error") is None
                and child.get("closure") == [] and scope_is_closed(child)
                and child.get("child_pid") == returned["qualification_pid"]
                and child.get("supervisor_pid") == returned["supervisor_pid"]
                and child.get("deadline_ns") == request["deadline_ns"],
                "actual complete original production child required")
        result = child.get("result")
        exact(result, {"task", "build_root", "original_report"}, "closed native result required")
        require(result["task"] == spec["task"] and result["build_root"] == str(child_output / "native")
                and result["original_report"]["path"] == str(original_path(spec["task"], child_output / "native")),
                "native task output location differs")
        capture.pinned(result["original_report"])
        report["production"] = sv.pin(child_raw, child_output / "PRODUCTION.json")
        report["result"] = result
        report["status"] = "PASS_CURRENT_PRODUCTION_TASK"
    except BaseException as error:
        report["error"] = repr(error)
    finally:
        for key, path in originals.items():
            try:
                if Path(path).exists():
                    raw = capture.read(path, limit=64 << 20)
                    report["owner_files"][key] = sv.pin(raw, path)
            except BaseException as error:
                report["closure"].append({"domain": "original owner file " + key, "error": repr(error)})
        if binding is not None:
            report["closure"].extend(binding.close())
        try:
            capture.close()
        except BaseException as error:
            report["closure"].append({"domain": "original complete inputs", "error": repr(error)})
        if report["closure"]:
            report["status"] = "FAIL"
    captured = {"outer": capture.records,
                "common": binding.capture.records if binding is not None else {}}
    if created:
        try:
            report["captured_inputs"] = sv.new_file(output / "CAPTURED_INPUTS.json",
                                                   sv.wire(captured), mode=0o600)
        except BaseException as error:
            report["status"] = "FAIL"
            report["closure"].append({"domain": "capture publication", "error": repr(error)})
    else:
        report["captured_inputs"] = captured
    report["completed_ns"] = time.monotonic_ns()
    report["elapsed_seconds"] = (report["completed_ns"] - started_ns) / 1e9
    if report["completed_ns"] > whole_deadline_ns:
        report["status"] = "FAIL"
        report["closure"].append({"domain": "task whole570", "error": "outer deadline exhausted"})
    if created:
        ref = sv.new_file(output / "REPORT.json", sv.wire(report), mode=0o600)
        print(json.dumps({"report": ref, "status": report["status"], **SCOPE}, sort_keys=True))
    else:
        print(json.dumps({"preflight_report": report}, sort_keys=True))
    return 0 if report["status"] == "PASS_CURRENT_PRODUCTION_TASK" else 1


def configurations(common, admitted):
    """Construct only the exact public reader inputs, preserving every group."""
    exact(admitted, TASKS, "all fifteen original producer tasks are required")
    for task, row in admitted.items():
        require(row["result"]["task"] == task and row["spec"]["task"] == task
                and sv.same(row["spec"]["common"], common), "task/common association differs")
        exact(row["spec"]["dependencies"], DEPENDENCIES[task], "complete dependency domain differs")
        for dependency, ref in row["spec"]["dependencies"].items():
            require(sv.same(ref, admitted[dependency]["reference"]),
                    "dependency refers to another actual task execution")
    base = {"compiler": common["compiler"], "cold_report": common["cold_report"]}
    result = {"store": {**base, "build_root": admitted["store"]["result"]["build_root"]}}
    result["prerequisites"] = {**base, "producers": {
        role: admitted["prerequisite-" + role]["result"]["build_root"] for role in PREREQUISITES}}
    result["mcp"] = {**base, "producers": {
        family: {role: admitted["mcp-" + family + "-" + role]["result"]["original_report"]
                 for role in CONTROLLERS} for family in FAMILIES}}
    for kind in GROUPS[3:]:
        result[kind] = {**base, "build_root": admitted[kind]["result"]["build_root"],
                       **{name + "_root": admitted[name]["result"]["build_root"]
                          for name in DEPENDENCIES[kind]}}
    require(tuple(result) == GROUPS and len(TASKS) == 15 and len(GROUPS) == 8,
            "canonical fifteen-to-eight domain differs")
    return result


def collect(input_path, output):
    started_ns = time.monotonic_ns()
    capture = sv.Capture()
    binding = None
    created = False
    report = {"schema": COLLECT_SCHEMA, "status": "FAIL", "input": None,
              "producer_configurations": None, "original_tasks": None,
              "original_admissions": {}, "error": None, "closure": [], **SCOPE}
    try:
        raw = capture.read(sv.canonical(input_path), limit=64 << 20)
        report["input"] = sv.pin(raw, input_path)
        spec = sv.document(raw)
        exact(spec, {"schema", "common", "task_reports"}, "closed complete producer collection required")
        require(spec["schema"] == COLLECT_SCHEMA, "producer collection schema differs")
        preparation.checked_common_shape(spec["common"])
        exact(spec["task_reports"], TASKS, "all fifteen original process reports required")
        output = preparation.independent_output(output)
        output.mkdir(mode=0o700)
        created = True
        binding = preparation.Binding(spec["common"])
        binding.admit()
        binding.module("tools.hia_current_installation_inputs")
        binding.module("tools.hia_current_worker_production")
        admitted = {task: admit_task(binding, spec["task_reports"][task], task) for task in TASKS}
        configs = configurations(spec["common"], admitted)
        old = binding.module("tools.hia_current_worker_prepared_inputs")
        new = binding.module("tools.hia_current_worker_remaining_inputs")
        require(tuple(old.KINDS) == GROUPS[:3] and tuple(new.KINDS) == GROUPS[3:],
                "canonical three-plus-five input readers changed")
        for kind in GROUPS:
            selected = (old if kind in old.KINDS else new).select(kind, binding.context, configs[kind])
            binding.observe("original complete reader " + kind, selected)
            selected.recheck()
            report["original_admissions"][kind] = selected.report
        report["producer_configurations"] = configs
        report["original_tasks"] = spec["task_reports"]
        report["prepared8_input"] = {"schema": preparation.SCHEMA, "phase": "prepared8",
                                    "common": spec["common"], "producer_configurations": configs}
        report["status"] = "PASS_CURRENT_EIGHT_PRODUCERS"
    except BaseException as error:
        report["error"] = repr(error)
    finally:
        if binding is not None:
            report["closure"].extend(binding.close())
        try:
            capture.close()
        except BaseException as error:
            report["closure"].append({"domain": "original collection inputs", "error": repr(error)})
        if report["closure"]:
            report["status"] = "FAIL"
    report["elapsed_seconds"] = (time.monotonic_ns() - started_ns) / 1e9
    if created:
        ref = sv.new_file(output / "COLLECTION.json", sv.wire(report), mode=0o600)
        print(json.dumps({"report": ref, "status": report["status"], **SCOPE}, sort_keys=True))
    else:
        print(json.dumps({"preflight_report": report}, sort_keys=True))
    return 0 if report["status"] == "PASS_CURRENT_EIGHT_PRODUCERS" else 1


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--input", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--child", action="store_true")
    modes.add_argument("--collect", action="store_true")
    parser.add_argument("--owner-request", type=Path)
    args = parser.parse_args(argv)
    if not args.child:
        require(args.owner_request is None, "only an actual owner selects a child request")
        return (collect if args.collect else run_task)(args.input, args.output)
    require(args.owner_request is not None, "actual original process owner request required")
    capture = sv.Capture()
    try:
        input_path = sv.canonical(args.input)
        spec = sv.document(capture.read(input_path, limit=64 << 20))
        produce_child(spec, args.output, sv.canonical(args.owner_request), input_path)
        return 0
    finally:
        capture.close()


if __name__ == "__main__":
    raise SystemExit(main())
