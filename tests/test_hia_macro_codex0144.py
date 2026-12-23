
"""Authored protocol controls; none of these fixtures is real model evidence."""
from __future__ import annotations
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch
ROOT = Path(__file__).resolve().parents[1]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))
from tools import hia_macro_codex0144_exec_adapter as a
from tools import hia_macro_codex0144_provider as p
from tools import hia_macro_exec_adapter as old_adapter
from tools.hia_agent_codex_transport import checked_usage as old_usage
from tools.hia_macro_multistep_provider import RESPONSE_SCHEMA, INSTRUCTION, SCHEMA as REQUEST_SCHEMA, encoded
FEATURES = ROOT / "tests/fixtures/codex0144/features-requested.txt"
FEATURE_SHA = "a5bb16b60fb62e271f13544c9caa05eae4e658e85ae6476e2ddd1cc49bd01463"
USAGE = {"input_tokens": 20, "cached_input_tokens": 4, "output_tokens": 10, "reasoning_output_tokens": 6}


def config(root="/private/campaign"):
    return {"schema": a.CONFIG_SCHEMA, "profile": a.PROFILE, "official_source_commit": a.SOURCE_COMMIT,
        "campaign_root": root, "task_ids": ["task"], "model": a.MODEL, "reasoning_effort": a.EFFORT,
        "real_cli": {"path": "/private/native/codex", "sha256": a.CLI_SHA256, "bytes": a.CLI_BYTES},
        "host_dependency_identity": {"path": "/private/native/codex-code-mode-host",
            "sha256": a.HOST_SHA256, "bytes": a.HOST_BYTES},
        "disabled_features": list(a.DISABLED_FEATURES), "enabled_dependencies": list(a.ENABLED_DEPENDENCIES),
        "registered_startup_warnings": [], "response_schema_sha256": sha256(encoded(RESPONSE_SCHEMA) + b"\n").hexdigest(),
        "adapter_module_sha256": sha256((ROOT / "tools/hia_macro_codex0144_exec_adapter.py").read_bytes()).hexdigest(),
        "feature_list_sha256": FEATURE_SHA}


def binding(root):
    c = config(str(root)); raw = FEATURES.read_bytes()
    return {"schema": a.BINDING_SCHEMA, "profile": a.PROFILE,
        "launcher": {"path": str(root / "launcher"), "sha256": "b" * 64, "bytes": 100},
        "underlying_cli": deepcopy(c["real_cli"]), "configuration": c,
        "feature_observation": {"raw_sha256": FEATURE_SHA, "raw_bytes": len(raw), "raw_utf8": raw.decode(),
            "rows": a.feature_observation(raw),
            "scope": "metadata command only; not model tool-inventory attestation"},
        "known_residual_capabilities": list(a.RESIDUAL_CAPABILITIES),
        "equivalent_to_original_49_feature_policy": False, "complete_capability_isolation_attested": False}


def rows(*, usage=USAGE, text='{"assembly":"hia-asm.v1"}'):
    return [{"type": "thread.started", "thread_id": "fixture"}, {"type": "turn.started"},
        {"type": "item.completed", "item": {"id": "r", "type": "reasoning", "text": "fixture reasoning"}},
        {"type": "item.completed", "item": {"id": "a", "type": "agent_message", "text": text}},
        {"type": "turn.completed", "usage": deepcopy(usage)}]


def stream(values):
    return b"".join(encoded(x) + b"\n" for x in values)


