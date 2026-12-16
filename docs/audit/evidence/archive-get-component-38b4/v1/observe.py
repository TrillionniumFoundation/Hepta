"""Normal archive comparison on retained real cold inputs.

The 64-byte reports are explicitly reconstructed component metadata. Archive
member programs and installed entry points are never executed here.
"""
from pathlib import Path
import argparse
import fcntl
import hashlib
import json
import os
import stat
import struct
import subprocess
import sys
import time

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from observation_io import capture, error_record, pin, require_pin
from observation_io import save_json, save_raw, snapshot_paths

CONFIG_PIN = {"bytes": 4516,
              "sha256": "2f509861f9f407fccb068565b1cc734b26f2c89abda9935354dcbcf183b72c31",
              "git_blob": "a8e461e1d9fbaaf271a60628c0cd765c90b82007"}
ENV = {"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C", "TZ": "UTC",
       "PYTHONDONTWRITEBYTECODE": "1"}


def require(condition, message):
    if not condition:
        raise ValueError(message)


def load_inputs():
    config_raw, _ = capture(HERE / "INPUTS.json")
    require_pin(config_raw, CONFIG_PIN)
    config = json.loads(config_raw)
    require((config["qualification_seconds"], config["cleanup_seconds"],
             config["positive_archive_calls"], config["changed_journal_refusal_calls"])
            == (180, 3, 6, 2), "fixed original component budget changed")
    paths = [HERE / "INPUTS.json", HERE / "observe.py", HERE / "observation_io.py"]
    raw = {}
    for role, row in config["inputs"].items():
        path = Path(row["path"])
        value, _ = capture(path)
        require_pin(value, row)
        paths.append(path)
        raw[role] = value
    corpus = json.loads(raw["corpus_manifest"])
    require(len(corpus["files"]) == 23, "fixed actual corpus inventory differs")
    for row in corpus["files"]:
        path = Path(row["local_path"])
        value, _ = capture(path)
        require_pin(value, row)
        paths.append(path)
    return config, corpus, raw, paths


def check_fd(fd, raw, executable=False):
    st = os.fstat(fd)
    require(stat.S_ISREG(st.st_mode) and st.st_size == len(raw)
            and stat.S_IMODE(st.st_mode) == (0o500 if executable else 0o400)
            and fcntl.fcntl(fd, 1034) & 15 == 15
            and os.pread(fd, len(raw) + 1, 0) == raw, "sealed component input differs")


def sealed(name, raw, executable=False):
    fd = os.memfd_create(name, os.MFD_CLOEXEC | os.MFD_ALLOW_SEALING)
    try:
        view = memoryview(raw)
        while view:
            amount = os.write(fd, view)
            require(amount > 0, "sealed write failed")
            view = view[amount:]
        os.fchmod(fd, 0o500 if executable else 0o400)
        os.lseek(fd, 0, os.SEEK_SET)
        fcntl.fcntl(fd, 1033, 15)
        check_fd(fd, raw, executable)
        return fd
    except BaseException:
        os.close(fd)
        raise


def read_archive(raw, files, plan, nodes):
    require(raw[:8] == b"HIAQAR01" and len(raw) >= 64, "archive header absent")
    count, saved_nodes, plan_bytes = struct.unpack_from("<3Q", raw, 8)
    require((saved_nodes, plan_bytes) == (nodes, len(plan))
            and raw[32:64] == hashlib.sha256(plan).digest(), "archive plan identity differs")
    at = 64
    members = {}
    for _ in range(count):
        require(len(raw) - at >= 176, "partial archive member")
        length, size = struct.unpack_from("<2Q", raw, at)
        require(1 <= length <= 127 and size <= len(raw) - at - 176, "archive member extent")
        name_raw = raw[at + 48:at + 176]
        require(name_raw[length:] == bytes(128 - length), "archive name padding differs")
        name = name_raw[:length].decode("ascii")
        require(name in files and name not in members and Path(name).name == name,
                "unexpected archive member")
        value = raw[at + 176:at + 176 + size]
        require(value == files[name] and hashlib.sha256(value).digest() == raw[at + 16:at + 48],
                "complete archived member differs")
        members[name] = pin(value)
        at += 176 + size
    require(at == len(raw) and set(members) == set(files), "archive inventory incomplete")
    return members


