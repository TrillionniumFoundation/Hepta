"""Author the archive window and compare only original journal read slices.

This is source authoring and finite read-only control, not native installation,
MCP, cold-construction or deployment qualification. Original failures remain.
"""
from __future__ import annotations
import argparse
import base64
from hashlib import sha1, sha256
import importlib.util
import json
import os
from pathlib import Path
import stat
import subprocess
import sys
import time

BASE = "b11771029bb1356fc5363fd9836dba5e4ad7b3d8"
BASE_TREE = "99f9f89755576778417500e49c583947e7c58b94"
AUTHOR_PATH = "tools/author_hia_cold_archive_window_source.py"
WORKFLOW_PATH = ".github/workflows/hia-cold-archive-window-source.yml"
PRODUCT_AUTHOR = "tools/generate_hia_cold_master_archive.py"
CHANGED_SOURCE = "examples/hia_bootstrap/cold_master_archive.hepta"
OLD_SOURCE_BLOB = "dfa8bb74061e56f94747686b7dc37df00048f8c1"
ADDED = {AUTHOR_PATH, WORKFLOW_PATH, "tools/hia_cold_archive_window_readback.py",
         "tests/test_hia_cold_archive_window.py",
         "tests/fixtures/hia_cold_archive_window_original_author.py.txt"}
INPUT_PINS = {
    PRODUCT_AUTHOR: "7a853f3113e8c924d3b1d45f402f28679e1a3c47",
    "tools/hia_cold_archive_window_readback.py": "9e566fa57e64ac64683b92d80b84cce463d9c721",
    "tests/test_hia_cold_archive_window.py": "b26f52417607041f2823fba40e1196644cc47e58",
    "tests/fixtures/hia_cold_archive_window_original_author.py.txt": "991a617a949744a648a3f1def9033f0aaf2f55ea",
    "tools/hia_selfhost_process_owner.py": "6f600ab75894859b9840c0311cc8891a67b6c53a",
    "tools/run_hia_unittest_gate.py": "e3fd4bd38f16ae32c8b6e2c403d15f24f9a8d08d",
}
CONTROLS = ("tests.test_hia_cold_archive_window",)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest(),
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}


def file_pin(path):
    before = path.lstat()
    assert stat.S_ISREG(before.st_mode) and before.st_nlink == 1, path
    digest = sha256()
    blob = sha1(b"blob " + str(before.st_size).encode() + b"\0")
    with path.open("rb") as stream:
        while block := stream.read(65536):
            digest.update(block)
            blob.update(block)
    after = path.lstat()
    physical = lambda s: (s.st_dev, s.st_ino, s.st_mode, s.st_size, s.st_mtime_ns, s.st_ctime_ns)
    assert physical(before) == physical(after), path
    return {"bytes": after.st_size, "sha256": digest.hexdigest(), "git_blob": blob.hexdigest(),
            "mode": "100755" if after.st_mode & 0o111 else "100644"}


