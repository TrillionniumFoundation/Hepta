"""Actual issued-resource reads through the explicit ordinary Mac Agent and Worker."""
from hashlib import sha256
import json
import os
from pathlib import Path
import sqlite3
import sys
import tempfile
import unittest

from hepta import hia_agent_worker
from hepta.clang_capture import run_bounded
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import digest, wire
from hepta.hia_macos_scalar_profile import MODE
from hepta.hia_macos_scalar_scope import macos_scalar_execution_scope


@unittest.skipUnless(sys.platform == "darwin" and os.uname().machine == "arm64",
                     "requires the actual ordinary Darwin service")
class MacOSScalarResourceTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-macos-resource-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve() / "state"
        self.clang = os.environ["HEPTA_MACOS_SCALAR_CLANG"]
        self.sdk = os.environ["HEPTA_MACOS_SCALAR_SDK"]
        scope = macos_scalar_execution_scope(MODE, clang=self.clang, sdk=self.sdk)
        scope.__enter__()
        self.addCleanup(lambda: scope.__exit__(None, None, None))
        self.service = HIAAgentService(self.root)
        self.addCleanup(self.service.close)
        self.text = "ordinary Mac issued resource\\n"
        result = self.service.call("hia_artifact", {
            "catalog_sha256": self.service.catalog_sha256, "request_key": "resource-fixture",
            "artifact_profile": self.service.profiles["artifact"],
            "source": {"kind": "utf8", "text": self.text}})
        self.assertEqual(result["status"], "completed", result)
        self.ref = result["result"]["artifact"]
        self.assertEqual(len(self.service.tools), 4)
        self.assertNotIn("hia_resource_read", self.service.tools)

    def state(self, db=None):
        db = self.service.store.db if db is None else db
        tables = [r[0] for r in db.execute(
            "SELECT name FROM sqlite_master WHERE type='table' ORDER BY name")
            if not r[0].startswith("sqlite_") and r[0] not in {"costs", "cursors"}]
        self.assertTrue(all(n.replace("_", "").isalnum() for n in tables))
        return {n: sorted((tuple(r) for r in db.execute('SELECT * FROM "' + n + '"')), key=repr)
                for n in tables}

    def test_complete_issued_uri_reads_original_bytes_without_selection_or_journal_writes(self):
        before = self.state()
        statements = []
        self.service.store.db.set_trace_callback(statements.append)
        arguments = {"uri": self.ref["uri"], "max_bytes": 65536}
        result = self.service.call("hia_resource_read", arguments)
        self.service.store.db.set_trace_callback(None)
        self.assertEqual(result["status"], "completed", result)
        self.assertEqual(result["result"], {"artifact": self.ref, "encoding": "utf8",
                         "content": self.text, "next_cursor": None})
        expected = digest({"tool": "hia_resource_read", "arguments": arguments,
                           "macos_execution_backend": self.service.identities["backend_sha256"]})
        self.assertEqual(result["request_id"], "r-" + expected)
        self.assertEqual(self.state(), before)
        mutations = [s for s in statements if s.lstrip().split(" ", 1)[0].upper()
                     in {"INSERT", "UPDATE", "DELETE", "REPLACE"}]
        self.assertEqual(len(mutations), 1, mutations)
        self.assertTrue(mutations[0].startswith("INSERT INTO costs "), mutations)
        self.assertIsNone(self.service._macos.runtime)

    def test_unissued_complete_uri_is_rejected_without_creating_artifact_or_selection(self):
        before = self.state()
        result = self.service.call("hia_resource_read", {"uri": self.ref["uri"] + "/unissued"})
        self.assertEqual(result["status"], "rejected", result)
        self.assertEqual(result["error"]["code"], "E_HIA_ARTIFACT_IDENTITY")
        self.assertEqual(self.state(), before)
        self.assertIsNone(self.service._macos.runtime)

    def test_real_worker_preserves_internal_resource_tool_and_full_request_binding(self):
        identities = dict(self.service.identities)
        before = self.state()
        request = {"schema": "hia-agent-worker-request-v1", "tool": "hia_resource_read",
                   "arguments": {"uri": self.ref["uri"], "max_bytes": 65536},
                   "profile_sha256": self.service.profiles["backend"]["sha256"],
                   "catalog_sha256": self.service.catalog_sha256}
        request["request_sha256"] = sha256(wire(request)).hexdigest()
        self.service.close()
        core = Path(hia_agent_worker.__file__).resolve().parents[1]
        bootstrap = ("import sys;sys.path.insert(0," + repr(str(core)) +
                     ");from hepta.hia_agent_worker import main;raise SystemExit(main())")
        argv = [sys.executable, "-I", "-B", "-c", bootstrap, "--execution-mode", MODE,
                "--macos-clang", self.clang, "--macos-sdk", self.sdk, "--state-root", str(self.root),
                "--request-json-stdin", "--expected-worker-sha256", identities["worker_sha256"],
                "--expected-backend-sha256", identities["backend_sha256"],
                "--expected-catalog-sha256", identities["catalog_sha256"]]
        completed = run_bounded(argv, cwd=core, timeout=30, input_text=wire(request).decode(),
                                stdout_limit=4 << 20, stderr_limit=2 << 20, stdin_limit=8 << 20)
        self.assertEqual(completed.returncode, 0, completed.raw_stderr)
        self.assertEqual(completed.raw_stderr, b"")
        report = json.loads(completed.raw_stdout)
        self.assertTrue(report["complete"])
        for key in ("tool", "request_sha256", "profile_sha256", "catalog_sha256"):
            self.assertEqual(report[key], request[key])
        self.assertEqual(report["response"]["status"], "completed", report)
        self.assertEqual(report["response"]["result"]["artifact"], self.ref)
        self.assertEqual(report["response"]["result"]["content"], self.text)
        reader = sqlite3.connect("file:" + str(self.root / "state.sqlite3") + "?mode=ro", uri=True)
        try:
            self.assertEqual(self.state(reader), before)
        finally:
            reader.close()


    def test_uri_issued_by_another_actual_store_is_not_current_authority(self):
        foreign = HIAAgentService(self.root.parent / "independent-state")
        self.addCleanup(foreign.close)
        result = foreign.call("hia_artifact", {
            "catalog_sha256": foreign.catalog_sha256, "request_key": "foreign-resource-fixture",
            "artifact_profile": foreign.profiles["artifact"],
            "source": {"kind": "utf8", "text": "independently issued different bytes"}})
        self.assertEqual(result["status"], "completed", result)
        ref = result["result"]["artifact"]
        self.assertRegex(ref["uri"], r"\Ahia://artifacts/[0-9a-f]{32}\Z")
        self.assertNotEqual(ref["uri"], self.ref["uri"])
        self.assertEqual(foreign.store.resolve_uri(ref["uri"]), ref)
        self.assertEqual(foreign.store.get(ref)[0], b"independently issued different bytes")
        self.assertIsNone(self.service.store.db.execute(
            "SELECT id FROM artifacts WHERE uri=?", (ref["uri"],)).fetchone())
        before = self.state()
        statements = []
        self.service.store.db.set_trace_callback(statements.append)
        try:
            refused = self.service.call("hia_resource_read", {"uri": ref["uri"]})
        finally:
            self.service.store.db.set_trace_callback(None)
        self.assertEqual(refused["status"], "rejected", refused)
        self.assertEqual(refused["error"]["code"], "E_HIA_ARTIFACT_IDENTITY")
        self.assertEqual(self.state(), before)
        mutations = [s for s in statements if s.lstrip().split(" ", 1)[0].upper()
                     in {"INSERT", "UPDATE", "DELETE", "REPLACE"}]
        self.assertEqual(len(mutations), 1, mutations)
        self.assertTrue(mutations[0].startswith("INSERT INTO costs "), mutations)
        self.assertIsNone(self.service._macos.runtime)


if __name__ == "__main__":
    unittest.main(verbosity=2)