class CurrentAdapterTests(unittest.TestCase):
    def test_original_observation_bytes_and_namespace(self):
        raw = FEATURES.read_bytes()
        self.assertEqual(sha256(raw).hexdigest(), FEATURE_SHA)
        observed = a.feature_observation(raw)
        self.assertEqual(len(observed), 92)
        self.assertFalse(observed["apps"]["enabled"])
        self.assertTrue(observed["code_mode_host"]["enabled"])

    def test_all_49_original_names_have_explicit_unique_classification(self):
        original = set(old_adapter.LEGACY_DISABLED_FEATURES) | {"skip_host_skill_discovery"}
        self.assertEqual(set(a.ORIGINAL_49), original)
        self.assertEqual(len(a.ORIGINAL_49), 49)
        self.assertEqual(len(a.SUPPORTED_ORIGINAL_FEATURES), 30)
        self.assertEqual(len(original - set(a.SUPPORTED_ORIGINAL_FEATURES)), 19)
        self.assertNotIn("view_image", a.CURRENT_STAGES)
        self.assertTrue(any("view_image" in value for value in a.RESIDUAL_CAPABILITIES))


    def test_missing_extra_duplicate_stage_boolean_and_enable_drift_refuse(self):
        raw = FEATURES.read_bytes()
        variants = [raw.split(b"\n", 1)[1], raw + b"future_tools stable false\n",
            raw + raw.splitlines()[0] + b"\n", raw.replace(b"removed", b"stable", 1),
            raw.replace(b"false", b"maybe", 1)]
        for name, old, new in ((b"apps ", b"false", b"true"), (b"code_mode_host ", b"true", b"false")):
            variants.append(b"\n".join(
                (line.rsplit(old, 1)[0] + new if line.startswith(name) else line)
                for line in raw.splitlines()) + b"\n")
        for value in variants:
            with self.subTest(value=value[:70]), self.assertRaises(ValueError):
                a.feature_observation(value)

    def test_exact_current_argv_preserves_owner_model_and_read_only(self):
        c = config(); root = Path(c["campaign_root"]) / "provider-task-ndu-1"
        command = p.command("/private/launcher", a.MODEL, a.EFFORT, root)
        actual, admitted = a.adapt(command[1:], root / "cwd", c)
        self.assertEqual(admitted, root)
        self.assertEqual(actual[:8], [c["real_cli"]["path"], *command[1:8]])
        self.assertIn("--strict-config", actual)
        self.assertIn("--ignore-user-config", actual)
        for token in ("--ignore-rules", "--dangerously-bypass-approvals-and-sandbox",
                "features.view_image=false", "features.skip_host_skill_discovery=true",
                "skills.bundled.enabled=false"):
            self.assertNotIn(token, actual)
        self.assertIn("features.code_mode_host=true", actual)
        self.assertEqual(actual[-1], "-")

    def test_legacy_cannot_be_silently_reused(self):
        with self.assertRaises(ValueError):
            old_adapter.restrictions(config())
        c = config(); c["schema"] = "hepta.hia.explicit-codex-launch-config.v3"
        with self.assertRaises(ValueError):
            a.restrictions(c)

    def test_argv_mutation_path_escape_and_extra_round_refuse(self):
        c = config(); root = Path(c["campaign_root"]) / "provider-task-ndu-1"
        argv = p.command("/private/launcher", a.MODEL, a.EFFORT, root)[1:]
        variants = [argv + ["--resume"], [x.replace("read-only", "workspace-write") for x in argv],
            [x.replace(a.MODEL, "different-model") for x in argv],
            [x.replace('"xhigh"', '"low"') for x in argv],
            [x.replace(str(root / "response-schema.json"), "/outside/schema.json") for x in argv]]
        for value in variants:
            with self.subTest(value=value), self.assertRaises(ValueError):
                a.adapt(value, root / "cwd", c)
        for bad_root in (root.with_name("provider-task-ndu-4"), Path("/outside/provider-task-ndu-1"), root / "nested"):
            with self.subTest(path=str(bad_root)), self.assertRaises(ValueError):
                a.adapt(p.command("/private/launcher", a.MODEL, a.EFFORT, bad_root)[1:], bad_root / "cwd", c)

    def test_config_unknown_fields_wrong_model_warning_hash_and_matrix_refuse(self):
        variants = []
        for key, value in (("future", True), ("model", "other"), ("reasoning_effort", "low"),
                ("registered_startup_warnings", ["ignore this"]), ("disabled_features", []),
                ("task_ids", ["task", "task"]), ("campaign_root", "/private/../elsewhere"),
                ("feature_list_sha256", "missing")):
            c = config(); c[key] = value; variants.append(c)
        c = config(); c["real_cli"]["sha256"] = "0" * 64; variants.append(c)
        c = config(); c["host_dependency_identity"]["bytes"] += 1; variants.append(c)
        for c in variants:
            with self.subTest(config=c), self.assertRaises(ValueError):
                a.validate_config(c)


