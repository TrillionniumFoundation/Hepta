#!/usr/bin/env python3
"""Read-only source/data check; never imports Hepta or executes its tools."""
import ast
import copy
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parent
CURRENT_MAP = Path("/tmp/hia-normal-package-49633842651-original-38b4-v1/history-inputs/normal-author-001/AFTER_GENERATE.json")
CURRENT_MAP_GIT = "72c3e64df7debdb60172ec536cc95e295222fe88"
BASE_COMMIT = "1c4823c96d1223ced35020124fc4467e92bdf9c5"
BASE_TREE = "d62ba5cbf0c34b6c2cd15e7ce6b7713ca0d4b2df"
OLD = "primitive v6-v8 with one explicit version for all modules; older schemas and nominal types refused"
NEW = "primitive v6-v9 with one explicit version for all modules; older schemas and nominal types refused"
CHANGES = (
    ("docs/HIA_CORE_WORKSPACE_PIPELINE.md",
     "The compiler pipeline accepts **primitive v6–v8**.",
     "The compiler pipeline accepts **primitive v6–v9**."),
    ("tools/hia_selfhost_contract.py", OLD, NEW),
    ("docs/HIA_NATIVE_SELFHOST_METADATA.json", OLD, NEW),
)

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}

def write(name, value):
    raw = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    path = ROOT / name
    if path.exists():
        assert path.read_bytes() == raw, "refuse to overwrite different prior evidence: " + name
    else:
        with path.open("xb") as out:
            out.write(raw)
    return pin(raw)

map_raw = CURRENT_MAP.read_bytes()
assert pin(map_raw)["git_blob"] == CURRENT_MAP_GIT
source_map = json.loads(map_raw)
assert source_map["errors"] == {}
source_map = source_map["files"]
assert len(source_map) == 11344
assert sum(row["bytes"] for row in source_map.values()) == 722051881
source_index = {}
for path in sorted((ROOT / "original").rglob("*")):
    if not path.is_file():
        continue
    rel = path.relative_to(ROOT / "original").as_posix()
    actual = pin(path.read_bytes())
    expected = {key: source_map[rel][key] for key in actual}
    assert actual == expected, ("original does not equal fixed current Git content", rel, actual, expected)
    source_index[rel] = actual

candidate_files = {p.relative_to(ROOT / "candidate").as_posix()
                   for p in (ROOT / "candidate").rglob("*") if p.is_file()}
assert candidate_files == {row[0] for row in CHANGES}
rows = {}
diff_parts = []
for path, old, new in CHANGES:
    previous = (ROOT / "original" / path).read_bytes()
    candidate = (ROOT / "candidate" / path).read_bytes()
    old_raw, new_raw = old.encode(), new.encode()
    assert previous.count(old_raw) == 1
    assert candidate == previous.replace(old_raw, new_raw, 1)
    assert candidate.count(new_raw) == 1
    assert candidate.replace(new_raw, old_raw, 1) == previous
    assert len(previous) == len(candidate)
    changed = [i for i, pair in enumerate(zip(previous, candidate)) if pair[0] != pair[1]]
    assert len(changed) == 1 and previous[changed[0]] == ord("8") and candidate[changed[0]] == ord("9")
    rows[path] = {"before": pin(previous), "candidate": pin(candidate),
                  "changed_byte_offsets": changed, "complete_inverse": True}
    diff_parts.extend(difflib.unified_diff(previous.decode().splitlines(True),
                                          candidate.decode().splitlines(True),
                                          fromfile="a/" + path, tofile="b/" + path))
assert "".join(diff_parts).encode() == (ROOT / "SOURCE.diff").read_bytes()

author_before = ast.parse((ROOT / "original/tools/hia_selfhost_contract.py").read_bytes())
author_after = ast.parse((ROOT / "candidate/tools/hia_selfhost_contract.py").read_bytes())
author_constants = [node for node in ast.walk(author_after)
                    if isinstance(node, ast.Constant) and node.value == NEW]