def write_json(path, value):
    with path.open("x", encoding="utf-8") as stream:
        stream.write(json.dumps(value, sort_keys=True, indent=2) + "\n")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--archive", type=Path, required=True)
    parser.add_argument("--expected-head", required=True)
    args = parser.parse_args()
    source = args.source.resolve()
    output = args.output.resolve()
    archive = args.archive.resolve()
    started = time.monotonic_ns()
    assert not output.is_relative_to(source) and not archive.is_relative_to(source)
    output.mkdir(mode=0o700, parents=True, exist_ok=False)

    def git(*argv):
        return subprocess.check_output(["/usr/bin/git", "--no-replace-objects", *argv], cwd=source)

    assert git("rev-parse", "HEAD").decode().strip() == args.expected_head
    commit = git("cat-file", "commit", "HEAD")
    assert sha1(b"commit " + str(len(commit)).encode() + b"\0" + commit).hexdigest() == args.expected_head
    headers = commit.decode().split("\n\n", 1)[0].splitlines()
    assert [line.split()[1] for line in headers if line.startswith("parent ")] == [BASE]
    assert git("rev-parse", BASE + "^{tree}").decode().strip() == BASE_TREE
    assert not git("status", "--porcelain=v1", "--untracked-files=all")
    delta = git("diff-tree", "--no-commit-id", "--name-status", "-r", "HEAD").decode().splitlines()
    assert set(delta) == {"A\t" + path for path in ADDED} | {"M\t" + PRODUCT_AUTHOR}, delta

    entries = {}
    for row in git("ls-tree", "-rz", "HEAD").split(b"\0"):
        if not row:
            continue
        header, raw_name = row.split(b"\t", 1)
        mode, kind, blob = header.decode().split()
        assert kind == "blob" and mode in ("100644", "100755")
        name = raw_name.decode()
        assert name not in entries
        entries[name] = {"git_blob": blob, "mode": mode}

    def snapshot():
        assert not list(source.rglob("*.pyc")) and not list(source.rglob("*.pyo"))
        result = {name: file_pin(source / name) for name in sorted(entries)}
        return result

    before = snapshot()
    for name, row in before.items():
        assert {key: row[key] for key in ("git_blob", "mode")} == entries[name], name
    assert before[CHANGED_SOURCE]["git_blob"] == OLD_SOURCE_BLOB
    for name, expected in INPUT_PINS.items():
        assert before[name]["git_blob"] == expected, name
    archive_pin = file_pin(archive)
    assert archive_pin["bytes"] == 345269229
    assert archive_pin["sha256"] == "497387aa8167b1c8f84a3427aa99c456f9112be2b10c58ce88c2f32d1e625a13"
    write_json(output / "ORIGINAL-ARTIFACT.json", archive_pin)
    identity = {"head": args.expected_head, "tree": git("rev-parse", "HEAD^{tree}").decode().strip(),
                "sole_parent": BASE, "parent_tree": BASE_TREE, "files": before}
    write_json(output / "ORIGINAL-SOURCE.json", identity)

    spec = importlib.util.spec_from_file_location("archive_window_original_owner", source / "tools/hia_selfhost_process_owner.py")
    owner = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = owner
    spec.loader.exec_module(owner)
    environment = {"PATH": str(Path(sys.executable).parent) + ":/usr/bin:/bin",
                   "LANG": "C.UTF-8", "PYTHONDONTWRITEBYTECODE": "1"}

    def owned(label, command):
        directory = output / label
        directory.mkdir(mode=0o700)
        write_json(directory / "INTENT.json", {
            "argv": command, "cwd": str(source), "environment": environment,
            "qualification_seconds": 120, "cleanup_seconds": 3,
            "source_and_read_slice_controls_only": True})
        result = owner.run_owned(command, cwd=source, env=environment,
                                 stdout_path=directory / "stdout", stderr_path=directory / "stderr",
                                 receipt_path=directory / "OWNER.json",
                                 qualification_seconds=120, cleanup_seconds=3)
        write_json(directory / "RESULT.json", {
            "owner": result, "stdout": file_pin(directory / "stdout"),
            "stderr": file_pin(directory / "stderr")})
        print("HIA_ARCHIVE_WINDOW_PHASE " + json.dumps({"label": label, "owner": result}, sort_keys=True), flush=True)
        print((directory / "stdout").read_text(), end="", flush=True)
        print((directory / "stderr").read_text(), end="", flush=True)
        assert result["status"] == "OWNED_PROCESS_COMPLETED" and result["returncode"] == 0, result
        assert result["supervisor_returncode"] == 0 and result["exit_observed_before_deadline"]
        assert not result["timed_out"] and not result["interrupted_signals"]
        cleanup = result["cleanup"]
        assert cleanup["complete"] and cleanup["observed_echild"] and cleanup["leader_reaped"]
        assert not cleanup["deadline_exceeded"] and not cleanup["remaining_direct_children"] and not cleanup["errors"]
        return result

    authored = owned("normal-author", [sys.executable, "-B", "-m", "tools.generate_hia_cold_master_archive"])
    after = snapshot()
    changed = {name: {"before": before[name], "after": after[name]}
               for name in before if before[name] != after[name]}
    assert set(changed) == {CHANGED_SOURCE}, changed
    assert git("status", "--porcelain=v1", "--untracked-files=all").decode().splitlines() == [" M " + CHANGED_SOURCE]
    lines = (output / "normal-author/stdout").read_text().splitlines()
    assert len(lines) == 2 and {line.split()[0] for line in lines} == {"cold_master_archive", "cold_master_archive_packer"}
    for line in lines:
        name, size, functions, blocks, ops, digest = line.split()
        item = after["examples/hia_bootstrap/" + name + ".hepta"]
        assert int(size) == item["bytes"] and digest == item["sha256"]
        assert 0 < int(functions) <= 128 and 0 < int(blocks) <= 1536 and 0 < int(ops) <= 8192
    raw = (source / CHANGED_SOURCE).read_bytes()
    assert pin(raw) == {key: after[CHANGED_SOURCE][key] for key in ("bytes", "sha256", "git_blob")}
    (output / "authored").mkdir(mode=0o700)
    with (output / "authored/cold_master_archive.hepta").open("xb") as stream:
        stream.write(raw)
    write_json(output / "SOURCE-DELTA.json", changed)
    encoded = base64.b64encode(raw).decode("ascii")
    parts = [encoded[offset:offset + 2048] for offset in range(0, len(encoded), 2048)]
    for index, part in enumerate(parts):
        print("HIA_ARCHIVE_WINDOW_SOURCE_PART " + str(index) + "/" + str(len(parts)) + " " + part, flush=True)

    sys.path.insert(0, str(source))
    from tools.run_hia_unittest_gate import load_declared_suite
    _, planned = load_declared_suite(CONTROLS)
    assert len(planned) == 18
    write_json(output / "FINITE-CONTROL-PLAN.json", {"selectors": CONTROLS, "tests": planned,
                                                    "expected_tests": len(planned)})
    gated = owned("finite-read-controls",
                  [sys.executable, "-B", "tools/run_hia_unittest_gate.py", *CONTROLS])
    compared = owned("original-47-journal-reads",
        [sys.executable, "-B", "tools/hia_cold_archive_window_readback.py", "--source", str(source),
         "--archive", str(archive), "--output", str(output / "original-journal-readback")])
    readback_raw = (output / "original-journal-readback/RESULT.json").read_bytes()
    readback = json.loads(readback_raw)
    assert readback["passed"] is True and len(readback["journals"]) == 47
    assert readback["read_only_worker_count"] == 2 and readback["expected_journal_count"] == 47
    assert readback["previous_episode_results_reused"] is False
    assert len(readback["worker_lifecycles"]) == 2
    assert all(row["returncode"] == 0 and row["direct_child_reaped"]
               and not row["new_session"] and row["descendant_cleanup_authority"] is False
               and row["wait_observed_ns"] < readback["control_deadline_ns"]
               for row in readback["worker_lifecycles"])
    assert readback["native_reexecutions"] == readback["model_calls"] == 0
    assert readback["original_cold_qualified"] is False and readback["new_candidate_cold_qualified"] is False
    assert readback["original_domain"]["phase_count"] == 60
    assert readback["original_domain"]["planned_node_count"] == 479882
    assert file_pin(archive) == archive_pin, "original artifact bytes or modes changed"

    final = snapshot()
    assert final == after, "source bytes or modes changed during original controls"
    assert git("status", "--porcelain=v1", "--untracked-files=all").decode().splitlines() == [" M " + CHANGED_SOURCE]
    result = {"schema": "hepta.hia.cold-archive-window-source-authoring.v1", "passed": True,
              "source_commit": args.expected_head, "source_tree": identity["tree"],
              "source_parent": BASE, "source_parent_tree": BASE_TREE,
              "source_file_count": len(before), "changed_sources": changed,
              "author": authored, "finite_read_controls": gated, "finite_control_count": len(planned),
              "actual_read_comparison": compared, "readback_result": pin(readback_raw),
              "actual_pread_totals": readback["totals"],
              "original_cold_timeout_preserved": True,
              "original_phase_count": 60, "original_planned_nodes": 479882,
              "original_cold_qualification_seconds": 180, "original_cleanup_seconds": 3,
              "phase_workers": 2, "archive_workers": 1,
              "actual_native_speedup_or_budget_pass": None, "whole_economic_cost": None,
              "native_cold_reexecutions": 0, "model_calls": 0,
              "only_reviewed_archive_author_changed": True,
              "all_original_validation_helpers_unchanged": True,
              "started_ns": started, "ended_ns": time.monotonic_ns(),
              "all_original_budgets_unchanged": True, "whole_cold_qualified": False,
              "whole_native_delivery_qualified": False, "installation_or_mcp_qualified": False,
              "any_prior_failed_or_unknown_execution_replaced": False,
              "github_run_id": os.environ["GITHUB_RUN_ID"],
              "github_run_attempt": os.environ["GITHUB_RUN_ATTEMPT"]}
    write_json(output / "RESULT.json", result)
    print("HIA_ARCHIVE_WINDOW_SOURCE_RESULT " + json.dumps(result, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
