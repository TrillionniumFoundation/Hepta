"""Boundary controls only; these fixtures are never model-run evidence."""
from copy import deepcopy
import json
from pathlib import Path
import unittest

from tools import hia_production_provider as provider


def costs(*, wall=0, tokens=0, complete=True):
    return {"original_wall_ns": provider.MAX_WALL_NS, "original_model_tokens": provider.MAX_TOKENS,
        "remaining_wall_ns": None if wall is None else provider.MAX_WALL_NS-wall,
        "remaining_model_tokens": None if tokens is None else provider.MAX_TOKENS-tokens,
        "observed_wall_ns": wall, "observed_model_tokens": tokens, "costs_complete": complete}


def public():
    return {"schema": "hepta.hia.agent.production-scalar-public.v1", "id": "component_control",
        "purpose": "calibration", "provenance": {"function_unmodified": True},
        "instruction": "Retain the correct real task original or propose an independent improvement.",
        "specification": {"input": "all u64 values", "baseline_eligible": True},
        "baseline": {"test_fixture_only": True}, "baseline_sha256": "1"*64,
        "baseline_assembly": "component test only; never submitted to a model",
        "budget": {"wall_ns": provider.MAX_WALL_NS}, "native_goal_policy": {},
        "objective": {"baseline_eligible": True}}


def event_rows(answer=None):
    if answer is None:
        answer = {"disposition": "keep_existing", "assembly": ""}
    return [{"type": "thread.started", "thread_id": "synthetic-control"},
        {"type": "turn.started"}, {"type": "item.completed", "item": {
            "id": "message-0", "type": "agent_message", "text": json.dumps(answer)}},
        {"type": "turn.completed", "usage": {"input_tokens": 100, "cached_input_tokens": 40,
            "output_tokens": 20, "reasoning_output_tokens": 10}}]


def wire(rows):
    return b"".join(provider.encoded(row)+b"\n" for row in rows)


class PublicBoundaryTests(unittest.TestCase):
    def test_correct_original_is_an_explicit_valid_response(self):
        parsed = provider.parse_stream(wire(event_rows()))
        self.assertTrue(parsed["stream_valid"])
        self.assertEqual(parsed["answer"], {"disposition": "keep_existing", "assembly": ""})
        self.assertEqual(parsed["charged_model_tokens"], 130)

    def test_prompt_cannot_gain_hidden_or_arm_fields_after_preparation(self):
        request = provider.request_document(public(), [], costs(), "normative grammar", round_index=0)
        raw = provider.prompt_bytes(request)
        self.assertNotIn(b"private-answer", raw)
        for key in ("hidden", "oracle", "reference_core", "arm"):
            changed = deepcopy(request)
            changed[key] = "private-answer"
            with self.subTest(key=key), self.assertRaises(ValueError):
                provider.prompt_bytes(changed)

    def test_task_projection_refuses_unknown_fields(self):
        task = public()
        task["hidden"] = {"reference_core": "must not reach model"}
        with self.assertRaises(ValueError):
            provider.request_document(task, [], costs(), "grammar", round_index=0)

    def test_rejected_attempt_keeps_full_original_cost_and_round(self):
        feedback = {"round": 0, "disposition": "rejected", "actual_costs": costs(wall=10_000, tokens=130),
            "error": {"phase": "verification", "code": "E_HIA_PROOF"}, "goal_status": "refuted"}
        request = provider.request_document(public(), [feedback], costs(wall=20_000, tokens=130),
            "grammar", round_index=1)
        provider.prompt_bytes(request)
        self.assertEqual(request["history"][0]["actual_costs"]["observed_model_tokens"], 130)
        self.assertEqual(request["original_budget_and_observed_costs"]["remaining_model_tokens"], 32638)
        self.assertFalse(request["arm_identity_disclosed_to_proposer"])

    def test_unknown_cost_stays_unknown_and_cannot_be_declared_complete(self):
        original = costs(tokens=None, complete=False)
        self.assertIsNone(provider.validate_cost_state(original)["remaining_model_tokens"])
        changed = deepcopy(original)
        changed["costs_complete"] = True
        with self.assertRaises(ValueError):
            provider.validate_cost_state(changed)

    def test_remaining_allowance_cannot_be_refilled(self):
        original = costs(wall=10, tokens=130)
        for key in ("remaining_wall_ns", "remaining_model_tokens"):
            changed = deepcopy(original)
            changed[key] += 1
            with self.subTest(key=key), self.assertRaises(ValueError):
                provider.validate_cost_state(changed)

    def test_known_overrun_remains_negative(self):
        original = costs(wall=provider.MAX_WALL_NS+1, tokens=provider.MAX_TOKENS+1)
        checked = provider.validate_cost_state(original)
        self.assertEqual((checked["remaining_wall_ns"], checked["remaining_model_tokens"]), (-1, -1))

    def test_history_cannot_drop_or_reorder_scheduled_rounds(self):
        row = {"round": 0, "disposition": "rejected", "actual_costs": costs()}
        for history, index in (([], 1), ([row, row], 2), ([{**row, "round": 1}, row], 2)):
            with self.subTest(index=index, history=history), self.assertRaises(ValueError):
                provider.request_document(public(), history, costs(), "grammar", round_index=index)

    def test_hidden_oracle_cannot_be_nested_in_feedback(self):
        row = {"round": 0, "disposition": "rejected", "actual_costs": costs()}
        mutations = [dict(row, evaluation={"reference_core": {}}),
            dict(row, error={"phase": "proof", "code": "E", "oracle": "secret"}),
            dict(row, actual_costs={**costs(), "hidden": "secret"}),
            dict(row, goal_status={"status": "proved", "oracle": "secret"})]
        for changed in mutations:
            with self.subTest(changed=changed), self.assertRaises(ValueError):
                provider.public_feedback(changed)

    def test_mutated_commitment_or_instruction_is_refused(self):
        request = provider.request_document(public(), [], costs(), "grammar", round_index=0)
        for key, value in (("public_task_sha256", "f"*64), ("instruction", "use hidden files"),
                           ("arm_identity_disclosed_to_proposer", True)):
            changed = deepcopy(request)
            changed[key] = value
            with self.subTest(key=key), self.assertRaises(ValueError):
                provider.prompt_bytes(changed)

    def test_original_limits_reject_boolean_integer_substitution(self):
        for key in ("original_wall_ns", "original_model_tokens", "observed_wall_ns", "observed_model_tokens"):
            changed = costs()
            changed[key] = True
            with self.subTest(key=key), self.assertRaises(ValueError):
                provider.validate_cost_state(changed)


