"""Regenerate the existing jobs-v1 source and run the original release controls.

This is source authoring and source/recipe admission, not native installation,
MCP, cold-construction or deployment qualification.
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

BASE = "b11771029bb1356fc5363fd9836dba5e4ad7b3d8"
BASE_TREE = "99f9f89755576778417500e49c583947e7c58b94"
AUTHOR_PATH = "tools/author_hia_jobs_v1_environment_source.py"
WORKFLOW_PATH = ".github/workflows/hia-jobs-v1-environment-source.yml"
CHANGED_SOURCE = "examples/hia_bootstrap/mcp_jobs_v1_bridge_process.hepta"
OLD_SOURCE = {"bytes": 247757, "sha256": "469e64c6555ae69bcd57de110e566a30aad8fcab8180a3ca12b08f29713818dd",
              "git_blob": "365aa0da9e35bc411c2c137d053d5e3f194b239a", "mode": "100644"}
CONTROLS = ("tests.test_hia_worker_release_alias",
            "tests.test_hia_worker_install_owner_generation",
            "tests.test_hia_release_owner_constants",
            "tests.test_hia_job_control_v1_release")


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
    parser.add_argument("--expected-head", required=True)
    args = parser.parse_args()
    source = args.source.resolve()
    output = args.output.resolve()
    assert not output.is_relative_to(source)
    output.mkdir(mode=0o700, parents=True, exist_ok=False)

    def git(*argv):
        return subprocess.check_output(["/usr/bin/git", "--no-replace-objects", *argv], cwd=source)

    assert git("rev-parse", "HEAD").decode().strip() == args.expected_head
    commit = git("cat-file", "commit", "HEAD")
    assert sha1(b"commit " + str(len(commit)).encode() + b"\0" + commit).hexdigest() == args.expected_head
    assert [line.split()[1] for line in commit.decode().splitlines() if line.startswith("parent ")] == [BASE]
    assert git("rev-parse", BASE + "^{tree}").decode().strip() == BASE_TREE
    assert not git("status", "--porcelain=v1", "--untracked-files=all")
    delta = git("diff-tree", "--no-commit-id", "--name-status", "-r", "HEAD").decode().splitlines()
    assert set(delta) == {"A\t" + AUTHOR_PATH, "A\t" + WORKFLOW_PATH}, delta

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
    assert before[CHANGED_SOURCE] == OLD_SOURCE
    assert before["tools/generate_hia_mcp_job_control_v1.py"]["git_blob"] == "3eae10fc824a2f192c97374329ccbc35b9be40d0"
    assert before["tools/generate_hia_job_control_v1_release.py"]["git_blob"] == "91d6ade2bb0a6a848bba48bbb804ea12f33f3339"
    assert before["tools/hia_selfhost_process_owner.py"]["git_blob"] == "6f600ab75894859b9840c0311cc8891a67b6c53a"
    assert before["docs/HIA_SELFHOST_CORE_SUPPORT.json"]["git_blob"] == "77a1307b0bb81ef641dde429052b9288175163fb"
    identity = {"head": args.expected_head, "tree": git("rev-parse", "HEAD^{tree}").decode().strip(),
                "sole_parent": BASE, "parent_tree": BASE_TREE, "files": before}
    write_json(output / "ORIGINAL-SOURCE.json", identity)

    spec = importlib.util.spec_from_file_location("original_jobs_v1_owner", source / "tools/hia_selfhost_process_owner.py")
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
            "source_and_recipe_controls_only": True})
        result = owner.run_owned(command, cwd=source, env=environment,
                                 stdout_path=directory / "stdout", stderr_path=directory / "stderr",
                                 receipt_path=directory / "OWNER.json",
                                 qualification_seconds=120, cleanup_seconds=3)
        write_json(directory / "RESULT.json", {
            "owner": result, "stdout": file_pin(directory / "stdout"),
            "stderr": file_pin(directory / "stderr")})
        print("HIA_JOBS_V1_PHASE " + json.dumps({"label": label, "owner": result}, sort_keys=True), flush=True)
        print((directory / "stdout").read_text(), end="", flush=True)
        print((directory / "stderr").read_text(), end="", flush=True)
        assert result["status"] == "OWNED_PROCESS_COMPLETED" and result["returncode"] == 0, result
        assert result["supervisor_returncode"] == 0 and result["exit_observed_before_deadline"]
        assert not result["timed_out"] and not result["interrupted_signals"]
        cleanup = result["cleanup"]
        assert cleanup["complete"] and cleanup["observed_echild"] and cleanup["leader_reaped"]
        assert not cleanup["deadline_exceeded"] and not cleanup["remaining_direct_children"] and not cleanup["errors"]
        return result

    authored = owned("normal-author", [sys.executable, "-B", "-m", "tools.generate_hia_mcp_job_control_v1"])
    after = snapshot()
    changed = {name: {"before": before[name], "after": after[name]}
               for name in before if before[name] != after[name]}
    assert set(changed) == {CHANGED_SOURCE}, changed
    assert git("status", "--porcelain=v1", "--untracked-files=all").decode().splitlines() == [" M " + CHANGED_SOURCE]
    raw = (source / CHANGED_SOURCE).read_bytes()
    assert pin(raw) == {key: after[CHANGED_SOURCE][key] for key in ("bytes", "sha256", "git_blob")}
    (output / "authored").mkdir(mode=0o700)
    with (output / "authored/mcp_jobs_v1_bridge_process.hepta").open("xb") as stream:
        stream.write(raw)
    write_json(output / "SOURCE-DELTA.json", changed)
    encoded = base64.b64encode(raw).decode("ascii")
    parts = [encoded[offset:offset + 2048] for offset in range(0, len(encoded), 2048)]
    for index, part in enumerate(parts):
        print("HIA_JOBS_V1_SOURCE_PART " + str(index) + "/" + str(len(parts)) + " " + part, flush=True)

    sys.path.insert(0, str(source))
    from tools.run_hia_unittest_gate import load_declared_suite
    _, planned = load_declared_suite(CONTROLS)
    write_json(output / "ORIGINAL-CONTROL-PLAN.json", {"selectors": CONTROLS, "tests": planned,
                                                    "expected_tests": len(planned)})
    gated = owned("original-release-controls",
                  [sys.executable, "-B", "tools/run_hia_unittest_gate.py", *CONTROLS])
    final = snapshot()
    assert final == after, "source bytes or modes changed during original controls"
    assert git("status", "--porcelain=v1", "--untracked-files=all").decode().splitlines() == [" M " + CHANGED_SOURCE]
    result = {"schema": "hepta.hia.jobs-v1-normal-source-authoring.v1", "passed": True,
              "source_commit": args.expected_head, "source_tree": identity["tree"],
              "source_parent": BASE, "source_parent_tree": BASE_TREE,
              "source_file_count": len(before), "changed_sources": changed,
              "author": authored, "original_controls": gated, "original_control_count": len(planned),
              "all_original_authors_and_tests_unchanged": True,
              "all_original_budgets_unchanged": True, "whole_cold_qualified": False,
              "whole_native_delivery_qualified": False, "installation_or_mcp_qualified": False,
              "prior_disconnected_local_execution_reconciled": False,
              "github_run_id": os.environ["GITHUB_RUN_ID"],
              "github_run_attempt": os.environ["GITHUB_RUN_ATTEMPT"]}
    write_json(output / "RESULT.json", result)
    print("HIA_JOBS_V1_SOURCE_RESULT " + json.dumps(result, sort_keys=True), flush=True)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
