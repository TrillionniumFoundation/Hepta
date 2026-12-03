"""One source-only Delivery9 bridge trial; no native product or installation claim."""
import argparse
import ast
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import signal
import stat
import subprocess
import sys
import time
import traceback

BASE = "93dc38752bc4300664d57aee58086a7c6d92fda8"
BASE_TREE = "7b48fe7bda828f7fc28f110ce84f04d6b3afcef3"
HISTORY = "tools/hia_delivery_source9_history.py"
FOCUSED = "tests/test_hia_delivery_source9_proof_caller.py"
PROOF = "tests/test_hia_agent_native_proof_contract.py"
FIXTURE = "tests/fixtures/hia_delivery_source9_current_to_original_v1.json"
BRIDGE = "tools/hia_agent_proof_source_history.py"
PINS = {
 HISTORY: (14124, "3e9603c14433c676a1e957edad98eafbb673693a64b5c100eab3a9b8ddcea69b"),
 FOCUSED: (10573, "6b9ea456ea39a5ccb10a1a1424d6c68cc3242afb53a5c38efec92b690b8068af"),
 PROOF: (25975, "b11263806603e5c3c28c14f2ff5a3633bdf18405444744cdac99d2c013936bcb"),
 FIXTURE: (662549, "bce1c4f69771e0531bed5d4edb92dd324ffa0ced8b6f45785f6fe44e8ab43550"),
 BRIDGE: (4000, "96cbd4f82fd93212e7dd726aaecb575c0390b4223b2a86e8cefc9b6ede5f92b7"),
 "tests/test_hia_delivery_source9_history.py": (8275, "5e40d056687384717b09881c54c4383573fa62f75a66f863f8d274db3c5e3217"),
}
OVERLAYS = {HISTORY, FOCUSED}
OLD_HISTORY = {"bytes": 11513, "sha256": "ca1c3657a0f7f5e087346bfa9b30da4052683dffb11cbd6e8ade62c1dcd630bf"}

def pin(raw):
    return {"bytes": len(raw), "sha256": hashlib.sha256(raw).hexdigest()}

def stamp(info):
    return (info.st_dev, info.st_ino, info.st_mode, info.st_uid, info.st_nlink,
            info.st_size, info.st_mtime_ns, info.st_ctime_ns)

def held(path, maximum=64 << 20):
    path = Path(path).absolute()
    assert ".." not in path.parts
    fds = []
    parents = []
    try:
        fds.append(os.open("/", os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW))
        for part in path.parts[1:-1]:
            child = os.open(part, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=fds[-1])
            parents.append((fds[-1], part, child, os.fstat(child)))
            fds.append(child)
        fd = os.open(path.name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=fds[-1])
        fds.append(fd)
        before = os.fstat(fd)
        assert stat.S_ISREG(before.st_mode) and before.st_uid == os.geteuid() and before.st_nlink == 1
        assert before.st_size <= maximum
        blocks = []
        count = 0
        while True:
            block = os.read(fd, min(1 << 20, maximum + 1 - count))
            if not block:
                break
            blocks.append(block)
            count += len(block)
            assert count <= maximum
        assert count == before.st_size and stamp(os.fstat(fd)) == stamp(before)
        assert stamp(os.stat(path.name, dir_fd=fds[-2], follow_symlinks=False)) == stamp(before)
        for parent, name, child, old in parents:
            for now in (os.fstat(child), os.stat(name, dir_fd=parent, follow_symlinks=False)):
                assert (now.st_dev, now.st_ino, now.st_mode) == (old.st_dev, old.st_ino, old.st_mode)
        return b"".join(blocks), stat.S_IMODE(before.st_mode)
    finally:
        for fd in reversed(fds):
            os.close(fd)

