"""Independent private-delivery ordering controls, not an audit qualification.

An intentionally incomplete internal capability is used only to isolate the
receive-private boundary. It cannot pass read_private/read_submissions, owns
no learner receipts and never grants a task, parent or actual audit PASS.
No provider, MCP service, native code or real private task is invoked here.
"""
from pathlib import Path
import tempfile
import time
import unittest

from tools import hia_maintenance_audit as audit
from tools.hia_maintenance_evidence import Evidence


class PrivateOrderingControls(unittest.TestCase):
    def test_input_arriving_during_submission_readback_is_refused_before_ready(self):
        with tempfile.TemporaryDirectory(prefix="hia-audit-ordering-") as temporary:
            root = Path(temporary).resolve()
            raw = b"FINITE PRIVATE INPUT ORDERING FIXTURE ONLY"
            path = root / "INPUT.json"
            reference = {"path": str(path), **audit.pin(raw), "mode": 0o400}
            absent = audit.private_input_absent(reference)
            now = time.monotonic_ns()
            interval = {"origin_ns": now, "deadline_ns": now + audit.WORK_NS,
                        "boot_id": audit.runner.boot_id()}
            capability = object.__new__(audit.submissions.ClosedSubmissionSet)
            capability._public = {"id": "finite.ordering"}
            capability._phase = "heldout"
            capability._binding = {"audit_deadline_ns": interval["deadline_ns"],
                "plan": {"sha256": "a" * 64}, "audit_commitment_sha256": "b" * 64,
                "finite_component_fixture_not_authenticated": True}
            evidence = Evidence(root / "evidence")
            # This imitates early arrival while four original submissions are
            # still being checked. It is not the authorized publisher path.
            path.write_bytes(raw); path.chmod(0o400)
            with self.assertRaisesRegex(ValueError, "before.*readiness|before.*READY|already.*private|private.*already"):
                audit.receive_private(absent, capability, interval=interval, evidence=evidence)
            self.assertFalse((evidence.root / "PRIVATE-INPUT-READY.json").exists())
            self.assertFalse(absent.received)
            self.assertEqual(path.read_bytes(), raw)


if __name__ == "__main__":
    unittest.main()
