#!/usr/bin/env python3
# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Inert controls and optional read-only mutation checks for retained private runs."""
import argparse
from contextlib import redirect_stdout
from io import StringIO
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check_operator as op
from check_operator import c

RETAINED = None
REPORT = op.REPORT
WORKER = PUBLICATION = NATIVE = V9 = FROZEN = False
BINARY = c.BINARY_SHA


class Controls(unittest.TestCase):
    def test_original_selection_is_separate(self):
        self.assertEqual(c.SOURCES["hepta"]["commit"], "93bea8ccc50e7114404e6299920811e754cd39bd")
        self.assertEqual(c.SOURCES["runtime"]["commit"], "307a80fbe5daf7090cdd1d656255973f863c90c6")
        self.assertNotEqual(op.PINS["worker_sha256"], c.PINS["worker_sha256"])
        self.assertNotEqual(op.INPUTS, c.INPUTS_SHA)
        self.assertEqual(op.PINS["catalog_sha256"], c.CATALOG)
        self.assertEqual(len(c.CHECKS), 7)
        self.assertEqual(len(op.CHECKS), 12)
        self.assertEqual(len(set(op.CHECKS)), 12)
        self.assertNotEqual(op.WORKER_PINS["worker_sha256"], op.PINS["worker_sha256"])
        self.assertEqual(op.WORKER_PINS["catalog_sha256"], op.PINS["catalog_sha256"])
        self.assertNotEqual(op.WORKER_INPUTS, op.INPUTS)
        self.assertEqual(len(set(op.WORKER_CHECKS)), 12)
        self.assertIs(op.WORKER_SCOPE["worker_package_verification"], True)
        self.assertIs(op.WORKER_SCOPE["ordinary_hia_verify_used_for_package"], False)
        self.assertIs(op.SCOPE["worker_package_verification"], False)
        self.assertNotEqual(op.WORKER_PINS, op.PUBLICATION_PINS)
        self.assertNotEqual(op.WORKER_INPUTS, op.PUBLICATION_INPUTS)
        self.assertEqual(len(set(op.PUBLICATION_CHECKS)), 14)

    def test_baseline_has_separate_sources_checks_and_no_implicit_fallback(self):
        import check_baseline as b
        import check_scalar_v9 as s
        self.assertEqual(len(set(op.PUBLICATION_CHECKS+b.CHECKS)),23)
        self.assertNotEqual(b.INPUTS,s.INPUTS)
        self.assertNotEqual(b.PINS,s.PINS)
        self.assertNotEqual(b.PROFILE,s.PROFILE)
        self.assertEqual(b.PINS["catalog_sha256"], c.CATALOG)
        self.assertEqual(b.QUERIES[:2],b.n.V3_QUERIES[:2])
        self.assertTrue(set(b.QUERIES[2:]).isdisjoint(b.n.V3_QUERIES))
        for other in ("worker_review","publication","native","scalar_v9"):
            with self.assertRaises(c.Invalid):
                op.summarize(Path("/inert"),frozen=True,**{other:True})
        for length in (14,22,32,51,53):
            with self.assertRaises(c.Invalid):
                b.verify(None,dict(calls=[{}]*length))

    def test_failure_does_not_expose_evidence(self):
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "private-canary"
            directory.mkdir()
            data = b'{"private-canary":"secret-canary"}'
            (directory/"report.json").write_bytes(data)
            for pin in (c.sha(data), REPORT):
                output = StringIO()
                with redirect_stdout(output):
                    self.assertEqual(op.main([str(directory), "--report-sha256", pin]), 1)
                self.assertNotIn("canary", output.getvalue())
                self.assertEqual(c.decode(output.getvalue())["status"], "HOLD")

    def test_distinct_durable_negative_terminal(self):
        both = lambda x: dict(stdout=x, stderr=x)
        record = dict(job_id="job", launch_nonce="b"*32, state="failed", exit_code=2,
                      terminal_publication_protocol=1, terminal_publication_confirmed=True,
                      output_complete=True, output_durable=True, automatic_retry=False, cancelled=False, timed_out=False,
                      log_bytes=dict(stdout=dict(seen=11, stored=11), stderr=dict(seen=0, stored=0)),
                      log_synced=both(True), log_truncated=both(False), log_errors=both(None), audit_recorded=True)
        c.terminal(record, "job", "b"*32, 11, exit_code=2)
        with self.assertRaises(c.Invalid):
            c.terminal(record, "job", "b"*32, 11)
        for key, value in (("exit_code", 0), ("exit_code", 1), ("state", "succeeded"), ("audit_recorded", 1),
                           ("timed_out", True), ("output_complete", False), ("automatic_retry", True)):
            with self.assertRaises(c.Invalid):
                c.terminal(dict(record, **{key:value}), "job", "b"*32, 11, exit_code=2)


