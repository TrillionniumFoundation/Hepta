"""Read-only custody around the two unchanged original source gate entries.

The workflow executes the exact candidate helper itself, preserving its owner,
physical current 24, original Core body and separate 1800-second inspect domain.
This observer does not execute or substitute tests and grants no native status.
"""
import argparse
import ast
import base64
import hashlib
import json
import os
from pathlib import Path
import stat
import sys
import time
import traceback
import types

PLAN_SHA256 = "4cf9d5e66b2b2fe3996dfe2ba4ca9e3bf9c18fdb4a04ff346f088293402470b4"
HELPER = "tools/hia_core_reference_source.py"
HELPER_PIN = (48064, "29f4ee7426d1fb6a9bd0c883ec467916fface80b002356d0d2508856a170bf25")
EXPECTED_STATUS = "CURRENT_PROOF_AND_REVIEWED_REFERENCE_CONTROLS_PASS"
MAXIMUM = 64 << 20

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)

def held(path, maximum=64 << 20):
    path = Path(path).absolute()
    assert ".." not in path.parts
    fds = []
    parents = []
    try:
        fds.append(os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW))
        for part in path.parts[1:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fds[-1])
            parents.append((fds[-1], part, child, os.fstat(child)))
            fds.append(child)
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fds[-1])
        fds.append(fd)
        before = os.fstat(fd)
        assert stat.S_ISREG(before.st_mode) and before.st_uid == os.geteuid() and before.st_nlink == 1
        assert before.st_size <= maximum
        blocks = []
        count = 0
        while True:
            block = os.read(fd, min(1 << 20, maximum + 1 - count))
            if not block:
                break
            blocks.append(block)
            count += len(block)
            assert count <= maximum
        assert count == before.st_size and stamp(os.fstat(fd)) == stamp(before)
        assert stamp(os.stat(path.name, dir_fd=fds[-2], follow_symlinks=False)) == stamp(before)
        for parent, name, child, old in parents:
            for now in (os.fstat(child), os.stat(name, dir_fd=parent, follow_symlinks=False)):
                assert (now.st_dev, now.st_ino, now.st_mode) == (old.st_dev, old.st_ino, old.st_mode)
        return b"".join(blocks), stat.S_IMODE(before.st_mode)
    finally:
        for fd in reversed(fds):
            os.close(fd)



def canonical(value):
    return (json.dumps(value, ensure_ascii=True, sort_keys=True,
                       separators=(",", ":"), allow_nan=False) + "\n").encode("ascii")


def require(test, message):
    if not test:
        raise ValueError(message)


def load_helper(source):
    raw, mode = held(source / HELPER)
    require(pin(raw) == {"bytes": HELPER_PIN[0], "sha256": HELPER_PIN[1]}
            and mode == 0o644, "exact admitted helper differs")
    module = types.ModuleType("_combined_original_source_reader")
    module.__file__ = str(source / HELPER)
    exec(compile(raw, module.__file__, "exec", dont_inherit=True), module.__dict__)
    require(held(source / HELPER)[0] == raw, "helper changed during load")
    return module


def load_plan():
    raw, mode = held(Path(__file__).absolute().with_name("combined-core-plan.json"))
    require(hashlib.sha256(raw).hexdigest() == PLAN_SHA256 and mode == 0o644,
            "fixed complete plan differs")
    return json.loads(raw)


def capture(output, helper, relative, value):
    raw = value if type(value) is bytes else canonical(value)
    with helper.Tree(output) as tree:
        result = tree.write(relative, raw)
    return result


def bind_source(source, helper, plan):
    with helper.Tree(source) as tree:
        state = helper.git_state(tree)
        require(state["head"] == plan["candidate"] and state["tree"] == plan["tree"],
                "actual source Git head/tree differs")
        commit = helper.git(source, "cat-file", "commit", state["head"])
        parents = [line.split(b" ", 1)[1].decode("ascii") for line in
                   commit.split(b"\n\n", 1)[0].splitlines() if line.startswith(b"parent ")]
        require(parents == plan["ordered_parents"], "actual ordered parents differ")
        changed = helper.git(source, "diff", "--name-only", "--no-renames",
                             plan["comparison_base"], plan["candidate"], "--")
        require(sorted(changed.decode("utf-8").splitlines())
                == sorted(row["path"] for row in plan["changed_files"]),
                "complete actual combined change set differs")
        for row in plan["changed_files"]:
            raw, mode, unused_identity = tree.read(row["path"])
            require(pin(raw) == {"bytes": row["bytes"], "sha256": row["sha256"]}
                    and mode == 0o644 and state["files"][row["path"]]["git_blob"] == row["git"],
                    "complete changed source pin differs: " + row["path"])
        rows = helper.inventory(tree, state["files"])
        require(len(rows) == plan["complete_source"]["files"]
                and sum(row["bytes"] for row in rows.values()) == plan["complete_source"]["bytes"],
                "complete source cardinality or byte count differs")
        require(helper.git_state(tree) == state, "source Git state changed during binding")
        return state, rows


