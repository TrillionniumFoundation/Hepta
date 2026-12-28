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
WORKER = PUBLICATION = False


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


class Retained(unittest.TestCase):
    def test_full_private_original_and_mutations(self):
        if RETAINED is None:
            self.skipTest("supply --retained for the full private receipt")
        result = op.summarize(RETAINED, REPORT, worker_review=WORKER and not PUBLICATION, publication=PUBLICATION)
        self.assertEqual(result["status"], "PASS")
        self.assertEqual(result["transport"]["original_jobs"], 14)
        self.assertEqual(result["operator"]["transport"]["original_jobs"], 8 if WORKER else 6)
        self.assertEqual(result["operator"]["transport"]["complete_inventories"], 18 if WORKER else 16)
        self.assertIs(result["operator"]["scope"]["worker_package_verification"], WORKER)
        section = "worker_package" if WORKER else "operator_package"
        encoded = c.wire(result)
        self.assertLess(len(encoded), 9000)
        with c.Evidence(RETAINED) as evidence:
            raw = evidence.read("report.json", 24 << 20)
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
                        op.summarize(RETAINED, pin, worker_review=WORKER and not PUBLICATION, publication=PUBLICATION)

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
    args = parser.parse_args()
    PUBLICATION = args.worker_checked_publication
    RETAINED, REPORT, WORKER = args.retained, args.report_sha256, args.worker_package_review or PUBLICATION
    unittest.main(argv=[sys.argv[0]], verbosity=2)
