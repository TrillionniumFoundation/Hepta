"""One observable Codex app-server proposal, with no resend or answer repair.

Pure protocol state only. The caller owns the native process and the original
deadline. Configuration and gateway readiness are checked on the connection
that receives the sole turn. Six original cumulative token counters are kept;
the existing five-counter study interface is an explicit projection.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import re

from tools import hia_maintenance_client_configuration as profile

SCHEMA = "hepta.hia.maintenance-app-server-protocol.v1"
UPSTREAM = {
    "commit": "ff6aec96948b70d94983af2641a6b67c94faeff5",
    "common": "c37c4956f1c3cbf21f293ca2aa41a6fec209bcfa",
    "thread": "2e166d5506b10996e2da286feb6082d6b8711340",
    "turn": "f938d179e697fa116666d6673ec249805f6f614e",
    "item": "04f68a3351c765d6c2be8d492b1a3cded43a22bb",
    "thread_data": "5f5bcce4bc581c904edf5c89cb672afd02649ee8",
    "permissions": "fd13791112ce3391801a7507d0ac9126b65ab46e",
    "account": "e1b8e8b2dfead5023a8f267d87cbc07181f38ed0",
    "notification": "ca0e7753f3cb3c007e544b3507881b6cffeecacd",
}
COUNTERS = ("totalTokens", "inputTokens", "cachedInputTokens",
            "cacheWriteInputTokens", "outputTokens", "reasoningOutputTokens")
PROJECTED = ("input_tokens", "cached_input_tokens", "cache_write_input_tokens",
             "output_tokens", "reasoning_output_tokens")
PASSIVE = frozenset(("remoteControl/status/changed", "account/updated",
                     "account/rateLimits/updated", "account/gatewayOAuth/changed",
                     "configWarning"))
DELTA = {
    "item/agentMessage/delta": ("agentMessage", None),
    "item/reasoning/summaryTextDelta": ("reasoning", "summaryIndex"),
    "item/reasoning/summaryPartAdded": ("reasoning", "summaryIndex"),
    "item/reasoning/textDelta": ("reasoning", "contentIndex"),
}


def require(ok, reason):
    if not ok:
        raise ValueError("E_HIA_MAINTENANCE_APP_SERVER: " + reason)


def pin(raw):
    return {"bytes": len(raw), "sha256": sha256(raw).hexdigest()}


def wire(value):
    return profile.encoded(value) + b"\n"


def identifier(value):
    require(type(value) is str and re.fullmatch(r"[A-Za-z0-9_.:-]{1,160}", value),
            "bounded original identifier")
    return value


def nonnegative(value):
    require(type(value) is int and 0 <= value <= (1 << 63) - 1,
            "exact bounded nonnegative integer")
    return value


def usage(value):
    require(type(value) is dict and set(value) == set(COUNTERS),
            "all six original usage counters required")
    for counter in COUNTERS:
        nonnegative(value[counter])
    require(value["totalTokens"] == value["inputTokens"] + value["outputTokens"],
            "original inclusive total differs")
    require(value["cachedInputTokens"] <= value["inputTokens"]
            and value["cacheWriteInputTokens"] <= value["inputTokens"]
            and value["reasoningOutputTokens"] <= value["outputTokens"],
            "usage detail exceeds inclusive count")
    return deepcopy(value)


def safe_capabilities(configuration, *, disabled_mcp_servers=()):
    """No values, credentials, commands, environment values or server names."""
    config = configuration.get("config") if type(configuration) is dict else None
    if type(config) is not dict:
        return {"config_object": False}
    expected = {"approval_policy": "never", "sandbox_mode": "read-only",
                "web_search": "disabled", "mcp_servers": {},
                "project_doc_max_bytes": 0}
    result = {key: {"observed_type": type(config.get(key)).__name__,
                    "exact_requested_value": type(config.get(key)) is type(value)
                    and config.get(key) == value}
              for key, value in expected.items()}
    servers = config.get("mcp_servers")
    result["mcp_servers"]["exact_requested_value"] = profile.disabled_mcp_configuration(
        servers, disabled_mcp_servers)
    if type(servers) is dict:
        result["mcp_server_entries"] = len(servers)
        result["mcp_enabled_counts"] = {
            label: sum(type(row) is dict and row.get("enabled") is state
                       for row in servers.values())
            for label, state in (("true", True), ("false", False), ("unspecified", None))}
        result["mcp_names_sha256"] = sha256(profile.encoded(sorted(servers))).hexdigest()
    return result


class Conversation:
    def __init__(self, *, model, cwd, prompt, response_schema, disabled_mcp_servers=()):
        require(type(model) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", model),
                "explicit model selector")
        require(type(cwd) is str and Path(cwd).is_absolute(), "absolute private cwd")
        require(type(prompt) is bytes and 0 < len(prompt) <= 256 << 10, "bounded original prompt")
        self.prompt = prompt.decode("utf-8", "strict")
        require(type(response_schema) is dict, "registered response schema")
        self.model, self.cwd = model, cwd
        self.disabled_mcp_servers = profile.mcp_names(disabled_mcp_servers)
        self.response_schema = deepcopy(response_schema)
        self.pending, self.request_ids, self.sent = None, set(), []
        self.responses, self.notifications, self.original_usage = [], [], []
        self.configuration, self.capabilities, self.requirements = None, None, None
        self.private_mcp_names = None
        self.gateway, self.thread_id, self.turn_id = None, None, None
        self.thread_started = False
        self.turn_started = False
        self.turn_response = False
        self.turn_completed = None
        self.turn_requested = False
        self.items, self.deltas, self.completed_items = {}, {}, {}
        self.last_total = None
        self.failure = None
        self.lines = 0
        self.deferred = []

    def _request(self, number, method, params=None):
        require(self.failure is None and self.pending is None
                and number not in self.request_ids, "no request resend or concurrent request")
        self.request_ids.add(number)
        self.pending = number
        row = {"id": number, "method": method}
        if params is not None:
            row["params"] = params
        self.sent.append({"id": number, "method": method, "pin": pin(wire(row))})
        return row

    def start(self):
        require(not self.sent, "one original initialization")
        return self._request(0, "initialize", {
            "clientInfo": {"name": "hepta_maintenance_provider", "version": "1"},
            "capabilities": {"experimentalApi": True, "explicitGatewayOauth": True}})

    def receive(self, raw):
        """Return new requests only after their prerequisites passed on this connection."""
        require(self.failure is None, "failed connection cannot resume")
        try:
            require(type(raw) is bytes and raw.endswith(b"\n")
                    and 1 < len(raw) <= (1 << 20), "complete bounded original line")
            self.lines += 1
            require(self.lines <= 4096, "bounded original event count")
            row = profile.strict_json(raw)
            require(type(row) is dict, "RPC object")
            self._retain_usage(row, raw)
            if "id" in row:
                require(set(row) == {"id", "result"} and type(row["id"]) is int
                        and row["id"] == self.pending and type(row["result"]) is dict,
                        "original response, server request, RPC error or duplicate differs")
                number, self.pending = self.pending, None
                self.responses.append({"id": number, "pin": pin(raw)})
                return self._response(number, row["result"])
            require(set(row) in ({"method", "params"}, {"method", "params", "emittedAtMs"})
                    and type(row["method"]) is str and type(row["params"]) is dict,
                    "notification envelope or server request differs")
            if "emittedAtMs" in row:
                nonnegative(row["emittedAtMs"])
            self.notifications.append({"method": row["method"], "pin": pin(raw)})
            self._notification(row["method"], row["params"])
            return []
        except (ValueError, TypeError, UnicodeError, RecursionError) as error:
            self.failure = str(error)
            raise

    def _retain_usage(self, row, raw):
        if type(row) is dict and row.get("method") == "thread/tokenUsage/updated":
            require(len(self.original_usage) < 4096, "bounded original usage records")
            # Text preserves every original integer and its original encoding.
            self.original_usage.append({"pin": pin(raw), "original_text": raw.decode("utf-8")})

    def retain_after_failure(self, raw):
        """Keep late cost evidence without reviving a failed or ambiguous turn."""
        try:
            if type(raw) is bytes and raw.endswith(b"\n") and len(raw) <= 1 << 20:
                self._retain_usage(profile.strict_json(raw), raw)
        except (ValueError, TypeError, UnicodeError, RecursionError):
            pass

    def _response(self, number, result):
        if number == 0:
            require(type(result.get("userAgent")) is str, "initialization response")
            return [{"method": "initialized"}, self._request(5, "account/gatewayOAuth/read")]
        if number == 5:
            require(result.get("providerId") == profile.PROVIDER_ID
                    and result.get("providerName") == "OpenAI"
                    and result.get("required") is False and result.get("status") is None
                    and result.get("error") is None, "normal gateway capability probe differs")
            self.gateway = {"provider_id": result["providerId"], "required": False,
                            "explicit_login_capability_observed": True}
            return [self._request(2, "configRequirements/read")]
        if number == 2:
            self.requirements = result
            return [self._request(1, "config/read", {"includeLayers": False, "cwd": self.cwd})]
        if number == 1:
            self.capabilities = safe_capabilities(result, disabled_mcp_servers=self.disabled_mcp_servers)
            current = result.get("config")
            values = current.get("mcp_servers") if type(current) is dict else None
            if type(values) is dict and all(type(name) is str
                    and re.fullmatch(r"[A-Za-z0-9_-]{1,128}", name) for name in values):
                self.private_mcp_names = sorted(values)
            self.configuration = profile.validate_configuration(result, self.requirements, model=self.model,
                disabled_mcp_servers=self.disabled_mcp_servers)
            return [self._request(3, "thread/start", {
                "model": self.model, "modelProvider": profile.PROVIDER_ID,
                "allowProviderModelFallback": False, "cwd": self.cwd,
                "approvalPolicy": "never", "sandbox": "read-only", "ephemeral": True,
                "environments": [], "experimentalRawEvents": False})]
        if number == 3:
            require(self.configuration is not None and self.gateway is not None,
                    "configuration and ordinary auth readiness must precede thread")
            require(result.get("model") == self.model
                    and result.get("modelProvider") == profile.PROVIDER_ID
                    and result.get("cwd") == self.cwd
                    and result.get("approvalPolicy") == "never"
                    and result.get("reasoningEffort") == "low"
                    and result.get("sandbox") == {"type": "readOnly", "networkAccess": False}
                    and result.get("instructionSources") == [], "actual thread configuration differs")
            self.thread_id = self._thread(result.get("thread"))
            for method, params in self.deferred:
                self._notification(method, params)
            self.deferred = []
            self.turn_requested = True
            return [self._request(4, "turn/start", {
                "threadId": self.thread_id,
                "input": [{"type": "text", "text": self.prompt, "text_elements": []}],
                "environments": [], "outputSchema": self.response_schema})]
        require(number == 4 and self.turn_requested and set(result) == {"turn"}, "sole turn response")
        self._turn(result["turn"], completed=False)
        self.turn_response = True
        return []

    def _thread(self, thread):
        require(type(thread) is dict and thread.get("ephemeral") is True
                and thread.get("forkedFromId") is None and thread.get("parentThreadId") is None
                and thread.get("turns") == [] and thread.get("preview") == ""
                and thread.get("modelProvider") == profile.PROVIDER_ID
                and thread.get("model") in (None, self.model)
                and thread.get("reasoningEffort") in (None, "low")
                and thread.get("cwd") == self.cwd, "one fresh ephemeral thread")
        value = identifier(thread.get("id"))
        require(self.thread_id is None or self.thread_id == value, "original thread identity differs")
        return value

    def _bound(self, params, *, turn=True):
        require(self.thread_id is not None and params.get("threadId") == self.thread_id,
                "original notification thread differs")
        if turn:
            require(self.turn_requested, "turn event before original submission")
            value = identifier(params.get("turnId"))
            if self.turn_id is None:
                self.turn_id = value
            require(self.turn_id == value, "original notification turn differs")

    def _turn(self, turn, *, completed):
        require(type(turn) is dict, "turn object")
        value = identifier(turn.get("id"))
        require(self.turn_id is None or self.turn_id == value, "turn response and events differ")
        self.turn_id = value
        require(turn.get("status") == ("completed" if completed else "inProgress")
                and turn.get("error") is None and type(turn.get("items")) is list,
                "original turn status or items differ")
        view = turn.get("itemsView", "full")
        require(view in ("notLoaded", "summary", "full"), "known turn items view")
        if view == "notLoaded":
            require(turn["items"] == [], "not-loaded turn contains items")
        for item in turn["items"]:
            self._item(item)
            if completed:
                require(item.get("id") in self.completed_items
                        and self.completed_items[item["id"]] == item,
                        "terminal turn item differs from original completed item")
        if completed and view == "full":
            require({item["id"] for item in turn["items"]} == set(self.completed_items),
                    "full terminal item inventory differs")

    def _item(self, item):
        require(type(item) is dict, "item object")
        identifier(item.get("id"))
        kind = item.get("type")
        require(kind in ("userMessage", "agentMessage", "reasoning"), "tool or unreviewed item")
        if kind == "userMessage":
            require(set(item) <= {"type", "id", "clientId", "content"}
                    and item.get("clientId") is None and type(item.get("content")) is list
                    and len(item["content"]) == 1, "sole original user input")
            content = item["content"][0]
            require(type(content) is dict and set(content) <= {"type", "text", "text_elements"}
                    and content.get("type") == "text" and content.get("text") == self.prompt
                    and content.get("text_elements", []) == [], "original prompt bytes differ")
        if kind == "agentMessage":
            require(set(item) <= {"type", "id", "text", "phase", "memoryCitation", "delivery", "questions"}
                    and type(item.get("text")) is str and len(item["text"].encode()) <= 1 << 20
                    and item.get("phase") in (None, "commentary", "final_answer")
                    and item.get("memoryCitation") is None and item.get("questions") is None,
                    "agent message fields differ")
        if kind == "reasoning":
            require(set(item) <= {"type", "id", "summary", "content"}
                    and all(type(item.get(key, [])) is list
                            and all(type(text) is str for text in item.get(key, []))
                            for key in ("summary", "content")), "reasoning item fields differ")
        return kind

    def _notification(self, method, params):
        if method in PASSIVE:
            return
        if method == "warning":
            require(set(params) == {"threadId", "message"}
                    and type(params["message"]) is str
                    and len(params["message"].encode()) <= 16384,
                    "bounded ordinary warning notification")
            target = params["threadId"]
            if target is not None:
                identifier(target)
                if self.thread_id is None:
                    require(3 in self.request_ids and len(self.deferred) < 8,
                            "warning must target the requested new thread")
                    self.deferred.append((method, params))
                    return
                require(target == self.thread_id, "warning targets another thread")
            # A warning carries no requested action. Keep its complete wire pin;
            # never turn warning text into configuration or another request.
            return
        if method in ("thread/started", "thread/status/changed") and self.thread_id is None:
            require(3 in self.request_ids and len(self.deferred) < 8,
                    "bounded notification for the requested new thread")
            self.deferred.append((method, params))
            return
        if method == "thread/started":
            require(3 in self.request_ids and not self.thread_started, "one requested thread notification")
            require(set(params) == {"thread"}, "thread notification fields")
            self._thread(params["thread"])
            self.thread_started = True
            return
        if method in ("thread/status/changed", "thread/closed"):
            self._bound(params, turn=False)
            require(method != "thread/closed" or self.turn_completed is not None,
                    "thread closed before terminal turn")
            return
        if method in ("turn/started", "turn/completed"):
            self._bound(params, turn=False)
            require(self.turn_requested and self.turn_completed is None
                    and set(params) == {"threadId", "turn"}, "sole original turn lifecycle")
            terminal = method == "turn/completed"
            self._turn(params["turn"], completed=terminal)
            if terminal:
                require(self.turn_started, "completion before original turn start")
                self.turn_completed = deepcopy(params["turn"])
            else:
                require(not self.turn_started, "duplicate turn start")
                self.turn_started = True
            return
        self._bound(params)
        if method == "thread/tokenUsage/updated":
            require(set(params) == {"threadId", "turnId", "tokenUsage"}
                    and type(params["tokenUsage"]) is dict
                    and set(params["tokenUsage"]) == {"total", "last", "modelContextWindow"},
                    "complete original token update")
            row = params["tokenUsage"]
            total, last = usage(row["total"]), usage(row["last"])
            if row["modelContextWindow"] is not None:
                nonnegative(row["modelContextWindow"])
            require(all(last[key] <= total[key] for key in COUNTERS), "last usage exceeds total")
            require(self.last_total is None or all(total[key] >= self.last_total[key] for key in COUNTERS),
                    "cumulative usage regressed or reset")
            self.last_total = total
            return
        require(self.turn_started and self.turn_completed is None, "item event outside active original turn")
        if method in ("item/started", "item/completed"):
            time_key = "startedAtMs" if method == "item/started" else "completedAtMs"
            require(set(params) == {"item", "threadId", "turnId", time_key}, "item lifecycle fields")
            nonnegative(params[time_key])
            item = params["item"]
            kind = self._item(item)
            key = item["id"]
            if method == "item/started":
                require(key not in self.items and len(self.items) < 128, "unique bounded original item")
                self.items[key] = kind
            else:
                require(self.items.get(key) == kind and key not in self.completed_items,
                        "completed item lacks original start or is duplicated")
                if kind == "agentMessage" and key in self.deltas:
                    require(self.deltas[key] == item["text"], "original agent deltas differ from completion")
                self.completed_items[key] = deepcopy(item)
            return
        require(method in DELTA, "unreviewed event, reroute, retry or tool request")
        kind, index = DELTA[method]
        key = identifier(params.get("itemId"))
        require(self.items.get(key) == kind and key not in self.completed_items,
                "delta lacks active original item")
        fields = {"threadId", "turnId", "itemId"}
        if index is not None:
            fields.add(index)
            nonnegative(params.get(index))
        if method != "item/reasoning/summaryPartAdded":
            fields.add("delta")
            require(type(params.get("delta")) is str, "original text delta")
        require(set(params) == fields, "delta fields differ")
        if kind == "agentMessage":
            self.deltas[key] = self.deltas.get(key, "") + params["delta"]
            require(len(self.deltas[key].encode()) <= 1 << 20, "bounded original agent text")

    def result(self, *, stream_complete):
        complete = (self.failure is None and stream_complete and self.pending is None
                    and self.thread_started and self.turn_started and self.turn_response
                    and self.turn_completed is not None and set(self.items) == set(self.completed_items)
                    and self.last_total is not None and self.last_total["totalTokens"] > 0)
        totals = deepcopy(self.last_total)
        projection = None if totals is None else dict(zip(PROJECTED, (totals[key] for key in COUNTERS[1:])))
        answer, content_error = None, None
        if complete:
            final = [item for item in self.completed_items.values()
                     if item["type"] == "agentMessage" and item.get("phase") != "commentary"]
            try:
                require(len(final) == 1, "exactly one terminal answer")
                answer = profile.strict_json(final[0]["text"].encode())
                require(type(answer) is dict and set(answer) == {"assembly", "reason"}
                        and (answer["assembly"] is None or type(answer["assembly"]) is str
                             and 1 <= len(answer["assembly"].encode()) <= 65536)
                        and type(answer["reason"]) is str and len(answer["reason"].encode()) <= 4096,
                        "bounded exact proposal or explicit retain")
            except (ValueError, TypeError, UnicodeError, RecursionError) as error:
                answer, content_error = None, str(error)
        return {
            "schema": SCHEMA, "upstream": UPSTREAM,
            "configuration": self.configuration, "capability_observations": self.capabilities,
            "gateway": self.gateway, "requests": deepcopy(self.sent),
            "responses": deepcopy(self.responses), "notifications": deepcopy(self.notifications),
            "original_usage_records": deepcopy(self.original_usage), "six_cumulative_counters": totals,
            "usage": projection, "charged_model_tokens": totals["totalTokens"] if complete else None,
            "stream_valid": bool(complete), "protocol_error": self.failure,
            "answer": answer, "content_error": content_error,
            "content_rejected_with_known_usage": bool(complete and content_error is not None),
            "thread_id": self.thread_id, "turn_id": self.turn_id,
            "turn_start_requests": int(self.turn_requested), "same_process_configuration_required": True,
            "http_request_count_attested": False, "model_weight_attested": False,
            "zero_usage_is_ambiguous": totals is not None and totals["totalTokens"] == 0,
        }
