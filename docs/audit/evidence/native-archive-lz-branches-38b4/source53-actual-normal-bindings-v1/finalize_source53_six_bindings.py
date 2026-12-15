"""Fill six reviewed source53 constants from retained actual normal package data.

Only parses and writes data. Does not execute product code, tests or workflows.
"""
import ast
from datetime import datetime
import difflib
import hashlib
import json
from pathlib import Path
import runpy

BASE = Path(__file__).resolve().parent
D = BASE / "native-binding-inputs"
M = runpy.run_path(str(BASE / "bind_source53_actual_normal_data.py"))
require, pin, document = M["require"], M["pin"], M["document"]
values = M["templates"](BASE / "observe_source53_unbound.py", BASE / "source53_workflow_unbound.yml")
report = document((BASE / "SOURCE53_ACTUAL_TREE_PREBINDING.json").read_bytes())
commit = document((D / "FINAL_COMMIT_API.json").read_bytes())
head = "1c4823c96d1223ced35020124fc4467e92bdf9c5"
tree = "d62ba5cbf0c34b6c2cd15e7ce6b7713ca0d4b2df"
parent = "c5ba1b963bc6c0b993c4b0ed79591526fa154d94"
require(commit["sha"] == head and commit["tree"]["sha"] == tree
        and [row["sha"] for row in commit["parents"]] == [parent], "actual final commit differs")
require(commit["verification"]["signature"] is None, "unexpected signed commit")
headers = ["tree " + tree, "parent " + parent]
for role in ("author", "committer"):
    row = commit[role]
    stamp = int(datetime.fromisoformat(row["date"].replace("Z", "+00:00")).timestamp())
    headers.append(f'{role} {row["name"]} <{row["email"]}> {stamp} +0000')
raw_candidates = [("\n".join(headers) + "\n\n" + commit["message"] + tail).encode() for tail in ("", "\n")]
matches = [raw for raw in raw_candidates if M["digest"](raw, "commit") == head]
# GitHub's JSON metadata normalizes dates and is not the raw commit object.
# Do not turn a reconstruction guess into evidence. The original source53
# checkout observer independently reads its actual raw Git commit before tests.
commit_reconstruction = {
    "metadata_candidates_matched": len(matches),
    "candidate_commit_shas": [M["digest"](raw, "commit") for raw in raw_candidates],
    "raw_commit_reread_by_this_mapper": False,
}
after = M["source_map"]((D / "AFTER_CONTROLS.json").read_bytes())
directories = M["check_tree"]((D / "FINAL_TREE_API.json").read_bytes(), after, tree)
require(len(after) == report["source_count"] == 11344
        and sum(row["bytes"] for row in after.values()) == report["source_bytes"] == 722051881,
        "actual complete final source totals differ")
authority_raw = (D / "HIA_NATIVE_SOURCE_AUTHORITY.json").read_bytes()
contract_raw = (D / "HIA_SELFHOST_CORE_SUPPORT.json").read_bytes()
for path, raw in ((M["AUTHORITY_PATH"], authority_raw), (M["CONTRACT_PATH"], contract_raw)):
    require(pin(raw) == {key: after[path][key] for key in ("bytes", "sha256", "git_blob")},
            "actual final native relation file differs")
authority, contract = document(authority_raw), document(contract_raw)
native = contract["source_identity"]["files"]
require(len(native) == 1912 and set(native) == set(authority["paths"]) - {M["CONTRACT_PATH"]},
        "complete native domain differs")
changed = sorted(name for name, old in native.items() if after[name]["sha256"] != old)
require(changed == report["expected_changed_native_inputs"], "actual native difference changed")
binding = {
    "head": head, "tree": tree, "source_count": 11344, "source_bytes": 722051881,
    "pending_native_contract": {key: pin(contract_raw)[key] for key in ("bytes", "sha256")},
    "expected_changed_native_inputs": changed,
}
source = values["observer"].decode()
replacements = [('    "' + key + '": None,', '    "' + key + '": ' + repr(binding[key]) + ',')
                for key in ("head", "tree", "source_count", "source_bytes")]
replacements += [("PENDING_NATIVE_CONTRACT_PIN = None", "PENDING_NATIVE_CONTRACT_PIN = " + repr(binding["pending_native_contract"])),
                 ("EXPECTED_CHANGED_NATIVE_INPUTS = None", "EXPECTED_CHANGED_NATIVE_INPUTS = " + repr(changed))]