def publish(root, name, value):
    raw = value if type(value) is bytes else (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    path = root / name
    with path.open("xb") as stream:
        os.fchmod(stream.fileno(), 0o600)
        stream.write(raw)
        stream.flush()
        os.fsync(stream.fileno())
    assert held(path, len(raw))[0] == raw
    return pin(raw)

def git(source, *args):
    return subprocess.check_output(["git", "--no-replace-objects", "-C", str(source), *args], timeout=60)

def inventory(source, overrides):
    rows = {}
    entries = git(source, "ls-tree", "-r", "-z", "--full-tree", "HEAD").split(b"\0")
    for entry in entries:
        if not entry:
            continue
        prefix, name = entry.split(b"\t", 1)
        mode, kind, identity = prefix.decode().split()
        name = name.decode()
        assert kind == "blob" and mode in ("100644", "100755")
        assert not name.startswith("/") and all(p not in ("", ".", "..", ".git") for p in name.split("/"))
        raw, actual_mode = held(source / name)
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        expected = overrides.get(name)
        if expected is None:
            assert blob == identity
        else:
            assert pin(raw) == expected
        assert actual_mode == (0o755 if mode == "100755" else 0o644)
        rows[name] = {**pin(raw), "git_blob": blob, "base_git_blob": identity, "mode": mode}
    for name, expected in overrides.items():
        if name in rows:
            continue
        raw, actual_mode = held(source / name)
        assert pin(raw) == expected and actual_mode == 0o644
        blob = hashlib.sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        rows[name] = {**pin(raw), "git_blob": blob, "base_git_blob": None, "mode": "100644"}
    status = git(source, "status", "--porcelain=v1", "--untracked-files=all").decode().splitlines()
    assert set(status) == {" M " + HISTORY, "?? " + FOCUSED}
    assert len(status) == 2 and len(rows) == 8592
    return rows

def run(root, label, argv, cwd, *, timeout=900):
    started = time.monotonic()
    stdout = root / (label + ".stdout")
    stderr = root / (label + ".stderr")
    row = {"label": label, "argv": list(map(str, argv)), "cwd": str(cwd),
           "wrapper_timeout_seconds": timeout, "timed_out": False}
    with stdout.open("xb") as out, stderr.open("xb") as err:
        child = subprocess.Popen(row["argv"], cwd=cwd,
            env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"},
            stdout=out, stderr=err, start_new_session=True)
        row["pid"] = child.pid
        try:
            child.wait(timeout=timeout)
        except subprocess.TimeoutExpired:
            row["timed_out"] = True
            if child.poll() is None and os.getpgid(child.pid) == child.pid:
                os.killpg(child.pid, signal.SIGKILL)
            child.wait(timeout=3)
        row["returncode"] = child.returncode
    row["elapsed_seconds"] = time.monotonic() - started
    raw_out = held(stdout, 64 << 20)[0]
    raw_err = held(stderr, 64 << 20)[0]
    row["stdout"] = pin(raw_out)
    row["stderr"] = pin(raw_err)
    match = re.search(rb"^Ran ([0-9]+) tests? in ([0-9.]+)s$", raw_err, re.M)
    row["reported_tests"] = int(match[1]) if match else None
    row["unittest_ok"] = re.search(rb"^OK$", raw_err, re.M) is not None
    publish(root, label + ".command.json", row)
    return row

def main():
    assert sys.dont_write_bytecode and not sys.flags.optimize
    ap = argparse.ArgumentParser()
    ap.add_argument("--source", type=Path, required=True)
    ap.add_argument("--output", type=Path, required=True)
    ap.add_argument("--overlay-root", type=Path, required=True)
    args = ap.parse_args()
    source = args.source.resolve(strict=True)
    output = args.output.absolute()
    overlay_root = args.overlay_root.resolve(strict=True)
    output.mkdir(mode=0o700)
    started = time.monotonic()
    report = {"schema": "hepta.delivery9-proof-caller-bridge-source-controls.v1",
              "status": "HOLD", "base": BASE, "base_tree": BASE_TREE, "commands": [],
              "native_product_qualified": False, "whole_worker_qualified": False}
    try:
        report["head"] = git(source, "rev-parse", "HEAD").decode().strip()
        assert report["head"] == BASE
        assert git(source, "rev-parse", "HEAD^{tree}").decode().strip() == BASE_TREE
        assert not git(source, "status", "--porcelain=v1", "--untracked-files=all")
        assert pin(held(source / HISTORY)[0]) == OLD_HISTORY
        assert not (source / FOCUSED).exists() and not (source / FOCUSED).is_symlink()
        overrides = {}
        for name in sorted(OVERLAYS):
            raw, mode = held(overlay_root / name)
            assert mode == 0o644 and pin(raw) == {"bytes": PINS[name][0], "sha256": PINS[name][1]}
            destination = source / name
            temporary = destination.with_name(destination.name + ".delivery9-private-tmp")
            with temporary.open("xb") as stream:
                os.fchmod(stream.fileno(), 0o644)
                stream.write(raw)
                stream.flush()
                os.fsync(stream.fileno())
            assert held(temporary)[0] == raw
            if name == HISTORY:
                assert pin(held(destination)[0]) == OLD_HISTORY
                os.replace(temporary, destination)
            else:
                os.link(temporary, destination, follow_symlinks=False)
                temporary.unlink()
            assert held(destination)[0] == raw
            overrides[name] = pin(raw)
        report["candidate_overrides"] = overrides
        report["evidence_observer_head"] = git(overlay_root, "rev-parse", "HEAD").decode().strip()
        for path, (size, digest) in PINS.items():
            raw = held(source / path)[0]
            assert pin(raw) == {"bytes": size, "sha256": digest}, path
        for path in (HISTORY, FOCUSED):
            ast.parse(held(source / path)[0], filename=path)
        before = inventory(source, overrides)
        report["source_before"] = publish(output, "source-before.json", before)
        report["complete_source_count"] = len(before)
        report["complete_source_bytes"] = sum(row["bytes"] for row in before.values())
        report["changed_paths"] = sorted(OVERLAYS)
        physical = held(source / PROOF)[0]
        sys.path.insert(0, str(source))
        from tools import hia_agent_proof_source_history as caller
        caller.verify_executed_source(held(source / BRIDGE)[0])
        reviewed, bridge = caller.predecessor(physical)
        report["caller_bridge"] = bridge
        assert pin(reviewed) == caller.PRIOR
        focused = run(output, "physical-focused-and-original-caller-history",
                      [sys.executable, "-B", "tools/run_hia_unittest_gate.py",
                       "tests.test_hia_delivery_source9_proof_caller",
                       "tests.test_hia_agent_proof_source_history"], source)
        report["commands"].append(focused)
        report["physical_focused_passed"] = (
            focused["returncode"] == 0 and not focused["timed_out"]
            and focused["reported_tests"] == 11 and focused["unittest_ok"])
        reviewed_root = output / "reviewed-control-source"
        reviewed_root.mkdir(mode=0o700)
        for name, row in before.items():
            raw, mode = held(source / name)
            assert pin(raw) == {key: row[key] for key in ("bytes", "sha256")}
            if name == PROOF:
                raw = reviewed
            destination = reviewed_root / name
            destination.parent.mkdir(parents=True, exist_ok=True)
            with destination.open("xb") as stream:
                stream.write(raw)
            destination.chmod(mode)
        for name, row in before.items():
            raw, mode = held(reviewed_root / name)
            expected = pin(reviewed) if name == PROOF else {key: row[key] for key in ("bytes", "sha256")}
            assert pin(raw) == expected
            assert mode == (0o755 if row["mode"] == "100755" else 0o644)
        legacy = run(output, "original-five-history-controls-on-exact-reviewed-input",
                     [sys.executable, "-B", "tools/run_hia_unittest_gate.py",
                      "tests.test_hia_delivery_source9_history"], reviewed_root)
        report["commands"].append(legacy)
        report["legacy_reviewed_input"] = {
            "root": str(reviewed_root),
            "scope": "Original five controls on their exact reviewed caller endpoint; not current physical-source qualification",
            "only_byte_difference": PROOF, "complete_physical_current": pin(physical),
            "complete_reviewed_predecessor": pin(reviewed), "complete_source_files": len(before)}
        report["legacy_five_passed"] = (
            legacy["returncode"] == 0 and not legacy["timed_out"]
            and legacy["reported_tests"] == 5 and legacy["unittest_ok"])
        for name, row in before.items():
            raw, mode = held(reviewed_root / name)
            expected = pin(reviewed) if name == PROOF else {key: row[key] for key in ("bytes", "sha256")}
            assert pin(raw) == expected
            assert mode == (0o755 if row["mode"] == "100755" else 0o644)
        report["legacy_reviewed_input"]["complete_after_readback_identical"] = True
        # Invoke the unchanged original supervisor. Its own nine-test timeout
        # stays 900 seconds and its cleanup stays 3. The existing workflow's
        # 30-minute outer source-preparation boundary is also retained.
        original = run(output, "original-delivery-nine",
                       [sys.executable, "-B", "tools/qualify_hia_current_source_generation.py",
                        "--source", str(source), "--domain", "core-delivery-source",
                        "--output", str(output / "original-delivery-nine")],
                       source, timeout=1800)
        report["commands"].append(original)
        result_path = output / "original-delivery-nine/result.json"
        if result_path.is_file():
            raw = held(result_path, 64 << 20)[0]
            value = json.loads(raw)
            report["original_result"] = pin(raw)
            report["original_result_scope"] = {
                key: value.get(key) for key in (
                    "schema", "domain", "scope", "source_head", "original_selectors",
                    "expected_tests", "original_timeout_seconds", "passed", "returncode",
                    "reported_tests", "timed_out", "elapsed_seconds",
                    "current_product_execution_qualified", "whole_native_stack_qualified", "error")}
            chain = value.get("source_preparation", {}).get("delivery_source9_history")
            report["complete_delivery_chain"] = chain
            report["original_nine_passed"] = (
                original["returncode"] == 0 and not original["timed_out"]
                and value.get("passed") is True and value.get("returncode") == 0
                and value.get("timed_out") is False and value.get("reported_tests") == 9
                and value.get("expected_tests") == 9 and value.get("original_timeout_seconds") == 900
                and type(chain) is dict and chain.get("complete_source_count") == 153
                and chain.get("changed_source_count") == 49
                and chain.get("physical_to_reviewed_source_count") == 1
                and value["source_preparation"].get("terminal_reread_identical") is True)
        else:
            report["original_nine_passed"] = False
        after = inventory(source, overrides)
        report["source_after"] = publish(output, "source-after.json", after)
        assert after == before
        assert held(source / PROOF)[0] == physical
        report["all_current_physical_source_bytes_and_modes_unchanged"] = True
        report["elapsed_seconds"] = time.monotonic() - started
        if all(report.get(key) is True for key in
               ("physical_focused_passed", "legacy_five_passed", "original_nine_passed")):
            report["status"] = "SOURCE_BRIDGE_AND_ORIGINAL_DELIVERY9_PASS"
    except BaseException as error:
        report["error"] = {"type": type(error).__name__, "message": str(error), "traceback": traceback.format_exc()}
        report["elapsed_seconds"] = time.monotonic() - started
    report_pin = publish(output, "report.json", report)
    for path in sorted(output.glob("*.stderr")):
        raw = held(path, 64 << 20)[0]
        print("SOURCE_CONTROL_STDERR " + json.dumps({"path": path.name, **pin(raw),
                                                   "text": raw.decode("utf-8", errors="strict")}, sort_keys=True), flush=True)
    print("DELIVERY9_BRIDGE_RESULT " + json.dumps({"report_pin": report_pin, "report": report}, sort_keys=True), flush=True)
    return 0 if report["status"] == "SOURCE_BRIDGE_AND_ORIGINAL_DELIVERY9_PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
