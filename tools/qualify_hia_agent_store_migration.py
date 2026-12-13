"""Offline SQLite-to-native Store qualification with retained Agent consumers.

This finite gate does not activate a deployment, recover an uncertain request,
retire a release, or qualify a whole Worker.
"""
from __future__ import annotations
import argparse
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import stat
import struct
import subprocess
import sys
import time
import traceback

TABLES = ("artifacts", "profiles", "contexts", "requests", "costs", "cursors",
          "slots", "versions", "leases", "execution_budgets")
MIGRATION_TIMEOUT_SECONDS = 15

def require(value, message):
    if not value:
        raise AssertionError(message)

def pin(path):
    raw = Path(path).read_bytes()
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}

def encoded(value):
    return (json.dumps(value, sort_keys=True, ensure_ascii=False, indent=2) + "\n").encode()

def save(path, value):
    raw = encoded(value)
    path.write_bytes(raw)
    return {"path": str(path), "bytes": len(raw), "sha256": sha256(raw).hexdigest()}

def snapshot(root):
    rows = {}
    for path in sorted(root.rglob("*")):
        require(not path.is_symlink(), "symbolic path in retained inventory")
        if path.is_file():
            rows[path.relative_to(root).as_posix()] = {
                **pin(path), "mode": stat.S_IMODE(path.stat().st_mode)}
    return rows

def compare_inventory(actual, expected, label):
    wanted = {name: {key: row[key] for key in ("bytes", "sha256", "mode")}
              for name, row in expected.items()}
    require(actual == wanted, label + " differs from the retained original")

def compare_rows(store, retained):
    """Read each retained row through the existing closed native API."""
    db = store.db
    lookups = {
        "artifacts": lambda row: db.artifact_by_id(row["id"]),
        "contexts": lambda row: db.context_lookup(row["id"]),
        "requests": lambda row: db.journal_lookup(row["key"]),
        "cursors": lambda row: db.cursor_lookup(row["id"]),
        "slots": lambda row: db.slot_lookup(row["name"]),
        "leases": lambda row: db.lease_lookup(row["id"]),
        "execution_budgets": lambda row: db.wall_budget_lookup(row["context_id"]),
    }
    counts = {}
    for table, lookup in lookups.items():
        for expected in retained[table]:
            actual = lookup(expected)
            require(actual is not None and dict(actual) == expected,
                    "retained " + table + " row differs")
        counts[table] = len(retained[table])
    for row in retained["profiles"]:
        require(dict(db.profile_lookup(row["id"], row["sha256"])) ==
                {"artifact": row["artifact"]}, "retained profile differs")
    counts["profiles"] = len(retained["profiles"])
    for row in retained["versions"]:
        require(dict(db.version_lookup(row["slot"], row["generation"])) ==
                {"artifact": row["artifact"]}, "retained version differs")
    counts["versions"] = len(retained["versions"])
    for slot in retained["slots"]:
        expected = sorted(row["generation"] for row in retained["versions"]
                          if row["slot"] == slot["name"])
        actual = sorted(row["generation"] for row in
                        db.slot_generations(slot["name"]).fetchall())
        require(actual == expected, "retained generations differ")
    costs = {}
    for context in [None, *(row["id"] for row in retained["contexts"])]:
        for row in db.context_costs(context):
            value = dict(row)
            require(costs.setdefault(value["sequence"], value) == value,
                    "cost lookup repeated a different row")
    require(sorted(costs.values(), key=lambda row: row["sequence"]) ==
            sorted(retained["costs"], key=lambda row: row["sequence"]),
            "retained costs differ")
    counts["costs"] = len(costs)
    require(set(counts) == set(TABLES), "table comparison incomplete")
    return counts