def original_entries(source, helper, plan):
    with helper.Tree(source) as tree:
        workflow = tree.read(".github/workflows/hia-core.yml")[0]
        prior = helper.git(source, "show", plan["comparison_base"] + ":.github/workflows/hia-core.yml")
        expected = plan["original_workflow"]
        require(pin(prior) == {"bytes": expected["bytes"], "sha256": expected["sha256"]},
                "full original workflow identity")
        reconstructed = prior.decode("utf-8")
        for before, after in plan["workflow_exact_edits"]:
            require(reconstructed.count(before) == 1, "exact workflow original occurrence")
            reconstructed = reconstructed.replace(before, after, 1)
        require(reconstructed.encode("utf-8") == workflow, "whole two-edit original workflow inverse")
        raw_body = held(Path(__file__).absolute().with_name("original-core-stdin.py"))[0]
        require(pin(raw_body) == plan["original_core_body"], "whole Core stdin pin")
        selectors = helper.check_core_body(raw_body)
        require(len(selectors) == 197, "complete original Core selectors")
        require(b"timeout-minutes: 30" in workflow, "original inspect boundary absent")
        return list(selectors)


def preflight(args, helper, plan):
    args.output.mkdir(mode=0o700)
    report = {"schema": "hepta.combined-original-source-preflight.v1", "status": "HOLD",
              "candidate": plan["candidate"], "tree": plan["tree"],
              "ordered_parents": plan["ordered_parents"],
              "original_entire_core_workflow_prerequisites_executed": False,
              "native_or_installation_qualification": False}
    started = time.monotonic()
    try:
        require(sys.version_info[:2] == (3, 14), "original Python major/minor required")
        selectors = original_entries(args.source, helper, plan)
        state, rows = bind_source(args.source, helper, plan)
        report["physical_git"] = {key: value for key, value in state.items() if key != "files"}
        report["complete_source_count"] = len(rows)
        report["complete_source_bytes"] = sum(row["bytes"] for row in rows.values())
        report["physical_inventory"] = capture(args.output, helper, "physical-before.json", rows)
        report["source_git_inventory"] = capture(args.output, helper, "source-git-inventory.json", state)
        report["original_core_selectors"] = selectors
        report["original_body"] = plan["original_core_body"]
        report["original_core_step_timeout_seconds"] = None
        report["original_inspect_step_timeout_seconds"] = 1800
        report["original_owned_cleanup_seconds"] = 3
        report["status"] = "EXACT_COMBINED_SOURCE_AND_ORIGINAL_ENTRIES_BOUND"
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error),
                           "traceback": traceback.format_exc()}
    report["elapsed_seconds"] = time.monotonic() - started
    receipt = capture(args.output, helper, "preflight-report.json", report)
    print("CORE_FULL_PREFLIGHT " + json.dumps({"pin": receipt, "report": report}, sort_keys=True), flush=True)
    return 0 if report["status"] == "EXACT_COMBINED_SOURCE_AND_ORIGINAL_ENTRIES_BOUND" else 1


def read_record(tree, relative):
    raw, mode, unused_identity = tree.read(relative, MAXIMUM)
    require(mode == 0o600, "private evidence mode: " + relative)
    return raw, json.loads(raw)


