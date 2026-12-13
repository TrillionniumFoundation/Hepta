"""Metadata-only binder for the reviewed exact048 raw-worker campaign.

Invoke with -B from outside the product checkout. All unknown pins in the
review template are null and are rejected before any output directory exists.
This is not an installation query, a native test, a producer run or device test.
"""
import argparse
from pathlib import Path
import sys
import time
import traceback
from platform_producer_common import *


def pending(value, prefix=""):
    found = []
    if value is None:
        return [prefix]
    if type(value) is dict:
        for key, item in value.items():
            found.extend(pending(item, prefix + "/" + key))
    elif type(value) is list:
        for index, item in enumerate(value):
            found.extend(pending(item, prefix + "/" + str(index)))
    elif type(value) is str and (value.startswith("PENDING") or value.startswith("<")):
        found.append(prefix)
    return found


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--spec", required=True, type=Path)
    parser.add_argument("--spec-sha256", required=True)
    parser.add_argument("--methods-sha256", required=True)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    started = time.monotonic_ns()
    deadline = started + 90_000_000_000
    require(sys.dont_write_bytecode, "use the exact -B entry")
    reject_ambient()
    directory = Path(__file__).resolve().parent
    raw, original = read_file(args.spec, 8 << 20)
    require(digest(args.spec_sha256) and original["sha256"] == args.spec_sha256, "specification SHA")
    spec = document(raw)
    require(type(spec) is dict and set(spec) == {
        "schema", "source", "python", "dependency_inventory", "cold",
        "selection", "owners", "installations"}, "closed input specification")
    require(spec["schema"] == "hepta.audit.six-owner-platform-inputs.v1", "input schema")
    unresolved = pending(spec)
    require(not unresolved, "unread pins remain: " + ",".join(unresolved[:30]))
    output = ordinary_absolute(str(args.output))
    source_root = ordinary_absolute(spec["source"]["root"])
    require(not output.is_relative_to(source_root) and not output.is_relative_to(directory),
            "new evidence is outside qualified source and methods")
    output = new_directory(output)
    save(output / "input-spec.original.json", raw)
    result = {"schema": "hepta.audit.six-owner-platform-binding-attempt.v1",
              "status": "FAIL", "metadata_only": True, "emission_occurred": False,
              "native_entry_invoked": False, "target_execution": False,
              "budget_seconds": 90, "started_monotonic_ns": started}
    try:
        before, source, inputs = snapshot(spec, directory, args.methods_sha256, deadline)
        before_ref = save_json(output / "before.json", before)
        after, _, _ = snapshot(spec, directory, args.methods_sha256, deadline)
        after_ref = save_json(output / "after.json", after)
        require(after == before, "source/tool/input/method custody changed during binding")
        final_spec_raw, final_spec = read_file(args.spec, 8 << 20)
        require(final_spec_raw == raw and final_spec == original, "original spec custody changed")
        check_deadline(deadline)
        binding = {"schema": "hepta.audit.six-owner-platform-binding.v1",
            "status": "BOUND_EXISTING_INPUTS", "producer_commit": COMMIT, "producer_tree": TREE,
            "source_files": FILES, "source_bytes": SOURCE_BYTES,
            "method_directory": str(directory), "methods_sha256": args.methods_sha256,
            "spec": spec, "spec_sha256": original["sha256"], "snapshot": before,
            "before": before_ref, "after": after_ref,
            "emission_occurred": False, "target_execution": False,
            "raw_continuous_custody_since_original_build_proved": False,
            "scope": "current whole-file identity plus the retained original typed receipts",
            "qualification_transfer": False}
        ref = save_json(output / "binding.json", binding)
        check_deadline(deadline)
        result.update(status="PASS", binding=ref, before=before_ref, after=after_ref,
            owner_binding=inputs["owners"], installations={
                target: item["pins"] for target, item in inputs["installations"].items()},
            expected_subjects=22, source_files=FILES, source_bytes=SOURCE_BYTES,
            source_tree=TREE, qualification_launch_authorized_by_this_file=False)
    except BaseException as error:
        result["error"] = {"type": type(error).__name__, "message": str(error),
                           "traceback": traceback.format_exc()}
    result["finished_monotonic_ns"] = time.monotonic_ns()
    result["within_metadata_budget"] = result["finished_monotonic_ns"] < deadline
    if not result["within_metadata_budget"]:
        result["status"] = "FAIL"
    summary = save_json(output / "preparation-summary.json", result)
    print(json.dumps({"status": result["status"], "summary": summary,
                      "binding": result.get("binding"), "executed_producer": False},
                     sort_keys=True), flush=True)
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
