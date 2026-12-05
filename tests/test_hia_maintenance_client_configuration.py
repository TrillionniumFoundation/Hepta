"""Finite configuration counterexamples. No client, model or credential access."""
from copy import deepcopy
from pathlib import Path
import json
import unittest
from unittest.mock import patch

from tools import hia_maintenance_client_configuration as profile


class ConfigurationControls(unittest.TestCase):
    def fixture(self):
        config = {
            "model": "gpt-6.1-sol", "model_reasoning_effort": "low",
            "model_provider": profile.PROVIDER_ID,
            "model_providers": {profile.PROVIDER_ID: deepcopy(profile.PROVIDER)},
            "features": {key: False for key in profile.DISABLED_FEATURES},
            "approval_policy": "never", "sandbox_mode": "read-only",
            "web_search": "disabled", "mcp_servers": {}, "project_doc_max_bytes": 0,
        }
        return {"config": config, "origins": {}}, {"requirements": None}

    def check(self, config, requirements):
        return profile.validate_configuration(config, requirements, model="gpt-6.1-sol")

    def test_ordinary_profile_preserves_auth_and_does_not_attest_http_count(self):
        config, requirements = self.fixture()
        with patch("builtins.open") as opening:
            observed = self.check(config, requirements)
        opening.assert_not_called()
        self.assertTrue(observed["managed_requirements_preserved"])
        for field in ("credentials_copied", "credential_files_read_by_observer",
                      "home_or_codex_home_changed", "endpoint_override",
                      "http_request_count_attested", "model_weight_attested",
                      "runtime_only_internal_metadata_equivalence"):
            self.assertIs(observed[field], False)
        self.assertEqual(observed["provider"]["request_max_retries"], 0)
        self.assertEqual(observed["provider"]["stream_max_retries"], 0)
        self.assertIs(observed["provider"]["supports_websockets"], False)

    def test_built_in_openai_cannot_silently_replace_requested_profile(self):
        config, requirements = self.fixture()
        config["config"]["model_provider"] = "openai"
        with self.assertRaisesRegex(ValueError, "effective provider differs"):
            self.check(config, requirements)

    def test_each_transport_retry_and_websocket_path_is_refused(self):
        for field, value in (("request_max_retries", 4), ("stream_max_retries", 5),
                             ("supports_websockets", True)):
            with self.subTest(field=field):
                config, requirements = self.fixture()
                config["config"]["model_providers"][profile.PROVIDER_ID][field] = value
                with self.assertRaisesRegex(ValueError, "provider field differs"):
                    self.check(config, requirements)

    def test_unbounded_retry_and_every_original_disabled_feature_are_refused(self):
        for name in profile.DISABLED_FEATURES:
            with self.subTest(feature=name):
                config, requirements = self.fixture()
                config["config"]["features"][name] = True
                with self.assertRaisesRegex(ValueError, "disabled features differ"):
                    self.check(config, requirements)

    def test_exact_zero_and_boolean_types_are_required(self):
        for field, value in (("request_max_retries", False), ("stream_max_retries", "0"),
                             ("supports_websockets", 0), ("requires_openai_auth", 1)):
            with self.subTest(field=field, value=value):
                config, requirements = self.fixture()
                config["config"]["model_providers"][profile.PROVIDER_ID][field] = value
                with self.assertRaisesRegex(ValueError, "provider field differs"):
                    self.check(config, requirements)

    def test_credentials_and_endpoint_values_never_enter_a_projection_or_error(self):
        marker = "private-value-that-must-not-be-published"
        for field in profile.FORBIDDEN_PROVIDER_OVERRIDES:
            with self.subTest(field=field):
                config, requirements = self.fixture()
                config["config"]["model_providers"][profile.PROVIDER_ID][field] = marker
                with self.assertRaises(ValueError) as raised:
                    self.check(config, requirements)
                self.assertNotIn(marker, str(raised.exception))

    def test_extra_header_and_unreviewed_provider_fields_are_refused(self):
        for extra in ({"http_headers": {"version": "0.159.2", "Authorization": "private"}},
                      {"new_transport_mode": False}, {"include_internal_metadata": True},
                      {"stream_idle_timeout_ms": 900000}):
            with self.subTest(extra=list(extra)):
                config, requirements = self.fixture()
                config["config"]["model_providers"][profile.PROVIDER_ID].update(extra)
                with self.assertRaises(ValueError):
                    self.check(config, requirements)

    def test_managed_provider_conflict_is_terminal_without_policy_edits(self):
        config, requirements = self.fixture()
        requirements["requirements"] = {"modelProvider": "openai"}
        original = deepcopy(requirements)
        with self.assertRaisesRegex(ValueError, "managed provider selection conflicts"):
            self.check(config, requirements)
        self.assertEqual(requirements, original)

    def test_matching_managed_definition_remains_required(self):
        config, requirements = self.fixture()
        requirements["requirements"] = {
            "modelProvider": profile.PROVIDER_ID,
            "modelProviders": {profile.PROVIDER_ID: deepcopy(profile.PROVIDER)},
            "featureRequirements": {"unbounded_connection_retries": False},
            "allowedApprovalPolicies": ["never"], "allowedSandboxModes": ["read-only"],
            "allowedWebSearchModes": ["disabled"],
        }
        self.assertEqual(self.check(config, requirements)["managed_provider_requirement"],
                         profile.PROVIDER_ID)
        requirements["requirements"]["modelProviders"][profile.PROVIDER_ID]["request_max_retries"] = 4
        with self.assertRaises(ValueError):
            self.check(config, requirements)

    def test_managed_feature_conflict_and_false_integer_are_refused(self):
        for value in (True, 0, 1, "false"):
            with self.subTest(value=value):
                config, requirements = self.fixture()
                requirements["requirements"] = {
                    "featureRequirements": {"unbounded_connection_retries": value}}
                with self.assertRaises(ValueError):
                    self.check(config, requirements)

    def test_managed_capability_restrictions_are_not_bypassed(self):
        for field in ("allowedApprovalPolicies", "allowedSandboxModes", "allowedWebSearchModes"):
            with self.subTest(field=field):
                config, requirements = self.fixture()
                requirements["requirements"] = {field: []}
                with self.assertRaisesRegex(ValueError, "managed capability restriction conflicts"):
                    self.check(config, requirements)

    def test_missing_read_or_provider_definition_is_not_assumed_safe(self):
        for part in ("requirements", "model_providers", "features"):
            with self.subTest(part=part):
                config, requirements = self.fixture()
                if part == "requirements":
                    del requirements[part]
                else:
                    del config["config"][part]
                with self.assertRaises(ValueError):
                    self.check(config, requirements)

    def test_model_effort_and_capability_drift_are_refused(self):
        changes = (("model", "another-model"), ("model_reasoning_effort", "high"),
                   ("web_search", "live"), ("mcp_servers", {"extra": {}}),
                   ("approval_policy", "on-request"), ("sandbox_mode", "workspace-write"),
                   ("project_doc_max_bytes", True))
        for key, value in changes:
            with self.subTest(key=key):
                config, requirements = self.fixture()
                config["config"][key] = value
                with self.assertRaises(ValueError):
                    self.check(config, requirements)

    def stream(self):
        config, requirements = self.fixture()
        rows = ({"id": 0, "result": {"userAgent": "neutral-fixture"}},
                {"id": 1, "result": config}, {"id": 2, "result": requirements})
        return b"".join(profile.encoded(row) + b"\n" for row in rows)

    def test_three_original_response_ids_form_only_a_configuration_observation(self):
        raw = self.stream()
        observed = profile.projection_from_stream(raw, model="gpt-6.1-sol")
        self.assertEqual(observed["responses"], 3)
        self.assertIs(observed["model_inference_requested"], False)
        self.assertEqual(observed["original_response_stream"]["bytes"], len(raw))

    def test_missing_duplicate_error_and_foreign_response_ids_are_refused(self):
        raw = self.stream()
        bad = (b"\n".join(raw.splitlines()[:-1]) + b"\n",
               raw + raw.splitlines()[1] + b"\n",
               raw.replace(b'"id":2', b'"id":3'),
               raw.replace(b'"id":2', b'"id":true'),
               raw + b'{"id":1,"error":{"code":1,"message":"rejected"}}\n')
        for changed in bad:
            with self.subTest(changed=len(changed)):
                with self.assertRaises(ValueError):
                    profile.projection_from_stream(changed, model="gpt-6.1-sol")

    def test_notifications_and_server_tool_requests_are_not_accepted_as_reads(self):
        for row in ({"method": "thread/started", "params": {}},
                    {"id": 9, "method": "item/commandExecution/requestApproval", "params": {}}):
            with self.subTest(method=row["method"]):
                with self.assertRaises(ValueError):
                    profile.projection_from_stream(self.stream() + profile.encoded(row) + b"\n",
                                                   model="gpt-6.1-sol")

    def test_duplicate_nested_json_nonfinite_and_unbounded_lines_are_refused(self):
        for raw in (b'{"config":{"x":1,"x":2}}', b'{"x":NaN}', b'{"x":Infinity}'):
            with self.subTest(raw=raw):
                with self.assertRaises(ValueError):
                    profile.strict_json(raw)
        with self.assertRaises(ValueError):
            profile.projection_from_stream(b"x" * ((1 << 20) + 1), model="gpt-6.1-sol")

    def test_requested_command_has_no_credential_home_or_endpoint_override(self):
        command = profile.configuration_command("/frozen/codex", "gpt-6.1-sol", Path("/private/observation"))
        self.assertEqual(command[-4:], ["app-server", "--strict-config", "--listen", "stdio://"])
        self.assertEqual(command[0], "/frozen/codex")
        self.assertNotIn("--ignore-user-config", command)
        values = {command[index + 1].split("=", 1)[0]: command[index + 1].split("=", 1)[1]
                  for index, part in enumerate(command[:-1]) if part == "-c"}
        self.assertEqual(values["model_provider"], json.dumps(profile.PROVIDER_ID))
        self.assertEqual(values["features.unbounded_connection_retries"], "false")
        self.assertNotIn("model_providers.openai", values)
        for text in ("CODEX_HOME", "HOME=", "base_url", "env_key", "experimental_bearer_token"):
            self.assertFalse(any(text in argument for argument in command))

    def test_config_requests_cannot_start_a_thread_turn_or_auth_refresh(self):
        requests = profile.configuration_requests("/private/observation/cwd")
        self.assertEqual([row["method"] for row in requests],
                         ["initialize", "initialized", "config/read", "configRequirements/read"])
        self.assertIs(requests[2]["params"]["includeLayers"], False)
        self.assertEqual(requests[2]["params"]["cwd"], "/private/observation/cwd")
        for path in ("relative",):
            with self.assertRaises(ValueError):
                profile.configuration_requests(path)
        with self.assertRaises(ValueError):
            profile.configuration_command("codex", "gpt-6.1-sol", "/private")
        with self.assertRaises(ValueError):
            profile.configuration_command("/frozen/codex", "bad model", "/private")


if __name__ == "__main__":
    unittest.main()
