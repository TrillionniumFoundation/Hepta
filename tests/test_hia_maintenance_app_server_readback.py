"""Neutral file/protocol controls, never a real provider/cell/parent receipt."""
from copy import deepcopy
from hashlib import sha1, sha256
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import time
import unittest

from tools import hia_maintenance_app_server_readback as reader
from tools import hia_maintenance_app_server_protocol as protocol
from tools import hia_maintenance_client_configuration as configuration


def put(path, raw, mode=0o400):
    path.parent.mkdir(parents=True, exist_ok=True)
    if path.exists():
        path.chmod(0o600)
    path.write_bytes(raw)
    path.chmod(mode)
    return path


def file_ref(path):
    raw = path.read_bytes()
    return {"path": str(path), **reader.pin(raw), "mode": path.stat().st_mode & 0o777}


def source_rows(root):
    rows = {}
    for name in reader.SOURCE_NAMES.values():
        raw = (root / name).read_bytes()
        rows[name] = {**reader.pin(raw), "mode": 0o644,
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
    return rows


class NeutralOriginal:
    """Synthetic complete file shape; no native process or model is started."""
    def __init__(self, root, *, content_refused=False, tokens=32768, expired_original=False,
                 output_name="attempt", request=None, prompt=None):
        self.root, self.output, self.objects = root, root / output_name, root / "objects"
        self.source_root = Path(reader.__file__).absolute().parents[1]
        self.source_files = source_rows(self.source_root)
        self.prompt = b"Neutral parser fixture. No real model call." if prompt is None else prompt
        self.request = ({"schema": reader.PROVIDER_SCHEMA,
                         "response_schema": {"type": "object"}, "fixture": "neutral-not-a-task"}
                        if request is None else deepcopy(request))
        self.request_raw = reader.encoded(self.request)
        self.parent_pid, self.interpreter = 31415, str(Path(sys.executable).absolute())
        origin = time.monotonic_ns() - (220_000_000_000 if expired_original else 10_000_000)
        self.interval = {"origin_ns": origin, "deadline_ns": origin + 180_000_000_000,
            "boot_id": Path("/proc/sys/kernel/random/boot_id").read_text().strip()}
        self.sources = {key: reader.pin((self.source_root / name).read_bytes())
                        for key, name in reader.SOURCE_NAMES.items()}
        native = bytearray(70001)
        native[:7] = b"\x7fELF\x02\x01\x01"
        native[18:20] = b"\x3e\x00"
        native[-1] = 37
        self.binary = put(root / "not-executable-neutral-ELF-data", bytes(native), 0o500)
        self.identity = {key: file_ref(self.binary)[key] for key in ("path", "bytes", "sha256")}
        self.version = {"returncode": 0, "stdout": "codex-cli 0.159.2\n", "stderr": "",
                        "cli_identity": deepcopy(self.identity)}
        self.env = {"PATH": "/usr/bin:/bin", "HOME": str(root / "unopened-normal-home"),
                    "LANG": "C.UTF-8", "LC_ALL": "C.UTF-8"}
        version = put(root / "version.json", reader.encoded(self.version))
        normal = {"schema": reader.ENVIRONMENT_SCHEMA, "variables": self.env,
                  "cli_identity": self.identity, "version_observation_sha256": file_ref(version)["sha256"],
                  "source_job": "neutral-no-native-version-job"}
        self.seed = {"root": str(root / "seed"), "files": {}, "source_job": "neutral-no-seed-job",
                     "preparation_receipt_sha256": "a" * 64}
        for name in reader.SEED_NAMES:
            raw = b"" if name.endswith("-wal") else ("neutral fixture " + name).encode()
            put(root / "seed" / name, raw)
            self.seed["files"][name] = reader.pin(raw)
        self.selected = {"schema": reader.SELECTION_SCHEMA, "profile": configuration.PROFILE,
            "evidence_layout": reader.EVIDENCE_LAYOUT,
            "binary": file_ref(self.binary), "model": "neutral-model",
            "version_observation": file_ref(version),
            "normal_environment": file_ref(put(root / "normal-environment.json", reader.encoded(normal))),
            "state_seed": file_ref(put(root / "seed.json", reader.encoded(self.seed))),
            "disabled_mcp_servers": ["hepta-paper-cloud", "node_repl"]}
        for key in ("driver", "protocol", "profile", "owner"):
            put(self.output / "sources" / (key + ".py"),
                (self.source_root / reader.SOURCE_NAMES[key]).read_bytes())
        self.cfg = {"schema": reader.DRIVER_SCHEMA,
            "binary": {"path": str(self.binary), "pin": reader.pin(bytes(native))},
            "model": self.selected["model"], "cwd": str(self.output / "cwd"), "output": str(self.output),
            "disabled_mcp_servers": self.selected["disabled_mcp_servers"], "prompt": self.prompt.decode(),
            "response_schema": self.request["response_schema"], "driver_pin": self.sources["driver"],
            "invocation_started_ns": origin + 1_000_000,
            "invocation_deadline_ns": self.interval["deadline_ns"]}
        for key in ("protocol", "profile"):
            self.cfg[key] = {"path": str(self.output / "sources" / (key + ".py")), "pin": self.sources[key]}
        cfg_raw = reader.encoded(self.cfg) + b"\n"
        put(self.output / "driver-request.json", cfg_raw)
        self.owner_request = {"schema": reader.OWNER_SCHEMA, "implementation_sha256": reader.OWNER_SHA256,
            "command": [self.interpreter, "-I", "-B", str(self.output / "sources/driver.py"),
                        str(self.output / "driver-request.json"), str(self.output / "native/owner.json.request.json")],
            "cwd": str(self.output), "env": self.env, "parent_pid": self.parent_pid,
            "stdout_path": str(self.output / "native/stdout"), "stderr_path": str(self.output / "native/stderr"),
            "receipt_path": str(self.output / "native/owner.json"),
            "started_ns": origin + 2_000_000, "deadline_ns": origin + 102_000_000_000,
            "qualification_seconds": 101.998, "cleanup_seconds": 3}
        # Match the real owner's sole int(seconds * 1e9) conversion exactly.
        self.owner_request["deadline_ns"] = self.owner_request["started_ns"] + int(101.998 * 1e9)
        self.owner = {"schema": reader.OWNER_SCHEMA, "implementation_sha256": reader.OWNER_SHA256,
            "platform": "linux", "supervisor_pid": 31416, "parent_pid": self.parent_pid,
            "qualification_seconds": self.owner_request["qualification_seconds"], "cleanup_seconds": 3,
            "status": "OWNED_PROCESS_COMPLETED", "returncode": 0, "timed_out": False,
            "qualification_started": True, "exit_observed_before_deadline": True,
            "subreaper_enabled": True, "event_overflow": False, "qualification_pid": 31417,
            "cleanup": {"attempted": True, "complete": True, "leader_reaped": True,
                "observed_echild": True, "deadline_exceeded": False, "remaining_direct_children": [],
                "errors": [], "started_ns": origin + 40_000_000, "elapsed_ns": 1_000_000},
            "events": [{"kind": "qualification_started", "pid": 31417, "monotonic_ns": origin + 3_000_000},
                {"kind": "qualification_exit_observed", "pid": 31417, "monotonic_ns": origin + 39_000_000}]}
        self.parsed, self.writes = self.conversation(content_refused)
        self.report = {"schema": reader.DRIVER_SCHEMA, "passed": True,
            "client_launches": 1, "client_pid": 31418, "client_returncode_observed": 0,
            "wire_requests": self.writes, "raw_client_config_retained": False,
            "raw_client_stderr_retained": False, "credential_files_read": False,
            "credential_files_copied": False, "home_changed": False,
            "fixed_inputs_before_after_equal": True, "streams_complete": True,
            "remaining_stream_names": [], "pending_line_pin": reader.pin(b""),
            "request_pin": reader.pin(cfg_raw), "protocol": self.parsed,
            "argv": configuration.configuration_command(self.binary, self.selected["model"], self.output,
                       disabled_mcp_servers=self.selected["disabled_mcp_servers"]),
            "original_stream_pins": {"stdout": reader.pin(self.full_wire),
                                     "stderr": reader.pin(b"")}, "elapsed_ns": "35000000"}
        self.receipt = {"schema": reader.PROVIDER_SCHEMA, "request_sha256": sha256(self.request_raw).hexdigest(),
            "provider": {"schema": reader.PROVIDER_SCHEMA, "transport": protocol.SCHEMA,
                "cli_identity": self.identity, "model": self.selected["model"], "version_observation": self.version,
                "client_profile": configuration.PROFILE, "reasoning_effort": "low",
                "original_cell_deadline_ns": self.interval["deadline_ns"],
                "disabled_mcp_servers": self.selected["disabled_mcp_servers"],
                "source_identities": {key: self.sources[key] for key in ("driver", "protocol", "profile", "owner")},
                "state_seed_manifest_sha256": sha256(reader.encoded(self.seed)).hexdigest(),
                "state_preparation_receipt_sha256": self.seed["preparation_receipt_sha256"],
                "upstream_protocol_blobs": protocol.UPSTREAM},
            "remaining_wall_ns": 179_999_000_000, "remaining_tokens": tokens,
            "process": {"status": "exited", "wall_ns": 60_000_000, "returncode": 0,
                "cleanup_confirmed": True, "leader_reaped": True, "streams_complete": True},
            "provider_process_and_usage_settled": True, "fixed_inputs_before_after_equal": True,
            "within_original_remaining_allowance": tokens >= 17,
            "status": "failed" if content_refused or tokens < 17 else "completed",
            "recoverable_content_rejection": content_refused and tokens >= 17,
            "total_observed_wall_ns": 60_000_000,
            "original_remaining_deadline_ns": self.cfg["invocation_deadline_ns"]}
        for name in ("usage", "charged_model_tokens", "stream_valid", "protocol_error", "answer", "content_error",
                     "six_cumulative_counters", "original_usage_records"):
            self.receipt[name] = deepcopy(self.parsed[name])
        for name in ("stderr", "owner.json.stdout.log", "owner.json.stderr.log"):
            put(self.output / "native" / name, b"", 0o600)
        self.publish()

    def conversation(self, content_refused):
        conversation = protocol.Conversation(model=self.selected["model"], cwd=self.cfg["cwd"],
            prompt=self.prompt, response_schema=self.cfg["response_schema"],
            disabled_mcp_servers=self.selected["disabled_mcp_servers"])
        writes = [conversation.start()]
        full_lines, suffix_lines = [], []
        def respond(row):
            raw = protocol.wire(row)
            full_lines.append(raw)
            if conversation.configuration is not None:
                suffix_lines.append(raw)
            writes.extend(conversation.receive(raw))
        respond({"id": 0, "result": {"userAgent": "neutral-test"}})
        respond({"id": 5, "result": {"providerId": configuration.PROVIDER_ID, "providerName": "OpenAI",
                                     "required": False, "status": None, "error": None}})
        respond({"id": 2, "result": {"requirements": None}})
        config = {"model": self.selected["model"], "model_provider": configuration.PROVIDER_ID,
            "model_reasoning_effort": "low", "model_providers": {configuration.PROVIDER_ID: configuration.PROVIDER},
            "approval_policy": "never", "sandbox_mode": "read-only", "web_search": "disabled",
            "project_doc_max_bytes": 0, "features": {name: False for name in configuration.DISABLED_FEATURES},
            "mcp_servers": {name: {"enabled": False} for name in self.selected["disabled_mcp_servers"]}}
        respond({"id": 1, "result": {"config": config}})
        thread = {"id": "neutral-thread", "ephemeral": True, "forkedFromId": None, "parentThreadId": None,
            "turns": [], "preview": "", "modelProvider": configuration.PROVIDER_ID,
            "model": self.selected["model"], "reasoningEffort": "low", "cwd": self.cfg["cwd"]}
        respond({"id": 3, "result": {"thread": thread, "model": self.selected["model"],
            "modelProvider": configuration.PROVIDER_ID, "cwd": self.cfg["cwd"], "approvalPolicy": "never",
            "reasoningEffort": "low", "sandbox": {"type": "readOnly", "networkAccess": False},
            "instructionSources": []}})
        respond({"method": "thread/started", "params": {"thread": thread}})
        turn = {"id": "neutral-turn", "status": "inProgress", "error": None, "items": []}
        respond({"id": 4, "result": {"turn": turn}})
        respond({"method": "turn/started", "params": {"threadId": thread["id"], "turn": turn}})
        text = "not a proposal" if content_refused else '{"assembly":null,"reason":"neutral fixture"}'
        item = {"id": "neutral-answer", "type": "agentMessage", "text": text, "phase": "final_answer"}
        for phase, key in (("started", "startedAtMs"), ("completed", "completedAtMs")):
            respond({"method": "item/" + phase, "params": {
                "threadId": thread["id"], "turnId": turn["id"], "item": item, key: 1}})
        counts = dict(zip(protocol.COUNTERS, (17, 11, 3, 2, 6, 4)))
        respond({"method": "thread/tokenUsage/updated", "params": {"threadId": thread["id"],
            "turnId": turn["id"], "tokenUsage": {"total": counts, "last": counts, "modelContextWindow": 200000}}})
        respond({"method": "turn/completed", "params": {"threadId": thread["id"],
            "turn": {**turn, "status": "completed", "items": [item]}}})
        parsed = conversation.result(stream_complete=True)
        assert parsed["stream_valid"] and parsed["charged_model_tokens"] == 17
        self.full_wire, self.suffix_wire = b"".join(full_lines), b"".join(suffix_lines)
        rows = [{"method": value["method"], "id": value.get("id"), "pin": reader.pin(protocol.wire(value)),
                 "written_bytes": len(protocol.wire(value)), "complete": True} for value in writes]
        return parsed, rows

    def object(self, raw):
        key = sha256(raw).hexdigest()
        put(self.objects / key, raw)
        return key

    def chunks(self, raw):
        return {**reader.pin(raw), "chunks": [self.object(raw[i:i + (1 << 20)])
                                             for i in range(0, len(raw), 1 << 20)]}

    def publish(self):
        request_raw = reader.encoded(self.owner_request) + b"\n"
        self.owner["request_sha256"] = sha256(request_raw).hexdigest()
        owner_raw = reader.encoded(self.owner) + b"\n"
        put(self.output / "native/owner.json.request.json", request_raw, 0o600)
        put(self.output / "native/owner.json", owner_raw, 0o600)
        self.report["owner_request_pin"] = reader.pin(request_raw)
        suffix_path = put(self.output / "post-configuration-wire.jsonl", self.suffix_wire, 0o600)
        info = suffix_path.stat()
        self.report["private_post_configuration_wire"] = {"path": str(suffix_path), **reader.pin(self.suffix_wire),
            "lines": len(self.suffix_wire.split(b"\n")) - 1, "complete_received_suffix": True,
            "contains_initial_configuration_response": False, "published_raw": False}
        self.receipt["private_post_configuration_wire"] = {"path": str(suffix_path),
            "pin": reader.pin(self.suffix_wire), "physical": [info.st_dev, info.st_ino, info.st_mode,
                info.st_nlink, info.st_uid, info.st_gid, info.st_size, str(info.st_mtime_ns), str(info.st_ctime_ns)],
            "raw_delivery_policy": "private original; publish only digest until reviewed"}
        raw_report = json.dumps(self.report, sort_keys=True, indent=2).encode() + b"\n"
        put(self.output / "native/stdout", raw_report, 0o600)
        self.receipt["driver"] = deepcopy(self.report)
        self.receipt["original_owner"] = {**deepcopy(self.owner), "supervisor_returncode": 0,
                                         "receipt_sha256": sha256(owner_raw).hexdigest()}
        self.receipt["owner_request_pin"] = reader.pin(request_raw)
        self.receipt["raw"] = {"driver_report": self.chunks(raw_report), "owner_receipt": self.chunks(owner_raw)}
        self.receipt_raw = reader.encoded(self.receipt)
        self.object(self.request_raw); self.object(self.receipt_raw)

    def read(self, **overrides):
        args = dict(output=self.output, object_root=self.objects, request_raw=self.request_raw,
            receipt_raw=self.receipt_raw, expected_prompt=self.prompt, selected=self.selected,
            source_root=self.source_root, source_files=self.source_files, original_interval=self.interval,
            provider_parent_pid=self.parent_pid, interpreter=self.interpreter,
            read_deadline_ns=time.monotonic_ns() + 60_000_000_000)
        args.update(overrides)
        return reader.read_completed_attempt(**args)


class ReadbackControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="hia-app-readback-neutral-")
        self.root = Path(self.temp.name)
    def tearDown(self):
        self.temp.cleanup()
    def fixture(self, **kwargs):
        return NeutralOriginal(self.root, **kwargs)

    def test_full_neutral_file_chain_never_grants_parent_cell_or_private(self):
        f = self.fixture(); cap = f.read(); value = cap.check_files()
        self.assertEqual(value["usage"]["charged_model_tokens"], 17)
        self.assertEqual(value["wire"]["request_count"], 7)
        self.assertFalse(value["parent_qualified"])
        self.assertFalse(value["cell_qualified"])
        self.assertFalse(value["private_audit_authorized"])
        self.assertIsNone(value["provider_http_request_count"])

    def test_known_content_refusal_keeps_full_usage_and_failed_status(self):
        value = self.fixture(content_refused=True).read().binding
        self.assertEqual(value["provider_status"], "failed")
        self.assertEqual(value["usage"]["charged_model_tokens"], 17)
        self.assertTrue(value["usage"]["model_usage_complete"])

    def test_known_token_overrun_preserves_cost_and_failure(self):
        value = self.fixture(tokens=16).read().binding
        self.assertEqual(value["provider_status"], "failed")
        self.assertFalse(value["within_original_remaining_allowance"])
        self.assertEqual(value["usage"]["charged_model_tokens"], 17)

    def test_later_read_only_window_does_not_renew_expired_business(self):
        f = self.fixture(expired_original=True)
        self.assertLess(f.interval["deadline_ns"], time.monotonic_ns())
        value = f.read().binding
        self.assertEqual(value["original_invocation_interval"]["deadline_ns"], f.interval["deadline_ns"])

    def test_partial_write_is_unsettled_without_zero_tokens(self):
        f = self.fixture(); f.report["wire_requests"][-1]["written_bytes"] -= 1; f.publish()
        with self.assertRaises(reader.UnsettledProvider) as caught:
            f.read()
        self.assertIsNone(caught.exception.known_model_tokens)
        self.assertFalse(caught.exception.model_usage_complete)

    def test_duplicate_or_wrong_original_wire_identity(self):
        f = self.fixture(); f.report["wire_requests"][-1]["id"] = 3; f.publish()
        with self.assertRaises(reader.UnsettledProvider): f.read()

    def test_boolean_wire_id_is_not_integer(self):
        f = self.fixture(); f.report["wire_requests"][0]["id"] = False; f.publish()
        with self.assertRaises(reader.UnsettledProvider): f.read()

    def test_original_usage_changed_without_pin_update(self):
        f = self.fixture(); f.parsed["original_usage_records"][0]["original_text"] += " "
        f.report["protocol"] = f.parsed; f.publish()
        with self.assertRaises(reader.UnsettledProvider): f.read()

    def test_cache_and_reasoning_are_not_charged_twice(self):
        f = self.fixture(); value = reader.usage_readback(f.parsed, require_complete=True)
        self.assertEqual(value["charged_model_tokens"], 17)
        changed = deepcopy(f.parsed); changed["charged_model_tokens"] = 23
        with self.assertRaises(ValueError): reader.usage_readback(changed, require_complete=True)

    def test_unknown_usage_preserves_prefix_without_claiming_completion(self):
        f = self.fixture(); value = reader.usage_readback(f.parsed, require_complete=False)
        self.assertEqual(value["six_original_counters"]["totalTokens"], 17)
        self.assertIsNone(value["charged_model_tokens"])
        self.assertFalse(value["model_usage_complete"])

    def test_all_zero_and_boolean_usage_refused(self):
        f = self.fixture()
        for boolean in (False, True):
            changed = deepcopy(f.parsed)
            original = json.loads(changed["original_usage_records"][0]["original_text"])
            values = dict(zip(protocol.COUNTERS, (0, 0, 0, 0, 0, 0)))
            if boolean: values["inputTokens"] = False
            original["params"]["tokenUsage"]["total"] = values
            original["params"]["tokenUsage"]["last"] = values
            raw = protocol.wire(original)
            changed["original_usage_records"][0] = {"pin": reader.pin(raw), "original_text": raw.decode()}
            with self.subTest(boolean=boolean), self.assertRaises(ValueError):
                reader.usage_readback(changed, require_complete=True)

    def test_usage_thread_binding_and_notification_inventory(self):
        f = self.fixture()
        for change in ("thread", "inventory"):
            parsed = deepcopy(f.parsed)
            if change == "thread": parsed["thread_id"] = "different"
            else: parsed["notifications"] = []
            with self.subTest(change=change), self.assertRaises(ValueError):
                reader.usage_readback(parsed, require_complete=True)

    def test_native_tail_changed_with_old_metadata_pin(self):
        f = self.fixture(); raw = bytearray(f.binary.read_bytes()); raw[-1] ^= 1
        put(f.binary, bytes(raw), 0o500)
        with self.assertRaises(reader.UnsettledProvider): f.read()

    def test_captured_driver_source_changed(self):
        f = self.fixture(); path = f.output / "sources/driver.py"
        put(path, path.read_bytes() + b"# changed\n")
        with self.assertRaises(reader.UnsettledProvider): f.read()

    def test_same_bytes_inode_replacement_invalidates_existing_capability(self):
        f = self.fixture(); cap = f.read(); path = f.output / "native/stdout"
        alternate = put(self.root / "replacement", path.read_bytes(), 0o600)
        os.replace(alternate, path)
        with self.assertRaises(ValueError): cap.check_files()
        with self.assertRaises(ValueError): _ = cap.binding

    def test_missing_owner_or_non_echild_cannot_grant(self):
        f = self.fixture(); f.owner["cleanup"]["observed_echild"] = False; f.publish()
        with self.assertRaises(reader.UnsettledProvider): f.read()
        (f.output / "native/owner.json").unlink()
        with self.assertRaises(reader.UnsettledProvider): f.read()

    def test_owner_request_environment_cannot_override_normal_home(self):
        f = self.fixture(); f.owner_request["env"] = {**f.env, "HOME": "/different-home"}; f.publish()
        with self.assertRaises(reader.UnsettledProvider): f.read()

    def test_owner_original_clock_wrong_boot_or_boolean_deadline(self):
        f = self.fixture()
        for name, value in (("boot_id", "different"), ("deadline_ns", True)):
            interval = {**f.interval, name: value}
            with self.subTest(name=name), self.assertRaises(reader.UnsettledProvider):
                f.read(original_interval=interval)

    def test_owner_renewal_or_cleanup_overrun_refused(self):
        f = self.fixture(); f.owner_request["deadline_ns"] = f.interval["deadline_ns"]; f.publish()
        with self.assertRaises(reader.UnsettledProvider): f.read()

    def test_provider_report_boolean_coercion_refused(self):
        f = self.fixture(); f.receipt["driver"] = deepcopy(f.report)
        f.receipt["driver"]["client_launches"] = True
        f.receipt_raw = reader.encoded(f.receipt); f.object(f.receipt_raw)
        with self.assertRaises(reader.UnsettledProvider): f.read()

    def test_effective_disabled_mcp_counts_are_exact_types(self):
        f = self.fixture()
        f.parsed["capability_observations"]["mcp_enabled_counts"]["true"] = False
        with self.assertRaises(ValueError): reader._configuration_projection(f.parsed, f.selected)

    def test_original_prompt_and_schema_must_match_actual_wire(self):
        f = self.fixture()
        with self.assertRaises(reader.UnsettledProvider): f.read(expected_prompt=b"changed prompt")

    def test_seed_complete_set_and_whole_bytes_required(self):
        f = self.fixture(); put(self.root / "seed/state_5.sqlite", b"different")
        with self.assertRaises(reader.UnsettledProvider): f.read()

    def test_no_legacy_process_file_layout_is_synthesized(self):
        f = self.fixture(); f.read()
        for name in ("PROCESS.json", "stdin.raw", "stdout.raw", "stderr.raw"):
            self.assertFalse((f.output / name).exists())

    def test_private_suffix_complete_bytes_and_actual_protocol_replayed(self):
        f = self.fixture(); value = f.read().binding["private_post_configuration_wire"]
        self.assertTrue(value["complete_suffix_replayed"])
        self.assertEqual(value["sha256"], sha256(f.suffix_wire).hexdigest())
        self.assertFalse(value["initial_configuration_response_reconstructed"])
        self.assertFalse(value["raw_published"])

    def test_missing_private_suffix_not_substituted_with_report(self):
        f = self.fixture(); (f.output / "post-configuration-wire.jsonl").unlink()
        with self.assertRaises(reader.UnsettledProvider): f.read()

    def test_private_suffix_tail_change_refused(self):
        f = self.fixture(); path = f.output / "post-configuration-wire.jsonl"
        put(path, path.read_bytes() + b" ", 0o600)
        with self.assertRaises(reader.UnsettledProvider): f.read()

    def test_summary_answer_cannot_replace_original_suffix_answer(self):
        f = self.fixture()
        changed = {"assembly": None, "reason": "forged summary"}
        f.parsed["answer"] = changed; f.receipt["answer"] = changed; f.report["protocol"] = f.parsed; f.publish()
        with self.assertRaises(reader.UnsettledProvider): f.read()

    def test_changed_suffix_usage_even_with_new_pin_cannot_replace_report(self):
        f = self.fixture()
        values = [json.loads(raw) for raw in f.suffix_wire.splitlines()]
        for value in values:
            if value.get("method") == "thread/tokenUsage/updated":
                value["params"]["tokenUsage"]["total"]["totalTokens"] += 1
                value["params"]["tokenUsage"]["total"]["inputTokens"] += 1
        f.suffix_wire = b"".join(protocol.wire(value) for value in values); f.publish()
        with self.assertRaises(reader.UnsettledProvider): f.read()

    def test_same_bytes_suffix_replacement_breaks_original_wrapper_physical_pin(self):
        f = self.fixture(); path = f.output / "post-configuration-wire.jsonl"
        replacement = put(self.root / "new-suffix", path.read_bytes(), 0o600)
        os.replace(replacement, path)
        with self.assertRaises(reader.UnsettledProvider): f.read()

    def test_initial_configuration_response_cannot_be_inserted_in_suffix(self):
        f = self.fixture(); f.suffix_wire = protocol.wire({"id": 1, "result": {}}) + f.suffix_wire; f.publish()
        with self.assertRaises(reader.UnsettledProvider): f.read()

    def test_late_wrapper_endpoint_is_known_failed_with_complete_original_usage(self):
        f = self.fixture()
        elapsed = f.cfg["invocation_deadline_ns"] - f.cfg["invocation_started_ns"] + 1
        f.receipt["process"]["wall_ns"] = f.receipt["total_observed_wall_ns"] = elapsed
        f.receipt["within_original_remaining_allowance"] = False
        f.receipt["status"] = "failed"; f.publish()
        value = f.read().binding
        self.assertEqual(value["provider_status"], "failed")
        self.assertEqual(value["usage"]["charged_model_tokens"], 17)

    def test_late_wrapper_endpoint_cannot_retain_old_completed_label(self):
        f = self.fixture()
        elapsed = f.cfg["invocation_deadline_ns"] - f.cfg["invocation_started_ns"] + 1
        f.receipt["process"]["wall_ns"] = f.receipt["total_observed_wall_ns"] = elapsed
        f.publish()
        with self.assertRaises(reader.UnsettledProvider): f.read()

    def test_original_process_and_total_endpoints_must_be_same_exact_integer(self):
        f = self.fixture(); f.receipt["total_observed_wall_ns"] += 1; f.publish()
        with self.assertRaises(reader.UnsettledProvider): f.read()

    def test_wrapper_endpoint_cannot_precede_actual_cleanup(self):
        f = self.fixture(); f.receipt["process"]["wall_ns"] = f.receipt["total_observed_wall_ns"] = 1; f.publish()
        with self.assertRaises(reader.UnsettledProvider): f.read()


