"""Finite publication-state regression; no real parent, private task or worker.

Admission and owner returns below are explicit control fixtures. Ordinary
neutral files exercise the real final physical read and error-state branch.
They never create a terminal audit capability or qualify any study result.
"""
from contextlib import ExitStack, nullcontext
from hashlib import sha256
from pathlib import Path
import os
import tempfile
import time
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from tools import hia_maintenance_audit_runner as publication
from tools import hia_maintenance_runner as runner


class PublicationTerminalReview(unittest.TestCase):
    def test_completed_worker_then_final_changed_bytes_cannot_remain_completed(self):
        with tempfile.TemporaryDirectory(prefix="hia-publication-terminal-control-") as temporary:
            root = Path(temporary).resolve()
            (root / "private").mkdir(mode=0o700)
            study = root / "study"; study.mkdir(mode=0o700)
            neutral = b"ordinary finite control bytes, no task or hidden answers"
            changed = neutral[:-1] + bytes([neutral[-1] ^ 1])
            reference = {"path": str(root / "private" / "INPUT.json"),
                         **publication.pin(neutral), "mode": 0o400}
            plan_raw, launch_raw = b"finite-control-plan", b"finite-control-audit-launch"
            plan = {"study": {"root": str(study)}}
            launch = {"output": str(root), "private_reference": reference,
                "plan": {"path": str(root / "PLAN"), **publication.pin(plan_raw), "mode": 0o400},
                "commitment_reference": {"path": str(root / "COMMITMENT")},
                "public_task": {"path": str(root / "PUBLIC")}}
            now = time.monotonic_ns()
            interval = {"origin_ns": now, "deadline_ns": now + publication.WORK_NS,
                        "boot_id": runner.boot_id()}
            captured = {publication.SELF: (b"finite-control-runner", None),
                        publication.RUNNER: (b"finite-control-common", None)}
            fixed = {launch["plan"]["path"]: plan_raw,
                     str(root / "COMMITMENT"): b"neutral commitment fixture",
                     str(root / "PUBLIC"): b"neutral public fixture"}
            references = SimpleNamespace(read=lambda ref: fixed[ref["path"]])
            admitted = SimpleNamespace(closed=SimpleNamespace(binding={"fixture": "not-authenticated"}),
                ready_raw=b"finite-control-ready", check=lambda: None, used=False)
            r = SimpleNamespace(ENVIRONMENT=runner.ENVIRONMENT,
                source_bytes=lambda *args: (b"finite-control-helper", None),
                study_manifest=lambda *args: ({"files": {publication.PUBLICATION_OWNER: {}}}, None, None),
                process_identity=runner.process_identity, create=runner.create,
                References=lambda: references, before_deadline=runner.before_deadline,
                read_reference=runner.read_reference, read_regular=runner.read_regular,
                strict_json=runner.strict_json, raw_evidence=runner.raw_evidence,
                OWNER=runner.OWNER)
            retained = {}

            def ordinary(path, raw, mode=0o400):
                path.write_bytes(raw); path.chmod(mode)

            def owner_return(*args, output, **kwargs):
                # An explicitly synthetic owner return selects only the branch
                # under review. No provider, native or worker process runs.
                owner = {"status": "OWNED_PROCESS_COMPLETED", "returncode": 0,
                    "exit_observed_before_deadline": True, "timed_out": False,
                    "supervisor_pid": 2001, "qualification_pid": 2002}
                owner_raw = publication.encoded(owner)
                request_raw = publication.encoded({"fixture": "not-an-owned-process"})
                publication_raw = (root / "PUBLISHER-LAUNCH.json").read_bytes()
                worker = {"schema": publication.SCHEMA, "task_id": "neutral-control",
                    "launch_sha256": sha256(launch_raw).hexdigest(), "status": "completed",
                    "private_input_published": True, "committed_input_read": True,
                    "owned_publication": {"publication_launch_sha256": sha256(publication_raw).hexdigest(),
                        "request": publication.pin(request_raw),
                        "supervisor": {"pid": 2001}, "worker": {"pid": 2002}}}
                ordinary(output / "owner.json", owner_raw, 0o600)
                ordinary(output / "owner.json.request.json", request_raw, 0o600)
                for name in ("owner.json.stdout.log", "owner.json.stderr.log", "stdout", "stderr"):
                    ordinary(output / name, b"", 0o600)
                ordinary(root / "PUBLISHER-ATTEMPT.json", publication.encoded({"fixture": True}))
                worker_raw = publication.encoded(worker)
                ordinary(root / "PUBLISHER-RESULT.json", worker_raw)
                ordinary(Path(reference["path"]), neutral)
                # A real same-size ordinary-file mutation occurs after the
                # fixture worker returned and before the real terminal read.
                Path(reference["path"]).chmod(0o600)
                Path(reference["path"]).write_bytes(changed)
                Path(reference["path"]).chmod(0o400)
                retained.update(owner=owner, worker=worker_raw)
                return {**owner, "receipt_sha256": sha256(owner_raw).hexdigest(), "supervisor_returncode": 0}

            helper = SimpleNamespace(run_until=owner_return, complete_owner=lambda *args: True)
            stream = root / "neutral-input"; ordinary(stream, neutral)
            descriptor = os.open(stream, os.O_RDONLY | os.O_CLOEXEC)
            try:
                with ExitStack() as stack:
                    for name, value in {
                        "common": lambda *args: (r, plan, plan_raw, None, captured),
                        "output_path": lambda *args: root,
                        "checked_launch": lambda *args: (launch, launch_raw, ["fixture-only"]),
                        "live_owner": lambda *args: (interval, b"neutral-original-owner", b"neutral-child-start"),
                        "publication_helper": lambda *args: helper,
                        "captured_admission": lambda *args: nullcontext((None, None, None, None)),
                        "publication_admission": lambda *args: admitted,
                        "publication_command": lambda *args: ["fixture-only"],
                    }.items():
                        stack.enter_context(patch.object(publication, name, value))
                    result = publication.launch_publication(root / "PLAN", sha256(plan_raw).hexdigest(),
                        "neutral-control", sha256(launch_raw).hexdigest(), descriptor=descriptor)
            finally:
                os.close(descriptor)
            self.assertEqual(Path(reference["path"]).read_bytes(), changed)
            self.assertIn("error", result)
            self.assertIs(result["private_input_published"], True)
            self.assertEqual(result["worker_result"], publication.pin(retained["worker"]))
            self.assertEqual(result["original_owner_return"]["returncode"], 0)
            self.assertEqual(result["status"], "unknown")


if __name__ == "__main__":
    unittest.main()
