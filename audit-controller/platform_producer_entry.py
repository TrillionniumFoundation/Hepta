"""Fixed GitHub/private carrier for the reviewed producer methods.

This carrier executes only the four named methods. Original target owners
remain 180+3 each; 210-second captures supervise their complete parent streams.
Any failure stops later producer stages. Its finally block attempts one bounded
archive of already-existing task evidence, including partial failed outcomes.
"""
import argparse
import base64
from pathlib import Path
import sys
import time
import traceback
import zipfile
from platform_producer_common import *

ENTRY_SECONDS = 660
MAX_ARCHIVE_RAW, MAX_ARCHIVE_ZIP, MAX_ARCHIVE_FILES = 192 << 20, 24 << 20, 12000


def run_stage(name, argv, source_root, destination, cap, final_deadline):
    from hepta.clang_capture import run_bounded, CaptureRejected
    check_deadline(final_deadline)
    folder = new_directory(destination)
    tmp = new_directory(folder / "tmp")
    # Reserve the existing capture's three-second reap interval within the
    # declared external stage supervision. This does not change run_owned's180.
    require((final_deadline - time.monotonic_ns()) / 1e9 >= cap,
            "no complete original stage/cleanup reservation; do not launch")
    timeout = cap - 3
    intent = {"schema": "hepta.audit.platform-parent-intent.v1", "stage": name,
              "argv": argv, "cwd": str(source_root), "env": clean_env(tmp),
              "supervision_seconds": cap, "effective_capture_seconds": timeout}
    save_json(folder / "intent.json", intent)
    outcome = {"schema": "hepta.audit.platform-parent-capture.v1",
        "scope": "fixed-reviewed-producer-command", "stage": name, "argv": argv,
        "actual_parent_exit_observed": False, "returncode": None, "timed_out": None,
        "output_complete": False, "transport_seconds": cap,
        "whole_descendant_cleanup_proved_by_capture": False}
    stdout = stderr = b""
    failure = None
    try:
        result = run_bounded(argv, cwd=source_root, timeout=timeout, env=clean_env(tmp),
                             stdout_limit=2 << 20, stderr_limit=2 << 20)
        require(type(result.raw_stdout) is bytes and type(result.raw_stderr) is bytes,
                "original raw parent streams required")
        stdout, stderr = result.raw_stdout, result.raw_stderr
        outcome.update(actual_parent_exit_observed=True, returncode=result.returncode,
            timed_out=False, output_complete=True,
            stdout_total_bytes=len(stdout), stderr_total_bytes=len(stderr))
    except CaptureRejected as error:
        failure = error
        outcome.update(error_type=type(error).__name__, error_code=error.code,
                       error=str(error), capture_error=error.capture_error,
                       timed_out=error.code == "E_CAPTURE_TIMEOUT")
        if error.capture is not None:
            stdout, stderr = error.capture.stdout, error.capture.stderr
            outcome.update(returncode=error.capture.returncode,
                actual_parent_exit_observed=error.capture.returncode is not None,
                stdout_total_bytes=error.capture.stdout_total_bytes,
                stderr_total_bytes=error.capture.stderr_total_bytes,
                partial_capture_available=True)
    except BaseException as error:
        failure = error
        outcome.update(error_type=type(error).__name__, error=str(error))
    finally:
        outcome["stdout"] = save(folder / "stdout.bin", stdout)
        outcome["stderr"] = save(folder / "stderr.bin", stderr)
        record = save_json(folder / "capture.json", outcome)
    if failure is not None:
        raise failure
    require(type(outcome["returncode"]) is int and outcome["returncode"] == 0
            and outcome["output_complete"] and not stderr, "original fixed stage failed")
    return document(stdout), record