def phase_inputs(name, corpus, fixed):
    rows = [r for r in corpus["files"] if r["phase"] == name]
    golden = [r for r in rows if r["original_member"].endswith(name + ".hiaqar")]
    plans = [r for r in rows if r["original_member"].endswith(name + ".hiacases")]
    require(len(golden) == len(plans) == 1, "actual phase inputs not unique")
    golden_raw, _ = capture(Path(golden[0]["local_path"]))
    plan, _ = capture(Path(plans[0]["local_path"]))
    prefix = "chain/cold/qualification/" + name + "/"
    files = {r["original_member"][len(prefix):]: capture(Path(r["local_path"]))[0]
             for r in rows if r["original_member"].startswith(prefix)}
    require(all(Path(k).name == k for k in files) and "evidence.hiaqj" in files,
            "actual phase member layout differs")
    nodes = struct.unpack_from("<Q", golden_raw, 16)[0]
    members = read_archive(golden_raw, files, plan, nodes)
    report = fixed["reconstructed_report:" + name]
    expected = b"HIAQOK01" + struct.pack("<3Q", nodes, len(plan), len(files["evidence.hiaqj"]))
    expected += hashlib.sha256(files["evidence.hiaqj"]).digest()
    require(report == expected, "reconstructed component input differs from actual data")
    return files, plan, nodes, report, golden_raw, members


def archive_call(name, image, files, plan, nodes, report, golden, deadline, out, result, rejected=False):
    folder = out / name
    folder.mkdir(mode=0o700)
    phase = folder / "phase"
    phase.mkdir(mode=0o700)
    copied = dict(files)
    if rejected:
        changed = bytearray(copied["evidence.hiaqj"])
        changed[-1] ^= 1
        copied["evidence.hiaqj"] = bytes(changed)
    for filename, value in copied.items():
        save_raw(phase / filename, value)
    save_raw(folder / "plan.bin", plan)
    save_raw(folder / "reconstructed-component-input.hiaqok", report)
    row = {"name": name, "image": pin(image), "plan": pin(plan), "plan_nodes": nodes,
           "component_report": pin(report), "component_report_is_original_driver_stdout": False,
           "phase_inputs": {k: pin(v) for k, v in copied.items()}, "expected_exit": 74 if rejected else 0,
           "same_original_shared_deadline": deadline, "timeout_maximum_seconds": 183,
           "timed_out": False, "returncode": None, "success": False}
    result["calls"].append(row)
    save_json(folder / "START.json", row)
    fds = []
    held = []
    started = None
    try:
        directory = os.open(phase, os.O_RDONLY | os.O_DIRECTORY)
        fds.append(directory)
        journal = os.open(phase / "evidence.hiaqj", os.O_RDONLY | os.O_NOFOLLOW)
        fds.append(journal)
        for label, data in (("reconstructed-report", report), ("actual-plan", plan)):
            fd = sealed(label, data)
            fds.append(fd)
            held.append((fd, data, False))
        receipt_fd, plan_fd = fds[-2:]
        archive_fd = os.open(folder / "evidence.hiaqar", os.O_CREAT | os.O_EXCL | os.O_RDWR, 0o600)
        fds.append(archive_fd)
        request = struct.pack("<10Q", int.from_bytes(b"HIAQARQ1", "little"), os.getpid(), deadline,
                              directory, journal, receipt_fd, plan_fd, len(plan), nodes, archive_fd)
        request += hashlib.sha256(plan).digest() + bytes(16)
        require(len(request) == 128, "normal archive request extent differs")
        save_raw(folder / "request.bin", request)
        image_fd = sealed(name + "-archive-image", image, True)
        fds.append(image_fd)
        held.append((image_fd, image, True))
        request_fd = sealed(name + "-archive-request", request)
        fds.append(request_fd)
        held.append((request_fd, request, False))
        left = (deadline - time.monotonic_ns()) / 1e9
        require(left > 0, "original component deadline reached before next archive")
        row["timeout_seconds"] = min(183, left)
        started = time.monotonic_ns()
        with (folder / "stdout.bin").open("xb") as stdout, (folder / "stderr.bin").open("xb") as stderr:
            child = subprocess.run(["/proc/self/fd/" + str(image_fd)], stdin=request_fd,
                                   stdout=stdout, stderr=stderr, pass_fds=tuple(fds),
                                   timeout=row["timeout_seconds"], env=ENV, cwd=folder)
        row["native_elapsed_ns"] = time.monotonic_ns() - started
        row["returncode"] = child.returncode
        for fd, data, executable in held:
            check_fd(fd, data, executable)
        actual, _ = capture(folder / "evidence.hiaqar")
        stdout, _ = capture(folder / "stdout.bin")
        stderr, _ = capture(folder / "stderr.bin")
        require(child.returncode == row["expected_exit"] and not stderr, "normal archive exit differs")
        if rejected:
            require(not stdout and not actual, "rejected journal published archive or success")
        else:
            require(len(stdout) == 128 and stdout[:8] == b"HIAQAS01", "normal archive success receipt absent")
            count, size, actual_nodes = struct.unpack_from("<3Q", stdout, 8)
            require((size, actual_nodes) == (len(actual), nodes)
                    and stdout[32:64] == hashlib.sha256(plan).digest()
                    and stdout[64:96] == report[32:]
                    and stdout[96:] == hashlib.sha256(actual).digest(), "normal archive receipt differs")
            members = read_archive(actual, copied, plan, nodes)
            require(count == len(members) and actual == golden, "actual archive differs from complete cold original")
            require(stat.S_IMODE(phase.stat().st_mode) == 0o500
                    and all(stat.S_IMODE(p.stat().st_mode) == 0o400 for p in phase.iterdir())
                    and stat.S_IMODE((folder / "evidence.hiaqar").stat().st_mode) == 0o400,
                    "normal archive final modes differ")
            row["members"] = members
            row["golden_full_bytes_equal"] = True
        require({p.name for p in phase.iterdir()} == set(copied), "actual phase inventory changed")
        require(all(capture(phase / k)[0] == v for k, v in copied.items()), "actual phase input bytes changed")
        row["success"] = True
    except BaseException as exc:
        row["error"] = error_record(exc)
        row["timed_out"] = isinstance(exc, subprocess.TimeoutExpired)
        raise
    finally:
        if started is not None and "native_elapsed_ns" not in row:
            row["native_elapsed_ns"] = time.monotonic_ns() - started
        for fd in reversed(fds):
            os.close(fd)
        for filename in ("request.bin", "stdout.bin", "stderr.bin", "evidence.hiaqar"):
            try:
                raw, observed = capture(folder / filename)
                row[filename] = {**pin(raw), "mode": observed["mode"]}
            except BaseException as exc:
                row.setdefault("observation_errors", {})[filename] = error_record(exc)
        save_json(folder / "RESULT.json", row)
    require(not row.get("observation_errors"), "component result observation failed")
    return row


