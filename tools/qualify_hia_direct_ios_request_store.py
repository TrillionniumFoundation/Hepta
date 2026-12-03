#!/usr/bin/env python3
"""Execute real process-crash controls for the iOS request journal on macOS.

The control executable uses the exact REQUEST_STORE_SOURCE from the current
iOS builder. Its callback payload is deliberately synthetic: these controls
qualify storage recovery only, not iOS execution, LAN or hard resource limits.
"""
from __future__ import annotations

import argparse
import ast
import base64
import hashlib
import json
import os
from pathlib import Path
import select
import shutil
import subprocess
import sys
import time

CONTROL_MAIN = "\nint main(int argc, char **argv) {\n    @autoreleasepool {\n        HIARequestStore store = {.directory=-1, .lock=-1};\n        @try {\n            HIAStoreNeed(argc == 5, @\"control argv\");\n            NSString *path = [NSString stringWithUTF8String:argv[1]];\n            NSString *mode = [NSString stringWithUTF8String:argv[2]];\n            NSString *key = [NSString stringWithUTF8String:argv[3]];\n            NSData *identityRaw = [[NSString stringWithUTF8String:argv[4]] dataUsingEncoding:NSUTF8StringEncoding];\n            NSError *error = nil;\n            NSDictionary *identity = HIARequestIdentity([NSJSONSerialization JSONObjectWithData:identityRaw options:0 error:&error]);\n            HIAStoreNeed(error == nil, @\"control request identity\");\n            HIAStoreOpen(&store, path);\n            if ([mode isEqual:@\"lock\"]) {\n                puts(\"LOCKED\"); fflush(stdout);\n                unsigned char done;\n                HIAStoreNeed(read(STDIN_FILENO, &done, 1) == 1, @\"control lock release\");\n                return 0;\n            }\n            NSDictionary *transaction = HIARequestBegin(&store, key, identity);\n            if ([mode isEqual:@\"pending-crash\"]) {\n                HIAStoreNeed([transaction[@\"status\"] isEqual:@\"NEW\"], @\"fresh pending crash control\");\n                _exit(78);\n            }\n            NSData *payload = transaction[@\"payload\"];\n            NSString *status = transaction[@\"status\"];\n            if (payload == nil) {\n                int audit = openat(store.directory, \"synthetic-executions.txt\",\n                    O_CREAT | O_APPEND | O_WRONLY | O_CLOEXEC | O_NOFOLLOW, 0600);\n                HIAStoreNeed(audit >= 0 && write(audit, \"execution\\n\", 10) == 10 && fsync(audit) == 0 &&\n                             close(audit) == 0, @\"retained synthetic callback count\");\n                payload = HIAStoreJSON(@{@\"machine\":@\"arm64\", @\"readback_before_entry\":@YES,\n                    @\"readback_after_entry\":@YES, @\"file_identity_unchanged\":@YES, @\"protection\":@5,\n                    @\"byte\":identity[@\"byte\"], @\"size\":identity[@\"size\"], @\"digest\":[@\"\" stringByPaddingToLength:64 withString:@\"a\" startingAtIndex:0],\n                    @\"payload_bytes\":@1, @\"payload_hex\":@\"00\", @\"payload_before_hex\":@\"00\",\n                    @\"payload_after_hex\":@\"00\", @\"pid\":@1, @\"inode\":@1, @\"device\":@1, @\"file_bytes\":@1});\n                HIANativeReceipt(payload, identity);\n                NSData *receiptRaw = HIARequestRetainReceipt(&store, key, transaction, payload);\n                if ([mode isEqual:@\"receipt-crash\"]) _exit(77);\n                HIARequestCommit(&store, key, transaction, receiptRaw);\n                if ([mode isEqual:@\"commit-crash\"]) _exit(79);\n                status = @\"COMMITTED\";\n            }\n            HIANativeReceipt(payload, identity);\n            NSData *result = HIAStoreJSON(@{@\"status\":status, @\"payload_sha256\":HIAStoreSHA(payload),\n                                           @\"synthetic_storage_control\":@YES});\n            fwrite(result.bytes, 1, result.length, stdout); putchar('\\n'); fflush(stdout);\n            return 0;\n        } @catch (NSException *exception) {\n            fprintf(stderr, \"%s: %s\\n\", exception.name.UTF8String, exception.reason.UTF8String);\n            return 125;\n        } @finally { HIAStoreClose(&store); }\n    }\n}\n"


