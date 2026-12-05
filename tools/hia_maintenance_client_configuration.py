"""Frozen ordinary OpenAI client settings for one maintenance attempt.

This module constructs requested settings and validates ordinary config/read
and configRequirements/read responses. It neither changes managed policy nor
opens credentials, changes HOME, starts a client, or submits a model request.
A validated projection is a configuration observation, not an HTTP-count or
model-weight attestation.
"""
from __future__ import annotations

from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import re

SCHEMA = "hepta.hia.maintenance-client-configuration.v1"
PROFILE = "codex-0.159.2-openai-no-resend-v2"
PROVIDER_ID = "hia_maintenance_openai_no_resend_v1"
UPSTREAM_COMMIT = "ff6aec96948b70d94983af2641a6b67c94faeff5"
DISABLED_FEATURES = (
    "shell_tool", "apps", "plugins", "memories", "multi_agent", "browser_use",
    "browser_use_external", "in_app_browser", "computer_use", "image_generation",
    "code_mode", "code_mode_host", "unbounded_connection_retries",
)
FORBIDDEN_PROVIDER_OVERRIDES = (
    "base_url", "model_catalog_url", "env_key", "env_key_instructions",
    "experimental_bearer_token", "auth", "gateway_oauth", "aws", "query_params",
)
PROVIDER = {
    "name": "OpenAI",
    "wire_api": "responses",
    "requires_openai_auth": True,
    "supports_websockets": False,
    "supports_standalone_web_search": True,
    "request_max_retries": 0,
    "stream_max_retries": 0,
    "http_headers": {"version": "0.159.2"},
    "env_http_headers": {
        "OpenAI-Organization": "OPENAI_ORGANIZATION",
        "OpenAI-Project": "OPENAI_PROJECT",
    },
}


def require(ok, message):
    if not ok:
        raise ValueError("E_HIA_MAINTENANCE_CLIENT_CONFIGURATION: " + message)


def encoded(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def strict_json(raw):
    def unique(pairs):
        out = {}
        for key, value in pairs:
            require(key not in out, "duplicate JSON key")
            out[key] = value
        return out

    def nonfinite(_value):
        raise ValueError("E_HIA_MAINTENANCE_CLIENT_CONFIGURATION: nonfinite JSON")

    require(type(raw) is bytes and 0 < len(raw) <= 16 << 20,
            "complete bounded original JSON bytes")
    return json.loads(raw, object_pairs_hook=unique, parse_constant=nonfinite)


def toml_value(value):
    if type(value) in (str, bool, int):
        return json.dumps(value, ensure_ascii=True, allow_nan=False)
    require(type(value) is dict and all(type(key) is str for key in value),
            "closed TOML value types")
    return "{" + ", ".join(json.dumps(key) + " = " + toml_value(item)
                          for key, item in value.items()) + "}"


def retry_settings():
    """These extend the catalog; built-in openai cannot be overridden."""
    return {
        "model_provider": toml_value(PROVIDER_ID),
        "model_providers." + PROVIDER_ID: toml_value(PROVIDER),
        "features.unbounded_connection_retries": "false",
    }


def mcp_names(value):
    require(type(value) in (tuple, list) and len(value) <= 64
            and all(type(name) is str and re.fullmatch(r"[A-Za-z0-9_-]{1,128}", name)
                    for name in value) and len(set(value)) == len(value),
            "bounded unique observed MCP names without dotted-path injection")
    return tuple(sorted(value))


def disabled_mcp_configuration(value, names):
    names = mcp_names(names)
    return (type(value) is dict and set(value) == set(names)
            and all(type(row) is dict and row.get("enabled") is False for row in value.values()))


def configuration_command(binary, model, output, *, disabled_mcp_servers=()):
    output = Path(output)
    require(Path(binary).is_absolute() and output.is_absolute(),
            "absolute frozen client and private observation output")
    require(type(model) is str and re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.:-]{0,127}", model),
            "one explicit model selector")
    settings = {
        "model": toml_value(model),
        "approval_policy": '"never"',
        "sandbox_mode": '"read-only"',
        "web_search": '"disabled"',
        "mcp_servers": "{}",
        "project_doc_max_bytes": "0",
        "model_reasoning_effort": '"low"',
        "sqlite_home": toml_value(str(output / "state")),
        "log_dir": toml_value(str(output / "logs")),
    }
    settings.update(retry_settings())
    settings.update({"features." + name: "false" for name in DISABLED_FEATURES})
    # Ordinary TOML merge preserves lower-layer entries when given an empty
    # table. Explicitly disable only the frozen observed names for this process.
    # Do not write user configuration or replace managed policy.
    settings.update({"mcp_servers." + name + ".enabled": "false"
                     for name in mcp_names(disabled_mcp_servers)})
    argv = [str(binary)]
    for key, value in settings.items():
        argv.extend(("-c", key + "=" + value))
    return [*argv, "app-server", "--strict-config", "--listen", "stdio://"]


def configuration_requests(cwd):
    cwd = Path(cwd)
    require(cwd.is_absolute(), "absolute configuration cwd")
    return (
        {"id": 0, "method": "initialize", "params": {
            "clientInfo": {"name": "hepta_maintenance_configuration",
                           "version": "1"},
            "capabilities": {"experimentalApi": True},
        }},
        {"method": "initialized"},
        {"id": 1, "method": "config/read",
         "params": {"includeLayers": False, "cwd": str(cwd)}},
        {"id": 2, "method": "configRequirements/read"},
    )