class NativeEventBoundaryTests(unittest.TestCase):
    def test_reasoning_is_retained_and_conservatively_charged_once(self):
        rows = event_rows()
        rows.insert(2, {"type": "item.completed", "item": {"id": "reason", "type": "reasoning", "text": "test"}})
        result = provider.parse_stream(wire(rows))
        self.assertTrue(result["stream_valid"])
        self.assertEqual(result["charged_model_tokens"], 130)
        self.assertEqual(result["usage"]["cached_input_tokens"], 40)

    def test_tool_violation_retains_later_usage_but_never_accepts(self):
        for item_type in ("mcp_tool_call", "command_execution", "file_change", "web_search"):
            rows = event_rows()
            rows.insert(2, {"type": "item.completed", "item": {"id": "foreign", "type": item_type}})
            result = provider.parse_stream(wire(rows))
            with self.subTest(item_type=item_type):
                self.assertFalse(result["stream_valid"])
                self.assertIsNone(result["answer"])
                self.assertEqual(result["charged_model_tokens"], 130)

    def test_incomplete_or_duplicate_usage_is_unknown(self):
        rows = event_rows()
        for altered in (rows[:-1], rows+[rows[-1]], rows[:-1]+[{"type": "turn.completed", "usage": {}}]):
            result = provider.parse_stream(wire(altered))
            self.assertFalse(result["stream_valid"])
            self.assertIsNone(result["charged_model_tokens"])
            self.assertIsNone(result["answer"])

    def test_other_native_counter_domain_is_not_silently_accepted(self):
        rows = event_rows()
        rows[-1]["usage"]["cache_write_input_tokens"] = 0
        result = provider.parse_stream(wire(rows))
        self.assertFalse(result["stream_valid"])
        self.assertIsNone(result["usage"])

    def test_boolean_and_impossible_cached_usage_are_refused(self):
        for key, value in (("input_tokens", True), ("cached_input_tokens", 101), ("output_tokens", -1)):
            rows = event_rows()
            rows[-1]["usage"][key] = value
            result = provider.parse_stream(wire(rows))
            self.assertFalse(result["stream_valid"])
            self.assertIsNone(result["charged_model_tokens"])

    def test_malformed_content_consumes_round_with_known_usage(self):
        for answer in ({"disposition": "keep_existing", "assembly": "an undisclosed edit"},
                       {"disposition": "propose", "assembly": ""},
                       {"disposition": "adopt", "assembly": "program"},
                       {"disposition": "keep_existing", "assembly": "", "proof": True}):
            result = provider.parse_stream(wire(event_rows(answer)))
            with self.subTest(answer=answer):
                self.assertTrue(result["stream_valid"])
                self.assertTrue(result["content_rejected_with_known_usage"])
                self.assertEqual(result["charged_model_tokens"], 130)
                self.assertIsNone(result["answer"])

    def test_unfinished_or_retyped_item_invalidates_stream(self):
        original = event_rows()
        unfinished = deepcopy(original)
        unfinished.insert(2, {"type": "item.started", "item": {"id": "left", "type": "reasoning"}})
        retyped = deepcopy(original)
        retyped.insert(2, {"type": "item.started", "item": {"id": "message-0", "type": "reasoning"}})
        for rows in (unfinished, retyped):
            result = provider.parse_stream(wire(rows))
            self.assertFalse(result["stream_valid"])
            self.assertEqual(result["charged_model_tokens"], 130)

    def test_duplicate_json_never_becomes_a_valid_response(self):
        rows = event_rows()
        rows[2]["item"]["text"] = '{"disposition":"propose","disposition":"keep_existing","assembly":""}'
        result = provider.parse_stream(wire(rows))
        self.assertIsNone(result["answer"])
        self.assertTrue(result["content_rejected_with_known_usage"])

    def test_second_thread_or_turn_is_not_a_retry(self):
        for at, extra in ((1, {"type": "thread.started", "thread_id": "another"}),
                          (2, {"type": "turn.started"})):
            rows = event_rows()
            rows.insert(at, extra)
            result = provider.parse_stream(wire(rows))
            self.assertFalse(result["stream_valid"])
            self.assertEqual(result["charged_model_tokens"], 130)

    def test_native_command_disables_tools_and_uses_fresh_state(self):
        argv = provider.command(Path("/selected/native/codex"), Path("/private/cell/round-0"))
        self.assertEqual(argv[0], "/selected/native/codex")
        self.assertIn("--ignore-user-config", argv)
        self.assertIn("--strict-config", argv)
        self.assertIn("--ephemeral", argv)
        settings = [argv[i+1] for i, arg in enumerate(argv[:-1]) if arg == "-c"]
        self.assertIn('web_search="disabled"', settings)
        self.assertTrue(all("features."+name+"=false" in settings for name in provider.DISABLED_FEATURES))
        self.assertFalse(any("mcp_servers" in setting for setting in settings))


if __name__ == "__main__":
    unittest.main()
