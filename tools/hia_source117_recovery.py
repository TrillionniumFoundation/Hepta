#!/usr/bin/env python3
"""Run the original fixed 117-step source replay once, with resource observations.

This controller does not compile or install a native owner, update a source ref,
change a test budget, or promote the result to whole-stack qualification.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
import signal
import subprocess
import sys
import tempfile
import threading
import time
import traceback

ROOT = Path(__file__).resolve().parents[1]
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
    for name in ("memory.current", "memory.max", "memory.events", "memory.events.local"):
        try:
            observation[name] = (Path("/sys/fs/cgroup") / name).read_text().strip()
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
    with (OUTPUT / (label + ".stdout")).open("wb") as stdout, (OUTPUT / (label + ".stderr")).open("wb") as stderr:
        child = subprocess.Popen(argv, cwd=cwd, env=env, stdin=subprocess.DEVNULL,
                                 stdout=stdout, stderr=stderr, start_new_session=True)
        timed_out = False
        try:
            child.wait(timeout=budget)
        except subprocess.TimeoutExpired:
            timed_out = True
            os.killpg(child.pid, signal.SIGTERM)
            try:
                child.wait(timeout=3)
            except subprocess.TimeoutExpired:
                os.killpg(child.pid, signal.SIGKILL)
                child.wait()
    record.update({"returncode": child.returncode, "timed_out": timed_out,
                   "seconds": time.monotonic() - started,
                   "status": "PASS" if child.returncode == 0 and not timed_out else "FAIL"})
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
        "HIA_SOURCE117_OUTPUT": str(OUTPUT),
        "HIA_SOURCE117_INPUTS": str(MATERIAL / "inputs"),
        "HIA_SOURCE117_PREFIX_PATCH": str(PREFIX),
        "HIA_SOURCE117_PYTHON": sys.executable,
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
            delta = subprocess.run(["git", "diff", "--binary", "--full-index", BASE],
                                   cwd=repo, stdin=subprocess.DEVNULL, capture_output=True, timeout=30)
            (OUTPUT / "source-worktree-delta.patch").write_bytes(delta.stdout)
            (OUTPUT / "source-worktree-delta.stderr").write_bytes(delta.stderr)
            report["delta_returncode"] = delta.returncode
        except (OSError, subprocess.TimeoutExpired) as error:
            report["delta_capture_error"] = repr(error)
    stop.set()
    observer.join(timeout=5)
    report["resource_observer_joined"] = not observer.is_alive()
    save()
    print(json.dumps({"status": report["status"], "native_qualified": False,
                      "output": str(OUTPUT)}), flush=True)