def inner(args):
    config, corpus, fixed, paths = load_inputs()
    out = args.output
    request_raw, _ = capture(args.owner_request)
    request = json.loads(request_raw)
    require(request["qualification_seconds"] == 180 and request["cleanup_seconds"] == 3,
            "original owner deadline declaration differs")
    require(request["implementation_sha256"] == config["inputs"]["owner"]["sha256"],
            "ordinary owner implementation differs")
    deadline = request["deadline_ns"]
    result = {"schema": "hepta.archive-get-real-corpus-component.v1", "success": False,
              "calls": [], "pairs": [], "driver_report_origin": config["driver_report_origin"],
              "driver_reexecuted": False, "archive_members_executed": False,
              "installed_entry_executed": False, "whole_cold_qualified": False,
              "benchmark_statistical_qualification": False}
    before = snapshot_paths(paths)
    save_json(out / "INPUTS_BEFORE.json", before)
    started = time.monotonic_ns()
    try:
        require(not before["errors"], "actual component input capture failed")
        for selected in config["phases"]:
            name = selected["name"]
            files, plan, nodes, report, golden, members = phase_inputs(name, corpus, fixed)
            pair = {"phase": name, "order": selected["order"], "golden_archive": pin(golden),
                    "nodes": nodes, "original_members": members, "lanes": {}}
            result["pairs"].append(pair)
            for lane in selected["order"]:
                pair["lanes"][lane] = archive_call(name + "-" + lane,
                    fixed[lane + "_archive"], files, plan, nodes, report, golden,
                    deadline, out, result)
            old = pair["lanes"]["original"]
            new = pair["lanes"]["candidate"]
            require(old["evidence.hiaqar"] == new["evidence.hiaqar"]
                    and old["stdout.bin"] == new["stdout.bin"]
                    and old["members"] == new["members"], "paired complete outputs differ")
            pair["complete_outputs_equal"] = True
            pair["single_pair_original_over_candidate"] = old["native_elapsed_ns"] / new["native_elapsed_ns"]
            save_json(out / (name + "-PAIR.json"), pair)
        files, plan, nodes, report, golden, _ = phase_inputs("base", corpus, fixed)
        for lane in ("original", "candidate"):
            archive_call("base-changed-journal-" + lane, fixed[lane + "_archive"],
                         files, plan, nodes, report, golden, deadline, out, result, rejected=True)
        require(len(result["calls"]) == 8 and all(r["success"] for r in result["calls"]),
                "finite normal component call inventory differs")
        result["success"] = True
    except BaseException as exc:
        result["error"] = error_record(exc)
        raise
    finally:
        after = snapshot_paths(paths)
        save_json(out / "INPUTS_AFTER.json", after)
        result["inputs_unchanged"] = before == after and not after["errors"]
        result["success"] = result["success"] and result["inputs_unchanged"]
        result["wall_ns"] = time.monotonic_ns() - started
        save_json(out / "RESULT.json", result)
    require(result["success"], "normal archive comparison incomplete")
    print(json.dumps({"success": True, "calls": len(result["calls"]),
                      "pairs": [{"phase": r["phase"], "ratio": r["single_pair_original_over_candidate"]}
                                for r in result["pairs"]]}), flush=True)


