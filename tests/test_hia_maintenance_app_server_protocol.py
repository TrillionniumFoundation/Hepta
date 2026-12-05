"""Finite protocol controls; fixtures are not native client or model evidence."""
from copy import deepcopy
import unittest

from tools import hia_maintenance_client_configuration as config
from tools.hia_maintenance_app_server_protocol import Conversation, wire

PROMPT = b"A public calibration fixture.\n"
RESPONSE_SCHEMA = {"type": "object"}


def configuration():
    return {"config": {
        "model": "gpt-6.1-sol", "model_reasoning_effort": "low",
        "model_provider": config.PROVIDER_ID,
        "model_providers": {config.PROVIDER_ID: deepcopy(config.PROVIDER)},
        "approval_policy": "never", "sandbox_mode": "read-only", "web_search": "disabled",
        "mcp_servers": {}, "project_doc_max_bytes": 0,
        "features": {key: False for key in config.DISABLED_FEATURES},
    }}


def thread():
    return {"id": "thread-1", "ephemeral": True, "forkedFromId": None, "parentThreadId": None,
            "preview": "", "turns": [], "modelProvider": config.PROVIDER_ID,
            "model": "gpt-6.1-sol", "reasoningEffort": "low", "cwd": "/tmp/private-fixture"}


def thread_response():
    return {"thread": thread(), "model": "gpt-6.1-sol", "modelProvider": config.PROVIDER_ID,
            "cwd": "/tmp/private-fixture", "approvalPolicy": "never", "reasoningEffort": "low",
            "sandbox": {"type": "readOnly", "networkAccess": False}, "instructionSources": []}


def turn(status):
    return {"id": "turn-1", "status": status, "error": None, "items": [], "itemsView": "notLoaded"}


def counters(input_tokens=10, output_tokens=4):
    return {"totalTokens": input_tokens + output_tokens, "inputTokens": input_tokens,
            "cachedInputTokens": min(3, input_tokens), "cacheWriteInputTokens": min(2, input_tokens),
            "outputTokens": output_tokens, "reasoningOutputTokens": min(2, output_tokens)}


def token_event(total=None):
    total = counters() if total is None else total
    return {"method": "thread/tokenUsage/updated", "params": {
        "threadId": "thread-1", "turnId": "turn-1", "tokenUsage": {
            "total": deepcopy(total), "last": deepcopy(total), "modelContextWindow": 100000}}}


def response(c, number, result):
    return c.receive(wire({"id": number, "result": result}))


def notification(c, method, params, *, timestamp=1700000000000):
    return c.receive(wire({"method": method, "params": params, "emittedAtMs": timestamp}))


def initialized():
    c = Conversation(model="gpt-6.1-sol", cwd="/tmp/private-fixture", prompt=PROMPT,
                     response_schema=RESPONSE_SCHEMA)
    c.start()
    response(c, 0, {"userAgent": "codex-cli fixture"})
    response(c, 5, {"providerId": config.PROVIDER_ID, "providerName": "OpenAI", "required": False,
                    "status": None, "error": None})
    response(c, 2, {"requirements": None})
    return c


def active():
    c = initialized()
    response(c, 1, configuration())
    response(c, 3, thread_response())
    notification(c, "thread/started", {"thread": thread()})
    response(c, 4, {"turn": turn("inProgress")})
    notification(c, "turn/started", {"threadId": "thread-1", "turn": turn("inProgress")})
    return c


def item(c, value, completed):
    method = "item/completed" if completed else "item/started"
    time_field = "completedAtMs" if completed else "startedAtMs"
    return notification(c, method, {"threadId": "thread-1", "turnId": "turn-1",
                                   "item": value, time_field: 1700000000000})


def answer(c, text='{"assembly":null,"reason":"retain"}'):
    user = {"type": "userMessage", "id": "user-1", "clientId": None,
            "content": [{"type": "text", "text": PROMPT.decode(), "text_elements": []}]}
    item(c, user, False)
    item(c, user, True)
    agent = {"type": "agentMessage", "id": "agent-1", "text": "", "phase": "final_answer"}
    item(c, agent, False)
    notification(c, "item/agentMessage/delta", {
        "threadId": "thread-1", "turnId": "turn-1", "itemId": "agent-1", "delta": text})
    agent["text"] = text
    item(c, agent, True)


def finish(c):
    notification(c, "turn/completed", {"threadId": "thread-1", "turn": turn("completed")})
    return c.result(stream_complete=True)


