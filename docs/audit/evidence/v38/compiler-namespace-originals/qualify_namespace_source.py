"""Fixed Source data-mapping control and official metadata; no native entry."""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import sys
import time

SUPERVISOR_GIT = "edb13a84224a58f2d79bca5b95eba22dd8b19573"
BASE = "7db65ac526edbeb1a30720551b4212eb98ac0c8d"
SOURCE_ID = ("tests.test_hia_compiler_owned_profile.CompilerOwnedProfileSourceTests."
             "test_adapter_checks_policy_original_source_and_bounds_before_allocation")
DERIVED = ("docs/HIA_SELFHOST_LANGUAGE_COVERAGE.json", "docs/HIA_SELFHOST_CORE_SUPPORT.json")


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + bytes([0]) + raw).hexdigest()}


def main():
    if sys.flags.isolated != 1 or not sys.dont_write_bytecode:
        raise ValueError("isolated bytecode-free Source method required")
    parser = argparse.ArgumentParser()
    for name in ("source", "source-map", "supervisor", "plan", "plan-sha256", "evidence"):
        parser.add_argument("--" + name, required=True)
    args = parser.parse_args()
    began = time.monotonic()
    deadline = began + 180.0
    source = Path(args.source).resolve(strict=True)
    sp = Path(args.supervisor).resolve(strict=True)
    sr = sp.read_bytes()
    if pin(sr)["git_blob"] != SUPERVISOR_GIT:
        raise ValueError("original Source supervisor differs")
    spec = importlib.util.spec_from_file_location("frozen_source_supervisor", sp)
    sup = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sup)
    sup.platform_precheck()
    sup.read_pinned(sp, pin(sr), 1 << 20)
    pr, _ = sup.read_stable(Path(args.plan), 1 << 20)
    if pin(pr)["sha256"] != args.plan_sha256:
        raise ValueError("plan SHA differs")
    plan = json.loads(pr)
    constants = {
        "schema": "hepta.audit.compiler-region-source-plan.v1", "enabled": True,
        "base_commit": BASE, "source_id": SOURCE_ID, "derived": list(DERIVED),
        "whole_seconds": 180, "post_reserve_seconds": 30, "phase_seconds": 30,
        "cleanup_seconds": 3, "stream_bytes": 4 << 20,
        "scope": "Source data mappings and official metadata only; no target entry",
    }
    if (set(plan) != set(constants) | {"method", "source_map"}
            or any(type(plan[k]) is not type(v) or plan[k] != v for k, v in constants.items())):
        raise ValueError("closed active Source plan differs")
    mp = Path(__file__).resolve(strict=True)
    mr = sup.read_pinned(mp, plan["method"], 1 << 20)
    map_path = Path(args.source_map)
    map_raw = sup.read_pinned(map_path, plan["source_map"], 2 << 20)
    expected = json.loads(map_raw)
    if expected["file_count"] != 3394:
        raise ValueError("fixed source file count differs")
    evidence = Path(args.evidence)
    evidence.mkdir(mode=0o700, exist_ok=False)
    result = {"schema": "hepta.audit.compiler-region-source-result.v1", "status": "HOLD",
              "base_commit": BASE, "method": pin(mr), "supervisor": pin(sr), "plan": pin(pr),
              "author_map": pin(map_raw), "Source_ids": [], "Native_execution": False,
              "target_execution": False, "original_two_second_timeout": "UNRESOLVED",
              "data_mapping_is_not_native_target_execution": True,
              "whole_seconds": 180, "post_reserve_seconds": 30, "phase_seconds": 30,
              "cleanup_seconds": 3, "stream_cap": 4 << 20}
    error = None
    after_tests = round_one = tools_before = None
    labels = []
    env = dict(os.environ)
    env.update({"PYTHONDONTWRITEBYTECODE": "1", "PYTHONHASHSEED": "0", "LC_ALL": "C.UTF-8"})

    def left(*, post=False):
        if time.monotonic() >= deadline - (0 if post else 30):
            raise TimeoutError("original Source method deadline exhausted")

    def keep_map(name, value):
        result[name] = sup.save(evidence / (name + ".json"), sup.wire(value))

    def run(label, argv):
        labels.append(label)
        return sup.run_phase(label, argv, 30.0, source=source, env=env,
                             evidence=evidence, deadline=deadline)

    try:
        tools_before = sup.tools_snapshot()
        result["tools_before"] = sup.save(evidence / "tools-before.json", sup.wire(tools_before))
        before = sup.source_snapshot(source, expected)
        keep_map("source-before", before)
        if before != expected:
            raise ValueError("complete source differs from frozen author map")
        rows = {row["path"]: row for row in before["files"]}
        for number in (1, 2):
            prefix = "round" + str(number)
            for label, tail in (
                    ("coverage", ["tests/test_hia_selfhost_language_coverage.py", "--generate-inventory"]),
                    ("support", ["tools/generate_hia_selfhost_contract.py"]),
                    ("check", ["tools/generate_hia_selfhost_contract.py", "--check"])):
                run(prefix + "-" + label, [sys.executable, "-I", "-B", *tail])
            current = sup.source_snapshot(source, expected)
            changed = {row["path"] for row in current["files"] if row != rows[row["path"]]}
            if not changed <= set(DERIVED):
                raise ValueError("official projection changed a non-derived file")
            keep_map(prefix + "-map", current)
            if number == 1:
                round_one = current
            elif current != round_one:
                raise ValueError("complete official generation rounds differ")
            for index, path in enumerate(DERIVED):
                raw, _ = sup.read_stable(source / path, 16 << 20)
                result.setdefault("outputs", []).append({
                    "source_path": path, "round": number,
                    **sup.save(evidence / (prefix + "-output-" + str(index) + ".json"), raw)})
            left()
        run("source-region", [sys.executable, "-I", "-B", "tools/run_hia_unittest_gate.py", SOURCE_ID])
        stderr, _ = sup.read_stable(evidence / "source-region.stderr", 4 << 20)
        text = stderr.decode("utf-8", errors="strict")
        observed = re.findall(r"^(test_[a-z0-9_]+) \(([^()]+)\) \.\.\. ok$", text, re.MULTILINE)
        if (observed != [(SOURCE_ID.rsplit(".", 1)[1], SOURCE_ID)]
                or "\nRan 1 test in " not in text or not text.rstrip().endswith("\nOK")):
            raise ValueError("exact single Source ID did not complete successfully")
        result["Source_ids"] = [SOURCE_ID]
        after_tests = sup.source_snapshot(source, expected)
        keep_map("source-after-tests", after_tests)
        if after_tests != round_one:
            raise ValueError("Source check changed source bytes")
        result["status"] = "SOURCE_DATA_MAPPING_AND_METADATA_PASS"
    except BaseException as caught:
        error = caught
        result["failure"] = {"type": type(caught).__name__, "message": str(caught)}
    finally:
        try:
            left(post=True)
            current = sup.source_snapshot(source, expected)
            keep_map("source-final", current)
            tools_after = sup.tools_snapshot()
            result["tools_after"] = sup.save(evidence / "tools-after.json", sup.wire(tools_after))
            for path, raw, limit in ((mp, mr, 1 << 20), (sp, sr, 1 << 20),
                                     (Path(args.plan), pr, 1 << 20), (map_path, map_raw, 2 << 20)):
                sup.read_pinned(path, pin(raw), limit)
            if error is None and (after_tests is None or current != after_tests
                                  or tools_before != tools_after):
                raise ValueError("final complete source or tool observation differs")
            left(post=True)
        except BaseException as final_error:
            result["final_observation_failure"] = {
                "type": type(final_error).__name__, "message": str(final_error)}
            result["status"] = "HOLD"
            if error is None or not isinstance(final_error, Exception):
                error = final_error
        result["commands"] = [
            json.loads((evidence / (label + ".command.json")).read_bytes())
            for label in labels if (evidence / (label + ".command.json")).is_file()]
        result["command_records"] = sup.save(evidence / "commands.json", sup.wire(result["commands"]))
        result["seconds"] = time.monotonic() - began
        if error is not None:
            result["status"] = "HOLD"
        sup.save(evidence / "result.json", sup.wire(result))
    try:
        left(post=True)
        print(json.dumps({"status": result["status"], "Source_ids": result["Source_ids"],
                          "command_count": len(result["commands"]), "seconds": result["seconds"],
                          "Native_execution": False, "target_execution": False,
                          "original_two_second_timeout": "UNRESOLVED"}, sort_keys=True))
        sys.stdout.flush()
        left(post=True)
    except BaseException as late_error:
        sup.save(evidence / "late-failure.json", sup.wire(
            {"status": "HOLD", "type": type(late_error).__name__, "message": str(late_error)}))
        raise
    if error is not None:
        if not isinstance(error, Exception):
            raise error
        print(type(error).__name__ + ": " + str(error), file=sys.stderr, flush=True)
        return 1
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