assert len(author_constants) == 1
author_constants[0].value = OLD
assert ast.dump(author_after, include_attributes=False) == ast.dump(author_before, include_attributes=False)
metadata_before = json.loads((ROOT / "original/docs/HIA_NATIVE_SELFHOST_METADATA.json").read_bytes())
metadata_after = json.loads((ROOT / "candidate/docs/HIA_NATIVE_SELFHOST_METADATA.json").read_bytes())
assert metadata_before["source_identity"]["files"] == metadata_after["source_identity"]["files"] == {}
assert metadata_before["core_workspace_pipeline_application"]["Core_profile"] == OLD
assert metadata_after["core_workspace_pipeline_application"]["Core_profile"] == NEW
restored = copy.deepcopy(metadata_after)
restored["core_workspace_pipeline_application"]["Core_profile"] = OLD
assert restored == metadata_before
contract = json.loads((ROOT / "original/docs/HIA_SELFHOST_CORE_SUPPORT.json").read_bytes())
assert contract["core_workspace_pipeline_application"]["Core_profile"] == OLD
native_map = contract["source_identity"]["files"]
assert len(native_map) == 1912
membership = {path: path in native_map for path, _, _ in CHANGES}
assert membership == {"docs/HIA_CORE_WORKSPACE_PIPELINE.md": False,
                      "tools/hia_selfhost_contract.py": False,
                      "docs/HIA_NATIVE_SELFHOST_METADATA.json": True}
pending_before = sorted(path for path, sha in native_map.items() if source_map[path]["sha256"] != sha)
assert pending_before == ["docs/HIA_AGENT_MACRO_POLICY.md",
                          "examples/hia_bootstrap/cli_discovery_json.hepta",
                          "examples/hia_bootstrap/cold_master_archive.hepta",
                          "examples/hia_bootstrap/core_cli/capabilities.hepta"]
prospective = {path: row["sha256"] for path, row in source_map.items()}
for path, row in rows.items():
    prospective[path] = row["candidate"]["sha256"]
pending_candidate = sorted(path for path, sha in native_map.items() if prospective[path] != sha)
assert pending_candidate == sorted(pending_before + ["docs/HIA_NATIVE_SELFHOST_METADATA.json"])

index = {"schema": "hepta.core-workspace-version-source-index.v1",
         "source_commit": BASE_COMMIT, "source_tree": BASE_TREE,
         "source_after_generate_map": pin(map_raw),
         "source_map_custody": "Original run 49633842651 map bytes; content identities checked against the independently verified final Git tree. No new physical observation of that runner is asserted.",
         "files": source_index}
index_pin = write("SOURCE_INDEX.json", index)
result = {"schema": "hepta.core-workspace-version-source-check.v1",
          "status": "SOURCE_DATA_CHECK_PASS", "source_index": index_pin,
          "checked_original_files": len(source_index),
          "checked_original_bytes": sum(row["bytes"] for row in source_index.values()),
          "candidate": rows, "source_diff": pin((ROOT / "SOURCE.diff").read_bytes()),
          "restored_author_AST_equal": True, "restored_metadata_JSON_equal": True,
          "native_metadata_source_identity_files_still_empty": True,
          "native_contract_map_count": len(native_map),
          "native_map_membership_of_candidate_paths": membership,
          "actual_frozen_source_differences_from_retained_contract": pending_before,
          "prospective_candidate_differences_from_retained_contract": pending_candidate,
          "prospective_comparison_is_not_a_generated_contract": True,
          "generated_support_contract_written": False,
          "project_modules_imported": False, "project_tests_run": False,
          "native_or_VM_or_install_or_Worker_run": False,
          "product_workflows_activated": False,
          "current_source_qualification_transferred": False}
result_pin = write("SOURCE_CHECK_RESULT.json", result)
print(json.dumps({"status": result["status"], "source_index": index_pin, "result": result_pin,
                  "original_files": len(source_index), "changed_files": len(rows),
                  "changed_bytes_total": 3, "prospective_native_differences": pending_candidate}))