class ProtocolControls(unittest.TestCase):
    def test_official_warning_is_passive_and_keeps_the_same_single_request(self):
        c = active()
        before = deepcopy(c.sent)
        notification(c, "warning", {"threadId": "thread-1", "message": "Public informational fixture."})
        notification(c, "warning", {"threadId": None, "message": "Public process warning."})
        self.assertEqual(c.sent, before)
        self.assertIsNone(c.failure)
        answer(c)
        c.receive(wire(token_event()))
        self.assertTrue(finish(c)["stream_valid"])

    def test_warning_cannot_target_another_thread_or_smuggle_a_server_request(self):
        for value in ({"threadId": "other-thread", "message": "x"},
                      {"threadId": "thread-1", "message": "x", "id": 4},
                      {"threadId": "thread-1", "message": False}):
            with self.subTest(value=value):
                c = active()
                with self.assertRaises(ValueError):
                    notification(c, "warning", value)

    def test_early_warning_binds_to_the_actual_thread_response(self):
        c = initialized()
        response(c, 1, configuration())
        notification(c, "warning", {"threadId": "thread-1", "message": "Public startup fixture."})
        response(c, 3, thread_response())
        self.assertIsNone(c.failure)
        self.assertEqual(c.thread_id, "thread-1")

    def test_explicit_observed_disabled_servers_are_accepted_and_projected(self):
        c = initialized()
        c.disabled_mcp_servers = ("hepta-paper-cloud", "node_repl")
        value = configuration()
        value["config"]["mcp_servers"] = {name: {"enabled": False} for name in c.disabled_mcp_servers}
        response(c, 1, value)
        self.assertEqual(c.pending, 3)
        self.assertEqual(c.configuration["disabled_mcp_servers"], list(c.disabled_mcp_servers))
        self.assertTrue(c.capabilities["mcp_servers"]["exact_requested_value"])

    def test_explicit_disabled_names_cannot_admit_an_enabled_or_implicit_server(self):
        for value in ({"enabled": True}, {}, {"enabled": 0}, {"enabled": "false"}):
            with self.subTest(value=value):
                c = initialized()
                c.disabled_mcp_servers = ("fixture",)
                cfg = configuration()
                cfg["config"]["mcp_servers"] = {"fixture": value}
                with self.assertRaises(ValueError):
                    response(c, 1, cfg)
                self.assertFalse(c.turn_requested)

    def test_additional_and_missing_server_names_are_not_silently_accepted(self):
        for servers in ({}, {"fixture": {"enabled": False}, "new": {"enabled": False}}):
            with self.subTest(servers=servers):
                c = initialized()
                c.disabled_mcp_servers = ("fixture",)
                cfg = configuration()
                cfg["config"]["mcp_servers"] = servers
                with self.assertRaises(ValueError):
                    response(c, 1, cfg)

    def test_cli_disable_flags_are_process_scoped_and_name_bound(self):
        argv = config.configuration_command("/tmp/codex", "gpt-6.1-sol", "/tmp/private-fixture",
            disabled_mcp_servers=["node_repl", "hepta-paper-cloud"])
        self.assertIn("mcp_servers.hepta-paper-cloud.enabled=false", argv)
        self.assertIn("mcp_servers.node_repl.enabled=false", argv)
        self.assertNotIn("--ignore-user-config", argv)
        self.assertEqual(argv[-4:], ["app-server", "--strict-config", "--listen", "stdio://"])

    def test_dotted_path_and_duplicate_name_injection_are_refused(self):
        for names in (["a.enabled"], ["x=x"], ["a", "a"], ["a\nb"], ["*"], [False]):
            with self.subTest(names=names):
                with self.assertRaises(ValueError):
                    config.configuration_command("/tmp/codex", "gpt-6.1-sol", "/tmp/private-fixture",
                                                 disabled_mcp_servers=names)

    def test_new_profile_does_not_relax_other_capabilities_or_policy(self):
        c = initialized()
        c.disabled_mcp_servers = ("fixture",)
        cfg = configuration()
        cfg["config"]["mcp_servers"] = {"fixture": {"enabled": False}}
        cfg["config"]["web_search"] = "live"
        with self.assertRaises(ValueError):
            response(c, 1, cfg)
        self.assertFalse(c.turn_requested)

    def test_complete_fixture_retains_six_projects_five_and_charges_inclusive_once(self):
        c = active()
        answer(c)
        original = wire(token_event())
        c.receive(original)
        r = finish(c)
        self.assertTrue(r["stream_valid"])
        self.assertEqual(r["charged_model_tokens"], 14)
        self.assertEqual(len(r["six_cumulative_counters"]), 6)
        self.assertEqual(len(r["usage"]), 5)
        self.assertEqual(r["usage"]["cache_write_input_tokens"], 2)
        self.assertEqual(r["original_usage_records"][0]["original_text"].encode(), original)
        self.assertEqual(r["answer"], {"assembly": None, "reason": "retain"})
        self.assertEqual([r["id"] for r in c.sent], [0, 5, 2, 1, 3, 4])

    def test_no_thread_or_turn_before_effective_config(self):
        c = initialized()
        self.assertEqual([x["id"] for x in c.sent], [0, 5, 2, 1])
        self.assertFalse(c.turn_requested)

    def test_effective_mcp_merge_fails_before_inference_without_publishing_config(self):
        c = initialized()
        value = configuration()
        value["config"]["mcp_servers"] = {"fixture": {"enabled": True, "env": {"SECRET": "private-fixture"}}}
        with self.assertRaises(ValueError):
            response(c, 1, value)
        r = c.result(stream_complete=True)
        self.assertFalse(c.turn_requested)
        self.assertEqual(r["capability_observations"]["mcp_enabled_counts"]["true"], 1)
        self.assertNotIn("private-fixture", str(r))
        self.assertNotIn("SECRET", str(r))

    def test_managed_policy_conflict_is_not_overridden(self):
        c = initialized()
        c.requirements = {"requirements": {"allowedApprovalPolicies": ["on-request"]}}
        with self.assertRaises(ValueError):
            response(c, 1, configuration())
        self.assertFalse(c.turn_requested)

    def test_provider_retry_change_is_refused_before_thread(self):
        c = initialized()
        value = configuration()
        value["config"]["model_providers"][config.PROVIDER_ID]["request_max_retries"] = 1
        with self.assertRaises(ValueError):
            response(c, 1, value)
        self.assertNotIn(3, c.request_ids)

    def test_exact_current_passive_envelopes(self):
        c = initialized()
        for method in ("remoteControl/status/changed", "account/gatewayOAuth/changed"):
            notification(c, method, {})
        self.assertIsNone(c.failure)

    def test_legacy_wrong_notification_method_is_refused(self):
        c = initialized()
        with self.assertRaises(ValueError):
            notification(c, "remoteControl/statusChanged", {})

    def test_bool_notification_timestamp_is_refused(self):
        c = initialized()
        with self.assertRaises(ValueError):
            notification(c, "account/updated", {}, timestamp=True)

    def test_successful_gateway_probe_required(self):
        c = Conversation(model="gpt-6.1-sol", cwd="/tmp/private-fixture", prompt=PROMPT,
                         response_schema=RESPONSE_SCHEMA)
        c.start()
        response(c, 0, {"userAgent": "fixture"})
        with self.assertRaises(ValueError):
            response(c, 5, {"providerId": config.PROVIDER_ID, "providerName": "OpenAI",
                            "required": True, "status": "notReady", "error": None})
        self.assertFalse(c.turn_requested)

    def test_early_thread_notifications_bind_to_later_original_response(self):
        c = initialized()
        response(c, 1, configuration())
        notification(c, "thread/started", {"thread": thread()})
        notification(c, "thread/status/changed", {"threadId": "thread-1", "status": {"type": "idle"}})
        response(c, 3, thread_response())
        self.assertTrue(c.thread_started)
        self.assertTrue(c.turn_requested)

    def test_thread_configuration_change_blocks_turn(self):
        c = initialized()
        response(c, 1, configuration())
        value = thread_response()
        value["sandbox"]["networkAccess"] = True
        with self.assertRaises(ValueError):
            response(c, 3, value)
        self.assertFalse(c.turn_requested)

    def test_duplicate_response_and_restart_are_refused(self):
        c = active()
        with self.assertRaises(ValueError):
            response(c, 4, {"turn": turn("inProgress")})
        with self.assertRaises(ValueError):
            c.start()

    def test_server_request_is_not_answered(self):
        c = active()
        with self.assertRaises(ValueError):
            c.receive(wire({"id": 81, "method": "item/commandExecution/requestApproval", "params": {}}))
        self.assertEqual(len(c.sent), 6)

    def test_foreign_thread_usage_is_retained_but_not_accepted(self):
        c = active()
        row = token_event()
        row["params"]["threadId"] = "other-thread"
        with self.assertRaises(ValueError):
            c.receive(wire(row))
        self.assertEqual(len(c.original_usage), 1)
        self.assertIsNone(c.result(stream_complete=True)["charged_model_tokens"])

    def test_missing_sixth_counter_is_not_silently_filled(self):
        c = active()
        row = token_event()
        del row["params"]["tokenUsage"]["total"]["cacheWriteInputTokens"]
        with self.assertRaises(ValueError):
            c.receive(wire(row))

    def test_exact_integer_above_javascript_safe_range_is_preserved(self):
        c = active()
        answer(c)
        value = counters(9007199254740993, 7)
        c.receive(wire(token_event(value)))
        r = finish(c)
        self.assertEqual(r["usage"]["input_tokens"], 9007199254740993)
        self.assertIn("9007199254740993", r["original_usage_records"][0]["original_text"])

    def test_bool_usage_and_nonfinite_json_are_refused(self):
        for raw in (wire(token_event({**counters(), "cachedInputTokens": True})),
                    b'{"method":"thread/tokenUsage/updated","params":{"n":NaN}}\n'):
            with self.subTest(raw=raw[:50]):
                c = active()
                with self.assertRaises(ValueError):
                    c.receive(raw)

    def test_duplicate_json_keys_are_refused(self):
        c = active()
        with self.assertRaises(ValueError):
            c.receive(b'{"method":"x","method":"account/updated","params":{}}\n')

    def test_cumulative_usage_is_not_summed(self):
        c = active()
        answer(c)
        c.receive(wire(token_event(counters(5, 2))))
        c.receive(wire(token_event()))
        c.receive(wire(token_event()))
        self.assertEqual(finish(c)["charged_model_tokens"], 14)
        self.assertEqual(len(c.original_usage), 3)

    def test_regressing_usage_cannot_fund_new_attempt(self):
        c = active()
        c.receive(wire(token_event()))
        with self.assertRaises(ValueError):
            c.receive(wire(token_event(counters(5, 2))))
        self.assertIsNone(c.result(stream_complete=True)["charged_model_tokens"])

    def test_zero_default_usage_remains_ambiguous(self):
        c = active()
        answer(c)
        c.receive(wire(token_event(counters(0, 0))))
        r = finish(c)
        self.assertFalse(r["stream_valid"])
        self.assertTrue(r["zero_usage_is_ambiguous"])
        self.assertIsNone(r["charged_model_tokens"])

    def test_missing_usage_cannot_be_reported_as_zero_cost(self):
        c = active()
        answer(c)
        self.assertIsNone(finish(c)["charged_model_tokens"])

    def test_partial_stream_is_not_complete_even_with_terminal_usage(self):
        c = active()
        answer(c)
        c.receive(wire(token_event()))
        finish(c)
        self.assertFalse(c.result(stream_complete=False)["stream_valid"])

    def test_tool_item_is_refused_and_late_usage_still_retained(self):
        c = active()
        with self.assertRaises(ValueError):
            item(c, {"type": "commandExecution", "id": "tool-1"}, False)
        raw = wire(token_event())
        c.retain_after_failure(raw)
        r = c.result(stream_complete=True)
        self.assertEqual(r["original_usage_records"][0]["original_text"].encode(), raw)
        self.assertFalse(r["stream_valid"])

    def test_model_reroute_is_refused_without_new_request(self):
        c = active()
        with self.assertRaises(ValueError):
            notification(c, "model/rerouted", {"threadId": "thread-1", "turnId": "turn-1"})
        self.assertEqual(len(c.sent), 6)

    def test_invalid_json_answer_is_known_cost_content_rejection(self):
        c = active()
        answer(c, "not JSON")
        c.receive(wire(token_event()))
        r = finish(c)
        self.assertTrue(r["stream_valid"])
        self.assertTrue(r["content_rejected_with_known_usage"])
        self.assertEqual(r["charged_model_tokens"], 14)

    def test_completed_agent_text_must_equal_original_deltas(self):
        c = active()
        item(c, {"type": "agentMessage", "id": "a", "text": ""}, False)
        notification(c, "item/agentMessage/delta", {
            "threadId": "thread-1", "turnId": "turn-1", "itemId": "a", "delta": "first"})
        with self.assertRaises(ValueError):
            item(c, {"type": "agentMessage", "id": "a", "text": "different"}, True)

    def test_full_terminal_inventory_cannot_omit_completed_items(self):
        c = active()
        answer(c)
        c.receive(wire(token_event()))
        value = turn("completed")
        value["itemsView"] = "full"
        with self.assertRaises(ValueError):
            notification(c, "turn/completed", {"threadId": "thread-1", "turn": value})

    def test_second_turn_and_foreign_turn_do_not_extend_original_request(self):
        c = active()
        value = turn("inProgress")
        value["id"] = "turn-2"
        with self.assertRaises(ValueError):
            notification(c, "turn/started", {"threadId": "thread-1", "turn": value})


if __name__ == "__main__":
    unittest.main()
