"""Pure syntax/text review of the actual-source53 original-data reader successor."""
from pathlib import Path
import ast
import difflib
import hashlib
import json

P = Path(__file__).resolve().parent
def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
old = (P / "read_source52_original.py").read_text()
new = (P / "read_source53_original.py").read_text()
changes = json.loads((P / "CHANGES.json").read_bytes())
forward = old.replace("source52", "source53").replace("SOURCE52", "SOURCE53").replace('"original_failure"', '"original_terminal"')
for before, after in changes:
    assert forward.count(before) == 1
    forward = forward.replace(before, after, 1)
assert forward == new
inverse = new
for before, after in reversed(changes):
    assert inverse.count(after) == 1
    inverse = inverse.replace(after, before, 1)
inverse = inverse.replace("source53", "source52").replace("SOURCE53", "SOURCE52").replace('"original_terminal"', '"original_failure"')
assert inverse == old
functions = lambda text: {n.name: ast.get_source_segment(text, n) for n in ast.parse(text).body if isinstance(n, ast.FunctionDef)}
a, b = functions(old), functions(new)
assert set(a) == set(b)
changed = [name for name in a if a[name] != b[name]]
assert changed == ["reader_snapshot", "read_source_control"]
imports = lambda text: [ast.dump(n, include_attributes=False) for n in ast.parse(text).body if isinstance(n, (ast.Import, ast.ImportFrom))]
assert imports(old) == imports(new)
for exact in ("download", "read_members", "uncompress", "ordinary", "metadata_tree", "diagnose", "publish_blob", "publish_one"):
    assert a[exact] == b[exact]
wf_old = (P / "source52_workflow.yml").read_text()
wf_new = (P / "source53_workflow.yml").read_text()
assert wf_old.replace("source52", "source53").replace("Read fixed failed source53 originals as data", "Read fixed actual source53 originals as data") == wf_new
assert wf_new.replace("Read fixed actual source53 originals as data", "Read fixed failed source53 originals as data").replace("source53", "source52") == wf_old
data_old = json.loads((P / "source52_INPUTS.json").read_bytes())
data_new = json.loads((P / "INPUTS_UNBOUND.json").read_bytes())
for name in ("authority", "contract", "pending", "owner", "bounds"):
    assert data_old[name] == data_new[name]
protocol = dict(data_old["protocol"])
protocol["tests"] = 53
assert data_new["protocol"] == protocol
assert all(data_new[name] is None for name in ("artifact", "stderr", "original_terminal"))
assert data_new["original"]["conclusion"] is None
assert "INPUTS_PIN = None\n" in new
wf_diff = "".join(difflib.unified_diff(wf_old.splitlines(True), wf_new.splitlines(True), fromfile="original/workflow.yml", tofile="unbound/workflow.yml"))
(P / "WORKFLOW.diff").write_text(wf_diff)
report = {
    "schema": "hia.source53-original-data-reader-static-successor.v1",
    "status": "REVIEWED_UNBOUND_ORIGINAL_RESULT_REQUIRED",
    "baseline_reader": pin(old.encode()), "draft_reader": pin(new.encode()),
    "baseline_workflow": pin(wf_old.encode()), "draft_workflow": pin(wf_new.encode()),
    "complete_forward_equal": True, "complete_inverse_equal": True,
    "top_functions": len(a), "whole_byte_identical_functions": [name for name in a if a[name] == b[name]],
    "changed_functions": changed, "imports_identical": True,
    "original_zip_download_publication_custody_functions_byte_identical": True,
    "exact_original_members": len(protocol["files"]), "original_selectors": len(protocol["selectors"]),
    "expected_tests": 53, "original_owner_seconds": 180, "original_cleanup_seconds": [3, 3],
    "actual_terminal_binding_pending": True, "actual_artifact_binding_pending": True,
    "gate_acceptance_requires_all_original_success_predicates": True,
    "failure_originals_remain_publishable_without_qualification": True,
    "reader_executed": False, "original_gate_reexecuted": False, "project_code_imported": False,
    "native_executed": False, "workflow_activated": False,
}
(P / "STATIC_REVIEW.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
print(json.dumps(report, indent=2, sort_keys=True))
