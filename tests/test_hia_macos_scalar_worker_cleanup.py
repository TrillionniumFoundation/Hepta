"""Worker cleanup preserves the primary failure in the actual ordinary Mac service."""
import argparse
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_agent_worker as worker
from hepta.hia_agent_contract import installation_manifest
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import wire
from hepta.hia_macos_scalar_agent import MacOSScalarAgent
from hepta.hia_macos_scalar_profile import MODE, TOOL
from hepta.hia_macos_scalar_scope import macos_scalar_execution_scope


class StopRequested(BaseException):
    pass


@unittest.skipUnless(sys.platform == "darwin" and os.uname().machine == "arm64",
                     "requires actual ordinary Darwin service construction")
class MacOSWorkerCleanupTests(unittest.TestCase):
    def exercise(self, primary):
        clang = os.environ["HEPTA_MACOS_SCALAR_CLANG"]
        sdk = os.environ["HEPTA_MACOS_SCALAR_SDK"]
        with tempfile.TemporaryDirectory(prefix="hia-macos-worker-cleanup-") as directory:
            root = Path(directory) / "state"
            with macos_scalar_execution_scope(MODE, clang=clang, sdk=sdk):
                probe = HIAAgentService(root)
                try:
                    profile = dict(probe.profiles["backend"])
                    catalog_sha = probe.catalog_sha256
                finally:
                    probe.close()
                arguments = {"catalog_sha256": catalog_sha, "request_key": "worker-primary-boundary",
                             "execution_profile": profile, "action": "status"}
                identities = installation_manifest(execution_mode=MODE)
                request = {"schema": "hia-agent-worker-request-v1", "tool": TOOL, "arguments": arguments,
                           "profile_sha256": profile["sha256"], "catalog_sha256": catalog_sha}
                request["request_sha256"] = sha256(wire(request)).hexdigest()
                args = SimpleNamespace(execution_mode=MODE, installation_manifest=False,
                    request_json_stdin=True, state_root=str(root), artifact_root=[],
                    expected_worker_sha256=identities["worker_sha256"],
                    expected_backend_sha256=identities["backend_sha256"],
                    expected_catalog_sha256=identities["catalog_sha256"])
                actual_close = MacOSScalarAgent.close
                entered = []; closed = []
                def call_then_fail(adapter, tool, values):
                    self.assertEqual(tool, TOOL)
                    self.assertEqual(values, arguments)
                    self.assertEqual(adapter.capability["execution_mode"], MODE)
                    entered.append(adapter)
                    raise primary
                def close_then_fail(adapter):
                    actual_close(adapter)
                    self.assertTrue(adapter.store_closed)
                    closed.append(adapter)
                    raise OSError("secondary Worker close failure")
                stdout = io.BytesIO()
                try:
                    with patch.object(MacOSScalarAgent, "call", call_then_fail), \
                         patch.object(MacOSScalarAgent, "close", close_then_fail), \
                         patch.object(sys, "stdin", SimpleNamespace(buffer=io.BytesIO(wire(request)))), \
                         patch.object(sys, "stdout", SimpleNamespace(buffer=stdout)), \
                         patch.object(sys, "stderr", io.StringIO()):
                        returned = worker._reference_run(argparse.ArgumentParser(), args)
                except BaseException:
                    self.assertEqual(len(entered), 1)
                    self.assertEqual(closed, entered)
                    self.assertTrue(entered[0].store_closed)
                    raise
                self.assertEqual(len(entered), 1)
                self.assertEqual(closed, entered)
                self.assertTrue(entered[0].store_closed)
                return returned, json.loads(stdout.getvalue())

    def test_base_exception_is_not_replaced_by_cleanup_or_returned_as_success(self):
        primary = StopRequested("original Worker cancellation")
        with self.assertRaises(StopRequested) as caught:
            self.exercise(primary)
        self.assertIs(caught.exception, primary)
        self.assertTrue(any("secondary Worker close failure" in note
                            for note in primary.__notes__))

    def test_caught_primary_keeps_cleanup_note_and_original_request_is_unknown(self):
        primary = ValueError("original Worker invocation diagnostic")
        returned, report = self.exercise(primary)
        self.assertEqual(returned, 0)
        self.assertEqual(report["response"]["status"], "rejected")
        self.assertEqual(report["response"]["error"]["code"], "E_HIA_REQUEST_UNKNOWN")
        self.assertEqual(report["response"]["error"]["retry_action"], "observe_original")
        self.assertTrue(any("secondary Worker close failure" in note
                            for note in getattr(primary, "__notes__", [])))


if __name__ == "__main__":
    unittest.main(verbosity=2)
