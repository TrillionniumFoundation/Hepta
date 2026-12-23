"""Replay whole RX custody on this source's completed word64 matrix target.

A test witness only: original 191 compiler calls, 27 groups and 1,378 entries
must have completed at the same physical source. The child loads the current
u8-cast target, performs 18 controls and never calls its entry.
"""
from __future__ import annotations
import argparse
from hashlib import sha256
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
NAMES = (
    "actual_ELF_whole_page_and_symbol", "actual_sealed_image_and_complete_RX_pages",
    "same_inode_wrong_device", "same_device_wrong_inode", "RX_file_offset",
    "writable_executable_map", "shared_executable_map", "missing_prefix_of_page",
    "missing_suffix_of_page", "extra_executable_alias", "actual_dlsym_address_changed",
    "bool_entry_is_not_an_address", "actual_RX_padding_mutation_past_p_filesz",
    "actual_original_full_page_restored", "IFUNC_probe_refused", "undefined_probe_refused",
    "probe_outside_executable_section", "probe_extent_exceeds_executable_segment",
)
LIMITS = {"wall_seconds": 20, "CPU_seconds": 10, "cleanup_seconds": 3,
          "address_bytes": 256 << 20, "stack_bytes": 8 << 20}


def require(value, message):
    if not value:
        raise ValueError(message)


def canonical(value):
    return (json.dumps(value, sort_keys=True, indent=2, allow_nan=False) + "\n").encode()


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def create(path, raw):
    fd = os.open(path, os.O_CREAT | os.O_EXCL | os.O_WRONLY | os.O_NOFOLLOW, 0o600)
    with os.fdopen(fd, "wb") as stream:
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())


def capture(path):
    require(path.is_absolute() and path == path.resolve(strict=True), "exact ordinary path required")
    before = path.lstat()
    require(stat.S_ISREG(before.st_mode) and before.st_nlink == 1, "one ordinary file required")
    raw = path.read_bytes()
    fields = ("st_dev", "st_ino", "st_mode", "st_nlink", "st_size", "st_mtime_ns", "st_ctime_ns")
    identity = tuple(getattr(before, name) for name in fields)
    require(identity == tuple(getattr(path.lstat(), name) for name in fields)
            and len(raw) == before.st_size, "input changed during complete read")
    return raw, identity


