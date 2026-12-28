# Copyright 2026 TrillionniumFoundation; SPDX-License-Identifier: Apache-2.0
"""Unit controls plus optional read-only mutation tests of the pinned private receipt.

Run with Python -IB test_check.py [--retained PRIVATE_DIRECTORY]. No SSH,
subprocess, private output, or modifications of the supplied files.
"""
import argparse
from contextlib import redirect_stdout
from io import StringIO
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parent))
import check as c

RETAINED = None


class Controls(unittest.TestCase):
    def test_strict_json(self):
        for raw in (b'{"result":false,"result":true}', b"[NaN]", b"1e9999", b"-Infinity", b'{}{}'):
            with self.assertRaises(ValueError):
                c.decode(raw)
        with self.assertRaises(c.Invalid):
            c.same({"a": [1]}, {"a": [True]})

    def test_public_failure(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder) / "private-canary"
            p.mkdir()
            (p/"report.json").write_text('{"private-canary":"secret-canary"}')
            stream = StringIO()
            with redirect_stdout(stream):
                self.assertEqual(c.main([str(p)]), 1)
            receipt = json.loads(stream.getvalue())
            self.assertEqual({"status", "checker_lines"}, set(receipt))
            self.assertEqual(receipt["status"], "HOLD")
            self.assertNotIn("canary", stream.getvalue())

    def test_paths_bounds_and_repeat(self):
        with tempfile.TemporaryDirectory() as folder:
            p = Path(folder).resolve()
            file = p/"origin"
            file.write_bytes(b"abc")
            (p/"alias").symlink_to(file)
            (p/"sub").symlink_to(p, target_is_directory=True)
            with c.Evidence(p) as evidence:
                for name in ("alias", "sub/origin", "../origin", "/origin", "missing"):
                    with self.assertRaises((c.Invalid, OSError)):
                        evidence.read(name)
                with self.assertRaises(c.Invalid):
                    evidence.read("origin", 2)
                self.assertEqual(evidence.read("origin"), b"abc")
                file.write_bytes(b"def")
                with self.assertRaises(c.Invalid):
                    evidence.read("origin")
                (p/"hard").hardlink_to(file)
                with self.assertRaises(c.Invalid):
                    evidence.read("hard")

    def test_solver_disallows_unreviewed_bytes(self):
        with self.assertRaises(c.Invalid):
            c.solve(b"(assert false)", c.CORE_QUERY, "unsat")

    def test_terminal_and_nonce(self):
        both = lambda x: dict(stdout=x, stderr=x)
        nonce = "2"*32
        row = dict(job_id="test", launch_nonce=nonce, exit_code=0, state="succeeded", terminal_publication_protocol=1,
                   terminal_publication_confirmed=True, output_complete=True, output_durable=True, automatic_retry=False,
                   cancelled=False, timed_out=False, audit_recorded=True, log_synced=both(True),
                   log_errors=both(None), log_truncated=both(False),
                   log_bytes=dict(stdout=dict(seen=42, stored=42), stderr=dict(seen=0, stored=0)))
        c.terminal(row, "test", nonce, 42)
        for key, value in (("job_id","replaced"), ("launch_nonce","3"*32), ("exit_code",False),
                           ("state","unknown"), ("terminal_publication_protocol",True),
                           ("output_durable",1), ("automatic_retry",True), ("log_synced",both(False)),
                           ("timed_out",True), ("audit_recorded",False), ("log_truncated",both(True))):
            with self.assertRaises(c.Invalid):
                c.terminal(dict(row, **{key:value}), "test", nonce, 42)
        with self.assertRaises(c.Invalid):
            c.terminal(row, "test", nonce, 41)

    def test_protocol_replay(self):
        owner = dict(owner="test", worker_request_sha256="3"*64)
        call = dict(tool="hia_read", arguments={"max_bytes":65536}, response={"status":"completed"})
        d = dict(calls=[call], original_owners=[owner])
        init = dict(protocolVersion="2025-03-26", capabilities={},
                    clientInfo=dict(name="hia-agent-native-qualification", version="1"))
        operation = dict(job_id="test", host="loopback", request_sha256="3"*64, report_artifact=None)
        pending = dict(status="accepted", request_id="hia_"+"3"*64, operation=operation, contract_version=c.CONTRACT)

        def fixture():
            protocol = []
            for idx, reply in enumerate(({}, pending, call["response"]), 1):
                method = "initialize" if idx == 1 else "tools/call"
                params = init if idx == 1 else dict(name=call["tool"], arguments=dict(call["arguments"]))
                req = dict(jsonrpc="2.0", id=idx, method=method, params=params)
                result = {} if idx == 1 else dict(isError=False, structuredContent=json.loads(c.wire(reply)),
                    content=[dict(type="text", text=json.dumps(reply))])
                protocol.append(dict(request=req, response=dict(jsonrpc="2.0", id=idx, result=result)))
            return dict(stderr="", protocol=protocol, initialize={})

        def verify(session):
            s = c.Session(session)
            s.hia(d)
            s.done()

        verify(fixture())
        for what in ("argument", "owner", "split", "response", "id", "missing", "extra"):
            session = fixture()
            rows = session["protocol"]
            pending_result = rows[1]["response"]["result"]
            done = rows[2]["response"]["result"]
            if what == "argument":
                rows[2]["request"]["params"]["arguments"]["max_bytes"] = 1
            if what == "owner":
                pending_result["structuredContent"]["operation"]["job_id"] = "replacement"
                pending_result["content"][0]["text"] = json.dumps(pending_result["structuredContent"])
            if what == "split":
                done["content"][0]["text"] = "{}"
            if what == "response":
                done["structuredContent"]["wrong"] = True
                done["content"][0]["text"] = json.dumps(done["structuredContent"])
            if what == "id":
                rows[2]["response"]["id"] = 2
            if what == "missing":
                rows.pop()
            if what == "extra":
                rows.append(rows[-1])
            with self.assertRaises((c.Invalid, IndexError)):
                verify(session)