def canonical(value):
    return (json.dumps(value, sort_keys=True, separators=(",", ":")) + "\n").encode()


def object_bytes(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":")).encode()


def qualify(source: Path, output: Path):
    source, output = source.resolve(), output.resolve()
    if sys.platform != "darwin":
        raise ValueError("macOS Foundation runtime is required for real storage controls")
    output.mkdir(parents=True, exist_ok=False)
    report = {"schema": "hepta.hia.ios-request-journal-controls.v1", "status": "FAIL",
              "synthetic_callback": True, "ios_executed": False,
              "network_recovery_qualified": False, "hard_resource_limits_qualified": False,
              "commands": [], "controls": []}
    raw = (source / "tools/build_hia_direct_ios_app.py").read_bytes()
    original_pin = hashlib.sha256(raw).hexdigest()
    tree = ast.parse(raw)
    assignments = [row for row in tree.body if isinstance(row, ast.Assign) and
                   any(isinstance(x, ast.Name) and x.id == "REQUEST_STORE_SOURCE" for x in row.targets)]
    if len(assignments) != 1:
        raise ValueError("one literal production request-store source is required")
    store = ast.literal_eval(assignments[0].value)
    if not isinstance(store, str):
        raise ValueError("literal production request-store source required")
    control = output / "journal-control.m"
    control.write_text(store + "\n" + CONTROL_MAIN)
    executable = output / "journal-control"
    identity = {"id": "sha-3", "version": "8", "byte": 97, "size": 3,
                "core_sha256": "1" * 64, "prepared_manifest_sha256": "2" * 64}

    def command(label, argv, expected=0, stdin=None):
        start = time.monotonic_ns()
        result = subprocess.run(argv, input=stdin, capture_output=True, timeout=10)
        elapsed = time.monotonic_ns() - start
        (output / (label + ".stdout")).write_bytes(result.stdout)
        (output / (label + ".stderr")).write_bytes(result.stderr)
        row = {"label": label, "argv": argv, "returncode": result.returncode,
               "elapsed_ns": elapsed, "stdout_sha256": hashlib.sha256(result.stdout).hexdigest(),
               "stderr_sha256": hashlib.sha256(result.stderr).hexdigest()}
        report["commands"].append(row)
        if result.returncode != expected:
            raise AssertionError(f"{label}: return {result.returncode}, expected {expected}: " +
                                 result.stderr.decode(errors="replace")[:2000])
        return result

    def run(label, folder, mode="execute", key="v8-sha-3", ident=None, code=0, status=None):
        result = command(label, [str(executable), str(folder), mode, key,
                                json.dumps(identity if ident is None else ident, sort_keys=True)], code)
        if code == 0:
            value = json.loads(result.stdout)
            if status is not None and value["status"] != status:
                raise AssertionError(f"{label}: unexpected storage status")
            if value["synthetic_storage_control"] is not True:
                raise AssertionError("synthetic control scope was lost")
            return value
        if code == 125 and b"HIA_IOS_HOLD" not in result.stderr:
            raise AssertionError(f"{label}: refusal is not an explicit HOLD")
        return None

    def executions(folder):
        path = folder / "synthetic-executions.txt"
        return path.read_bytes().count(b"execution\n") if path.exists() else 0

    def snapshot(folder):
        return {p.name: {"bytes": p.stat().st_size, "sha256": hashlib.sha256(p.read_bytes()).hexdigest(),
                         "inode": p.stat().st_ino, "mtime_ns": p.stat().st_mtime_ns}
                for p in folder.iterdir() if p.is_file() and p.name != "owner.lock"}

    def copied(name):
        folder = output / name
        shutil.copytree(positive, folder)
        os.chmod(folder, 0o700)
        return folder

    def control_pass(name, **details):
        report["controls"].append({"name": name, "passed": True, **details})

    try:
        command("compile", ["/usr/bin/xcrun", "--sdk", "macosx", "clang", "-fobjc-arc",
                            "-D_DARWIN_C_SOURCE", "-O2", "-framework", "Foundation", str(control),
                            "-o", str(executable)])
        positive = output / "positive"
        first = run("new", positive, status="COMMITTED")
        original = snapshot(positive)
        again = run("fresh-process-replay", positive, status="REPLAYED")
        assert first["payload_sha256"] == again["payload_sha256"] and executions(positive) == 1
        assert snapshot(positive) == original
        control_pass("fresh-process-replay-keeps-original-bytes-and-one-execution")
        for field, value in (("id", "sha-4"), ("version", "9"), ("byte", 98), ("size", 4),
                             ("core_sha256", "3" * 64), ("prepared_manifest_sha256", "4" * 64)):
            changed = dict(identity, **{field: value})
            run("identity-conflict-" + field, positive, ident=changed, code=125)
            assert snapshot(positive) == original and executions(positive) == 1
            control_pass("identity-conflict-" + field)
        for field, value in (("byte", True), ("size", 3.0), ("byte", -1), ("size", 1025)):
            name = "invalid-request-" + field + "-" + str(value)
            run(name, positive, ident=dict(identity, **{field: value}), code=125)
            assert snapshot(positive) == original
            control_pass(name)
        for key in ("../escape", "a/b", "a.b", "", "a" * 81):
            name = "invalid-key-" + str(len(report["controls"]))
            run(name, positive, key=key, code=125)
            assert snapshot(positive) == original
            control_pass(name)

        pending = output / "pending-crash"
        run("exit-after-pending", pending, mode="pending-crash", code=78)
        pending_before = snapshot(pending)
        run("pending-remains-hold", pending, code=125)
        run("pending-second-process-still-hold", pending, code=125)
        assert executions(pending) == 0 and snapshot(pending) == pending_before
        control_pass("unknown-pending-never-reexecuted-or-rewritten")

        recovery = output / "receipt-crash"
        run("exit-after-receipt", recovery, mode="receipt-crash", code=77)
        retained = snapshot(recovery)
        assert not (recovery / "v8-sha-3.committed.json").exists() and executions(recovery) == 1
        run("recover-durable-receipt", recovery, status="RECOVERED")
        for name, pin in retained.items():
            assert snapshot(recovery)[name] == pin
        run("replay-recovered-receipt", recovery, status="REPLAYED")
        assert executions(recovery) == 1
        control_pass("exit-between-receipt-and-commit-recovers-original-without-execution")

        committed = output / "commit-crash"
        run("exit-after-commit-before-response", committed, mode="commit-crash", code=79)
        before = snapshot(committed)
        run("replay-response-lost", committed, status="REPLAYED")
        assert executions(committed) == 1 and snapshot(committed) == before
        control_pass("exit-after-commit-before-response-is-idempotent")

        for suffix in ("pending", "receipt", "committed"):
            folder = copied("truncated-" + suffix)
            path = folder / ("v8-sha-3." + suffix + ".json")
            path.write_bytes(path.read_bytes()[:-1])
            before = snapshot(folder)
            run("refuse-truncated-" + suffix, folder, code=125)
            assert snapshot(folder) == before and executions(folder) == 1
            control_pass("truncated-" + suffix)

        for field in ("payload_sha256", "pending_sha256", "identity_sha256", "payload_b64"):
            folder = copied("receipt-corruption-" + field)
            path = folder / "v8-sha-3.receipt.json"
            row = json.loads(path.read_bytes())
            row[field] = base64.b64encode(b"changed").decode() if field == "payload_b64" else "0" * 64
            path.write_bytes(object_bytes(row))
            before = snapshot(folder)
            run("refuse-receipt-corruption-" + field, folder, code=125)
            assert snapshot(folder) == before and executions(folder) == 1
            control_pass("receipt-corruption-" + field)

        for suffix in ("pending", "receipt"):
            folder = copied("missing-" + suffix)
            (folder / ("v8-sha-3." + suffix + ".json")).unlink()
            before = snapshot(folder)
            run("refuse-missing-" + suffix, folder, code=125)
            assert snapshot(folder) == before and executions(folder) == 1
            control_pass("missing-" + suffix)

        folder = copied("commit-corruption")
        path = folder / "v8-sha-3.committed.json"
        row = json.loads(path.read_bytes()); row["receipt_sha256"] = "0" * 64
        path.write_bytes(object_bytes(row))
        before = snapshot(folder)
        run("refuse-commit-corruption", folder, code=125)
        assert snapshot(folder) == before
        control_pass("commit-must-bind-original-receipt")

        folder = copied("symlink-record")
        path = folder / "v8-sha-3.pending.json"
        path.unlink(); path.symlink_to(positive / "v8-sha-3.pending.json")
        run("refuse-record-symlink", folder, code=125)
        assert snapshot(positive) == original
        control_pass("record-symlink-refused")
        folder = copied("hardlink-record")
        path = folder / "v8-sha-3.pending.json"
        os.link(path, folder / "second-name")
        run("refuse-record-hardlink", folder, code=125)
        assert executions(folder) == 1
        control_pass("record-hardlink-refused")
        alias = output / "symlink-directory"; alias.symlink_to(positive)
        run("refuse-directory-symlink", alias, code=125)
        assert snapshot(positive) == original
        control_pass("journal-directory-symlink-refused")

        locked = copied("competing-owner")
        holder = subprocess.Popen([str(executable), str(locked), "lock", "v8-sha-3",
                                   json.dumps(identity)], stdin=subprocess.PIPE,
                                  stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            ready, _, _ = select.select([holder.stdout], [], [], 3)
            assert ready and holder.stdout.readline() == b"LOCKED\n"
            before = snapshot(locked)
            run("refuse-competing-owner", locked, code=125)
            assert snapshot(locked) == before and executions(locked) == 1
            stdout, stderr = holder.communicate(b"x", timeout=3)
            assert holder.returncode == 0 and not stdout and not stderr
        finally:
            if holder.poll() is None:
                holder.kill(); holder.communicate(timeout=3)
        run("replay-after-lock-release", locked, status="REPLAYED")
        control_pass("competing-process-owner-refused-without-native-retry")
        assert hashlib.sha256((source / "tools/build_hia_direct_ios_app.py").read_bytes()).hexdigest() == original_pin
        report["status"] = "PASS_STORAGE_PROCESS_CRASH_COMPONENT"
    except Exception as error:
        report["error"] = type(error).__name__ + ": " + str(error)
    report["builder_sha256"] = original_pin
    report["production_store_sha256"] = hashlib.sha256(store.encode()).hexdigest()
    report["control_source_sha256"] = hashlib.sha256(control.read_bytes()).hexdigest()
    report["control_count"] = len(report["controls"])
    report["completed_commands"] = len(report["commands"])
    (output / "REPORT.json").write_bytes(canonical(report))
    return report


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args(argv)
    report = qualify(args.source, args.output)
    print(json.dumps({key: report[key] for key in ("status", "control_count", "completed_commands")}, sort_keys=True))
    return 0 if report["status"] == "PASS_STORAGE_PROCESS_CRASH_COMPONENT" else 1


if __name__ == "__main__":
    raise SystemExit(main())