def evidence_paths(task):
    # State stores and temp/capture scratch are reproducible working material,
    # not necessary raw evidence. They are not archived. No path outside this
    # new task is scanned, and no Cargo target, user environment or credential
    # file can enter through a recursive whole-home/archive fallback.
    excluded = {"state", "tmp", "worker-tmp"}
    result = []
    for root_name in ("captures", "binding", "macos", "android", "collection", "inputs", "methods"):
        root = task / root_name
        if not root.exists():
            continue
        for path in root.rglob("*"):
            relative = path.relative_to(root)
            if any(part in excluded for part in relative.parts):
                continue
            st = path.lstat()
            require(stat.S_ISREG(st.st_mode) or stat.S_ISDIR(st.st_mode), "nonordinary evidence member")
            if stat.S_ISREG(st.st_mode):
                result.append(path)
    for name in ("carrier-intent.json", "carrier-outcome.json", "batches.json",
                 "launch.original.json", "input-spec.original.json"):
        path = task / name
        if path.exists():
            result.append(path)
    return sorted(result)


def preserve_input_files(task, spec, directory):
    root = new_directory(task / "inputs")
    refs = {"source-map.json": spec["source"]["manifest"],
            "cold-outer.json": spec["cold"]["outer"],
            "cold-nested.json": spec["cold"]["nested"],
            "compiler.bin": spec["cold"]["compiler"],
            "selection.json": spec["selection"],
            "python-dependencies.json": spec["dependency_inventory"]}
    for i, item in enumerate(spec["cold"]["generations"]):
        refs["generation-" + str(i) + ".bin"] = item
    for role, data in spec["owners"].items():
        for name, item in data.items():
            refs["owners/" + role + "/" + name + (".bin" if name == "image" else ".json")] = item
    for i, target in enumerate(TARGETS):
        for name in ("stdout", "stderr", "commands"):
            refs["installation-" + str(i) + "/" + name + ".original"] = spec["installations"][target][name]
    originals = {}
    for name, ref in refs.items():
        raw, observed = exact_ref(ref)
        save_relative(root, name, raw)
        originals[name] = observed
    save_json(root / "original-input-locations.json", originals)
    materials = new_directory(task / "methods")
    for name in ("methods.json", "platform_producer_common.py", "bind_platform_producer.py",
                 "run_platform_producer.py", "collect_platform_subjects.py",
                 "platform_producer_entry.py", "retained_subjects.py"):
        raw, _ = read_file(directory / name, 1 << 20)
        save(materials / name, raw)