class Retained(unittest.TestCase):
    """Read real originals through an in-memory overlay. Never edit private files."""
    def test_private_receipt_and_mutations(self):
        if RETAINED is None:
            self.skipTest("provide --retained for private full-receipt controls")
        public = c.summarize(RETAINED)
        encoded = c.wire(public)
        self.assertEqual(public["status"], "PASS")
        self.assertLess(len(encoded), 9000)
        with c.Evidence(RETAINED) as original:
            raw = original.read("report.json", 24 << 20)
            d = c.decode(raw)
            names = [r["directory"] for r in d["original_owners"]]
            for r in d["original_owners"]:
                self.assertFalse(any(r[k].encode() in encoded for k in ("owner", "nonce", "directory")))
            config = original.json("runtime-config.json")
            for text in (config["state_dir"], config["hosts"]["loopback"]["ssh_target"],
                         config["hia_worker"]["python_executable"], config["hia_worker"]["working_directory"]):
                self.assertFalse(text.encode() in encoded)
            job = d["original_owners"][0]["owner"]
            q = "local/queries/04-" + c.QUERIES[-1][0] + ".smt2"

            def refuse(name, replacement, pin=c.REPORT_SHA):
                read = c.Evidence.read

                def modified(self, key, limit=1 << 20):
                    data = read(self, key, limit)
                    return replacement if key == name else data

                with patch.object(c.Evidence, "read", modified):
                    with self.assertRaises((ValueError, KeyError, IndexError, StopIteration)):
                        c.summarize(RETAINED, pin)

            for name in ("local/base.hepta", "local/candidate.hepta", "local/pair.o", "local/pair.so",
                         "local/behavior.json", q, names[0]+"/stdin.bin", names[0]+"/"+job+".stdout",
                         names[0]+"/"+job+".stderr", "runtime-config.json"):
                refuse(name, original.read(name)+b"\n")
            for name, path, value in (
                ("private-local-ssh-cleanup.json", ("errors",), ["failed"]),
                ("private-local-ssh-identity.json", ("rootless_daemon",), False),
                (names[0]+"/request.json", ("args", 0), "-i"),
                (names[-1]+"/capture.json", ("owner", "launch_state"), "unknown"),
                (names[-1]+"/capture.json", ("worker", "complete"), 1),
                (names[-1]+"/capture.json", ("status", "exit_code"), False),
                ("local/build.json", ("claims", "direct_machine_code"), False),
                ("local/recheck.json", ("claims", "artifact_executed"), True),
                (q+".result.json", ("result",), "sat"),
            ):
                record = original.json(name)
                target = record
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = value
                refuse(name, c.wire(record))
            journal = original.read("calls.jsonl", 12 << 20)
            refuse("calls.jsonl", journal.split(b"\n", 1)[1])
            refuse("calls.jsonl", journal+b"{}\n")
            # Re-pin only in negative tests to exercise deeper consistency checks.
            for path, value in (
                (("status",), "HOLD"), (("scope", "image_executed"), True),
                (("original_owners", 1, "owner"), job),
                (("replayed_terminals", 13, "launch_nonce"), "0"*32),
                (("calls", 12, "response", "result", "content"), "substituted"),
                (("transport_sessions", 1, "protocol", 2, "request", "params", "name"), "hia_adopt"),
                (("transport_sessions", 1, "protocol", 2, "response", "result", "isError"), True),
                (("local", "refused", "object_only"), "accepted"),
            ):
                doc = c.decode(raw)
                target = doc
                for key in path[:-1]:
                    target = target[key]
                target[path[-1]] = value
                changed = c.wire(doc)
                del doc, target
                refuse("report.json", changed, c.sha(changed))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(allow_abbrev=False)
    parser.add_argument("--retained", type=Path)
    RETAINED = parser.parse_args().retained
    unittest.main(argv=[sys.argv[0]], verbosity=2)