def native_mutations(raw, evidence, refuse):
    """Exercise the new MCP calls and private native records using in-memory changes only."""
    data = c.decode(raw)
    for path, changed in (
        (("calls",14,"arguments","candidate","sha256"), "0"*64),
        (("calls",14,"response","result","native_execution_observed"), True),
        (("calls",15,"response","result","checks",1,"status"), "proved"),
        (("calls",17,"response","result","next_cursor"), "stale"),
        (("calls",18,"response","result","content"), "AA=="),
        (("calls",19,"response","result","encoding"), "utf8"),
        (("ordinary_native","ordinary_lowering_refinement"), "proved"),
        (("ordinary_native","independent_client_results",0,"result"), "unknown"),
        (("native_refinement","operator_local_only"), False),
        (("native_refinement","proof","checked_release_available"), True),
        (("native_refinement","proof","refinement_receipt_sha256"), "0"*64),
        (("native_refinement","proof","build_receipt_sha256"), "0"*64),
        (("native_refinement","proof","machine_query_sha256"), []),
        (("native_refinement","proof","execution_authority"), 0),
        (("native_refinement","proof","outstanding"), []),
        (("native_refinement","proof","selection","worker_evidence_sha256"), "0"*64),
        (("native_refinement","cli_report_sha256","issued"), "0"*64),
    ):
        report = c.decode(raw)
        target = report
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = changed
        changed_bytes = c.wire(report)
        refuse("report.json", changed_bytes, c.sha(changed_bytes))
    for file in data["ordinary_native"]["sha256"]:
        path = "ordinary-native/"+file
        refuse(path, evidence.read(path)+b"\n")
    for i,row in enumerate(data["ordinary_native"]["independent_client_results"]):
        path = "ordinary-native/queries/%02d-%s.smt2" % (i,row["name"])
        refuse(path, evidence.read(path)+b"\n")
    for label in ("issued","rechecked","wrong-build","wrong-refinement"):
        path = "native-refinement/"+label+".json"
        refuse(path, evidence.read(path)+b"\n")
    proof = data["native_refinement"]["proof"]
    for pin in (proof["core_receipt_sha256"],proof["build_receipt_sha256"],
                proof["refinement_receipt_sha256"],*proof["machine_query_sha256"],
                *proof["subject_sha256"].values()):
        path = "native-refinement/build-state/artifacts/"+pin
        refuse(path, evidence.read(path)+b"\n")
    # Change a private request digest within a disposable copy. The original store remains untouched.
    path = "native-refinement/build-state/state.sqlite3"
    db = evidence.read(path)
    import sqlite3
    from contextlib import closing
    with tempfile.TemporaryDirectory() as tmp:
        copy = Path(tmp)/"private.sqlite3"
        copy.write_bytes(db)
        with closing(sqlite3.connect(copy.as_uri()+"?mode=ro&immutable=1",uri=True)) as connection:
            value, = connection.execute("SELECT digest FROM requests WHERE tool='hia_emit'").fetchone()
    needle = value.encode()
    if db.count(needle) < 1:
        raise AssertionError("missing private request digest")
    refuse(path, db.replace(needle, b"0"*64))
    # Change one journal property at a time in a private copy, never the retained database.
    for statement in (
        "UPDATE costs SET wall_ns='-1' WHERE sequence=1",
        "UPDATE costs SET request_id='changed' WHERE sequence=10",
        "UPDATE costs SET context_id=NULL WHERE sequence=11",
        "DELETE FROM costs WHERE sequence=11",
        "UPDATE execution_budgets SET owner='owner'",
        "UPDATE execution_budgets SET used_native_ns='1'",
        "INSERT INTO slots VALUES('slot','context','0','0','changed')",
        "INSERT INTO leases VALUES('lease','slot','0','changed',1)",
        "INSERT INTO versions VALUES('slot','0','changed')",
        "INSERT INTO cursors VALUES('cursor','artifact','changed',0)",
    ):
        with tempfile.TemporaryDirectory() as tmp:
            copy = Path(tmp)/"private.sqlite3"
            copy.write_bytes(db)
            with closing(sqlite3.connect(copy)) as connection:
                connection.execute("PRAGMA trusted_schema=OFF")
                connection.execute("PRAGMA journal_mode=DELETE")
                connection.execute(statement)
                connection.commit()
            refuse(path, copy.read_bytes())