def run(root, component_report, output):
    require(sys.flags.isolated == 1 and sys.dont_write_bytecode, "isolated no-bytecode interpreter required")
    require(root == ROOT and root.resolve(strict=True) == root, "exact source root required")
    require(not any(name.startswith(("HIA_", "HEPTA_")) for name in os.environ),
            "ambient qualification selector refused")
    require(component_report.is_absolute() and component_report.name == "report.json"
            and not component_report.is_relative_to(root), "external original matrix report required")
    require(output.is_absolute() and output.resolve() == output and not output.exists()
            and not output.is_relative_to(root) and not output.is_relative_to(component_report.parent),
            "fresh independent external output required")
    sys.path.insert(0, str(root))
    from tools.hia_selfhost_process_owner import run_owned
    from experiments.hia_compiler_modules_v5_workspace.compile_workspace import owner_completed
    from experiments.hia_word64_consumers import word64_admission, word64_effect_cases, word64_unsigned_cases
    artifacts = {}
    def read(path):
        if path not in artifacts:
            artifacts[path] = capture(path)
        return artifacts[path][0]
    report_raw = read(component_report)
    report = json.loads(report_raw)
    require(type(report) is dict and report.get("schema") == "hepta.audit.word64-native-effects.v1"
            and report.get("status") == "WORD64_NATIVE_EFFECT_AND_TYPE_CONTROLS_PASSED"
            and report.get("source_root") == str(root) and report.get("source_unchanged") is True
            and "error" not in report
            and report.get("budgets") == {"wall_seconds": 20, "CPU_seconds": 10,
                "cleanup_seconds": 3, "address_bytes": 256 << 20,
                "output_bytes": 1 << 20, "workspace_bytes": 1 << 20},
            "complete original bounded matrix report required")
    source_path = component_report.parent / "source-before.json"
    source = json.loads(read(source_path))
    tracked = subprocess.check_output(["git", "-C", str(root), "ls-files", "-z"]).decode().split("\0")
    paths = {root / name for name in tracked if name}
    paths.update(HERE / name for name in word64_admission.SOURCE_FILES)
    require(type(source) is dict and set(source) == {str(path.relative_to(root)) for path in paths}
            and type(report.get("source_files")) is int and report["source_files"] == len(paths),
            "complete current source roster required")
    for path in sorted(paths):
        row = source[str(path.relative_to(root))]
        current = read(path)
        require(type(row) is dict and set(row) == {"bytes", "sha256", "physical"}
                and type(row["bytes"]) is int and row["bytes"] == len(current)
                and row["sha256"] == sha256(current).hexdigest()
                and type(row["physical"]) is list and len(row["physical"]) == 7
                and all(type(value) is int for value in row["physical"])
                and tuple(row["physical"]) == artifacts[path][1],
                "matrix source bytes or physical identity changed: " + str(path.relative_to(root)))
    cases, targets = word64_effect_cases.cases(), word64_unsigned_cases.documents()
    checks = [{"name": row["name"], "accepted": row["accepted"],
               "legacy_object_bytes_equal": row["legacy"], "passed": True} for row in cases]
    require(len(cases) == 142 and type(report.get("checks")) is list
            and all(type(row) is dict and all(type(row.get(key)) is bool
                    for key in ("accepted", "legacy_object_bytes_equal", "passed"))
                    for row in report["checks"])
            and report["checks"] == checks
            and type(report.get("target_groups")) is list and len(report["target_groups"]) == len(targets) == 27
            and type(report.get("target_entries")) is int and report["target_entries"] == 1378,
            "original complete case and target rosters required")
    groups = report["target_groups"]
    for actual, expected in zip(groups, targets, strict=True):
        require(type(actual) is dict and actual.get("name") == expected["name"]
                and actual.get("kind") == expected["kind"] and actual.get("origin") == expected["origin"]
                and type(actual.get("entries")) is int and actual["entries"] == len(expected["samples"])
                and actual.get("passed") is True, "original complete typed group differs")
    expected_calls = {"B1", "B2", "legacy-object", "current-object"}
    expected_calls.update("case-" + row["name"] for row in cases)
    expected_calls.update("legacy-" + row["name"] for row in cases if row["legacy"])
    expected_calls.update("target-compile-" + row["name"] for row in targets)
    calls = report.get("native_calls")
    require(type(calls) is list and len(calls) == len(expected_calls) == 191
            and all(type(row) is dict and type(row.get("label")) is str for row in calls)
            and {row["label"] for row in calls} == expected_calls,
            "original complete 191 native compiler calls required")
    target_row = next(row for row in groups if row["name"] == "u8-cast")
    expected_target = next(row for row in targets if row["name"] == "u8-cast")
    target = component_report.parent / "target-u8-cast"
    compiler = component_report.parent / "target-compile-u8-cast"
    expected_paths = {
        "custody_child": HERE / "word64_custody_child.py",
        "type_child": HERE / "word64_type_child.py",
        "qualifier": HERE / "qualify_word64_custody.py",
        "component_qualifier": HERE / "qualify_word64_effects.py",
        "component_report": component_report, "source_before": source_path,
        "target": target / "target.so", "target_source": target / "source.json",
        "target_object": target / "target.o", "execute_request": target / "execute/request.json",
        "execute_owner": target / "execute/owner.json", "execute_stdout": target / "execute/stdout.raw",
        "compiler_output": compiler / "output.bin", "compiler_owner": compiler / "owner.json",
        "compiler_stdout": compiler / "stdout.raw",
        "compiler_input": compiler / "input.bin", "compiler_request": compiler / "request.json",
        "execute_observed": target / "execute/owner-observed.json",
        "compiler_observed": compiler / "owner-observed.json",
    }
    files = {name: {"path": str(path), **pin(read(path))} for name, path in expected_paths.items()}
    require(pin(read(expected_paths["target"])) == target_row["linked_test_image"]
            and pin(read(expected_paths["target_source"])) == target_row["source"]
            and pin(read(expected_paths["target_object"])) == target_row["object"]
            and pin(read(expected_paths["execute_owner"])) == target_row["owner"]
            and pin(read(expected_paths["execute_stdout"])) == target_row["observation"]
            and read(expected_paths["target_source"]) == canonical(expected_target["core"]),
            "original u8-cast output or observation differs")
    request_raw = read(expected_paths["execute_request"])
    request = json.loads(request_raw)
    require(request == {"image": str(expected_paths["target"]),
            "image_sha256": files["target"]["sha256"], "samples": expected_target["samples"]},
            "original actual u8-cast request differs")
    observations = [{**sample, "C_status": 0, "actual": sample["expected"],
                     "backings_unchanged": True, "complete_RX_bytes_unchanged": True}
                    for sample in expected_target["samples"]]
    require(json.loads(read(expected_paths["execute_stdout"])) == {
        "status": "TYPED_TARGET_NATIVE_RETURNED", "image_sha256": files["target"]["sha256"],
        "request_sha256": sha256(request_raw).hexdigest(), "observations": observations,
        "all_seals": True, "target_entries": len(observations)},
        "original complete actual native return observations differ")
    compile_row = next(row for row in calls if row["label"] == "target-compile-u8-cast")
    data = read(expected_paths["compiler_output"])
    obj = read(expected_paths["target_object"])
    require(type(compile_row.get("core_u32")) is int and compile_row["core_u32"] == len(obj)
            and read(expected_paths["compiler_input"]) == expected_target["packet"]
            and pin(expected_target["packet"]) == compile_row["input"]
            and pin(data) == compile_row["output"] and len(data) == 1 << 20
            and data == obj + b"\xa5" * ((1 << 20) - len(obj))
            and pin(read(expected_paths["compiler_owner"])) == compile_row["owner"]
            and pin(read(expected_paths["compiler_stdout"])) == compile_row["receipt"],
            "original full target compiler output differs")
    for name in ("execute", "compiler"):
        receipt_raw = read(expected_paths[name + "_owner"])
        receipt = json.loads(receipt_raw)
        observed_owner = json.loads(read(expected_paths[name + "_observed"]))
        require(owner_completed(observed_owner)
                and observed_owner.get("schema") == "hepta.hia.selfhost-process-owner.v1"
                and observed_owner.get("receipt_sha256") == sha256(receipt_raw).hexdigest()
                and {key: value for key, value in observed_owner.items()
                     if key not in ("supervisor_returncode", "receipt_sha256")} == receipt,
                "actual supervisor observation and original raw receipt differ")
    output.mkdir(mode=0o700)
    witness = {"schema": "hepta.audit.word64-custody-request.v1", "source_root": str(root),
               "component_report": str(component_report), "files": files}
    witness_raw = canonical(witness)
    create(output / "request.json", witness_raw)
    result = {"schema": "hepta.audit.word64-custody.v1", "status": "HOLD",
              "component_report": {"path": str(component_report), **pin(report_raw)},
              "source_files": len(paths), "limits": LIMITS, "target_entries": 0,
              "complete_current_G3_qualified": False, "whole_controller_qualified": False}
    started = time.monotonic()
    try:
        require(all(capture(path) == old for path, old in artifacts.items()), "input changed before child")
        owner = run_owned([sys.executable, "-I", "-S", "-B", str(expected_paths["custody_child"]),
                           str(output / "request.json"), sha256(witness_raw).hexdigest()],
            cwd=output, env=dict(os.environ), stdout_path=output / "stdout.raw",
            stderr_path=output / "stderr.raw", receipt_path=output / "owner.json",
            qualification_seconds=20, cleanup_seconds=3)
        require(owner_completed(owner), "original 20+3 custody owner did not complete")
        observed = json.loads((output / "stdout.raw").read_bytes())
        require(type(observed) is dict and observed.get("schema") == "hepta.audit.word64-custody-child.v1"
                and observed.get("status") == "PASS" and type(observed.get("count")) is int
                and observed["count"] == 18 and type(observed.get("target_entries")) is int
                and observed["target_entries"] == 0 and observed.get("limits") == LIMITS
                and observed.get("request_sha256") == sha256(witness_raw).hexdigest()
                and observed.get("component_report_sha256") == sha256(report_raw).hexdigest()
                and observed.get("image_sha256") == files["target"]["sha256"]
                and observed.get("input_closure_unchanged") is True
                and type(observed.get("checks")) is list
                and [row.get("name") for row in observed["checks"]] == list(NAMES)
                and all(row.get("status") == "PASS" for row in observed["checks"]),
                "all 18 original custody controls and complete return required")
        result.update(status="WORD64_NATIVE_CUSTODY_CONTROLS_PASSED", checks=observed["checks"],
                      owner=pin((output / "owner.json").read_bytes()),
                      observation=pin((output / "stdout.raw").read_bytes()))
    finally:
        result["seconds"] = time.monotonic() - started
        result["source_and_inputs_unchanged"] = all(capture(path) == old for path, old in artifacts.items())
        if result["source_and_inputs_unchanged"] is not True:
            result["status"] = "HOLD"
        create(output / "report.json", canonical(result))
        require(result["source_and_inputs_unchanged"], "source or original input closure changed")
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--compiler-root", required=True, type=Path)
    parser.add_argument("--component-report", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    result = run(args.compiler_root, args.component_report, args.output)
    print(json.dumps({"status": result["status"], "checks": len(result["checks"]),
                      "target_entries": 0, "seconds": result["seconds"]}, sort_keys=True))


if __name__ == "__main__":
    main()
