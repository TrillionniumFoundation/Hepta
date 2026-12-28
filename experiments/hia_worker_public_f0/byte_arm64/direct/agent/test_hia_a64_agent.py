# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Inert transport, admission and evidence checks. No native compiler is launched."""
import io
import json
from pathlib import Path
import subprocess
import sys
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import hia_a64_agent as agent
from qualify_agent import INIT, body, message, request


def ready(compiler):
    session = agent.Session(compiler)
    session.handle(request(1, "initialize", INIT))
    session.handle(request(None, "notifications/initialized", {}))
    return session


class AgentTests(unittest.TestCase):
    def test_transport_metadata(self):
        session = ready(agent.Compiler(None))
        params = dict(name="hia_a64_examples", arguments={})
        for method, base in (("tools/list", {}), ("tools/call", params), ("ping", {})):
            expected = session.handle(request(2, method, base))
            for token in (0, 1, "cmp-2"):
                tagged = dict(base, _meta={"progressToken": token})
                self.assertEqual(expected, session.handle(request(2, method, tagged)))
            for meta in (None, [], {"progressToken": False}, {"progressToken": 2**53},
                         {"progressToken": "x"*257}, {"source": "bad"}, {"execute": True}):
                tagged = dict(base, _meta=meta)
                self.assertEqual(-32602, session.handle(request(2, method, tagged))["error"]["code"])
        nested = dict(params, arguments={"_meta": {"progressToken": 1}})
        self.assertEqual(-32602, session.handle(request(2, "tools/call", nested))["error"]["code"])

    def test_lifecycle_and_discovery(self):
        c = agent.Compiler(None)
        session = agent.Session(c)
        ask = request(2, "tools/list", {})
        self.assertIn("error", session.handle(ask))
        self.assertIn("result", session.handle(request(1, "initialize", INIT)))
        self.assertIn("error", session.handle(ask))
        self.assertIsNone(session.handle(request(None, "notifications/initialized", {})))
        tools = session.handle(ask)["result"]["tools"]
        self.assertEqual(len(tools), 3)
        for tool in tools:
            self.assertTrue(tool["annotations"]["readOnlyHint"])
            self.assertFalse(tool["inputSchema"]["additionalProperties"])
        guide = body(session.handle(message(3, "hia_a64_examples")))
        self.assertFalse(guide["compiler_enabled"])
        for source in guide["examples"].values():
            self.assertEqual(agent.source_bytes(source), source.encode("ascii"))
        self.assertIn("error", session.handle(request(4, "initialize", INIT)))

    def test_explicit_host_approval(self):
        command = [sys.executable, "-I", "-B", str(HERE/"hia_a64_agent.py")]
        raw = request(1, "initialize", INIT) + request(None, "notifications/initialized", {})
        raw += message(2, "hia_a64_check", source=agent.CANDIDATE)
        read = subprocess.run(command, input=raw, capture_output=True, timeout=5)
        self.assertEqual((read.returncode, read.stderr), (0, b""))
        self.assertEqual(body(json.loads(read.stdout.splitlines()[-1]), True)["reason"], "compiler_disabled")
        for args in (["--seed", "/unread"], ["--approve-compiler-selftest"],
                     ["--approve-compiler-selftest", "--seed", "relative"]):
            failed = subprocess.run(command + args, input=raw, capture_output=True, timeout=5)
            self.assertEqual((failed.returncode, failed.stdout), (2, b""))

    def test_default_never_builds(self):
        compiler = agent.Compiler(None)
        session = ready(compiler)
        with patch.object(compiler, "_build") as build:
            for data in (message(1, "hia_a64_check", source=agent.BASELINE),
                         message(2, "hia_a64_compare", baseline=agent.BASELINE, candidate=agent.CANDIDATE)):
                self.assertEqual(body(session.handle(data), True)["reason"], "compiler_disabled")
            build.assert_not_called()

    def test_closed_argument_sets(self):
        compiler = Mock()
        session = ready(compiler)
        bad = [message(1, "hia_a64_check", source=agent.BASELINE, seed="/unapproved"),
               message(1, "hia_a64_check", source=agent.BASELINE, execute=True),
               message(1, "hia_a64_check", source=True), message(1, "hia_a64_check", source="a"*4097),
               message(1, "hia_a64_examples", path="test"), message(1, "hia_a64_compare", baseline="x"),
               message(1, "hia_a64_compare", baseline="a", candidate="b", expected_baseline_sha256="x"),
               message(1, "hia_a64_adopt"), message(1, "hia_a64_run"), request(1, "command", {}),
               request(True, "tools/list", {}), request(1, "tools/call", {"name": [], "arguments": []})]
        for raw in bad:
            with self.subTest(raw=raw):
                self.assertIn("error", session.handle(raw))
        self.assertIsNone(session.handle(message(None, "hia_a64_check", source=agent.CANDIDATE)))
        compiler.call.assert_not_called()

    def test_malformed_json_and_framing(self):
        session = ready(agent.Compiler(None))
        for raw in (b'{"id":1,"id":2}', b'{"a":{"x":1,"x":2}}', b'{"id":NaN}', b'\xff', b'['*4000):
            self.assertEqual(session.handle(raw)["error"]["code"], -32700)
        for data in (b'x' * agent.FRAME + b'\n' + request(2, "ping", {}), b'{}'):
            stream = io.BytesIO()
            self.assertEqual(agent.serve(io.BytesIO(data), stream, agent.Compiler(None)), 2)
            self.assertEqual(json.loads(stream.getvalue())["error"]["code"], -32700)

    def test_bad_source_and_stale_pin_before_compile(self):
        c = agent.Compiler(Path("/unread"))
        s = ready(c)
        with patch.object(c, "_build") as build:
            for bad in ("", "arbitrary", agent.BASELINE[:-1], agent.BASELINE.replace("\n", "\r\n"),
                        agent.BASELINE + "\x00\n", agent.BASELINE + "字\n", agent.BASELINE + "\t\n"):
                failure = body(s.handle(message(1, "hia_a64_check", source=bad)), True)
                self.assertEqual(failure["reason"], "invalid_source_envelope")
            stale = message(1, "hia_a64_compare", baseline=agent.BASELINE, candidate=agent.CANDIDATE,
                            expected_baseline_sha256="f"*64)
            self.assertEqual(body(s.handle(stale), True)["reason"], "stale_baseline")
            build.assert_not_called()

    def test_hidden_diagnostics(self):
        c = agent.Compiler(Path("/unread"))
        s = ready(c)
        with patch.object(c, "_build", side_effect=RuntimeError("/private/server/location")):
            reply = s.handle(message(1, "hia_a64_check", source=agent.BASELINE))
            self.assertEqual(body(reply, True)["status"], "hold")
            self.assertNotIn("/private", str(reply))
            self.assertNotIn("int.add.wrap", str(reply))

    def test_identity_mismatch_stops_proof_or_domain(self):
        # Simulate only the compiler transport. The original graph and proof
        # checkers consume the altered bytes as they would for a real response.
        root = Path.cwd().resolve()
        sys.path[:0] = [str(root/agent.DIRECT), str(root)]
        import reference
        import a64proof
        from hepta.hia_agent_assembly import assemble_program
        wire = reference.encode(assemble_program(agent.BASELINE.encode()))
        image = reference.emit(wire)
        altered = image.replace(bytes.fromhex("0000010b"), bytes.fromhex("0000014b"), 1)
        self.assertNotEqual(image, altered)
        for results, reason in (([wire[:-1]], "wire_mismatch"), ([wire, altered], "qualification_incomplete")):
            front = Mock()
            front.run.side_effect = results
            model = Mock()
            c = agent.Compiler(Path("/unread"))
            c.context = ({}, None, model, front, reference, a64proof)
            s = ready(c)
            reply = s.handle(message(1, "hia_a64_check", source=agent.BASELINE))
            self.assertEqual(body(reply, True)["reason"], reason)
            self.assertEqual(front.run.call_count, len(results))
            model.domain.assert_not_called()


if __name__ == "__main__":
    unittest.main()