class CurrentUsageTests(unittest.TestCase):
    def test_current_original_four_fields_preserved_without_synthesized_counter(self):
        result = p.parse_stream(stream(rows()))
        self.assertTrue(result["stream_valid"])
        self.assertEqual(result["usage"], USAGE)
        self.assertEqual(result["charged_model_tokens"], 36)
        self.assertNotIn("cache_write_input_tokens", result["usage"])
        self.assertIsNone(result["usage_scope"]["cache_write_input_tokens"])
        self.assertIsNone(result["usage_scope"]["billed_cost"])
        self.assertFalse(result["usage_scope"]["complete_billing_or_underlying_usage_attested"])
        with self.assertRaises(ValueError):
            old_usage(USAGE)

    def test_missing_extra_boolean_negative_overflow_and_ambiguous_zero_refuse(self):
        cases = []
        for name in USAGE:
            missing = dict(USAGE); del missing[name]; cases.append(missing)
            for value in (True, -1, 1 << 63):
                invalid = dict(USAGE); invalid[name] = value; cases.append(invalid)
        cases += [{**USAGE, "cache_write_input_tokens": 0}, {**USAGE, "cached_input_tokens": 21},
            {name: 0 for name in USAGE}, {**USAGE, "input_tokens": 0}, {**USAGE, "output_tokens": 0}]
        for usage in cases:
            with self.subTest(usage=usage):
                result = p.parse_stream(stream(rows(usage=usage)))
                self.assertFalse(result["stream_valid"])
                self.assertIsNone(result["charged_model_tokens"])
                self.assertIsNone(result["usage"])


    def test_tool_item_refuses_even_with_later_known_usage_and_preserves_cost(self):
        for kind in ("command_execution", "file_change", "mcp_tool_call", "web_search",
                "view_image", "image_generation", "future_tool"):
            values = rows()
            values.insert(2, {"type": "item.started", "item": {"id": "tool", "type": kind}})
            result = p.parse_stream(stream(values))
            self.assertFalse(result["stream_valid"])
            self.assertEqual(result["charged_model_tokens"], 36)
            self.assertIsNone(result["answer"])

    def test_missing_multiple_or_unknown_events_do_not_qualify(self):
        values = rows()
        for invalid in (values[:-1], values + [values[-1]],
                values[:2] + [{"type": "future_event"}] + values[2:]):
            self.assertFalse(p.parse_stream(stream(invalid))["stream_valid"])
        self.assertIsNone(p.parse_stream(stream(values + [values[-1]]))["charged_model_tokens"])

    def test_bad_answer_retains_settled_usage_without_repair(self):
        for answer in ('not JSON', '{"assembly":"x","extra":1}', '{"assembly":""}'):
            result = p.parse_stream(stream(rows(text=answer)))
            self.assertTrue(result["stream_valid"])
            self.assertTrue(result["content_rejected_with_known_usage"])
            self.assertEqual(result["charged_model_tokens"], 36)
            self.assertIsNone(result["answer"])

    def test_duplicate_json_key_refuses(self):
        raw = stream(rows()).replace(b'"input_tokens":20', b'"input_tokens":20,"input_tokens":20')
        result = p.parse_stream(raw)
        self.assertFalse(result["stream_valid"])
        self.assertIsNone(result["charged_model_tokens"])


class Evidence:
    def __init__(self):
        self.originals = {}
    def put(self, value, binary=False):
        raw = value if binary else encoded(value)
        key = sha256(raw).hexdigest()
        self.originals[key] = raw
        return key


class CurrentOwnershipTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.binding = binding(self.root)
        self.identity_values = {v["path"]: v for v in (
            self.binding["launcher"], self.binding["underlying_cli"],
            self.binding["configuration"]["host_dependency_identity"])}
        self.identities = patch.object(p, "identity", side_effect=lambda path: deepcopy(self.identity_values[str(path)]))
        self.identities.start(); self.addCleanup(self.identities.stop)
        self.access = patch.object(p.os, "access", return_value=True)
        self.access.start(); self.addCleanup(self.access.stop)
        self.evidence = Evidence()
        self.request = {"schema": REQUEST_SCHEMA, "instruction": INSTRUCTION, "response_schema": RESPONSE_SCHEMA,
            "task": {"id": "fixture"}}
        self.raw = stream(rows())
        self.launch_mutator = lambda value: value
        self.process_mutator = lambda value: value

    def provider(self, binding_value=None):
        return p.CurrentStructuredProvider(self.binding["launcher"]["path"], a.MODEL,
            launcher_binding=self.binding if binding_value is None else binding_value)

    def fake_owned_transport(self, argv, cwd, output, *, input_bytes, wall_seconds, on_line):
        output.mkdir()
        original = {"stdin.raw": input_bytes, "stdout.raw": self.raw, "stderr.raw": b""}
        for name, raw in original.items():
            (output / name).write_bytes(raw)
        process = {"argv": argv, "cwd": str(cwd), "pid": 1234, "wall_ns": 1000, "returncode": 0,
            "status": "exited", "cleanup_confirmed": True, "leader_reaped": True, "streams_complete": True,
            "files": {name: {"bytes": len(raw), "sha256": sha256(raw).hexdigest()} for name, raw in original.items()}}
        c = self.binding["configuration"]
        actual, _ = a.adapt(argv[1:], cwd, c)
        launch = {"schema": a.RECEIPT_SCHEMA, "profile": a.PROFILE, "official_source_commit": a.SOURCE_COMMIT,
            "incoming_argv": argv, "actual_exec_argv": actual, "cwd": str(cwd),
            "actual_cli": self.binding["underlying_cli"], "adapter_sha256": self.binding["launcher"]["sha256"],
            "adapter_path": self.binding["launcher"]["path"], "adapter_module_sha256": c["adapter_module_sha256"],
            "host_dependency_observation": c["host_dependency_identity"], "capability_restrictions": a.restrictions(c),
            "registered_feature_list_sha256": c["feature_list_sha256"],
            "pid_before_exec": 1234, "pgid_before_exec": 1234, "sid_before_exec": 1234,
            "network_permissions_or_auth_files_modified": False, "new_process_group_created_by_adapter": False,
            "complete_capability_isolation_attested": False, "equivalent_to_original_49_feature_policy": False,
            "known_residual_capabilities": list(a.RESIDUAL_CAPABILITIES)}
        (output.parent / "LAUNCH-ADAPTER.json").write_bytes(encoded(self.launch_mutator(launch)))
        return self.process_mutator(process)

    def invoke(self, provider, round_number=1, tokens=100):
        with patch.object(p, "run_owned", side_effect=self.fake_owned_transport) as run:
            result = provider.invoke(self.request, self.evidence,
                self.root / ("provider-task-ndu-" + str(round_number)),
                remaining_wall_ns=180_000_000_000, remaining_tokens=tokens)
        return result, run.call_count


    def test_authored_complete_receipt_reconciles_without_authentication_or_billing_claim(self):
        provider = self.provider()
        result, calls = self.invoke(provider)
        self.assertEqual(calls, 1)
        self.assertEqual(result["status"], "completed")
        self.assertFalse(result["original_receipts_authenticated"])
        self.assertIsNone(result["billed_cost"])
        self.assertIsNone(result["model_http_request_count"])
        self.assertEqual(p.verify_receipt(result, self.evidence.originals, provider.description()), self.request)

    def test_no_bare_provider_or_legacy_binding_fallback(self):
        with self.assertRaises(ValueError):
            p.CurrentStructuredProvider(self.binding["launcher"]["path"], a.MODEL)
        bad = deepcopy(self.binding); bad["schema"] = "hepta.hia.explicit-codex-binding.v2"
        with self.assertRaises(ValueError):
            self.provider(bad)

    def test_authored_feature_rows_or_residual_scope_cannot_hide_originals(self):
        for mutate in (
                lambda b: b["feature_observation"]["rows"].pop("apps"),
                lambda b: b.__setitem__("known_residual_capabilities", []),
                lambda b: b.__setitem__("equivalent_to_original_49_feature_policy", True),
                lambda b: b["feature_observation"].__setitem__("raw_utf8", FEATURES.read_text() + "\n")):
            bad = deepcopy(self.binding); mutate(bad)
            with self.assertRaises(ValueError):
                self.provider(bad)

    def test_unknown_usage_freezes_later_attempt_without_new_owner(self):
        self.raw = stream(rows()[:-1])
        provider = self.provider()
        first, calls = self.invoke(provider)
        self.assertEqual((first["status"], calls), ("failed", 1))
        self.assertIsNone(first["charged_model_tokens"])
        second, calls = self.invoke(provider, 2)
        self.assertEqual((second["status"], calls), ("not_attempted", 0))
        self.assertFalse((self.root / "provider-task-ndu-2").exists())

    def test_tool_and_overbudget_attempts_preserve_spent_cost_and_freeze(self):
        values = rows()
        values.insert(2, {"type": "item.started", "item": {"id": "x", "type": "view_image"}})
        self.raw = stream(values)
        provider = self.provider()
        first, _ = self.invoke(provider, tokens=1)
        self.assertEqual(first["status"], "failed")
        self.assertEqual(first["charged_model_tokens"], 36)
        second, calls = self.invoke(provider, 2)
        self.assertEqual((second["status"], calls), ("not_attempted", 0))

    def test_transport_exception_keeps_unsettled_marker(self):
        provider = self.provider()
        with patch.object(p, "run_owned", side_effect=OSError("authored transport failure")) as run:
            with self.assertRaises(OSError):
                provider.invoke(self.request, self.evidence, self.root / "provider-task-ndu-1",
                    remaining_wall_ns=180_000_000_000, remaining_tokens=100)
            self.assertEqual(run.call_count, 1)
        self.assertEqual(provider.blocked_reason, "original_provider_attempt_receipts_unsettled")
        second, calls = self.invoke(provider, 2)
        self.assertEqual((second["status"], calls), ("not_attempted", 0))

    def test_changed_original_session_identity_fails_receipt_and_replay(self):
        self.launch_mutator = lambda value: {**value, "sid_before_exec": 999}
        provider = self.provider()
        result, _ = self.invoke(provider)
        self.assertEqual(result["status"], "failed")
        self.assertFalse(result["launcher_admitted"])
        p.verify_receipt(result, self.evidence.originals, provider.description())
        forged = deepcopy(result); forged["launcher_admitted"] = True
        with self.assertRaises(ValueError):
            p.verify_receipt(forged, self.evidence.originals, provider.description())

    def test_uncertain_cleanup_cannot_qualify_known_usage(self):
        self.process_mutator = lambda value: {**value, "cleanup_confirmed": False}
        result, _ = self.invoke(self.provider())
        self.assertEqual(result["status"], "failed")
        self.assertEqual(result["charged_model_tokens"], 36)
        self.assertFalse(result["recoverable_content_rejection"])

    def test_restart_same_output_cannot_create_replacement_owner(self):
        result, _ = self.invoke(self.provider())
        self.assertEqual(result["status"], "completed")
        with patch.object(p, "run_owned") as run, self.assertRaises(FileExistsError):
            self.provider().invoke(self.request, self.evidence, self.root / "provider-task-ndu-1",
                remaining_wall_ns=180_000_000_000, remaining_tokens=100)
        run.assert_not_called()

    def test_original_budget_ceiling_is_not_silently_enlarged(self):
        for wall, tokens in ((180_000_000_001, 100), (1000, 32769), (True, 100), (1000, True)):
            with patch.object(p, "run_owned") as run, self.assertRaises(ValueError):
                self.provider().invoke(self.request, self.evidence, self.root / "provider-task-ndu-1",
                    remaining_wall_ns=wall, remaining_tokens=tokens)
            run.assert_not_called()

    def test_preproposal_current_selector_is_explicit_and_matrix_still_closed(self):
        from types import SimpleNamespace
        from tools import hia_macro_preproposal as boundary
        provider = boundary.select_provider(self.binding["launcher"]["path"], a.MODEL, self.binding,
            "codex-0.144.1")
        self.assertIsInstance(provider, p.CurrentStructuredProvider)
        output = boundary.provider_output_path(provider, {"task": {"id": "task"}},
            {"generation": 1}, "ndu", SimpleNamespace(root=self.root))
        self.assertEqual(output, self.root / "provider-task-ndu-1")
        with self.assertRaises(ValueError):
            boundary.select_provider(self.binding["launcher"]["path"], a.MODEL, self.binding)
        with self.assertRaises(ValueError):
            boundary.select_provider(self.binding["launcher"]["path"], a.MODEL, self.binding, "future-profile")
        with self.assertRaises(ValueError):
            boundary.provider_output_path(provider, {"task": {"id": "other"}},
                {"generation": 1}, "ndu", SimpleNamespace(root=self.root))

    def test_preproposal_rejects_a_fixture_claiming_current_binding(self):
        from types import SimpleNamespace
        from tools import hia_macro_preproposal as boundary
        fake = SimpleNamespace(launcher_binding=self.binding)
        with self.assertRaises(ValueError):
            boundary.provider_output_path(fake, {"task": {"id": "task"}},
                {"generation": 1}, "ndu", SimpleNamespace(root=self.root))


    def test_current_source_drift_prevents_dispatch(self):
        provider = self.provider()
        altered = deepcopy(provider.source_identity)
        altered["tools/hia_macro_codex0144_provider.py"]["sha256"] = "0" * 64
        with patch.object(p, "source_inventory", return_value=altered), patch.object(p, "run_owned") as run:
            with self.assertRaises(ValueError):
                provider.invoke(self.request, self.evidence, self.root / "provider-task-ndu-1",
                    remaining_wall_ns=180_000_000_000, remaining_tokens=100)
            run.assert_not_called()

    def test_current_source_drift_after_original_attempt_retains_cost_and_blocks(self):
        provider = self.provider()
        altered = deepcopy(provider.source_identity)
        altered["tools/hia_macro_codex0144_provider.py"]["sha256"] = "0" * 64
        with patch.object(p, "source_inventory", side_effect=[provider.source_identity, altered]):
            result, calls = self.invoke(provider)
        self.assertEqual((result["status"], calls), ("failed", 1))
        self.assertEqual(result["charged_model_tokens"], 36)
        self.assertEqual(result["source_inventory_after"], altered)
        p.verify_receipt(result, self.evidence.originals, provider.description())
        second, calls = self.invoke(provider, 2)
        self.assertEqual((second["status"], calls), ("not_attempted", 0))




