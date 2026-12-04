"""Token accounting controls, with no provider invocation or real task.

The public Codex rust-v0.159.2 Responses test supplies input=100,
cached=40, cache-write=60, output=10, reasoning=5 and total=110. Its JSONL
processor copies these fields without subtracting the detail counters.
"""
from copy import deepcopy
import unittest

from tools import hia_maintenance_provider as provider
from tools import hia_maintenance_judge as judge
from tests.test_hia_maintenance_v3 import stream
from tests.test_hia_maintenance_judge import fixture, evaluate


OFFICIAL_USAGE = {"input_tokens": 100, "cached_input_tokens": 40,
                  "cache_write_input_tokens": 60, "output_tokens": 10,
                  "reasoning_output_tokens": 5}


class TokenAccountingReview(unittest.TestCase):
    def test_attempted_cli_default_zero_counters_remain_unknown_and_retained(self):
        usage = dict.fromkeys(OFFICIAL_USAGE, 0)
        result = provider.parse_stream(stream({"assembly": None, "reason": "fixture"}, usage=usage))
        self.assertFalse(result["stream_valid"])
        self.assertIsNone(result["charged_model_tokens"])
        self.assertIsNone(result["answer"])
        self.assertEqual(result["usage"], usage)
        self.assertIn("default zero counters", result["protocol_error"])
        self.assertFalse(result["content_rejected_with_known_usage"])
        self.assertEqual(judge.model_usage_tokens(usage), 0)

    def test_official_inclusive_totals_do_not_recharge_details(self):
        result = provider.parse_stream(stream({"assembly": None, "reason": "fixture"},
                                              usage=OFFICIAL_USAGE))
        self.assertTrue(result["stream_valid"])
        self.assertEqual(result["usage"], OFFICIAL_USAGE)
        self.assertEqual(result["charged_model_tokens"], 110)

    def test_original_32768_token_boundary_remains_exact(self):
        usage = {**OFFICIAL_USAGE, "input_tokens": 32000, "output_tokens": 768,
                 "reasoning_output_tokens": 600}
        result = provider.parse_stream(stream({"assembly": None, "reason": "fixture"}, usage=usage))
        self.assertEqual(result["charged_model_tokens"], 32768)
        usage["output_tokens"] += 1
        over = provider.parse_stream(stream({"assembly": None, "reason": "fixture"}, usage=usage))
        self.assertEqual(over["charged_model_tokens"], 32769)
        self.assertEqual(judge.MAX_TOKENS, 32768)
        self.assertEqual(judge.WORK_NS, 180_000_000_000)

    def test_pure_judge_counts_the_same_original_inclusive_usage(self):
        registration, evidence = fixture()
        for row in evidence["cells"]:
            row["provider_turns"][0]["usage"] = deepcopy(OFFICIAL_USAGE)
        result = evaluate(registration, evidence, authenticate=None)
        for arm in judge.ARMS:
            self.assertEqual(result["arms"][arm]["observed_known_model_tokens"], 110)
        self.assertFalse(result["evidence_authenticated"])

    def test_detail_outside_original_parent_counter_remains_unknown(self):
        for field, bad in (("cached_input_tokens", 101), ("cache_write_input_tokens", 101),
                           ("reasoning_output_tokens", 11)):
            usage = {**OFFICIAL_USAGE, field: bad}
            with self.subTest(field=field):
                result = provider.parse_stream(stream({"assembly": None, "reason": "fixture"}, usage=usage))
                self.assertIsNone(result["usage"])
                self.assertIsNone(result["charged_model_tokens"])
                self.assertFalse(result["stream_valid"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
