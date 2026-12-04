"""Prepare, but never launch, a source-bound archive authoring request."""
import ast
import difflib
import hashlib
import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
BASE = "11e847f5c7038b6c62ba50dba5f6ad87d6fd09c9"
TREE = "59f4552d0794d6c2a206624d8858bc62b90de410"
BRANCH = "evidence/hia-archive-forward-authoring-20261204-a0c846c577cc-v2"
NEW_TEST = "tests/test_hia_cold_archive_forward_read.py"
PREPARE_TOOL = "tools/hia_native_cold_prepare.py"
CODEC_TEST = "tests/test_hia_cold_codec_loops.py"


def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest(),
            "git_blob": hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def replace_once(text, before, after):
    if text.count(before) != 1:
        raise ValueError(("nonunique complete authoring preimage", before[:120], text.count(before)))
    return text.replace(before, after, 1)


def main():
    reference = (ROOT / "authoring/reference_f21_author.py").read_text()
    text = replace_once(reference,
        '"""Author a complete nominal presentation candidate; no qualification is inherited."""',
        '"""Author the sealed archive forward-read candidate; no qualification is inherited."""')
    text = replace_once(text, 'HEAD = "7e7cbedc96730317de8a62b5d104f0a4651d8176"', 'HEAD = "' + BASE + '"')
    text = replace_once(text, 'TREE = "4fbca596c6a6a6cd7fe5283852d44bf2fc5487e5"', 'TREE = "' + TREE + '"')
    start = text.index('ALLOWED = ')
    end = text.index('\n\n\ndef pin', start)
    text = text[:start] + '''ALLOWED = {"tools/generate_hia_cold_master_archive.py", "tests/test_hia_cold_archive_forward_read.py",
           "tools/hia_native_cold_prepare.py", "tests/test_hia_cold_codec_loops.py",
           "examples/hia_bootstrap/cold_master_archive.hepta", "docs/HIA_SELFHOST_CORE_SUPPORT.json"}''' + text[end:]
    text = replace_once(text, 'assert len(before) == 8596 and sum(row["bytes"] for row in before) == 563277321',
                        'assert len(before) == 8597\n        # Every full physical file above already matches the exact F22 Git blob.\n        report["before_bytes"] = sum(row["bytes"] for row in before)')
    text = replace_once(text, 'assert overlays["base"] == HEAD and len(overlays["files"]) == 3',
                        'assert overlays["base"] == HEAD and len(overlays["files"]) == 4')
    text = replace_once(text, '''        assert {r["path"] for r in overlays["files"]} == {
            "tools/generate_hia_nominal_build_hash.py", "tools/build_hia_core_edit.py",
            "tests/test_hia_nominal_build_presentation.py"}''',
                        '''        assert {r["path"] for r in overlays["files"]} == {
            "tools/generate_hia_cold_master_archive.py", "tests/test_hia_cold_archive_forward_read.py",
            "tools/hia_native_cold_prepare.py", "tests/test_hia_cold_codec_loops.py"}''')
    start = text.index('        private = source / "examples/hia_bootstrap/core_nominal_build_hash.hepta"')
    end = text.index('        module("native-preseed",', start)
    text = text[:start] + '''        archive = source / "examples/hia_bootstrap/cold_master_archive.hepta"
        packer = source / "examples/hia_bootstrap/cold_master_archive_packer.hepta"
        module("archive-source", "tools.generate_hia_cold_master_archive")
        first = physical(archive)[0]
        packer_first = physical(packer)[0]
        assert pin(packer_first)["git_blob"] == by_name["examples/hia_bootstrap/cold_master_archive_packer.hepta"]["git_blob"]
        module("archive-source-repeat", "tools.generate_hia_cold_master_archive")
        assert physical(archive)[0] == first and physical(packer)[0] == packer_first
        report["archive_source"] = pin(first)
        module("archive-source-controls", "unittest",
               ["tests.test_hia_cold_archive_forward_read", "tests.test_hia_cold_codec_loops", "-v"])
''' + text[end:]
    start = text.index('        recipe = source / "examples/hia_bootstrap/release_stage_core.hiastd"')
    end = text.index('        module("native-source-prepare",', start)
    text = text[:start] + text[end:]
    text = text.replace('tests/test_hia_nominal_build_presentation.py', NEW_TEST)
    text = replace_once(text, 'assert len(after) == 8597', 'assert len(after) == 8598')
    text = text.replace('hepta.f21.actual-native-presentation-authoring.v1', 'hepta.archive-forward.actual-native-source-authoring.v1')
    text = text.replace('hepta.f21.complete-authoring-before-after.v1', 'hepta.archive-forward.complete-authoring-before-after.v1')
    text = text.replace('F21_AUTHORING_STAGE', 'ARCHIVE_FORWARD_AUTHORING_STAGE')
    text = text.replace('F21_NATIVE_SOURCE_AUTHORING_PASS', 'ARCHIVE_FORWARD_NATIVE_SOURCE_AUTHORING_PASS')
    text = text.replace('"private_presentation": pin(first)', '"archive_source": pin(first)')
    gate = '''        assert {r["path"] for r in changed} == ALLOWED
'''
    extra = '''        old_contract = json.loads(git("cat-file", "blob", by_name["docs/HIA_SELFHOST_CORE_SUPPORT.json"]["git_blob"]))
        new_contract = json.loads(physical(source / "docs/HIA_SELFHOST_CORE_SUPPORT.json")[0])
        def leaves(before, after, path=()):
            if type(before) is not type(after):
                return [list(path)]
            if isinstance(before, dict):
                assert set(before) == set(after), path
                return [p for key in before for p in leaves(before[key], after[key], path + (key,))]
            if isinstance(before, list):
                assert len(before) == len(after), path
                return [p for index, value in enumerate(before) for p in leaves(value, after[index], path + (str(index),))]
            return [] if before == after else [list(path)]
        expected_leaf = ["source_identity", "files", "examples/hia_bootstrap/cold_master_archive.hepta"]
        assert leaves(old_contract, new_contract) == [expected_leaf]
        assert old_contract["source_identity"]["files"][expected_leaf[-1]] == by_name[expected_leaf[-1]]["sha256"]
        assert new_contract["source_identity"]["files"][expected_leaf[-1]] == pin(physical(archive)[0])["sha256"]
        report["contract_changed_leaves"] = [expected_leaf]
'''
    text = replace_once(text, gate, gate + extra)
    text = replace_once(text, '"authoring_only": True, "stages": []}',
                        '"authoring_only": True, "stages": [],\n              "author_script": pin(Path(__file__).read_bytes()), "python_version": sys.version}')
    ast.parse(text)
    assert '7e7cbedc96730317de8a62b5d104f0a4651d8176' not in text
    assert 'F21_' not in text and 'private_presentation' not in text
    (ROOT / "authoring/archive_forward_author.py").write_text(text)
    old_workflow = (ROOT / "authoring/reference_f21_workflow.yml").read_text()
    workflow = old_workflow.replace('Author complete F21 private presentation', 'Author complete sealed archive forward-read source')
    workflow = workflow.replace('evidence/hia-f21-nominal-presentation-authoring-20261204-a0c846c577cc-v1', BRANCH)
    workflow = workflow.replace('7e7cbedc96730317de8a62b5d104f0a4651d8176', BASE)
    workflow = workflow.replace('authoring/f21_author.py', 'authoring/archive_forward_author.py')
    workflow = workflow.replace('f21-presentation-authoring', 'archive-forward-authoring')
    (ROOT / "authoring/workflow.yml").write_text(workflow)
    overlays = {"base": BASE, "files": []}
    for path in ("tools/generate_hia_cold_master_archive.py", NEW_TEST, PREPARE_TOOL, CODEC_TEST):
        before = ROOT / "before" / path
        after = ROOT / "candidate" / path
        overlays["files"].append({"path": path, "before_blob": pin(before.read_bytes())["git_blob"] if before.exists() else None,
                                  "content": after.read_text(), "after": pin(after.read_bytes())})
    overlay_raw = (json.dumps(overlays, indent=2, sort_keys=True) + "\n").encode()
    (ROOT / "authoring/overlays.json").write_bytes(overlay_raw)
    (ROOT / "authoring/author-forward.diff").write_text(''.join(difflib.unified_diff(reference.splitlines(True), text.splitlines(True),
        fromfile='a/reference_f21_author.py', tofile='b/archive_forward_author.py')))
    (ROOT / "authoring/workflow-forward.diff").write_text(''.join(difflib.unified_diff(old_workflow.splitlines(True), workflow.splitlines(True),
        fromfile='a/reference_f21_workflow.yml', tofile='b/hia-archive-forward-author.yml')))
    report = {"schema": "hepta.archive-forward.authoring-request.v1", "status": "PREPARED_NOT_TRIGGERED",
              "repairs_original_run": 47286672385,
              "source_profile_repair": "The original codec control now selects the same explicit bulk_word_document as the original F22 archive author; all four complete source equality assertions and both other original methods remain.",
              "base_commit": BASE, "base_tree": TREE, "unique_trigger_branch": BRANCH,
              "original_workflow_run": 47272332330, "original_workflow_head": "9776797c0750ef7a67608bf6d519c20d1c97a8fa",
              "original_author": pin(reference.encode()), "original_workflow": pin(old_workflow.encode()),
              "proposed_author": pin(text.encode()), "proposed_workflow": pin(workflow.encode()), "overlays": pin(overlay_raw),
              "runner": "ubuntu-24.04", "python": "3.14 (original template; exact runtime patch captured in report)",
              "job_minutes": 20, "default_source_owner_seconds": 60, "native_preseed_owner_seconds": 180,
              "native_prepare_owner_seconds": 180, "cleanup_seconds": 3,
              "source_before_files": 8597, "source_after_files": 8598,
              "source_before_size_rule": "Every physical file is matched to exact F22 Git blob; total bytes reported from that complete inventory. F20's old aggregate number is not reused.",
              "expected_changed_paths": ["tools/generate_hia_cold_master_archive.py", NEW_TEST, PREPARE_TOOL, CODEC_TEST, "examples/hia_bootstrap/cold_master_archive.hepta", "docs/HIA_SELFHOST_CORE_SUPPORT.json"],
              "required_new_run_original_plan_artifacts": ["examples/hia_bootstrap/cold_build_plans/build-plan.json", "examples/hia_bootstrap/cold_source_bootstrap_plans/build-plan.json"],
              "plan_retention": "The actual patched native prepare stores both complete originals and pins under preparation/development-plans; the unchanged author additionally retains original post-prepare source bytes under development-metadata. No historic D21 file identity is reused.",
              "contract_changed_leaf": ["source_identity", "files", "examples/hia_bootstrap/cold_master_archive.hepta"],
              "original_native_source_count": 1897, "original_phase_count": 60, "original_qualification_nodes": 479882,
              "whole_cold_qualification_claimed": False, "whole_delivery_qualification_claimed": False,
              "installed_qualification_claimed": False,
              "execution_authorization_boundary": "Root source review must approve this exact prepared request before any trigger ref is created. No native command is executed by this preparation script."}
    (ROOT / "authoring/REQUEST.json").write_text(json.dumps(report, indent=2, sort_keys=True) + "\n")
    print(json.dumps(report, indent=2, sort_keys=True))


if __name__ == "__main__":
    main()