def validate_suite(receipt, expected_scope, expected_source, expected_selectors, expected_count):
    require(type(receipt) is dict
            and receipt["schema"] == "hepta.core-reference-suite-observation.v1"
            and receipt["scope"] == expected_scope and receipt["source"] == expected_source
            and receipt["original_selectors"] == expected_selectors
            and receipt["passed"] is True and receipt["original_exit_code"] == 0
            and receipt["runner_restored"] is True
            and receipt["runner_not_replaced_by_suite"] is True and receipt["error"] is None,
            "original suite result or source scope differs")
    observed = receipt["observations"]
    require(type(observed) is list and len(observed) == 1, "one complete original suite")
    row = observed[0]
    actual = row["actual_test_ids"]
    planned = row["planned_test_ids"]
    require(type(planned) is list and planned and planned == actual
            and row["tests_run"] == len(planned) and row["original_was_successful"] is True
            and row["complete_anomaly_free"] is True,
            "whole actual original method inventory differs")
    if expected_count is not None:
        require(row["tests_run"] == expected_count, "exact independently fixed suite count")
    require(all(type(row[key]) is int and row[key] == 0 for key in
                ("errors", "failures", "skipped", "expected_failures", "unexpected_successes")),
            "original suite anomaly")
    return {"actual_test_count": len(actual), "planned_test_ids": planned,
            "actual_test_ids": actual, "complete_original_suite": True}


def validate_gate(root, scope, outcome, source, helper, plan, before, state, core_selectors):
    with helper.Tree(root) as output:
        raw, report = read_record(output, "report.json")
        require(outcome == "success", "actual workflow gate did not exit zero")
        require(not os.path.lexists(root / "late-outcome.json"), "gate late outcome present")
        require(report["schema"] == "hepta.core-reference-source-view.v1"
                and report["status"] == EXPECTED_STATUS and report["scope"] == scope
                and report["scope_budget_seconds"] == (None if scope == "core" else 1800)
                and report.get("error") is None, "original gate report not complete")
        expected_git = {key: value for key, value in state.items() if key != "files"}
        require(report["physical_git"] == expected_git
                and report["complete_source_count"] == plan["complete_source"]["files"]
                and report["complete_source_bytes"] == plan["complete_source"]["bytes"]
                and report["physical_source"] == str(source)
                and report["reviewed_source"] == str(root / "reviewed-source"),
                "source identity in original gate differs")
        require(report["adapter"] == {"bytes": HELPER_PIN[0], "sha256": HELPER_PIN[1]},
                "actual helper pin differs")
        require(all(report[key] is True for key in
                    ("physical_source_full_readback_identical", "reviewed_source_full_readback_identical",
                     "current_proof_controls_passed", "reviewed_reference_controls_passed")),
                "original final source or test obligation incomplete")
        require(all(report[key] is False for key in
                    ("reference_tests_are_current_product_qualification",
                     "current_product_execution_qualified", "whole_native_stack_qualified")),
                "scope was improperly promoted")
        snapshots = {}
        for key, name in (("physical_inventory_before", "physical-before.json"),
                          ("physical_inventory_after", "physical-after.json"),
                          ("reviewed_inventory_before", "reviewed-before.json"),
                          ("reviewed_inventory_after", "reviewed-after.json")):
            data, value = read_record(output, name)
            require(pin(data) == report[key], "full snapshot pin differs")
            snapshots[name] = value
        require(snapshots["physical-before.json"] == snapshots["physical-after.json"] == before,
                "complete source before/after identity differs")
        require(snapshots["reviewed-before.json"] == snapshots["reviewed-after.json"],
                "reviewed complete source before/after differs")
        reviewed = snapshots["reviewed-before.json"]
        require(set(reviewed) == set(before), "reviewed complete source set differs")
        expected_projection = [helper.PROOF]
        projected_raw = {helper.PROOF: {"bytes": helper.PRIOR_PIN[0], "sha256": helper.PRIOR_PIN[1]}}
        if scope == "core":
            expected_projection += sorted(helper.BOOTSTRAP_PROOF_SOURCE_RELATIONS)
            for name, item in helper.BOOTSTRAP_PROOF_SOURCE_RELATIONS.items():
                projected_raw[name] = {"bytes": item["old_bytes"], "sha256": item["old_sha256"]}
            pair = report["bootstrap_producer_reader_pair"]
            require(pair["fixed_relations_sha256"] == helper.BOOTSTRAP_RELATIONS_SHA256
                    and pair["deeper_original393_qualifier_projection_applied"] is False,
                    "reviewed bootstrap endpoint scope")
        else:
            require("bootstrap_producer_reader_pair" not in report, "inspect acquired extra projection")
        require(report["projected_paths"] == expected_projection, "projected path set differs")
        for name, original in before.items():
            observed = reviewed[name]
            expected_pin = projected_raw.get(name, {"bytes": original["bytes"], "sha256": original["sha256"]})
            require({key: observed[key] for key in ("bytes", "sha256")} == expected_pin,
                    "reviewed source byte map differs: " + name)
            require(observed["mode"] == original["mode"], "reviewed source mode differs: " + name)
            require((observed["identity"]["st_dev"], observed["identity"]["st_ino"])
                    != (original["identity"]["st_dev"], original["identity"]["st_ino"]),
                    "private source aliases physical source")
        selectors = core_selectors if scope == "core" else plan["original_inspect_selectors"]
        require(report["original_selectors"] == selectors, "original selector set changed")
        require(len(report["commands"]) == 2, "both physical and original commands required")
        summaries = []
        for command, label, kind, cwd, tests in zip(
                report["commands"], ("physical-current-proof", "original-reference"),
                ("current", scope), (str(source), str(root / "reviewed-source")),
                (24, None if scope == "core" else 3)):
            saved_raw, saved = read_record(output, label + ".command.json")
            require(command == saved and command["label"] == label
                    and command["scope"] == kind and command["cwd"] == cwd
                    and command["returncode"] == 0 and command["timed_out"] is False
                    and command["cleanup_seconds"] == 3 and command["error"] is None
                    and command.get("cleanup_error") is None
                    and command["owned_child_reaped"] is True
                    and command["owned_group_absent"] is True and command["passed"] is True,
                    "original owned command terminal differs")
            for stream in ("stdout", "stderr"):
                complete_raw = output.read(label + "." + stream, MAXIMUM)[0]
                require(pin(complete_raw) == command[stream], "complete original stream differs")
            suite_raw, suite = read_record(output, label + ".suite.json")
            require(pin(suite_raw) == command["suite_receipt"] and suite == command["suite"]
                    and suite["nonce"] == command["nonce"], "actual suite nonce and receipt differ")
            selected = [helper.CURRENT_SELECTOR] if kind == "current" else selectors
            summaries.append(validate_suite(suite, kind, cwd, selected, tests))
        if scope == "core":
            body_raw = output.read("original-core-stdin.py")[0]
            require(pin(body_raw) == plan["original_core_body"] == report["original_body"],
                    "complete actual original Core body differs")
        else:
            require(report["elapsed_seconds"] <= 1800, "inspect original work deadline exceeded")
        return {"report": report, "report_pin": pin(raw), "suites": summaries,
                "full_original_gate_passed": True}