class PhysicalAndSelectionControls(unittest.TestCase):
    def test_duplicate_json_float_and_nonfinite_are_not_integer_authorities(self):
        with self.assertRaises(ValueError): reader.strict_json(b'{"a":1,"a":2}')
        with self.assertRaises(ValueError): reader.strict_json(b'{"a":NaN}')
        for value in (True, False, 1.0, "1", None):
            with self.subTest(value=value), self.assertRaises(ValueError): reader.integer(value)

    def test_canonical_paths_reject_relative_parent_and_double_separator(self):
        for path in ("relative", "/tmp//x", "/tmp/../x", "/tmp/./x", "//tmp/x", "/tmp/x/"):
            with self.subTest(path=path), self.assertRaises(ValueError): reader.absolute(path)

    def test_stream_hash_checks_tail_and_reopens_full_file(self):
        with tempfile.TemporaryDirectory(prefix="hia-neutral-stream-") as directory:
            path = put(Path(directory) / "data", b"X" * (2 << 20) + b"tail")
            files = reader.Files(read_deadline_ns=time.monotonic_ns() + 10_000_000_000)
            self.assertEqual(files.referenced(file_ref(path), stream=True), b"X" * 64)
            self.assertFalse(files.binding()["whole_bytes_rechecked"])
            files.terminal()
            self.assertEqual(files.complete_bytes_read, 2 * path.stat().st_size)
            self.assertTrue(files.binding()["whole_bytes_rechecked"])

    def test_symlink_hardlink_and_ancestor_replacement_refused(self):
        with tempfile.TemporaryDirectory(prefix="hia-neutral-links-") as directory:
            root = Path(directory); path = put(root / "one/file", b"original")
            link = root / "symlink"; link.symlink_to(path)
            files = reader.Files(read_deadline_ns=time.monotonic_ns() + 10_000_000_000)
            with self.assertRaises(OSError): files.read(link)
            hard = root / "hard"; os.link(path, hard)
            files = reader.Files(read_deadline_ns=time.monotonic_ns() + 10_000_000_000)
            with self.assertRaises(ValueError): files.read(path)
            hard.unlink()
            files = reader.Files(read_deadline_ns=time.monotonic_ns() + 10_000_000_000); files.read(path)
            (root / "one").rename(root / "old"); put(root / "one/file", b"original")
            with self.assertRaises(ValueError): files.terminal()

    def test_sibling_output_does_not_change_selected_source_ancestry(self):
        with tempfile.TemporaryDirectory(prefix="hia-neutral-sibling-") as directory:
            root = Path(directory); path = put(root / "selected/file", b"original")
            files = reader.Files(read_deadline_ns=time.monotonic_ns() + 10_000_000_000); files.read(path)
            put(root / "new-observer-output/file", b"observer")
            self.assertTrue(files.terminal()["whole_bytes_rechecked"])

    def test_reference_pin_failure_is_sticky(self):
        with tempfile.TemporaryDirectory(prefix="hia-neutral-sticky-") as directory:
            path = put(Path(directory) / "file", b"original")
            files = reader.Files(read_deadline_ns=time.monotonic_ns() + 10_000_000_000)
            wrong = {**file_ref(path), "sha256": "a" * 64}
            with self.assertRaises(ValueError): files.referenced(wrong)
            with self.assertRaises(ValueError): files.read(path)

    def test_reader_cannot_invent_a_longer_observation_window(self):
        for deadline in (True, time.monotonic_ns() - 1, time.monotonic_ns() + 181_000_000_000):
            with self.subTest(deadline=deadline), self.assertRaises(ValueError):
                reader.Files(read_deadline_ns=deadline)

    def test_unknown_exception_has_no_constructor_qualification(self):
        with self.assertRaises(ValueError): reader.AppServerReadback(None, None, {})


if __name__ == "__main__":
    unittest.main()
