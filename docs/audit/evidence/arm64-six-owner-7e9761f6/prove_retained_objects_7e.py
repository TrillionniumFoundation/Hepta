"""One public CLI proof per retained object; no emitter, linker or target call.

This audit driver is outside the frozen source. Each CLI retains its original
15-second deadline (including its internal cleanup/publication reserve). The
existing portable capture owner has a 15-second wall budget and its unchanged
3-second cleanup bound. Failed or unknown attempts are never retried here.
"""
from __future__ import annotations

import argparse
from datetime import datetime, timezone
from hashlib import sha256
import json
import os
from pathlib import Path, PurePosixPath
import platform
import stat
import subprocess
import sys
import time

SOURCE = "7e9761f656f1ebb271f60927faa6514afbc70fcd"
TREE = "79ab2458cdaed38d9da9e82bf6454c5ec4ad0eca"
SOURCE_MAP = "8a506f5d2108a843afa6788193c693533672c3ee07e9d951a66c76363ccd2b81"
MANIFEST = "910b2106bb72eaaa2fed52b891b527ae2648d01f1c264c1acf25514483cd44a7"
TARGETS = ("arm64-apple-macos13", "aarch64-linux-android")
NAMES = tuple(f"hia_portable_{kind}_{suffix}" for kind in ("u8", "u32", "u64")
              for suffix in ("added", "multiplied", "subtracted")) + (
                  "hia_portable_six_u64", "hia_portable_constant_u64")
OBLIGATIONS = (
    ("caller_precondition_is_satisfiable", "sat"),
    ("stack_accesses_within_owned_initialized_frame", "unsat"),
    ("integer_callee_state_and_sp_preserved", "unsat"),
    ("complete_straight_line_returns_to_restored_lr", "unsat"),
    ("full_x0_equals_zero_extended_core_result", "unsat"),
)


def require(condition, message):
    if not condition:
        raise RuntimeError(message)


def digest(raw):
    return sha256(raw).hexdigest()


def now():
    return datetime.now(timezone.utc).isoformat()


def regular(path):
    path = Path(path).absolute()
    require(path.resolve(strict=True) == path, f"symlink traversal: {path}")
    status = path.lstat()
    require(stat.S_ISREG(status.st_mode) and status.st_nlink == 1,
            f"not an independent regular file: {path}")
    return path.read_bytes()


def retained(root, ref):
    relative = PurePosixPath(ref["path"])
    require(not relative.is_absolute() and str(relative) == ref["path"]
            and all(part not in ("", ".", "..") for part in relative.parts),
            "invalid retained relative path")
    path = root.joinpath(*relative.parts)
    raw = regular(path)
    require(len(raw) == ref["bytes"] and digest(raw) == ref["sha256"],
            f"retained identity changed: {relative}")
    return path


def save(path, value):
    raw = (json.dumps(value, sort_keys=True, indent=2) + "\n").encode()
    with Path(path).open("xb") as stream:
        stream.write(raw)
    return {"bytes": len(raw), "sha256": digest(raw)}


def git(source, *args):
    return subprocess.run(["/usr/bin/git", "-C", str(source), *args],
                          check=True, capture_output=True, timeout=15).stdout


def source_identity(source, manifest):
    require(git(source, "rev-parse", "HEAD").decode().strip() == SOURCE,
            "source HEAD differs")
    require(git(source, "rev-parse", "HEAD^{tree}").decode().strip() == TREE,
            "source tree differs")
    require(git(source, "status", "--porcelain", "--untracked-files=all") == b"",
            "source checkout is not clean")
    tracked = git(source, "ls-files", "-z").decode().split("\0")[:-1]
    require(len(tracked) == 3250 and set(tracked) == set(manifest),
            "complete tracked source inventory differs")
    actual = {name: digest(regular(source / name)) for name in sorted(tracked)}
    require(actual == manifest, "complete tracked source bytes differ")
    raw = (json.dumps(actual, sort_keys=True, indent=2) + "\n").encode()
    require(digest(raw) == SOURCE_MAP, "source-map serialization differs")
    return actual


def bundle_identity(bundle):
    rows = {}
    for path in sorted(bundle.rglob("*")):
        require(not path.is_symlink(), "symlink in retained bundle")
        if path.is_dir():
            continue
        raw = regular(path)
        rows[path.relative_to(bundle).as_posix()] = {
            "bytes": len(raw), "sha256": digest(raw)}
    require(len(rows) == 210, "retained bundle inventory differs")
    require(rows["subjects-manifest.json"]["sha256"] == MANIFEST,
            "retained manifest differs")
    return rows