def emit_small_files(root, helper, prefix, record):
    """Full raw receipt/stream custody; inventories remain whole in artifact."""
    if not root.exists():
        record[prefix] = {"absent": True}
        return
    with helper.Tree(root) as tree:
        names = sorted(os.listdir(tree.fd))
        selected = []
        for name in names:
            info = os.stat(name, dir_fd=tree.fd, follow_symlinks=False)
            if stat.S_ISDIR(info.st_mode):
                continue
            require(stat.S_ISREG(info.st_mode), "special evidence leaf")
            raw, mode, identity = tree.read(name, MAXIMUM)
            selected.append({"path": prefix + "/" + name, **pin(raw), "mode": mode,
                             "identity": identity})
            if name.endswith((".stdout", ".stderr", ".suite.json", ".command.json")) or name in (
                    "report.json", "preflight-report.json", "late-outcome.json"):
                encoded = base64.b64encode(raw).decode("ascii")
                for offset in range(0, len(encoded), 24000):
                    print("CORE_FULL_FILE " + json.dumps({
                        "path": prefix + "/" + name, **pin(raw),
                        "base64_offset": offset, "data_base64": encoded[offset:offset+24000],
                        "base64_bytes": len(encoded)}, sort_keys=True), flush=True)
                if not encoded:
                    print("CORE_FULL_FILE " + json.dumps({
                        "path": prefix + "/" + name, **pin(raw), "base64_offset": 0,
                        "data_base64": "", "base64_bytes": 0}, sort_keys=True), flush=True)
        require(sorted(os.listdir(tree.fd)) == names, "evidence leaf set changed")
        record[prefix] = selected