class PreparationDirectoryControls(unittest.TestCase):
    """Real directory transitions; external CLI metadata is an authored fixture."""

    def setUp(self):
        import contextlib
        from types import SimpleNamespace
        from tools import prepare_hia_macro_codex0144 as prep
        from tools.hia_agent_codex_transport import identity as actual_identity
        self.prep = prep
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-current-preparation-")
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name).resolve()
        self.metadata, self.campaign = self.root / "metadata", self.root / "campaign"
        self.cli = self.root / "codex"
        self.configured = self.root / "selected.toml"
        self.configured.write_text('model = "gpt-6.1-sol"\nmodel_reasoning_effort = "xhigh"\nmodel_provider = "openai"\n')
        self.stack = contextlib.ExitStack()
        self.addCleanup(self.stack.close)
        def native_identity(path):
            path = Path(path)
            if path == self.cli:
                return {"path": str(path), "sha256": a.CLI_SHA256, "bytes": a.CLI_BYTES}
            if path == self.cli.with_name("codex-code-mode-host"):
                return {"path": str(path), "sha256": a.HOST_SHA256, "bytes": a.HOST_BYTES}
            return actual_identity(path)
        def metadata_command(argv, *, stdout, stderr, **kwargs):
            raw = b"codex-cli 0.144.1\n" if argv[-1] == "--version" else FEATURES.read_bytes()
            stdout.write(raw)
            return SimpleNamespace(returncode=0)
        self.stack.enter_context(patch.object(prep.platform, "machine", return_value="x86_64"))
        self.stack.enter_context(patch.object(prep.sys, "platform", "linux"))
        self.stack.enter_context(patch.object(prep, "identity", side_effect=native_identity))
        self.stack.enter_context(patch.object(p, "identity", side_effect=native_identity))
        self.run = self.stack.enter_context(patch.object(prep.subprocess, "run", side_effect=metadata_command))

    def prepare(self, metadata=None, campaign=None):
        return self.prep.prepare(metadata or self.metadata, self.cli,
            campaign_root=campaign or self.campaign, model=a.MODEL, reasoning_effort=a.EFFORT,
            task_ids=["task"], configured_model_file=self.configured)

    def test_metadata_then_original_evidence_and_current_matrix_binding_without_directory_mock(self):
        from tools import hia_macro_preproposal as boundary
        from tools.qualify_hia_macro_campaign import Evidence
        result = self.prepare()
        self.assertEqual(result["model_calls"], 0)
        self.assertFalse(self.campaign.exists())
        binding_value = json.loads((self.metadata / "binding.json").read_bytes())
        self.assertEqual(binding_value["configuration"]["campaign_root"], str(self.campaign))
        evidence = Evidence(self.campaign)
        provider = boundary.select_provider(binding_value["launcher"]["path"], a.MODEL,
            binding_value, "codex-0.144.1")
        self.assertEqual(boundary.provider_output_path(provider, {"task": {"id": "task"}},
            {"generation": 1}, "ordinary", evidence), self.campaign / "provider-task-ordinary-1")
        self.assertEqual(Path(binding_value["launcher"]["path"]).parent, self.metadata)
        self.assertTrue(result["metadata_and_campaign_disjoint"])
        self.assertFalse(result["future_campaign_created"])
        for child in self.metadata.iterdir():
            self.assertEqual(child.lstat().st_nlink, 1)
            self.assertFalse(child.is_symlink())
        with self.assertRaises(FileExistsError):
            Evidence(self.campaign)
        calls = self.run.call_count
        with self.assertRaises(ValueError):
            self.prepare(metadata=self.root / "metadata-again")
        self.assertEqual(self.run.call_count, calls)

    def test_same_future_and_metadata_directory_refused_before_metadata_commands(self):
        with self.assertRaises(ValueError):
            self.prepare(campaign=self.metadata)
        self.run.assert_not_called()
        self.assertFalse(self.metadata.exists())

    def test_nested_metadata_and_future_directories_refused(self):
        for metadata, campaign in ((self.metadata, self.metadata / "campaign"),
                                   (self.campaign / "metadata", self.campaign)):
            with self.subTest(metadata=metadata, campaign=campaign), self.assertRaises(ValueError):
                self.prepare(metadata=metadata, campaign=campaign)
        self.run.assert_not_called()

    def test_existing_campaign_and_existing_metadata_are_not_resume_paths(self):
        self.campaign.mkdir()
        with self.assertRaises(ValueError):
            self.prepare()
        self.metadata.mkdir()
        with self.assertRaises(ValueError):
            self.prepare(campaign=self.root / "another-campaign")
        self.run.assert_not_called()

    def test_both_roots_keep_original_non_project_boundary(self):
        project = self.root / "project"
        project.mkdir()
        (project / ".git").mkdir()
        for metadata, campaign in ((project / "metadata", self.campaign),
                                   (self.metadata, project / "campaign")):
            with self.subTest(metadata=metadata, campaign=campaign), self.assertRaises(ValueError):
                self.prepare(metadata=metadata, campaign=campaign)
        self.run.assert_not_called()

    def test_noncanonical_or_symlinked_physical_parent_refused(self):
        alias = self.root / "alias"
        alias.symlink_to(self.root, target_is_directory=True)
        for campaign in (Path("relative-campaign"), self.root / "unused" / ".." / "campaign",
                         alias / "campaign"):
            with self.subTest(campaign=campaign), self.assertRaises(ValueError):
                self.prepare(campaign=campaign)
        self.run.assert_not_called()

    def test_preparation_cli_requires_explicit_future_campaign(self):
        import contextlib
        import io
        argv = ["prepare", "--output", str(self.metadata), "--cli", str(self.cli),
            "--configured-model-file", str(self.configured), "--model", a.MODEL,
            "--reasoning-effort", a.EFFORT, "--task-id", "task"]
        with patch.object(sys, "argv", argv), contextlib.redirect_stderr(io.StringIO()):
            with self.assertRaises(SystemExit) as failure:
                self.prep.main()
        self.assertEqual(failure.exception.code, 2)
        self.run.assert_not_called()


if __name__ == "__main__":
    unittest.main()
