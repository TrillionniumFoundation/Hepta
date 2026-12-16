"""Parse only the retained/current NDU test source; never import the project."""
import ast
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
old_raw = (ROOT / "before/test_hia_current_composition_ndu_profile.py").read_bytes()
new_raw = (ROOT / "source/tests/test_hia_current_composition_ndu_profile.py").read_bytes()
edits = json.loads((ROOT / "EDITS.json").read_bytes())

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

assert pin(old_raw)["git_blob"] == "ca969734e9019e533c3d12de690e1bb70fa30486"
assert pin(new_raw)["git_blob"] == "333ba5559544d8396483e4e9fc154348e2b46a84"
current = old_raw.decode("ascii")
for edit in edits:
    assert current.count(edit["old"]) == edit["count"]
    current = current.replace(edit["old"], edit["new"])
assert current.encode() == new_raw
for edit in reversed(edits):
    assert current.count(edit["new"]) == edit["count"]
    current = current.replace(edit["new"], edit["old"])
assert current.encode() == old_raw
old_tree, new_tree = ast.parse(old_raw), ast.parse(new_raw)
def methods(tree):
    selected = [node for node in tree.body if isinstance(node, ast.ClassDef)]
    assert len(selected) == 1 and selected[0].name == "CurrentCompositionNduProfileSourceTests"
    return {node.name: node for node in selected[0].body if isinstance(node, ast.FunctionDef)}
old, new = methods(old_tree), methods(new_tree)
assert tuple(old) == tuple(new)
test_names = [name for name in old if name.startswith("test_")]
assert len(test_names) == 16
shape = lambda node: ast.dump(node, include_attributes=False)
report = json.loads((ROOT / "PREPARE_REVIEW.json").read_bytes())
rebound = report["rebound_current_positive_and_capture_methods"]
for name in rebound:
    expected = ast.parse("current = current_base").body[0]
    assert shape(new[name].body[0]) == shape(expected), name
    new[name].body.pop(0)
    assert shape(new[name]) == shape(old[name]), name
legacy = [
    "read", "predecessor_authority_fixture",
    "test_authority_rejects_changes_to_complete_fixed_byte_versions",
    "test_new_authority_capture_keeps_callback_and_final_physical_checks",
]
for name in legacy:
    assert shape(new[name]) == shape(old[name]), name
name = "test_unknown_selection_and_old_default_reject_new_domain"
assert [shape(node) for node in new[name].body[:len(old[name].body)]] == [shape(node) for node in old[name].body]
assert len(new[name].body) == len(old[name].body) + 3
name = "test_two_fixed_authority_serializations_follow_the_actual_writer"
assert [shape(node) for node in new[name].body[:-1]] == [shape(node) for node in old[name].body[:-1]]
last_call = new[name].body[-1].value.args[0]
assert isinstance(last_call, ast.Call) and shape(last_call.func) == shape(ast.parse("current_base.package_policy", mode="eval").body)
assert shape(last_call.keywords[0].value) == shape(ast.parse("current_base.PROFILE", mode="eval").body)
for name in ("test_worker_subprocesses_select_only_ndu_and_preserve_all_other_commands",
             "test_prepare_passes_same_selection_to_author_and_check"):
    loops = [node for node in ast.walk(new[name]) if isinstance(node, ast.For)
             and isinstance(node.target, ast.Name) and node.target.id == "selected"]
    assert len(loops) == 1
    assert shape(loops[0].iter) == shape(ast.parse("(None, current.PROFILE, current_base.PROFILE)", mode="eval").body)
for node in ast.walk(new_tree):
    if isinstance(node, ast.Call):
        name = node.func.id if isinstance(node.func, ast.Name) else node.func.attr if isinstance(node.func, ast.Attribute) else ""
        assert name not in ("skip", "skipIf", "skipUnless", "skipTest", "expectedFailure")
diff = "".join(difflib.unified_diff(old_raw.decode().splitlines(True), new_raw.decode().splitlines(True),
                                  fromfile="before/tests/test_hia_current_composition_ndu_profile.py",
                                  tofile="after/tests/test_hia_current_composition_ndu_profile.py"))
(ROOT / "SOURCE.diff").write_text(diff, encoding="ascii")
result = {"schema": "hia-current-base-ndu-test-successor-static-v1",
          "status": "AST_AND_COMPLETE_BYTE_INVERSE_PASS",
          "original": pin(old_raw), "candidate": pin(new_raw), "diff": pin(diff.encode()),
          "all_original_test_methods": test_names,
          "ten_method_bodies_exact_after_removing_one_explicit_profile_assignment": rebound,
          "complete_legacy_helpers_and_controls_unchanged": legacy,
          "original_unknown_and_default_rejection_body_is_exact_prefix": True,
          "legacy_serialization_body_exact_except_final_current_policy_assertion": True,
          "worker_and_prepare_cover_all_three_routes": True,
          "skip_or_expected_failure_added": False,
          "actual_selected_profile_bound": False,
          "project_imported": False, "unit_tests_executed": False, "native_executed": False}
(ROOT / "STATIC_REVIEW.json").write_text(json.dumps(result, sort_keys=True, indent=2) + "\n")
print(json.dumps({"status": result["status"], "candidate": result["candidate"], "tests": len(test_names),
                  "diff": result["diff"], "project_imported": False, "native_executed": False}, sort_keys=True))
