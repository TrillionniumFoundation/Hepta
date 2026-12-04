"""Build complete source/custody metadata for the isolated archive candidate."""
import ast
import difflib
import hashlib
import json
from pathlib import Path
import shutil
import subprocess

ROOT = Path(__file__).resolve().parents[1]
F22 = "11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9"
PRODUCT_PATHS = ("tools/generate_hia_cold_master_archive.py", "tests/test_hia_cold_archive_forward_read.py",
                 "tools/hia_native_cold_prepare.py", "tests/test_hia_cold_codec_loops.py")


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def main():
    expected = json.loads((ROOT / "evidence/f22-tools.json").read_bytes())
    entries = {"tools/" + row["path"]: row for row in expected["tree"] if row["type"] == "blob"}
    sources = []
    for original in sorted((ROOT / "before").rglob("*.py")):
        path = original.relative_to(ROOT / "before").as_posix()
        raw = original.read_bytes()
        if path in entries:
            assert pin(raw)["git_blob"] == entries[path]["sha"]
        after = ROOT / "candidate" / path
        sources.append({"path": path, "before": pin(raw), "after": pin(after.read_bytes()),
                        "changed": raw != after.read_bytes()})
    changes = []
    patch = []
    for path in PRODUCT_PATHS:
        before = ROOT / "before" / path
        after = ROOT / "candidate" / path
        old = before.read_bytes() if before.exists() else b""
        new = after.read_bytes()
        changes.append({"path": path, "before": pin(old) if before.exists() else None,
                        "after": pin(new), "mode": "100644"})
        patch.extend(difflib.unified_diff(old.decode().splitlines(True), new.decode().splitlines(True),
                                        fromfile="a/" + path if before.exists() else "/dev/null", tofile="b/" + path))
    wire = "".join(patch).encode()
    (ROOT / "evidence/full-forward.patch").write_bytes(wire)
    destination = ROOT / "evidence/inverse-check"
    if destination.exists():
        raise RuntimeError("inverse verification directory already exists; do not overwrite it")
    destination.mkdir()
    for p in (ROOT / "candidate").rglob("*.py"):
        q = destination / p.relative_to(ROOT / "candidate")
        q.parent.mkdir(parents=True, exist_ok=True)
        q.write_bytes(p.read_bytes())
    result = subprocess.run(["git", "apply", "--reverse", str(ROOT / "evidence/full-forward.patch")],
                            cwd=destination, capture_output=True, check=False)
    (ROOT / "evidence/inverse.stdout").write_bytes(result.stdout)
    (ROOT / "evidence/inverse.stderr").write_bytes(result.stderr)
    assert result.returncode == 0
    old_inventory = {p.relative_to(ROOT / "before").as_posix(): pin(p.read_bytes()) for p in (ROOT / "before").rglob("*.py")}
    inverse_inventory = {p.relative_to(destination).as_posix(): pin(p.read_bytes()) for p in destination.rglob("*.py")}
    assert old_inventory == inverse_inventory
    original = ast.parse((ROOT / "before/tools/generate_hia_cold_master_archive.py").read_bytes())
    candidate = ast.parse((ROOT / "candidate/tools/generate_hia_cold_master_archive.py").read_bytes())
    # Mechanical author shell, imports, packer and source transformations are
    # unchanged. Only the first SOURCE literal receives the scoped scan edit.
    def shell(tree):
        for node in tree.body:
            if isinstance(node, ast.Assign) and any(isinstance(t, ast.Name) and t.id == "SOURCE" for t in node.targets):
                node.value = ast.Constant("source literal separately reviewed")
        return ast.dump(tree)
    assert shell(original) == shell(candidate)
    authority_raw = (ROOT / "evidence/exact-f22-native-authority.json").read_bytes()
    contract_raw = (ROOT / "evidence/exact-f22-support-contract.json").read_bytes()
    authority = json.loads(authority_raw)
    contract = json.loads(contract_raw)
    assert pin(authority_raw)["git_blob"] == "00d211523e5998e2f942d48e83772a731d2ce167"
    assert pin(contract_raw)["git_blob"] == "7fe2f714faff59bed6b1888374a9575c9e456aaa"
    assert len(authority["paths"]) == 1897 and len(contract["source_identity"]["files"]) == 1896
    assert set(authority["paths"]) == set(contract["source_identity"]["files"]) | {"docs/HIA_SELFHOST_CORE_SUPPORT.json"}
    assert "tools/hia_native_cold_prepare.py" not in authority["paths"]
    assert "tests/test_hia_cold_codec_loops.py" not in authority["paths"]
    assert "tools/hia_native_cold_prepare.py" not in contract["source_identity"]["files"]
    report = {"schema": "hia.cold-archive-forward.source-candidate.v3", "base_commit": F22,
              "base_tree": "59f4552d0794d6c2a206624d8858bc62b90de410",
              "scope": "Four source paths: the archive generator and its controls, the original native-prepare consumer-input retention repair, and the original codec control profile correction. Generated native example and support contract are not claimed updated or qualified by this source packet.",
              "product_changes": changes, "complete_dependency_source_files": sources,
              "full_forward_patch": pin(wire), "inverse_git_apply_exit_code": result.returncode,
              "inverse_whole_file_inventory_equals_exact_before": True,
              "inverse_files": old_inventory,
              "whole_author_shell_and_source_append_unchanged": True,
              "source_controls": {"tests_run": 20, "result": "PASS", "reported_seconds": "9.703", "scope": "Unchanged archive generator and its data controls only; this does not claim execution of the added native-prepare retention repair."},
              "native_prepare_retention_review": json.loads((ROOT / "evidence/prepare-retention-static-review.json").read_bytes()),
              "native_prepare_not_in_authority_or_contract_file_map": True,
              "complete_native_authority": pin(authority_raw), "complete_support_contract": pin(contract_raw),
              "negative_controls": json.loads((ROOT / "evidence/refusal-controls.json").read_bytes()),
              "original_authoring_run": 47286672385,
              "original_authoring_result": "FAILED_AT_ORIGINAL_CODEC_PROFILE_CONTROL; full original bytes and outcome retained",
              "profile_repair_actual_controls": json.loads((ROOT / "archive-codec-profile-fix-v1/CONTROL_REPORT.json").read_bytes()),
              "profile_repair_independent_source_review": json.loads((ROOT / "evidence/independent-codec-profile-review.json").read_bytes()),
              "original_authoring_failure_readback": json.loads((ROOT / "archive-forward-authoring-execution-v1/failure-readback.json").read_bytes()),
              "native_execution": "NATIVE_PRESEED_AND_PREPARE_NOT_RUN; corrected four-overlay request pending root review",
              "original_request_seconds": 180, "original_cleanup_seconds": 3,
              "original_phase_count": 60, "original_planned_node_count": 479882,
              "original_workspace_bytes": 4194304, "original_max_encoded_chunk_bytes": 65536,
              "original_max_decoded_chunk_bytes": 65504,
              "read_window": {"start": 3866624, "exclusive_end": 3932160, "bytes": 65536,
                              "prior_role": "admission copy scratch, inactive after completed sealed-copy SHA check",
                              "live_phases": [500, 501, 502, 503, 505, 506, 507, 510, 511],
                              "new_state_words": {"2288": "physical start", "2296": "valid bytes",
                                                  "2304": "next forward-read destination", "2312": "next physical forward position",
                                                  "2320": "remaining requested bytes", "2328": "continuation", "2336": "pending full fill length"}},
              "preserved": ["per-chunk original deadline calls", "all chunk size/EOF bounds", "all independent decoder calls",
                            "journal node scan", "back-reference physical header and payload reads", "complete original file SHA gates",
                            "sealed memfd identity, mode, uid and extent", "archive output bytes", "all original phase and node domains"]}
    (ROOT / "evidence/SOURCE_REPORT.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps({"report": pin((ROOT / "evidence/SOURCE_REPORT.json").read_bytes()),
                      "changes": changes, "inverse": True}, indent=2))


if __name__ == "__main__":
    main()