def collect(args, helper, plan):
    started = time.monotonic()
    report = {"schema": "hepta.combined-original-core-inspect-observation.v1", "status": "HOLD",
              "candidate": plan["candidate"], "tree": plan["tree"], "errors": [],
              "workflow_outcomes": {"core": args.core_outcome, "inspect": args.inspect_outcome},
              "original_entire_core_workflow_prerequisites_executed": False,
              "current_product_execution_qualified": False, "whole_native_stack_qualified": False,
              "installation_qualified": False, "gate_reports": {}, "raw_files": {}}
    before = state = selectors = None
    try:
        with helper.Tree(args.output) as tree:
            unused_raw, pre = read_record(tree, "preflight-report.json")
            require(pre["status"] == "EXACT_COMBINED_SOURCE_AND_ORIGINAL_ENTRIES_BOUND",
                    "preflight was not complete")
            inventory_raw, before = read_record(tree, "physical-before.json")
            require(pin(inventory_raw) == pre["physical_inventory"], "preflight inventory binding")
            unused_raw, state = read_record(tree, "source-git-inventory.json")
            selectors = pre["original_core_selectors"]
        for scope, root, outcome in (
                ("core", args.core, args.core_outcome),
                ("inspect", args.inspect, args.inspect_outcome)):
            try:
                report["gate_reports"][scope] = validate_gate(
                    root, scope, outcome, args.source, helper, plan, before, state, selectors)
            except BaseException as error:
                report["errors"].append({"scope": scope, "type": type(error).__name__,
                                         "message": str(error), "traceback": traceback.format_exc()})
                try:
                    with helper.Tree(root) as tree:
                        raw, value = read_record(tree, "report.json")
                    report["gate_reports"][scope] = {"report_pin": pin(raw), "report": value,
                                                     "full_original_gate_passed": False}
                except BaseException as absent:
                    report["gate_reports"][scope] = {"full_original_gate_passed": False,
                                                     "read_error": str(absent)}
        after_state, after = bind_source(args.source, helper, plan)
        report["physical_inventory_after"] = capture(args.output, helper, "physical-after.json", after)
        require(after_state == state and after == before, "complete physical source changed across gates")
        report["complete_physical_source_unchanged"] = True
    except BaseException as error:
        report["errors"].append({"scope": "outer-source-custody", "type": type(error).__name__,
                                 "message": str(error), "traceback": traceback.format_exc()})
    for prefix, root in (("custody", args.output), ("core", args.core), ("inspect", args.inspect)):
        try:
            emit_small_files(root, helper, prefix, report["raw_files"])
        except BaseException as error:
            report["errors"].append({"scope": prefix + "-raw-readback", "type": type(error).__name__,
                                     "message": str(error), "traceback": traceback.format_exc()})
    if (not report["errors"]
            and all(report["gate_reports"].get(scope, {}).get("full_original_gate_passed") is True
                    for scope in ("core", "inspect"))):
        report["status"] = "FULL_ORIGINAL_CORE_AND_INSPECT_WITH_CURRENT_PROOF_PASS"
    report["elapsed_seconds"] = time.monotonic() - started
    receipt = capture(args.output, helper, "complete-report.json", report)
    print("CORE_FULL_RESULT " + json.dumps({"pin": receipt, "report": report}, sort_keys=True), flush=True)
    return 0 if report["status"] == "FULL_ORIGINAL_CORE_AND_INSPECT_WITH_CURRENT_PROOF_PASS" else 1


def main():
    require(sys.dont_write_bytecode and not sys.flags.optimize, "original nonoptimized -B execution")
    parser = argparse.ArgumentParser()
    parser.add_argument("mode", choices=("preflight", "collect"))
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--core", type=Path)
    parser.add_argument("--inspect", type=Path)
    parser.add_argument("--core-outcome")
    parser.add_argument("--inspect-outcome")
    args = parser.parse_args()
    args.source = args.source.absolute()
    args.output = args.output.absolute()
    plan = load_plan()
    helper = load_helper(args.source)
    if args.mode == "preflight":
        return preflight(args, helper, plan)
    require(args.core is not None and args.inspect is not None, "both actual gate directories required")
    args.core, args.inspect = args.core.absolute(), args.inspect.absolute()
    return collect(args, helper, plan)


if __name__ == "__main__":
    raise SystemExit(main())