def observe():
    os.umask(0o077)
    config, corpus, fixed, paths = load_inputs()
    out = HERE / "attempt001"
    out.mkdir(mode=0o700)
    component = out / "component"
    component.mkdir(mode=0o700)
    before = snapshot_paths(paths)
    save_json(out / "INPUTS_BEFORE.json", before)
    result = {"schema": "hepta.archive-get-real-corpus-owner.v1", "success": False,
              "source": config["source"], "source_tree": config["source_tree"],
              "actual_cold_run": config["actual_cold_run"], "actual_cold_artifact": config["actual_cold_artifact"],
              "qualification_seconds": 180, "cleanup_seconds": 3,
              "driver_report_origin": config["driver_report_origin"],
              "archive_member_programs_executed": False, "driver_executed": False,
              "installed_entry_executed": False, "whole_cold_qualified": False,
              "complete_repository_physical_capture": False,
              "executed_python_code_attested": False}
    started = time.monotonic_ns()
    try:
        require(not before["errors"], "fixed actual source/corpus capture failed")
        import hia_selfhost_process_owner as owner
        require(Path(owner.__file__).resolve() == HERE / "hia_selfhost_process_owner.py",
                "ordinary process owner selection differs")
        command = [sys.executable, "-I", "-S", "-B", str(HERE / "observe.py"), "--inner",
                   "--output", str(component), "--owner-request", str(out / "owner.json.request.json")]
        receipt = owner.run_owned(command, cwd=str(out), env=ENV,
                                 stdout_path=out / "component.stdout", stderr_path=out / "component.stderr",
                                 receipt_path=out / "owner.json", qualification_seconds=180, cleanup_seconds=3)
        result["owner"] = receipt
        require(receipt.get("status") == "OWNED_PROCESS_COMPLETED"
                and receipt.get("returncode") == receipt.get("supervisor_returncode") == 0
                and receipt.get("cleanup", {}).get("complete") is True
                and receipt.get("cleanup", {}).get("observed_echild") is True,
                "ordinary owner did not confirm successful completion and cleanup")
        component_raw, _ = capture(component / "RESULT.json")
        result["component_result"] = pin(component_raw)
        require(json.loads(component_raw)["success"] is True, "finite archive comparison failed")
        result["success"] = True
    except BaseException as exc:
        result["error"] = error_record(exc)
    finally:
        after = snapshot_paths(paths)
        save_json(out / "INPUTS_AFTER.json", after)
        result["complete_input_bytes_and_physical_identity_unchanged"] = before == after and not after["errors"]
        result["success"] = result["success"] and result["complete_input_bytes_and_physical_identity_unchanged"]
        result["wall_ns"] = time.monotonic_ns() - started
        save_json(out / "RESULT.json", result)
    print(json.dumps({"success": result["success"], "wall_ns": result["wall_ns"],
                      "error": result.get("error"), "owner_status": result.get("owner", {}).get("status")}))
    require(result["success"], "normal archive comparison or custody failed")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--inner", action="store_true")
    parser.add_argument("--output", type=Path)
    parser.add_argument("--owner-request", type=Path)
    args = parser.parse_args()
    if args.inner:
        inner(args)
    else:
        observe()