def scalar_mutations(raw, evidence, refuse):
    """The report digest is recomputed after edits. All retained files stay read-only."""
    for path, changed in (
        (("calls",22,"arguments","artifact","sha256"), "0"*64),
        (("calls",23,"arguments","validation_profile","id"), "hia-validation-v1"),
        (("calls",23,"arguments","subject","build_receipt","sha256"), "0"*64),
        (("calls",23,"arguments","claims"), ["encoding_check"]),
        (("calls",23,"response","result","checks",0,"status"), "unsupported"),
        (("calls",24,"response","result","next_cursor"), "more"),
        (("calls",25,"response","result","content"), "{}"),
        (("calls",26,"response","result","encoding"), "base64"),
        (("calls",31,"arguments","artifact","sha256"), "0"*64),
        (("scalar_v9","status"), "unknown"),
        (("scalar_v9","matching_independent_client_queries"), 4),
        (("scalar_v9","default_lowering_refinement"), "proved"),
        (("scalar_v9","original_build_receipt_sha256"), "0"*64),
        (("scalar_v9","execution_authority"), 0),
        (("scalar_v9","release_qualified"), True),
        (("scalar_v9","subject","object_sha256"), "0"*64),
    ):
        report = c.decode(raw)
        target = report
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = changed
        data = c.wire(report)
        refuse("report.json",data,c.sha(data))
    for name in c.decode(raw)["scalar_v9"]["sha256"]:
        path = "worker-scalar-v9/"+name
        refuse(path, evidence.read(path)+b"\n")


def baseline_mutations(raw,evidence,refuse):
    """Repin changed reports. All mutations are in memory. No new Worker operations."""
    for path,value in (
        (("calls",32,"arguments","source","text"),"{}"),
        (("calls",34,"response","result","execution_authority_granted"),True),
        (("calls",37,"arguments","budget","max_candidates"),3),
        (("calls",37,"arguments","baseline_program"),None),
        (("calls",37,"response","result","context_is_execution_authority"),0),
        (("calls",38,"arguments","change","format"),"hia-asm.v2"),
        (("calls",39,"response","result","candidate","sha256"),c.HASHES["base"]),
        (("calls",40,"arguments","claims"),["core_admission"]),
        (("calls",40,"response","result","checks",1,"status"),"unknown"),
        (("calls",41,"response","result","verification_receipt","sha256"),"0"*64),
        (("calls",42,"response","result","native_execution_observed"),True),
        (("calls",43,"arguments","validation_profile","id"),"hia-validation-v1"),
        (("calls",43,"arguments","subject","native_artifact","sha256"),c.HASHES["image"]),
        (("calls",44,"response","result","next_cursor"),"more"),
        (("calls",46,"response","result","encoding"),"utf8"),
        (("calls",51,"arguments","artifact","sha256"),"0"*64),
        (("frozen_baseline","evaluation_performed"),0),
        (("frozen_baseline","proof","evaluation_baseline_bound"),1),
        (("frozen_baseline","proof","release_qualified"),True),
        (("frozen_baseline","proof","outstanding"),[]),
        (("frozen_baseline","proof","frozen_baseline","ordinary_journal_sha256"),"0"*64),
        (("frozen_baseline","proof","frozen_baseline","specialist_build_receipt_sha256"),"0"*64),
        (("frozen_baseline","proof","frozen_baseline","specialist_candidate_core_sha256"),c.HASHES["base"]),
        (("frozen_baseline","proof","frozen_baseline","matched_public_abi"),1),
        (("frozen_baseline","proof","frozen_baseline","matched_frozen_inputs"),False),
        (("frozen_baseline","cli_report_sha256","bound"),"0"*64),
    ):
        report = c.decode(raw)
        target = report
        for key in path[:-1]:
            target = target[key]
        target[path[-1]] = value
        data = c.wire(report)
        refuse("report.json",data,c.sha(data))
    baseline = c.decode(raw)["frozen_baseline"]
    files = list(baseline["sha256"]) + [k+".json" for k in baseline["cli_report_sha256"]]
    files.extend("queries/"+k for k in baseline["sha256"] if k.endswith(".smt2"))
    for name in files:
        path = "frozen-baseline/"+name
        refuse(path,evidence.read(path)+b"\n")


