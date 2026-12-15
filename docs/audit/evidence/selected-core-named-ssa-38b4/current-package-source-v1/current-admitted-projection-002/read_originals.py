"""Pure data readback of the already completed one-test follow-up."""
from pathlib import Path
import ast
import hashlib
import json

ROOT = Path(__file__).resolve().parent
PRIOR = ROOT.with_name("current-admitted-projection-001")
SOURCE = ROOT / "source"
ORIGINAL = ROOT / "source-controls-attempt001"


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def main():
    data = {p.name: p.read_bytes() for p in ORIGINAL.iterdir() if p.is_file()}
    assert set(data) == {"RESULT.json", "UNIT_RESULT.json", "BEFORE.json", "AFTER.json", "stdout", "stderr"}
    result = json.loads(data["RESULT.json"])
    unit = json.loads(data["UNIT_RESULT.json"])
    before = json.loads(data["BEFORE.json"])
    after = json.loads(data["AFTER.json"])
    assert data["BEFORE.json"] == data["AFTER.json"] and before == after
    assert before["errors"] == {} and len(before["files"]) == 57
    for name, field in (("BEFORE.json", "source_before"), ("AFTER.json", "source_after"),
                        ("stdout", "stdout"), ("stderr", "stderr"), ("UNIT_RESULT.json", "UNIT_RESULT.json")):
        assert result[field] == pin(data[name]), name
    assert result["success"] is True and result["returncode"] == 0
    assert result["timed_out"] is False and result["group_present_after_wait"] is False
    assert all(result[k] is True for k in ("root_reaped", "group_absent_after_cleanup", "echild_after_reap", "source_unchanged"))
    assert result["budget_seconds"] == 60 and result["term_seconds"] == result["kill_seconds"] == 3
    assert result["target_execution_requested"] is False and result["product_gate"] is False
    assert [unit[k] for k in ("testsRun", "failures", "errors", "skipped")] == [1, 0, 0, 0]
    assert unit["portable_selection_before_and_after"] is True
    assert unit["executed_code_attested"] is False
    assert unit["target_execution_requested"] is unit["native_product_gate"] is False
    stderr = data["stderr"].decode()
    assert stderr.count(" ... ok\n") == 1 and "Ran 1 test in 0.024s" in stderr and stderr.endswith("\nOK\n")
    for rel, expected in before["files"].items():
        actual = pin((SOURCE / rel).read_bytes())
        assert all(actual[k] == expected[k] for k in actual), rel
    for item in unit["loaded_source_files"]:
        actual = pin((SOURCE / item["path"]).read_bytes())
        assert all(actual[k] == item[k] for k in ("bytes", "sha256")), item["path"]
    helper = "hepta/hia_admitted_core_projection.py"
    old = (PRIOR / "source" / helper).read_bytes()
    new = (SOURCE / helper).read_bytes()
    addition = b'        "param_names": [item["name"] for item in function["params"]],\n'
    assert new.count(addition) == 1 and new.replace(addition, b"", 1) == old
    tests = "tests/test_hia_admitted_core_projection.py"
    old_tests = ast.parse((PRIOR / "source" / tests).read_bytes())
    new_tests = ast.parse((SOURCE / tests).read_bytes())
    extra = [n for n in new_tests.body if isinstance(n, ast.ClassDef) and n.name == "ReturnedLoanSignatureTests"]
    assert len(extra) == 1
    stripped = ast.Module(body=[n for n in new_tests.body if n not in extra], type_ignores=[])
    assert ast.dump(stripped, include_attributes=False) == ast.dump(old_tests, include_attributes=False)
    methods = [n.name for n in extra[0].body if isinstance(n, ast.FunctionDef) and n.name.startswith("test_")]
    assert methods == ["test_same_type_second_parameter_loan_is_unambiguous"]
    output = {
        "schema": "hepta.current-projection-return-origin-readback.v1",
        "status": "DATA_READBACK_PASS", "original_source_attempt_pass": True,
        "tests": 1, "skipped": 0, "old_ten_tests_reexecuted": False,
        "old_test_ast_unchanged": True, "helper_exact_inverse": True,
        "source_files": 57, "original_physical_map_equal": True,
        "loaded_source_files": len(unit["loaded_source_files"]),
        "artifacts": {name: pin(raw) for name, raw in sorted(data.items())},
        "source": {helper: pin(new), tests: pin((SOURCE / tests).read_bytes())},
        "native_object_or_abi_qualified": False,
        "scope": "Actual complete Core admission and data projection of a returned second same-type borrowed parameter; original native and installed gates remain open."
    }
    (ROOT / "ORIGINAL_READBACK.json").write_text(json.dumps(output, indent=2) + "\n")
    print(json.dumps(output))


if __name__ == "__main__":
    main()