def _provider(value):
    require(type(value) is dict, "selected provider definition")
    for key, expected in PROVIDER.items():
        actual = value.get(key)
        require(type(actual) is type(expected) and actual == expected,
                "selected provider field differs: " + key)
    for key in FORBIDDEN_PROVIDER_OVERRIDES:
        require(value.get(key) is None, "credential or endpoint override is not the frozen ordinary profile")
    require(value.get("include_internal_metadata") is None
            or value.get("include_internal_metadata") is False,
            "runtime-only internal metadata is not a configurable equivalence")
    require(value.get("stream_idle_timeout_ms") is None
            and value.get("websocket_connect_timeout_ms") is None,
            "ordinary timeout defaults must remain unchanged")
    known = set(PROVIDER) | set(FORBIDDEN_PROVIDER_OVERRIDES) | {
        "include_internal_metadata", "stream_idle_timeout_ms", "websocket_connect_timeout_ms",
    }
    require(set(value) <= known, "unreviewed provider fields")
    return deepcopy(PROVIDER)


def validate_configuration(config_response, requirements_response, *, model, disabled_mcp_servers=()):
    require(type(config_response) is dict and type(requirements_response) is dict,
            "two complete original read responses")
    config = config_response.get("config")
    require(type(config) is dict and config.get("model_provider") == PROVIDER_ID,
            "effective provider differs; respect managed selection and do not submit")
    definitions = config.get("model_providers")
    require(type(definitions) is dict, "effective provider catalog")
    provider = _provider(definitions.get(PROVIDER_ID))
    require(config.get("model") == model and config.get("model_reasoning_effort") == "low",
            "effective model or reasoning effort differs")
    require(config.get("approval_policy") == "never"
            and config.get("sandbox_mode") == "read-only"
            and config.get("web_search") == "disabled"
            and disabled_mcp_configuration(config.get("mcp_servers"), disabled_mcp_servers)
            and type(config.get("project_doc_max_bytes")) is int
            and config["project_doc_max_bytes"] == 0,
            "effective requested capability restrictions differ")
    features = config.get("features")
    require(type(features) is dict and all(features.get(key) is False for key in DISABLED_FEATURES),
            "effective disabled features differ")
    require("requirements" in requirements_response, "managed requirements response absent")
    requirements = requirements_response["requirements"]
    require(requirements is None or type(requirements) is dict,
            "managed requirements response shape")
    requirements = requirements or {}
    selected = requirements.get("modelProvider")
    require(selected is None or selected == PROVIDER_ID,
            "managed provider selection conflicts; do not alter policy")
    required_definitions = requirements.get("modelProviders")
    require(required_definitions is None or type(required_definitions) is dict,
            "managed provider definitions shape")
    if required_definitions and PROVIDER_ID in required_definitions:
        _provider(required_definitions[PROVIDER_ID])
    required_features = requirements.get("featureRequirements")
    require(required_features is None or type(required_features) is dict,
            "managed feature requirements shape")
    required_features = required_features or {}
    require(all(type(value) is bool for value in required_features.values()),
            "managed feature requirements must be exact booleans")
    require(all(required_features.get(key) is None or required_features[key] is False
                for key in DISABLED_FEATURES),
            "managed feature requirement conflicts; do not alter policy")
    for field, required in (("allowedApprovalPolicies", "never"),
                            ("allowedSandboxModes", "read-only"),
                            ("allowedWebSearchModes", "disabled")):
        permitted = requirements.get(field)
        require(permitted is None or type(permitted) is list
                and all(type(item) is str for item in permitted) and required in permitted,
                "managed capability restriction conflicts; do not alter policy")
    return {
        "schema": SCHEMA, "profile": PROFILE, "upstream_commit": UPSTREAM_COMMIT,
        "model": model, "reasoning_effort": "low", "provider_id": PROVIDER_ID,
        "provider": provider, "disabled_features": list(DISABLED_FEATURES),
        "disabled_mcp_servers": list(mcp_names(disabled_mcp_servers)),
        "mcp_disable_semantics_source": "4b627edc7769cdbe3c20e8903bb06234b9f6f8b5",
        "mcp_toml_merge_source": "ef67c26f72bbfac3f752dfa3c62a3f5a0d85a2eb",
        "managed_provider_requirement": selected,
        "managed_requirements_preserved": True,
        "credential_files_read_by_observer": False,
        "credentials_copied": False, "home_or_codex_home_changed": False,
        "endpoint_override": False, "runtime_only_internal_metadata_equivalence": False,
        "http_request_count_attested": False, "model_weight_attested": False,
    }


def projection_from_stream(raw, *, model, disabled_mcp_servers=()):
    require(type(raw) is bytes and len(raw) <= 16 << 20, "bounded original response stream")
    responses = {}
    lines = raw.splitlines()
    require(1 <= len(lines) <= 4096, "bounded response line count")
    for line in lines:
        require(0 < len(line) <= 1 << 20, "bounded complete response line")
        value = strict_json(line)
        require(type(value) is dict, "response object")
        if "id" in value:
            key = value["id"]
            require(type(key) is int and key in (0, 1, 2)
                    and key not in responses and set(value) == {"id", "result"},
                    "original response identity, errors, or duplicate response")
            require(type(value["result"]) is dict, "result object")
            responses[key] = value["result"]
        else:
            # Configuration reads need no thread, turn, tool, auth, or server-request traffic.
            require(False, "unexpected server notification or request")
    require(set(responses) == {0, 1, 2}, "all original configuration responses required")
    projection = validate_configuration(responses[1], responses[2], model=model,
                                        disabled_mcp_servers=disabled_mcp_servers)
    return {
        "projection": projection,
        "original_response_stream": {"bytes": len(raw), "sha256": sha256(raw).hexdigest()},
        "responses": 3, "model_inference_requested": False,
    }