def archive_existing(task, deadline):
    started = time.monotonic_ns()
    check_deadline(deadline)
    records, total = {}, 0
    paths = evidence_paths(task)
    require(0 < len(paths) <= MAX_ARCHIVE_FILES, "bounded explicit original evidence inventory")
    for path in paths:
        check_deadline(deadline)
        raw, info = read_file(path)
        total += len(raw)
        require(total <= MAX_ARCHIVE_RAW, "private raw evidence exceeds frozen archive limit")
        records[path.relative_to(task).as_posix()] = info
    manifest = {"schema": "hepta.audit.platform-private-archive-members.v1",
                "metadata_only": True, "qualification_transfer": False,
                "files": records, "total_bytes": total}
    save_json(task / "archive-members.json", manifest)
    archive = task / "original-evidence.zip"
    with zipfile.ZipFile(archive, "x", compression=zipfile.ZIP_DEFLATED, compresslevel=1) as zipped:
        os.chmod(archive, 0o600)
        for name, expected in records.items():
            check_deadline(deadline)
            raw, actual = read_file(task / name)
            require(actual == expected, "raw evidence changed while archiving")
            zipped.writestr(name, raw)
        zipped.writestr("archive-members.json", wire(manifest))
    raw_zip, archive_info = read_file(archive, MAX_ARCHIVE_ZIP)
    with zipfile.ZipFile(archive, "r") as zipped:
        require(len(zipped.infolist()) == len(records) + 1
                and {item.filename for item in zipped.infolist()} ==
                    {*records, "archive-members.json"}, "exact archive member set")
        for item in zipped.infolist():
            check_deadline(deadline)
            body = zipped.read(item)  # Explicit full CRC and member decompression.
            expected = wire(manifest) if item.filename == "archive-members.json" else None
            if expected is not None:
                require(body == expected, "archive manifest bytes")
            else:
                require(len(body) == records[item.filename]["bytes"]
                        and sha256(body).hexdigest() == records[item.filename]["sha256"],
                        "archive member bytes differ")
    current, current_info = read_file(archive, MAX_ARCHIVE_ZIP)
    require(current == raw_zip and current_info == archive_info, "archive custody changed")
    # Complete machine-recoverable carrier in the original job log, in addition
    # to the bounded artifact. Each frame includes offset/length and SHA; never
    # truncate or replace an unavailable suffix with a success marker.
    print("HIA_PLATFORM_ARCHIVE_BEGIN " + json.dumps({
        "bytes": len(raw_zip), "sha256": sha256(raw_zip).hexdigest(),
        "encoding": "base64-49152-byte-independent-frames"}, sort_keys=True), flush=True)
    for offset in range(0, len(raw_zip), 49152):
        check_deadline(deadline)
        chunk = raw_zip[offset:offset + 49152]
        print("HIA_PLATFORM_ARCHIVE_CHUNK " + json.dumps({
            "offset": offset, "bytes": len(chunk), "sha256": sha256(chunk).hexdigest(),
            "base64": base64.b64encode(chunk).decode("ascii")}, sort_keys=True), flush=True)
    print("HIA_PLATFORM_ARCHIVE_END " + json.dumps({
        "bytes": len(raw_zip), "sha256": sha256(raw_zip).hexdigest()}, sort_keys=True), flush=True)
    check_deadline(deadline)
    return {"archive": {key: archive_info[key] for key in ("path", "bytes", "sha256")},
            "members": len(records) + 1, "original_raw_bytes": total,
            "complete_CRC_and_member_SHA_verified": True,
            "original_job_log_complete_frames_emitted": True,
            "elapsed_seconds": (time.monotonic_ns() - started) / 1e9}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--launch", required=True, type=Path)
    parser.add_argument("--launch-sha256", required=True)
    args = parser.parse_args()
    require(sys.dont_write_bytecode, "use the original -B entry")
    reject_ambient()
    started = time.monotonic_ns()
    deadline = started + ENTRY_SECONDS * 1_000_000_000
    directory = Path(__file__).resolve().parent
    raw, launch_ref = read_file(args.launch, 2 << 20)
    require(digest(args.launch_sha256) and launch_ref["sha256"] == args.launch_sha256,
            "explicit reviewed launch identity")
    launch = document(raw)
    require(type(launch) is dict and set(launch) == {
        "schema", "producer_commit", "producer_tree", "methods_sha256",
        "input_spec", "task_root", "enabled"} and launch["schema"] ==
            "hepta.audit.platform-producer-launch.v1" and launch["enabled"] is True
            and launch["producer_commit"] == COMMIT and launch["producer_tree"] == TREE,
            "pending or disabled producer launch")
    method_inputs(directory, launch["methods_sha256"])
    spec_raw, spec_ref = exact_ref(launch["input_spec"], limit=8 << 20)
    spec = document(spec_raw)
    from bind_platform_producer import pending
    require(not pending(spec), "no producer launch with unread actual pins")
    # All source and input checks precede any capture or native worker.
    before, source, inputs = snapshot(spec, directory, launch["methods_sha256"],
                                      min(deadline, started + 90_000_000_000))
    task = ordinary_absolute(launch["task_root"])
    require(not task.is_relative_to(Path(source["root"])) and not task.is_relative_to(directory),
            "task outside producer source/methods")
    task = new_directory(task)
    save(task / "launch.original.json", raw)
    save(task / "input-spec.original.json", spec_raw)
    captures = new_directory(task / "captures")
    save_json(task / "carrier-intent.json", {"launch": launch_ref, "source_tree": TREE,
        "entry_supervision_seconds": ENTRY_SECONDS, "targets": list(TARGETS),
        "each_original_target_seconds": 180, "each_original_cleanup_seconds": 3,
        "no_target_execution": True, "controller_source_is_not_product_source": True})
    result = {"schema": "hepta.audit.platform-producer-carrier.v1", "status": "FAIL",
              "producer_commit": COMMIT, "producer_tree": TREE,
              "target_execution": False, "original_target_qualifications": []}
    python = spec["python"]["argv_path"]
    base = [python, "-B"]
    try:
        preserve_input_files(task, spec, directory)
        prepared, prepared_capture = run_stage("bind",
            [*base, str(directory / "bind_platform_producer.py"),
             "--spec", str(task / "input-spec.original.json"), "--spec-sha256", spec_ref["sha256"],
             "--methods-sha256", launch["methods_sha256"], "--output", str(task / "binding")],
            source["root"], captures / "bind", 93, deadline)
        require(prepared["status"] == "PASS", "binder refused")
        binding_ref, prep_ref = prepared["binding"], prepared["summary"]
        shared = ["--binding", binding_ref["path"], "--binding-sha256", binding_ref["sha256"],
                  "--preparation-sha256", prep_ref["sha256"],
                  "--methods-sha256", launch["methods_sha256"]]
        batches = []
        previous = None
        for target, label in zip(TARGETS, LABELS, strict=True):
            argv = [*base, str(directory / "run_platform_producer.py"), *shared,
                    "--target", target]
            if previous is not None:
                argv += ["--prior", previous["path"], "--prior-sha256", previous["sha256"]]
            argv += ["--output", str(task / label)]
            actual, capture = run_stage(label, argv, source["root"], captures / label, 210, deadline)
            require(actual["status"] == "PASS" and actual["target"] == target, "original batch failed")
            previous = actual["summary"]
            batches.append({"target": target, "summary": previous, "parent_capture": capture})
            result["original_target_qualifications"].append({"target": target,
                "summary": previous, "parent_capture": capture})
        index = save_json(task / "batches.json", {
            "schema": "hepta.audit.platform-original-batches.v1", "batches": batches})
        collected, capture = run_stage("collect",
            [*base, str(directory / "collect_platform_subjects.py"), *shared,
             "--batches", index["path"], "--batches-sha256", index["sha256"],
             "--output", str(task / "collection")],
            source["root"], captures / "collect", 93, deadline)
        require(collected["status"] == "PASS", "original collection failed")
        result.update(status="PASS", preparation=prep_ref, preparation_capture=prepared_capture,
            collection=collected, collection_capture=capture, new_objects=22,
            consumer_device_qualification=False)
    except BaseException as exc:
        result["error"] = {"type": type(exc).__name__, "message": str(exc),
                           "traceback": traceback.format_exc()}
    result["elapsed_seconds_before_archive"] = (time.monotonic_ns() - started) / 1e9
    save_json(task / "carrier-outcome.json", result)
    try:
        archived = archive_existing(task, min(deadline, time.monotonic_ns() + 60_000_000_000))
        result["evidence_archive"] = archived
    except BaseException as exc:
        result["status"] = "FAIL"
        result["archive_error"] = {"type": type(exc).__name__, "message": str(exc),
                                  "traceback": traceback.format_exc()}
    result["within_carrier_supervision"] = time.monotonic_ns() < deadline
    if not result["within_carrier_supervision"]:
        result["status"] = "FAIL"
    final = save_json(task / "carrier-final.json", result)
    print("HIA_PLATFORM_CARRIER_FINAL " + json.dumps({
        "status": result["status"], "summary": final}, sort_keys=True), flush=True)
    check_deadline(deadline)
    return 0 if result["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
