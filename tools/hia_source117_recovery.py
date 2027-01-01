#!/usr/bin/env python3
"""Run the original fixed 117-step source replay once, with resource observations.

This controller does not compile or install a native owner, update a source ref,
change a test budget, or promote the result to whole-stack qualification.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import sys
import tempfile
import threading
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools.hia_source117_process_owner import run_source_command

parser = argparse.ArgumentParser(description=__doc__)
parser.add_argument("--local", action="store_true", help="Record an explicit local-executor run")
options = parser.parse_args()
if not options.local and os.environ.get("GITHUB_ACTIONS") != "true":
    parser.error("Use --local outside GitHub Actions")
EXECUTION_SURFACE = "local-executor" if options.local else "github-actions"

MATERIAL = ROOT / "docs/audit/HIA_SOURCE117_RECOVERY_20261231"
OUTPUT = ROOT / "hia-source117-recovery-results"
BASE = "4674035adabe4377de6556ba0cd76153fc16a6b5"
INCOMING = "9a26894ff9da20a9da97e616205b28c9f58c65ad"
BASE_TREE = "a522da5da26318a508fda51f60b3dd371ad7c1c1"
MERGE_BASE = "7fb3fdd15bf2be1ec02fd1c1851a3bbfeb505894"
PREFIX = ROOT / "docs/audit/HIA_RETAINED_PREFIX_AST_20261231/prefix-empty-fields-source.patch"
os.umask(0o022)
OUTPUT.mkdir(exist_ok=False)
report = {
    "schema": "hia.source117.hosted-recovery.v1",
    "execution_surface": EXECUTION_SURFACE,
    "status": "RUNNING", "source_base": BASE, "source_incoming": INCOMING,
    "original_phase_budget_seconds": 900,
    "original_phase_cleanup_seconds": 3,
    "source_authors": 98, "source_stages": 117,
    "native_qualified": False, "installed_worker_qualified": False,
    "previous_local3553": {"returncode": -9, "seconds": 84.40918225500081,
                          "timed_out": False, "cause": "unestablished"},
    "prior_unknown_jobs_reconciled": False, "commands": [],
}
stop = threading.Event()
repo = None


def save():
    (OUTPUT / "controller.json").write_text(json.dumps(report, indent=2) + "\n")


def resource_sample():
    observation = {"monotonic_seconds": time.monotonic()}
    try:
        wanted = {"MemTotal", "MemAvailable", "SwapTotal", "SwapFree"}
        observation["memory_kib"] = {
            name: int(value.split()[0])
            for name, value in (line.split(":", 1) for line in Path("/proc/meminfo").read_text().splitlines())
            if name in wanted
        }
    except (OSError, ValueError) as error:
        observation["memory_observation_error"] = type(error).__name__
    root = Path("/sys/fs/cgroup")
    selected = root
    cgroup = {"path": str(root), "scope": "mount-root-only; process membership unverified"}
    try:
        membership = Path("/proc/self/cgroup").read_text()
        cgroup["proc_self_cgroup"] = membership
        unified = [line.split(":", 2)[2] for line in membership.splitlines() if line.startswith("0::")]
        candidates = []
        if len(unified) == 1:
            relative = Path(unified[0])
            if relative.is_absolute() and ".." not in relative.parts:
                candidates.append(root / unified[0].lstrip("/"))
        candidates.append(root)
        for candidate in dict.fromkeys(candidates):
            try:
                with (candidate / "cgroup.procs").open() as stream:
                    members = stream.read(65537)
                if (len(members) <= 65536 and str(os.getpid()) in members.split()
                        and Path("/proc/self/cgroup").read_text() == membership):
                    selected = candidate
                    cgroup.update(path=str(candidate), scope="verified current process membership")
                    break
            except OSError:
                continue
    except (OSError, ValueError) as error:
        cgroup["membership_observation_error"] = type(error).__name__
    observation["cgroup_observation"] = cgroup
    for name in ("memory.current", "memory.max", "memory.events", "memory.events.local"):
        try:
            observation[name] = (selected / name).read_text().strip()
        except OSError as error:
            observation[name] = {"error": type(error).__name__}
    return observation

def monitor():
    with (OUTPUT / "resource-observations.jsonl").open("w") as stream:
        while not stop.is_set():
            stream.write(json.dumps(resource_sample(), sort_keys=True) + "\n")
            stream.flush()
            stop.wait(1)
        stream.write(json.dumps(resource_sample(), sort_keys=True) + "\n")


def command(label, argv, *, cwd=ROOT, env=None, budget=300):
    record = {"name": label, "argv": argv, "budget_seconds": budget, "status": "RUNNING"}
    report["commands"].append(record)
    save()
    started = time.monotonic()
    owned = run_source_command(
        argv, cwd=cwd, env=dict(os.environ) if env is None else env,
        stdout_path=OUTPUT / (label + ".stdout"), stderr_path=OUTPUT / (label + ".stderr"),
        receipt_path=OUTPUT / (label + ".owner.json"), budget_seconds=budget)
    completed = (owned.get("status") == "OWNED_PROCESS_COMPLETED"
                 and owned.get("returncode") == 0 and owned.get("timed_out") is False
                 and owned.get("cleanup", {}).get("complete") is True)
    record.update({"returncode": owned.get("returncode"), "timed_out": owned.get("timed_out"),
                   "seconds": time.monotonic() - started, "process_owner": owned,
                   "status": "PASS" if completed else "FAIL"})
    for channel in ("stdout", "stderr"):
        raw = (OUTPUT / (label + "." + channel)).read_bytes()
        record[channel] = {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}
    save()
    print(json.dumps(record), flush=True)
    if record["status"] != "PASS":
        raise RuntimeError(label + " failed")
    return (OUTPUT / (label + ".stdout")).read_bytes()


observer = threading.Thread(target=monitor, daemon=True)
observer.start()
try:
    assert sys.version_info[:3] == (3, 14, 10), sys.version
    assert 1 in os.sched_getaffinity(0), "Original CPU-1 affinity is unavailable"
    report["python"] = sys.version
    report["available_cpu_affinity"] = sorted(os.sched_getaffinity(0))
    controller = command("controller-identity", ["git", "rev-parse", "HEAD"]).decode().strip()
    assert controller == os.environ["GITHUB_SHA"]
    report["controller_commit"] = controller
    controls_environment = dict(os.environ)
    controls_environment.update({
        "PYTHONDONTWRITEBYTECODE": "1",
        "HIA_SOURCE117_LIFECYCLE_RESULTS": str(OUTPUT / "controller-lifecycle-controls"),
    })
    command("controller-lifecycle-controls",
            [sys.executable, "-B", "-m", "unittest", "tests.test_hia_source117_process_owner"],
            env=controls_environment, budget=60)
    pins = json.loads((MATERIAL / "inputs.json").read_text())
    for pin in pins:
        raw = (MATERIAL / pin["path"]).read_bytes()
        assert len(raw) == pin["bytes"] and hashlib.sha256(raw).hexdigest() == pin["sha256"], pin["path"]
    prefix_raw = PREFIX.read_bytes()
    assert len(prefix_raw) == 3657 and hashlib.sha256(prefix_raw).hexdigest() == "0510c0e97caa191ccdc47a3969075477b8f963a536b74f647afb6fa0f5899eb9"
    # The original normal Git objects and four-conflict merge are reproduced.
    # There is no synthesized object database or replacement for either parent.
    command("fetch-original-parents", ["git", "fetch", "--no-tags", "origin", BASE, INCOMING])
    assert command("verify-base-tree", ["git", "rev-parse", BASE + "^{tree}"]).decode().strip() == BASE_TREE
    assert command("verify-merge-base", ["git", "merge-base", BASE, INCOMING]).decode().strip() == MERGE_BASE
    work = Path(tempfile.mkdtemp(prefix="hia-source117-", dir=os.environ["RUNNER_TEMP"]))
    repo = work / "repo"
    command("create-source-worktree", ["git", "worktree", "add", "--detach", str(repo), BASE])
    environment = dict(os.environ)
    environment.update({
        "HIA_SOURCE117_REPOSITORY": str(repo),
        "GITHUB_WORKSPACE": str(repo),
        "HIA_SOURCE117_OUTPUT": str(OUTPUT),
        "HIA_SOURCE117_INPUTS": str(MATERIAL / "inputs"),
        "HIA_SOURCE117_PREFIX_PATCH": str(PREFIX),
        "HIA_SOURCE117_PYTHON": sys.executable,
        "HIA_SOURCE117_EXECUTION_SURFACE": EXECUTION_SURFACE,
        "PYTHONDONTWRITEBYTECODE": "1",
        "GIT_AUTHOR_NAME": "HIA source validation",
        "GIT_AUTHOR_EMAIL": "hia-validation@users.noreply.github.com",
        "GIT_COMMITTER_NAME": "HIA source validation",
        "GIT_COMMITTER_EMAIL": "hia-validation@users.noreply.github.com",
    })
    command("normal-merge", [sys.executable, "-B", str(MATERIAL / "merge.py")], env=environment, budget=60)
    command("source-reconstruction", [sys.executable, "-B", str(MATERIAL / "reconstruct.py")], env=environment, budget=60)
    # The nested driver retains the original 900-second limit for each of its
    # three phases and the original 3-second cleanup allowance.
    command("original-source-gates", [sys.executable, "-B", str(MATERIAL / "validate.py")],
            env=environment, budget=2760)
    qualification = json.loads((OUTPUT / "derived-source-validation-v1/receipt.json").read_text())
    assert qualification["status"] == "PASS" and qualification["native_qualified"] is False
    assert [row["name"] for row in qualification["commands"]] == [
        "author-write", "author-check", "integrated-source-controls"]
    assert all(row["rc"] == 0 and row["timed_out"] is False for row in qualification["commands"])
    for mode in ("write", "check"):
        assert qualification[mode]["core_authors"] == 98 and qualification[mode]["stages"] == 117
    report["status"] = "SOURCE_ONLY_PASS"
except BaseException as error:
    report["status"] = "FAIL"
    report["error"] = repr(error)
    report["traceback"] = traceback.format_exc()
    raise
finally:
    if repo is not None and repo.exists():
        try:
            delta = run_source_command(
                ["git", "diff", "--binary", "--full-index", BASE], cwd=repo, env=dict(os.environ),
                stdout_path=OUTPUT / "source-worktree-delta.patch",
                stderr_path=OUTPUT / "source-worktree-delta.stderr",
                receipt_path=OUTPUT / "source-worktree-delta.owner.json", budget_seconds=30)
            report["delta_returncode"] = delta.get("returncode")
            report["delta_process_owner"] = delta
        except (OSError, RuntimeError, ValueError) as error:
            report["delta_capture_error"] = repr(error)
    stop.set()
    observer.join(timeout=5)
    report["resource_observer_joined"] = not observer.is_alive()
    save()
    print(json.dumps({"status": report["status"], "native_qualified": False,
                      "output": str(OUTPUT)}), flush=True)