class Retained(unittest.TestCase):
    def test_full_private_original_and_mutations(self):
        if RETAINED is None:
            self.skipTest("supply --retained for the full private receipt")
        result = op.summarize(RETAINED, REPORT, BINARY, worker_review=WORKER and not PUBLICATION, publication=PUBLICATION and not NATIVE, native=NATIVE and not V9, scalar_v9=V9 and not FROZEN, frozen=FROZEN)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["transport"]["original_jobs"], 52 if FROZEN else 32 if V9 else 22 if NATIVE else 14)
        self.assertEqual(result["operator"]["transport"]["original_jobs"], 8 if WORKER else 6)
        self.assertEqual(result["operator"]["transport"]["complete_inventories"], 18 if WORKER else 16)
        self.assertIs(result["operator"]["scope"]["worker_package_verification"], WORKER)
        section = "worker_package" if WORKER else "operator_package"
        encoded = c.wire(result)
        self.assertLess(len(encoded), 9000)
        with c.Evidence(RETAINED) as evidence:
            raw = evidence.read("report.json", (32 if FROZEN else 24) << 20)
            phase = c.decode(raw)[section]
            worker = phase["original_owners"][2]
            first, second = phase["reviewers"]
            for row in phase["reviewers"]:
                for value in (row["owner"]["id"], row["owner"]["idempotency_key"], row["owner"]["cwd"],
                              row["owner"]["ssh_target"], row["owner"]["executable"], row["status"]["launch_nonce"]):
                    self.assertFalse(value.encode() in encoded)

            def refuse(name, data, pin=REPORT):
                read = c.Evidence.read

                def change(self, key, limit=1<<20):
                    original = read(self, key, limit)
                    return data if key == name else original

                with patch.object(c.Evidence, "read", change):
                    with self.assertRaises((ValueError, KeyError, IndexError, StopIteration)):
                        op.summarize(RETAINED, pin, BINARY, worker_review=WORKER and not PUBLICATION, publication=PUBLICATION and not NATIVE, native=NATIVE and not V9, scalar_v9=V9 and not FROZEN, frozen=FROZEN)

            # All mutations live in memory. Repin modified reports to reach deep checks.
            for path, value in (
                (("worker_package_verification",), not WORKER),
                (("expected_review","release_qualified"), True),
                (("calls",2,"arguments","request_key"), "unexpected"),
                (("calls",2,"response","result","execution_authority_granted"), True),
                (("calls",3,"response","result","next_cursor"), "next"),
                (("original_owners",2,"owner"), "replacement"),
                (("reviewers",0,"status","exit_code"), False),
                (("replayed_reviewers",1,"owner","request_digest"), "0"*64),
                (("replayed_reviewers",1,"outcome","ok"), True),
                (("transport_sessions",1,"protocol",-1,"request","id"), 0),
                (("transport_sessions",0,"stderr"), "changed"),
            ):
                report = c.decode(raw)
                target = report[section]
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = value
                data = c.wire(report)
                refuse("report.json", data, c.sha(data))
            for path in ("local/supplied.json", "operator/issued.json", "operator/changed-proof.json",
                         "operator/runtime-config.json", "operator/" + worker["directory"] + "/stdin.bin",
                         "operator/issued-original/" + first["owner"]["id"] + ".stdout",
                         "operator/changed-proof-replay/" + second["owner"]["id"] + ".stdout",
                         "operator/changed-proof-original/" + second["owner"]["id"] + ".stderr"):
                refuse(path, evidence.read(path) + b"\n")
            for path, key, value in (
                ("operator/private-local-ssh-cleanup.json", "errors", ["changed"]),
                ("operator/private-local-ssh-identity.json", "rootless_daemon", False),
                ("operator/issued-original/request.json", "args", []),
                ("operator/issued-replay/owner-record.json", "request_digest", "0"*64),
                ("operator/changed-proof-original/request.json", "allow_detached_fallback", True),
                ("operator/changed-proof-replay/request.json", "stdin_path", "unexpected"),
                ("local/package-receipt.json", "execution_authority", True),
            ):
                record = evidence.json(path)
                record[key] = value
                refuse(path, c.wire(record))
            if WORKER:
                for label in ("issued-original", "issued-replay", "changed-proof-original", "changed-proof-replay"):
                    path = "operator/" + label + "/stdin.bin"
                    refuse(path, evidence.read(path) + b"\n")
                for path, value in (
                    (("calls", 4, "arguments", "request_key"), "pair8-worker-package/1/call"),
                    (("calls", 5, "response", "result", "content"), "{}"),
                    (("ordinary_hia_verify_used_for_package",), True),
                    (("publication_or_execution_authority",), True),
                ):
                    report = c.decode(raw)
                    target = report[section]
                    for key in path[:-1]:
                        target = target[key]
                    target[path[-1]] = value
                    changed = c.wire(report)
                    refuse("report.json", changed, c.sha(changed))
            if PUBLICATION:
                for name in ("checked.json", "altered.stdout", "wrong-core.json", "changed-review.json",
                             "published.json", "rechecked.json"):
                    path = "static-publication/" + name
                    refuse(path, evidence.read(path) + b"\n")
                for path, changed in (
                    (("release_qualified",), True), (("local_only",), 1),
                    (("worker_release_evidence", "outstanding"), []),
                    (("worker_release_evidence", "execution_authority"), True),
                    (("worker_release_evidence", "checked_release_available"), True),
                    (("worker_release_evidence", "core_verification", "receipt_sha256"), "0"*64),
                    (("worker_release_evidence", "review_sha256"), "0"*64),
                    (("cli_report_sha256", "published"), "0"*64),
                ):
                    report = c.decode(raw)
                    target = report["static_publication"]
                    for key in path[:-1]:
                        target = target[key]
                    target[path[-1]] = changed
                    data = c.wire(report)
                    refuse("report.json", data, c.sha(data))
            if NATIVE:
                native_mutations(raw,evidence,refuse)
            if V9:
                scalar_mutations(raw,evidence,refuse)
            if FROZEN:
                baseline_mutations(raw,evidence,refuse)
            journal = evidence.read("operator/calls.jsonl", 12 << 20)
            refuse("operator/calls.jsonl", journal.split(b"\n",1)[1])
            refuse("operator/calls.jsonl", journal + b"{}\n")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--retained", type=Path)
    parser.add_argument("--report-sha256", default=REPORT)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--worker-package-review", action="store_true")
    mode.add_argument("--worker-checked-publication", action="store_true")
    mode.add_argument("--worker-native-refinement", action="store_true")
    mode.add_argument("--worker-scalar-v9", action="store_true")
    mode.add_argument("--worker-frozen-baseline", action="store_true")
    parser.add_argument("--runtime-sha256", default=BINARY)
    args = parser.parse_args()
    FROZEN = args.worker_frozen_baseline
    V9 = args.worker_scalar_v9 or FROZEN
    NATIVE, BINARY = args.worker_native_refinement or V9, args.runtime_sha256
    PUBLICATION = args.worker_checked_publication or NATIVE
    RETAINED, REPORT, WORKER = args.retained, args.report_sha256, args.worker_package_review or PUBLICATION
    unittest.main(argv=[sys.argv[0]], verbosity=2)