def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    for name in ("source-root", "copy-inventory", "native-installation", "output"):
        parser.add_argument("--" + name, type=Path, required=True)
    parser.add_argument("--release-name", required=True)
    args = parser.parse_args(argv)
    require(not [k for k in os.environ if k.startswith(
        ("HEPTA_HIA_", "HIA_SAFE_CORE_ARTIFACT_"))], "inherited native selectors")
    source = args.source_root.resolve(strict=True)
    installation = args.native_installation.resolve(strict=True)
    output = args.output.absolute()
    require(not output.exists(), "qualification output must be fresh")
    require(source not in output.parents and installation not in output.parents,
            "output must be outside immutable inputs")
    output.mkdir(mode=0o700)
    os.environ["PYTHONDONTWRITEBYTECODE"] = "1"
    sys.path.insert(0, str(source))
    inventory = json.loads(args.copy_inventory.read_bytes())
    expected_source = {n.removeprefix("source/"): v for n, v in inventory["files"].items()
                       if n.startswith("source/")}
    expected_install = {n.removeprefix("installed/"): v for n, v in inventory["files"].items()
                        if n.startswith("installed/")}
    report = {
        "schema": "hepta.hia.agent-store-migration-consumer.v1", "status": "HOLD",
        "scope": "OFFLINE_SQLITE_TO_HIA_NATIVE_STORE_WITH_LOCAL_AGENT_CONSUMERS",
        "source_commit": inventory["source_commit"], "qualifier": pin(Path(__file__)),
        "copy_inventory": pin(args.copy_inventory), "whole_worker_qualified": False,
        "production_activated": False, "old_release_retired": False,
        "uncertain_operations_replayed_or_recovered": False,
        "hosted_legacy_fixture_and_service_policy": True,
        "migration_and_persistent_store_are_actual_native_executables": True,
        "migration_timeout_seconds": MIGRATION_TIMEOUT_SECONDS,
        "native_invocation_timeout_ms": 10000, "checks": {}}
    started = time.monotonic_ns()
    legacy = migrated = reopened = None
    clients = []
    before_source = before_install = None
    try:
        before_source, before_install = snapshot(source), snapshot(installation)
        compare_inventory(before_source, expected_source, "original source")
        compare_inventory(before_install, expected_install, "native installation")
        save(output / "SOURCE-BEFORE.json", before_source)
        save(output / "INSTALLATION-BEFORE.json", before_install)
        from hepta.hia_agent_service import HIAAgentService
        from hepta.hia_agent_store import AgentRejected, AgentStore, digest
        from hepta.hia_agent_store_native import release_identity
        from tools.hia_agent_native_qualification import (
            ToolClient, Session, add_program, exhaustive_u8_workload)
        release = installation / "store" / args.release_name
        require(release.is_dir() and not release.is_symlink(), "ordinary release required")
        release_identity(release)
        images = ("hia-agent-store", "hia-artifact", "hia-agent-artifact-capture")
        selection = (release, *(pin(release / name)["sha256"] for name in images))
        migration = release / "hia-sqlite-migrate"
        report["native_images"] = {name: pin(release / name)
                                  for name in (*images, "hia-sqlite-migrate")}
        require(sqlite3.sqlite_version_info[:2] in ((3, 46), (3, 53)),
                "no admitted SQLite writer profile")
        profile = "34600" if sqlite3.sqlite_version_info[:2] == (3, 46) else "35302"
        report["sqlite_version"] = sqlite3.sqlite_version
        old_root, new_root = output / "legacy", output / "migrated"
        legacy = HIAAgentService(old_root)
        require(not legacy.store._native_backend and legacy.store.database.is_file(),
                "fixture did not select actual legacy SQLite")
        client = ToolClient(legacy.call); clients.append(client)
        session = Session(client, prefix="offline-native-migration")
        workload = exhaustive_u8_workload()
        session.freeze(workload)
        base = session.import_program(add_program())
        session.freeze(workload, baseline=base)
        candidate = session.import_program(add_program(optimized=True))
        base_check, check = session.verify(base), session.verify(candidate)
        baseline = session.emit(base, receipts=[base_check["verification_receipt"]])
        build = session.emit(candidate, receipts=[check["verification_receipt"]])
        encoding = session.encoding(candidate, build)
        receipts = [check["verification_receipt"], encoding["verification_receipt"]]
        evaluation = session.evaluate(baseline, build, receipts=receipts)
        adopted = client.result("hia_adopt", session.arguments(target_slot="migrated-slot",
            expected_current={"generation": "0", "epoch": "0"},
            candidate_artifact=build["native_artifact"],
            evaluation_receipt=evaluation["evaluation_receipt"], verification_receipts=receipts))
        held = legacy.acquire_slot("migrated-slot")
        require(held["generation"] == adopted["current"]["generation"], "wrong held generation")
        artifact_args = session.arguments(context=False,
            artifact_profile=session.profiles["artifact"],
            source={"kind": "utf8", "text": "persistent migration replay\n" * 2048})
        completed = client.call("hia_artifact", artifact_args)
        payload_ref = completed["result"]["artifact"]
        first_page = client.result("hia_read", {"catalog_sha256": session.catalog_sha256,
            "artifact": payload_ref, "max_bytes": 4096})
        require(first_page["next_cursor"] is not None, "fixture needs a real issued cursor")
        pending_args = session.arguments(context=False,
            artifact_profile=session.profiles["artifact"],
            source={"kind": "utf8", "text": "reserved original request; no completion"})
        pending_key = digest({"tool": "hia_artifact", "key": pending_args["request_key"]})
        pending_digest = digest({"tool": "hia_artifact", "arguments": pending_args})
        with legacy.store.transaction():
            legacy.store.journal_reserve(pending_key, pending_digest, "hia_artifact",
                                         str(time.time_ns()))
        budget_owner = "offline-migration-retained-original-owner"
        legacy.store.execution_budgets.claim(session.context["id"], budget_owner,
                                             10000, time.monotonic_ns())
        original_budget = legacy.store.execution_budgets.observe(session.context["id"])
        require(original_budget["owner"] == budget_owner and
                int(original_budget["used_native_ns"]) > 0,
                "fixture lacks original unfinished owner or real native consumption")
        highwater = 1000000
        legacy.store.db.execute(
            "INSERT INTO costs VALUES (?,NULL,'hia_artifact','deleted-migration-highwater','1','completed','{}')",
            (highwater,))
        legacy.store.db.execute("DELETE FROM costs WHERE sequence=?", (highwater,))
        retained = {table: [dict(row) for row in legacy.store.db.execute(
            "SELECT * FROM " + table).fetchall()] for table in TABLES}
        require(all(retained.values()), "all ten source tables must be nonempty")
        save(output / "RETAINED-LOGICAL-ROWS.json", retained)
        report["source_row_counts"] = {name: len(rows) for name, rows in retained.items()}
        report["unfinished_request"] = {"key": pending_key, "digest": pending_digest,
            "origin": "actual journal_reserve deliberately left without completion",
            "terminal_result_fabricated": False}
        report.update(unfinished_budget=original_budget, held_lease=held, evaluation=evaluation)
        legacy.store.db.execute("PRAGMA wal_checkpoint(TRUNCATE)")
        legacy.close(); legacy = None
        old_before = snapshot(old_root)
        save(output / "LEGACY-BEFORE.json", old_before)
        require(not any((old_root / ("state.sqlite3" + suffix)).exists()
                        for suffix in ("-wal", "-shm", "-journal")), "checkpoint sidecars remain")
        new_root.mkdir(mode=0o700)
        command = [str(migration), str(old_root), "state.sqlite3",
                   str(old_root / "artifacts"), str(new_root), "2", profile]
        with (output / "migration.audit.bin").open("xb") as audit:
            run = subprocess.run(command, input=b"", stdout=subprocess.PIPE, stderr=audit,
                                 env={"PATH": ""}, timeout=MIGRATION_TIMEOUT_SECONDS, check=False)
        (output / "migration.stdout.bin").write_bytes(run.stdout)
        report["migration"] = {"command": command, "returncode": run.returncode,
            "stdout": pin(output / "migration.stdout.bin"), "audit": pin(output / "migration.audit.bin")}
        require(run.returncode == 0 and len(run.stdout) == 32 and run.stdout[:8] == b"HIASDUR1",
                "native migration did not return a durable receipt")
        report["migration"]["durable_receipt_words"] = list(struct.unpack("<3Q", run.stdout[8:]))
        require(snapshot(old_root) == old_before, "migration changed original data")
        report["checks"]["original_sqlite_and_artifacts_unchanged"] = True
        store = AgentStore(new_root, native_store=selection)
        try:
            require(store._native_backend, "consumer did not select native Store")
            report["compared_migrated_rows"] = compare_rows(store, retained)
            for row in retained["artifacts"]:
                ref = {key: row[key] for key in ("id", "sha256", "uri")}
                raw, metadata = store.get(ref)
                require(sha256(raw).hexdigest() == row["sha256"] and
                        metadata == json.loads(row["metadata"]), "migrated artifact differs")
            require(store.execution_budgets.observe(session.context["id"]) == original_budget,
                    "migration changed unfinished budget")
        finally:
            store.close()
        report["checks"]["all_retained_rows_and_artifacts_read_by_native_store"] = True
        try:
            invalid = AgentStore(new_root)
        except AgentRejected:
            report["checks"]["implicit_sqlite_reopen_refused"] = True
        else:
            invalid.close(); raise AssertionError("native namespace reopened as SQLite")
        migrated = HIAAgentService(new_root, native_store=selection)
        client = ToolClient(migrated.call); clients.append(client); session.client = client
        require(client.call("hia_artifact", artifact_args) == completed, "exact replay differs")
        changed = deepcopy(artifact_args); changed["source"]["text"] = "replacement under original key"
        conflict = client.call("hia_artifact", changed, expected_status="rejected")
        require(conflict["error"]["code"] == "E_HIA_REQUEST_CONFLICT", "changed ownership accepted")
        unknown = client.call("hia_artifact", pending_args, expected_status="rejected")
        require(unknown["error"]["code"] == "E_HIA_REQUEST_UNKNOWN" and
                unknown["error"]["retry_action"] == "observe_original", "unfinished intent was replayed")
        require(dict(migrated.store.journal_lookup(pending_key)) ==
                next(row for row in retained["requests"] if row["key"] == pending_key),
                "observing pending request changed its record")
        try:
            migrated.store.execution_budgets.claim(session.context["id"], "replacement-owner",
                                                   10000, time.monotonic_ns())
        except AgentRejected as error:
            require(error.code == "E_HIA_BUDGET_BUSY", "wrong occupied-budget refusal")
        else:
            raise AssertionError("migration released an unfinished budget")
        require(migrated.store.execution_budgets.observe(session.context["id"]) == original_budget,
                "rejected claimant changed the original budget")
        report["checks"]["completed_pending_and_budget_owners_preserved"] = True
        next_page = client.result("hia_read", {"catalog_sha256": session.catalog_sha256,
            "artifact": payload_ref, "max_bytes": 4096, "cursor": first_page["next_cursor"]})
        require(next_page["artifact"] == payload_ref, "issued cursor lost artifact identity")
        report["checks"]["issued_cursor_continues_after_migration"] = True
        before_call = migrated.invoke_lease(held, "transform", [250])
        require(before_call["status"] == "returned" and before_call.get("values") == [1] and
                before_call["artifact"] == build["native_artifact"], "held lease did not execute")
        rollback_args = session.arguments(target_slot="migrated-slot",
            expected_current=adopted["current"], retained_generation=adopted["previous"]["generation"],
            reason="offline migration preserves in-flight logical leases")
        rollback = client.result("hia_rollback", rollback_args)
        old_after = migrated.invoke_lease(held, "transform", [250])
        future = migrated.acquire_slot("migrated-slot")
        future_call = migrated.invoke_lease(future, "transform", [250])
        require(old_after["status"] == future_call["status"] == "returned" and
                old_after.get("values") == future_call.get("values") == [1], "native calls differ")
        require(old_after["artifact"] == build["native_artifact"] and
                old_after["generation"] == held["generation"] and
                future_call["artifact"] == baseline["native_artifact"] and
                future_call["generation"] == rollback["current"]["generation"],
                "rollback changed old lease or failed to redirect future acquisition")
        migrated.release_slot(held); migrated.release_slot(future)
        try:
            migrated.invoke_lease(held, "transform", [250])
        except AgentRejected as error:
            require(error.code == "E_HIA_LEASE", "wrong released-lease refusal")
        else:
            raise AssertionError("released lease executed")
        report.update(lease_calls=[before_call, old_after, future_call], rollback=rollback)
        report["checks"]["held_and_future_leases_preserve_generation_across_rollback"] = True
        require(max(row["sequence"] for row in migrated.store.context_costs(None)) > highwater,
                "deleted cost sequence high-water mark reset")
        report["checks"]["deleted_cost_sequence_highwater_preserved"] = True
        migrated.close(); migrated = None
        reopened = HIAAgentService(new_root, native_store=selection)
        require(reopened.inspect_slot("migrated-slot")["current"] == rollback["current"],
                "publication did not survive restart")
        require(reopened.call("hia_rollback", rollback_args)["result"] == rollback,
                "rollback did not retain its exact result")
        for lease in (held, future):
            try:
                reopened.invoke_lease(lease, "transform", [0])
            except AgentRejected as error:
                require(error.code == "E_HIA_LEASE", "wrong restarted released-lease refusal")
            else:
                raise AssertionError("released lease revived after restart")
        require(reopened.store.execution_budgets.observe(session.context["id"]) == original_budget,
                "restart lost unfinished budget ownership")
        report["checks"]["restart_preserves_publication_release_and_unfinished_owner"] = True
        reopened.close(); reopened = None
        target_before_repeat = snapshot(new_root)
        with (output / "repeat.audit.bin").open("xb") as audit:
            repeat = subprocess.run(command, input=b"", stdout=subprocess.PIPE, stderr=audit,
                                    env={"PATH": ""}, timeout=MIGRATION_TIMEOUT_SECONDS, check=False)
        report["repeat"] = {"returncode": repeat.returncode,
            "stdout": {"bytes": len(repeat.stdout), "sha256": sha256(repeat.stdout).hexdigest()},
            "audit": pin(output / "repeat.audit.bin")}
        require(repeat.returncode == 65 and repeat.stdout == b"", "published target not refused")
        require(snapshot(new_root) == target_before_repeat, "refused repeat changed migrated data")
        require(snapshot(old_root) == old_before, "consumer changed original SQLite/artifacts")
        require(not (new_root / "state.sqlite3").exists(), "native consumer created SQLite")
        report["checks"]["published_target_refuses_remigration_without_effect"] = True
        report["status"] = "PASS"
    except BaseException:
        report["error"] = traceback.format_exc()
        raise
    finally:
        for service in (legacy, migrated, reopened):
            if service is not None:
                try:
                    service.close()
                except BaseException:
                    report.setdefault("cleanup_errors", []).append(traceback.format_exc())
        report["client_sessions"] = [client.records for client in clients]
        after_source, after_install = snapshot(source), snapshot(installation)
        report["source_unchanged"] = before_source == after_source
        report["installation_unchanged"] = before_install == after_install
        report["source_after"] = save(output / "SOURCE-AFTER.json", after_source)
        report["installation_after"] = save(output / "INSTALLATION-AFTER.json", after_install)
        if not report["source_unchanged"] or not report["installation_unchanged"] or report.get("cleanup_errors"):
            report["status"] = "HOLD"
        report["wall_elapsed_ns"] = time.monotonic_ns() - started
        result = save(output / "RESULT.json", report)
        print(json.dumps({"status": report["status"], "result": result,
                          "checks": report["checks"]}, sort_keys=True), flush=True)
    return 0 if report["status"] == "PASS" else 1

if __name__ == "__main__":
    raise SystemExit(main())