def check_receipt(output, stdout, returncode, subject):
    terminal = json.loads(stdout)
    raw = regular(output / "attempt.json")
    receipt = json.loads(raw)
    require(returncode == 0 and terminal.get("ok") is True,
            "public command did not return successful terminal")
    require(terminal.get("receipt_sha256") == digest(raw),
            "stdout does not bind the actual published attempt")
    require(terminal.get("status") == "smt_validated_not_executed"
            and terminal.get("elapsed_seconds", 16) < 15,
            "public command did not finish inside its original deadline")
    require(receipt.get("ok") is True and receipt.get("status") == terminal["status"]
            and receipt.get("timeout_ms") == 15000
            and receipt.get("target") == subject["target"],
            "owner receipt status/target/budget differs")
    process = receipt["process"]
    require(process.get("started") is True and process.get("returncode") == 0
            and process.get("leader_reaped") is True
            and process.get("cleanup_confirmed") is True
            and process.get("cleanup_budget_seconds") == 3.0,
            "inner child cleanup/terminal was not established")
    require(receipt["owner_before"] == receipt["owner_after"],
            "CLI owner files changed")
    require("platform_process_capture" in receipt["owner_before"]
            and receipt["owner_before"]["platform_process_capture"]["file"] == "darwin_capture.py",
            "Mac portable owner helper was not bound")
    for kind, key in (("source", "canonical_core"), ("object", "object")):
        expected = subject[key]
        observed = receipt["inputs"][kind]
        require(observed["sha256"] == expected["sha256"]
                and observed["bytes"] == expected["bytes"],
                f"CLI captured different {kind} bytes")
        require(digest(regular(output / observed["snapshot"])) == expected["sha256"],
                f"CLI retained different {kind} bytes")
    require(digest(regular(output / "worker.json")) == receipt["worker_report"]["sha256"],
            "worker receipt changed")
    validation = receipt["validation"]
    require(validation["ok"] is True and validation["status"] == terminal["status"]
            and validation["schema"] == "hepta.hia.arm64-scalar-object-validation.v1"
            and validation["profile"] == "hepta.hia.arm64-scalar-supplied-object-semantics.v1"
            and validation["input_sha256"] == subject["canonical_core"]["sha256"]
            and validation["object_sha256"] == subject["object"]["sha256"]
            and validation["target"] == subject["target"], "validation identity differs")
    require(validation["checker_before"] == validation["checker_after"]
            and validation["solver_before"] == validation["solver_after"],
            "checker or solver identity changed")
    require(validation["solver_before"]["name"] == "Z3"
            and validation["solver_before"]["version"] == "4.15.4",
            "pinned solver identity differs")
    require(validation["machine"]["full_text_consumed"] is True
            and validation["machine"]["entry_argument_high_bits_arbitrary"] is True,
            "machine scope differs")
    obligations = validation["obligations"]
    require([(row["name"], row["expected"]) for row in obligations] == list(OBLIGATIONS)
            and all(row["result"] == row["expected"] for row in obligations),
            "all five original obligations were not established")
    for row in obligations:
        raw_query = regular(output / "queries" / row["query_file"])
        require(len(raw_query) == row["bytes"] and digest(raw_query) == row["smt2_sha256"]
                and raw_query == row["smt2"].encode(), "retained query bytes differ")
    for key in ("compiler_invoked", "linker_invoked", "native_execution_observed", "adopted",
                "final_image_checked", "loaded_image_checked"):
        require(receipt[key] is False, f"unexpected scope: {key}")
    return {"receipt_sha256": digest(raw), "obligations": len(obligations),
            "satisfiable": 1, "unsatisfiable": 4,
            "elapsed_seconds": terminal["elapsed_seconds"],
            "assumptions": validation["assumptions"], "scope": validation["scope"]}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-root", type=Path, required=True)
    parser.add_argument("--bundle-root", type=Path, required=True)
    parser.add_argument("--source-manifest", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    source, bundle, output = (p.absolute() for p in
                              (args.source_root, args.bundle_root, args.output))
    require(sys.platform == "darwin", "this attempt is scoped to the prepared Mac host")
    require(output.parent.resolve(strict=True) == output.parent, "output parent traverses symlink")
    output.mkdir(exist_ok=False, mode=0o700)
    report = {"schema": "hepta.audit.retained-arm64-supplied-object-proofs.v1",
              "status": "RUNNING", "source": SOURCE, "tree": TREE,
              "source_manifest_sha256": SOURCE_MAP, "retained_manifest_sha256": MANIFEST,
              "started_utc": now(), "python": sys.version, "python_executable": sys.executable,
              "platform": sys.platform, "machine": platform.machine(),
              "public_cli_timeout_ms": 15000, "outer_capture_seconds": 15,
              "outer_capture_cleanup_seconds": 3, "retries": 0,
              "objects_re_emitted": False, "target_native_calls": 0,
              "whole_isa_proved": False, "whole_abi_proved": False,
              "linked_or_loaded_image_proved": False, "execution_authorized": False,
              "rows": []}
    started = time.monotonic()
    try:
        require(not [name for name in os.environ
                     if name.startswith("HEPTA_HIA_") and name.endswith("_MANIFEST")],
                "inherited native producer selector is present")
        manifest_raw = regular(args.source_manifest)
        require(digest(manifest_raw) == SOURCE_MAP, "source manifest identity differs")
        manifest = json.loads(manifest_raw)
        before_source = source_identity(source, manifest)
        before_bundle = bundle_identity(bundle)
        save(output / "source-before.json", before_source)
        save(output / "bundle-before.json", before_bundle)
        subjects = json.loads(regular(bundle / "subjects-manifest.json"))["subjects"]
        require([(row["target"], row["name"]) for row in subjects]
                == [(target, name) for target in TARGETS for name in NAMES],
                "22 retained subject order/identity differs")
        sys.path.insert(0, str(source))
        from hepta import clang_capture
        require(Path(clang_capture.__file__).resolve() == source / "hepta/clang_capture.py",
                "portable owner imported from another source")
        report["driver"] = {"bytes": len(regular(Path(__file__))),
                            "sha256": digest(regular(Path(__file__)))}
        for index, subject in enumerate(subjects):
            directory = output / f"{index:02d}-{subject['name']}"
            directory.mkdir(mode=0o700)
            attempt = directory / "proof"
            core_path = retained(bundle, subject["canonical_core"])
            object_path = retained(bundle, subject["object"])
            argv = [sys.executable, "-B", str(source / "tools/check_hia_arm64_scalar_object.py"),
                    "--source", str(core_path), "--source-sha256", subject["canonical_core"]["sha256"],
                    "--object", str(object_path), "--object-sha256", subject["object"]["sha256"],
                    "--target", subject["target"], "--output", str(attempt), "--timeout-ms", "15000"]
            row = {"index": index, "name": subject["name"], "target": subject["target"],
                   "source_sha256": subject["canonical_core"]["sha256"],
                   "object_sha256": subject["object"]["sha256"], "argv": argv, "status": "UNKNOWN"}
            save(directory / "request.json", row)
            row_started = time.monotonic()
            try:
                completed = clang_capture.run_bounded(argv, cwd=source, timeout=15,
                                                      stdout_limit=65536, stderr_limit=131072)
                stdout = completed.raw_stdout if completed.raw_stdout is not None else completed.stdout.encode()
                stderr = completed.raw_stderr if completed.raw_stderr is not None else completed.stderr.encode()
                (directory / "stdout.log").write_bytes(stdout)
                (directory / "stderr.log").write_bytes(stderr)
                row.update(returncode=completed.returncode, outer_cleanup_confirmed=True,
                           stdout={"bytes": len(stdout), "sha256": digest(stdout)},
                           stderr={"bytes": len(stderr), "sha256": digest(stderr)})
                try:
                    row.update(check_receipt(attempt, stdout, completed.returncode, subject), status="PASS")
                except Exception as error:
                    row.update(status="FAIL", error={"type": type(error).__name__, "message": str(error)})
            except Exception as error:
                row.update(status="UNKNOWN", error={"type": type(error).__name__, "message": str(error)})
                failure = getattr(error, "capture", None)
                if failure is not None:
                    (directory / "stdout.log").write_bytes(failure.stdout)
                    (directory / "stderr.log").write_bytes(failure.stderr)
                    row.update(returncode=failure.returncode,
                               capture_error=getattr(error, "capture_error", None))
                row["elapsed_seconds_outer"] = time.monotonic() - row_started
                save(directory / "terminal.json", row)
                report["rows"].append(row)
                raise RuntimeError("outer lifecycle failed; no further proof is launched") from error
            row["elapsed_seconds_outer"] = time.monotonic() - row_started
            save(directory / "terminal.json", row)
            report["rows"].append(row)
        after_source = source_identity(source, manifest)
        after_bundle = bundle_identity(bundle)
        save(output / "source-after.json", after_source)
        save(output / "bundle-after.json", after_bundle)
        require(before_source == after_source and before_bundle == after_bundle,
                "source or retained inputs changed")
        report.update(source_before_after_identical=True, bundle_before_after_identical=True)
        report["status"] = "PASS" if len(report["rows"]) == 22 and all(
            row["status"] == "PASS" for row in report["rows"]) else "FAIL"
    except Exception as error:
        report.update(status="FAIL", error={"type": type(error).__name__, "message": str(error)})
    report.update(completed_utc=now(), elapsed_seconds=time.monotonic() - started)
    report["objects_passed"] = sum(row["status"] == "PASS" for row in report["rows"])
    report["obligations_established"] = sum(row.get("obligations", 0) for row in report["rows"]
                                           if row["status"] == "PASS")
    summary = save(output / "SUMMARY.json", report)
    print(json.dumps({"status": report["status"], "objects_passed": report["objects_passed"],
                      "obligations_established": report["obligations_established"],
                      "summary": summary}, sort_keys=True), flush=True)
    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    raise SystemExit(main())