updated = source
for old, new in replacements:
    require(updated.count(old) == 1, "binding is not unique")
    updated = updated.replace(old, new, 1)
restored = updated
for old, new in reversed(replacements):
    require(restored.count(new) == 1, "inverse binding is not unique")
    restored = restored.replace(new, old, 1)
require(restored == source, "complete source inverse differs")
functions = lambda text: {node.name: ast.get_source_segment(text, node) for node in ast.parse(text).body
                          if isinstance(node, ast.FunctionDef)}
require(functions(updated) == functions(source), "any source function changed")
require(updated.encode()[-1068:] == values["observer"][-1068:], "complete original tail changed")
workflow = values["workflow"].decode()
require(workflow.count("UNBOUND_FINAL_SOURCE53_COMMIT") == 1, "workflow source slot differs")
new_workflow = workflow.replace("UNBOUND_FINAL_SOURCE53_COMMIT", head)
require(new_workflow.replace(head, "UNBOUND_FINAL_SOURCE53_COMMIT") == workflow, "workflow inverse differs")
review = {
    "schema": "hia.actual-normal-final-source53-six-binding-review.v1",
    "status": "READY_FOR_AUTHORIZED_SOLE_SOURCE53_RUN",
    "bindings": binding,
    "actual_final_commit_api_pin": pin((D / "FINAL_COMMIT_API.json").read_bytes()),
    "actual_final_commit_api_sha": head,
    "commit_metadata_reconstruction": commit_reconstruction,
    "source_map_pin": pin((D / "AFTER_CONTROLS.json").read_bytes()),
    "actual_final_recursive_tree_pin": pin((D / "FINAL_TREE_API.json").read_bytes()),
    "prebinding_report": pin((BASE / "SOURCE53_ACTUAL_TREE_PREBINDING.json").read_bytes()),
    "root_original_zip_and_complete_history_review_blob": "f13abfeeac0bf8caba1ee052a78a0a55589f4335",
    "root_complete_history_reader_blob": "d85e4ed5c83e11bd4a1d8c23c78443aeae43b1a4",
    "normal_run": 49633842651, "normal_job": 152861976504,
    "complete_final_tree_verified": True, "final_directories": directories,
    "complete_binding_inverse": True, "source53_functions_byte_identical": len(functions(source)),
    "original_owner": M["OWNER"], "original_tail_bytes": 1068, "original_tail_sha256": M["TAIL_SHA256"],
    "bound_assignment_count": 6, "original_selectors": 9, "expected_tests": 53,
    "source53_passed": False, "native_executed": False, "whole_cold_qualified": False,
    "all_source_payloads_reread_by_this_mapper": False,
    "history_output_payload_reread_by_this_mapper": False,
    "scope": "Actual normal maps, complete final commit API metadata, full final Git Merkle relation and native contract were read here. Normalized API metadata is not a raw commit object; failed reconstruction candidates grant no raw-object proof. Root independently read the complete original ZIP and decoded all 340 history buffers. The unchanged original source53 observer will re-read the actual raw Git commit and every actual checkout payload.",
    "runner_files": {"observe_current1913.py": pin(updated.encode()),
                     ".github/workflows/hia-current1913-source.yml": pin(new_workflow.encode())},
}
outputs = {
    "observe_current1913.py": updated.encode(), "hia-current1913-source.yml": new_workflow.encode(),
    "SOURCE.diff": "".join(difflib.unified_diff(source.splitlines(True), updated.splitlines(True),
                                               fromfile="unbound/observe_current1913.py", tofile="bound/observe_current1913.py")).encode(),
    "WORKFLOW.diff": "".join(difflib.unified_diff(workflow.splitlines(True), new_workflow.splitlines(True),
                                                 fromfile="unbound/hia-current1913-source.yml", tofile="bound/hia-current1913-source.yml")).encode(),
    "BINDING_REVIEW.json": (json.dumps(review, indent=2, sort_keys=True) + "\n").encode(),
}
out = BASE / "source53-bound-001"
require(not out.exists(), "unique output already exists")
out.mkdir(mode=0o700)
for name, raw in outputs.items():
    (out / name).write_bytes(raw)
print(json.dumps({"files": {name: pin(raw) for name, raw in outputs.items()}, "review": review}, indent=2, sort_keys=True))
