"""Pure data readback of the five existing attempts; no project imports."""
from pathlib import Path
import ast
import hashlib
import json
import re

ROOT = Path(__file__).resolve().parent
V1 = ROOT.with_name("current-budgeted-object-001")
V2 = ROOT.with_name("current-budgeted-object-002")
CASES = ((V1, "author", False), (V2, "author", True),
         (V2, "controls", False), (ROOT, "controls", True), (ROOT, "capture", True))
PRODUCTS = tuple("examples/hia_bootstrap/current_budgeted_word_" + name + ".hepta"
                 for name in ("frontend", "object", "linker"))


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def methods(raw):
    return {n.name: ast.dump(n, include_attributes=False)
            for c in ast.parse(raw).body if isinstance(c, ast.ClassDef)
            for n in c.body if isinstance(n, ast.FunctionDef)}


def main():
    observations = []
    for root, phase, success in CASES:
        directory = root / (phase + "-attempt001")
        data = {p.name: p.read_bytes() for p in directory.iterdir() if p.is_file()}
        names = {"BEFORE.json", "AFTER.json", "CHILD_RESULT.json", "RESULT.json", "stdout", "stderr"}
        if phase == "capture":
            names |= {"canonical_" + stem + ".json" for stem in ("frontend", "object", "linker")}
        assert set(data) == names
        row, child, before, after = (json.loads(data[name])
            for name in ("RESULT.json", "CHILD_RESULT.json", "BEFORE.json", "AFTER.json"))
        assert row["phase"] == child["phase"] == phase
        assert before["errors"] == after["errors"] == {}
        assert row["success"] is success and child["success"] is success
        assert row["returncode"] == (0 if success else 1) and row["timed_out"] is False
        assert [row[k] for k in ("budget_seconds", "term_seconds", "kill_seconds")] == [60, 3, 3]
        assert row["group_present_after_wait"] is False
        assert all(row[k] is True for k in ("root_reaped", "group_absent_after_cleanup", "echild_after_reap", "observer_unchanged"))
        assert row["observer_before"] == row["observer_after"]
        observer = "observe_canonical_capture.py" if phase == "capture" else "observe_source_only.py"
        identity = pin((root / observer).read_bytes())
        assert all(row["observer_after"][k] == identity[k] for k in identity)
        assert child["portable_before"] is child["portable_after"] is True
        assert child["target_executed"] is child["native_product_gate"] is False
        assert child["executed_python_code_attested"] is False and child["loaded_read_errors"] == []
        for name in ("BEFORE.json", "AFTER.json", "stdout", "stderr", "CHILD_RESULT.json"):
            assert row[name] == pin(data[name]), (directory, name)
        changed = sorted(p for p in before["files"] if p in after["files"] and before["files"][p] != after["files"][p])
        added = sorted(set(after["files"]) - set(before["files"]))
        removed = sorted(set(before["files"]) - set(after["files"]))
        assert changed == row["changed"] == [] and removed == row["removed"] == []
        assert added == row["added"] == (sorted(PRODUCTS) if root == V2 and phase == "author" else [])
        for path, expected in after["files"].items():
            actual = pin((root / "source" / path).read_bytes())
            assert all(actual[k] == expected[k] for k in actual), path
        for item in child["loaded_source_files"]:
            actual = after["files"][item["path"]]
            assert actual["bytes"] == item["bytes"] and actual["sha256"] == item["sha256"]
        observation = {"directory": str(directory), "phase": phase,
            "original_success": success, "returncode": row["returncode"], "elapsed_ns": row["elapsed_ns"],
            "source_before_files": len(before["files"]), "source_after_files": len(after["files"]),
            "changed": changed, "added": added, "observer_unchanged": True,
            "portable_before_and_after": True, "root_reaped_group_absent_echild": True,
            "loaded_source_files": len(child["loaded_source_files"]),
            "artifacts": {name: pin(raw) for name, raw in sorted(data.items())}}
        if phase == "controls":
            expected = [10, 1, 0, 0] if root == V2 else [1, 0, 0, 0]
            assert [child[k] for k in ("testsRun", "failures", "errors", "skipped")] == expected
            stderr = data["stderr"].decode()
            outcomes = re.findall(r"^(test_\S+) \([^\n]+\) \.\.\. (ok|FAIL|ERROR|skipped)\s*$", stderr, re.M)
            assert len(outcomes) == expected[0]
            assert sum(status == "ok" for _, status in outcomes) == expected[0] - expected[1]
            observation["tests"] = {"run": expected[0], "failures": expected[1], "errors": 0,
                                    "skipped": 0, "outcomes": outcomes}
            if root == V2:
                assert "'mp_prefix'" in stderr and "AssertionError" in stderr
            else:
                assert outcomes == [("test_frontend_and_linker_preserve_other_complete_functions", "ok")]
        elif phase == "capture":
            assert len(child["canonical"]) == 3
            for item in child["canonical"]:
                assert pin(data[item["output"]]) == item["output_pin"]
                source = pin((root / "source" / item["source"]).read_bytes())
                assert source == item["source_pin"]
                assert json.loads(data[item["output"]])["schema"] == "hepta.hia.program.v8"
            observation["canonical"] = child["canonical"]
        elif root == V1:
            assert child["normal_authors"] == [] and child["exception"]["type"] == "AssertionError"
            assert "assert len(raw)<=24" in data["stderr"].decode()
            observation["first_failure"] = "new literal exceeded retained 24-byte packing domain; no products"
        else:
            assert len(child["normal_authors"]) == 3
            for item in child["normal_authors"]:
                assert pin((V2 / "source" / item["path"]).read_bytes()) == {k: item[k] for k in ("bytes", "sha256", "git_blob")}
                assert item["functions"] <= 128 and item["blocks"] <= 1536 and item["operations"] <= 8192
            observation["normal_authors"] = child["normal_authors"]
        observations.append(observation)
    old, new = (methods((root / "source/tests/test_hia_current_budgeted_word_profile.py").read_bytes())
                for root in (V2, ROOT))
    changed_methods = [name for name in old if old[name] != new[name]]
    assert set(old) == set(new) and changed_methods == ["test_frontend_and_linker_preserve_other_complete_functions"]
    for path in (V2 / "source").rglob("*"):
        if path.is_file():
            rel = str(path.relative_to(V2 / "source"))
            if rel != "tests/test_hia_current_budgeted_word_profile.py":
                assert path.read_bytes() == (ROOT / "source" / rel).read_bytes(), rel
    result = {"schema": "hepta.current-budgeted-word-original-readback.v1", "status": "DATA_READBACK_PASS",
        "observations": observations, "production_unchanged_after_normal_authors": True,
        "test_only_changed_methods": changed_methods, "old_nine_passing_methods_repeated": False,
        "original_ten_control_failure_preserved": True, "focused_followup_pass": True,
        "actual_control_coverage_unique_methods": 10, "all_ten_single_successful_gate_claimed": False,
        "canonical_capture_is_a_new_data_attempt": True, "executed_python_code_attested": False,
        "target_executed_by_these_gates": False, "native_object_or_linker_qualified": False,
        "installed_gate_closed": False}
    (ROOT / "ORIGINALS_READBACK.json").write_text(json.dumps(result, indent=2) + "\n")
    print(json.dumps({"status": result["status"], "original_attempts": len(observations),
        "ordinary_author_success": True, "original_controls": "9 ok, 1 failed, 0 skipped",
        "focused_control": "1 ok, 0 skipped", "canonical_capture_success": True,
        "native_object_or_linker_qualified": False}))


if __name__ == "__main__":
    main()
