"""No-dispatch receipts cannot supply fabricated model answers or usage.

All process streams in these tests are authored fixtures. No model is called,
and a fixture's successful byte validation is never real-provider evidence.
"""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

from tools import hia_macro_multistep_provider as provider_module
from tools.qualify_hia_macro_campaign import Evidence


class NoAttemptReceiptTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-provider-no-attempt-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.evidence = Evidence(self.root / "bundle")
        self.provider = provider_module.StructuredProvider(
            str(Path(sys.executable).absolute()), "authored-no-model-fixture")
        self.request = provider_module.request_document({
            "id": "authored-control", "instruction": "test only", "specification": {},
            "baseline_assembly": "fixture", "objective": {},
            "provenance": {"authored_fixture_only": True}}, [], {})

    def originals(self):
        return {key: (self.evidence.root / "objects" / key).read_bytes()
                for key in self.evidence.inventory}

    def not_attempted(self, *, remaining_wall_ns=0, remaining_tokens=32768, blocked=None):
        self.provider.blocked_reason = blocked
        with patch.object(provider_module, "run_owned",
                          side_effect=AssertionError("a no-dispatch control launched a process")) as invoke:
            receipt = self.provider.invoke(self.request, self.evidence, self.root / "unused-invocation",
                remaining_wall_ns=remaining_wall_ns, remaining_tokens=remaining_tokens)
        invoke.assert_not_called()
        self.assertFalse((self.root / "unused-invocation").exists())
        return receipt

    def test_actual_non_attempt_fields_verify_for_all_existing_early_returns(self):
        for options in ({}, {"remaining_wall_ns": 100, "remaining_tokens": 0},
                        {"remaining_wall_ns": 100, "blocked": "previous provider settlement unknown"}):
            with self.subTest(options=options):
                receipt = self.not_attempted(**options)
                self.assertEqual(provider_module.verify_receipt(
                    receipt, self.originals(), self.provider.description()), self.request)
                self.assertEqual(receipt["status"], "not_attempted")
                self.assertIsNone(receipt["process"])
                self.assertIsNone(receipt["usage"])
                self.assertEqual(receipt["charged_model_tokens"], 0)
                self.assertIsNone(receipt["answer"])
                self.assertFalse(receipt["recoverable_content_rejection"])

    def test_no_process_cannot_supply_tokens_usage_answers_or_recoverable_feedback(self):
        original = self.not_attempted()
        cases = [("charged_model_tokens", 1), ("charged_model_tokens", True),
                 ("charged_model_tokens", None), ("charged_model_tokens", 0.0),
                 ("usage", {"input_tokens": 1, "cached_input_tokens": 0,
                            "cache_write_input_tokens": 0, "output_tokens": 1,
                            "reasoning_output_tokens": 0}),
                 ("answer", {"assembly": "authored text is not model output"}),
                 ("recoverable_content_rejection", True), ("recoverable_content_rejection", 0)]
        for key, value in cases:
            with self.subTest(key=key, value=value):
                receipt = deepcopy(original)
                receipt[key] = value
                with self.assertRaisesRegex(ValueError, "non-attempt"):
                    provider_module.verify_receipt(receipt, self.originals(), self.provider.description())

    def test_absent_non_attempt_accounting_is_not_an_implicit_zero(self):
        for key in ("usage", "charged_model_tokens", "answer", "recoverable_content_rejection"):
            with self.subTest(key=key):
                receipt = self.not_attempted()
                del receipt[key]
                with self.assertRaisesRegex(ValueError, "non-attempt"):
                    provider_module.verify_receipt(receipt, self.originals(), self.provider.description())

    def test_dispatched_failed_fixture_retains_unknown_usage_and_cannot_be_relabelled(self):
        def settled_failure(argv, cwd, output, *, input_bytes, **_kwargs):
            # Explicit transport fixture: this function starts no process.
            raw = {"stdin.raw": input_bytes, "stderr.raw": b"",
                   "stdout.raw": b"".join(json.dumps(row).encode() + b"\n" for row in (
                       {"type": "thread.started", "thread_id": "authored-fixture"},
                       {"type": "turn.started"},
                       {"type": "turn.failed", "error": {"message": "authored failed attempt"}}))}
            output = Path(output)
            output.mkdir()
            for name, data in raw.items():
                (output / name).write_bytes(data)
            return {"cwd": str(cwd), "argv": argv, "status": "exited", "returncode": 1,
                    "cleanup_confirmed": True, "leader_reaped": True, "streams_complete": True,
                    "wall_ns": 10, "files": {name: {"bytes": len(data),
                        "sha256": sha256(data).hexdigest()} for name, data in raw.items()}}

        with patch.object(provider_module, "run_owned", side_effect=settled_failure) as invoked:
            receipt = self.provider.invoke(self.request, self.evidence, self.root / "failed-fixture",
                remaining_wall_ns=1000, remaining_tokens=32768)
        invoked.assert_called_once()
        self.assertEqual(receipt["status"], "failed")
        self.assertIsNone(receipt["usage"])
        self.assertIsNone(receipt["charged_model_tokens"])
        self.assertIsNone(receipt["answer"])
        self.assertIsNotNone(self.provider.blocked_reason)
        self.assertEqual(provider_module.verify_receipt(
            receipt, self.originals(), self.provider.description()), self.request)
        relabelled = deepcopy(receipt)
        relabelled.update(status="not_attempted", process=None, raw=None)
        with self.assertRaisesRegex(ValueError, "non-attempt"):
            provider_module.verify_receipt(relabelled, self.originals(), self.provider.description())
        self.assertIsNone(receipt["charged_model_tokens"])


if __name__ == "__main__":
    unittest.main()
