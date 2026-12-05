"""Neutral admission controls; no native client or proposal is invoked."""
from copy import deepcopy
from hashlib import sha1, sha256
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from tools import hia_maintenance_app_server_admission as admission
from tools import hia_maintenance_app_server_readback as reader
from tools import hia_maintenance_provider as prompt_module

HERE = Path(__file__).absolute().parent
spec = importlib.util.spec_from_file_location("_neutral_app_readback_fixture", HERE / "test_hia_maintenance_app_server_readback.py")
fixture = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixture)


def full_rows(root):
    rows = {}
    for path in sorted((root / "tools").glob("*.py")):
        raw = path.read_bytes()
        rows[path.relative_to(root).as_posix()] = {**reader.pin(raw), "mode": path.stat().st_mode & 0o777,
            "git_blob": sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()}
    return rows


class AdmissionControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="hia-app-admission-neutral-")
        self.root = Path(self.temp.name)
        self.fixture = fixture.NeutralOriginal(self.root)
    def tearDown(self):
        self.temp.cleanup()

    def selection(self):
        value = deepcopy(self.fixture.selected)
        actual = {key: os.environ[key] for key in reader.ENVIRONMENT_KEYS if key in os.environ}
        # Values are read from this ordinary neutral control process; the test
        # never writes HOME/CODEX_HOME, opens their files or invokes a client.
        normal = {"schema": reader.ENVIRONMENT_SCHEMA, "variables": actual,
            "cli_identity": self.fixture.identity,
            "version_observation_sha256": value["version_observation"]["sha256"],
            "source_job": "neutral-test-process-not-a-provider-observation"}
        path = self.root / "normal-environment.json"
        fixture.put(path, reader.encoded(normal))
        value["normal_environment"] = fixture.file_ref(path)
        return value

    def admit(self, value=None, interval=None):
        selected = self.selection() if value is None else value
        raw = reader.encoded(selected)
        return admission.admit_app_server_provider(selection_raw=raw, selection_sha256=sha256(raw).hexdigest(),
            source_root=self.fixture.source_root, source_files=full_rows(self.fixture.source_root),
            original_interval=self.fixture.interval if interval is None else interval)

    def test_actual_constructor_only_and_full_closure_no_native_or_parent(self):
        cap = self.admit()
        value = cap.check_files()
        self.assertEqual(value["constructor_invocations"], 1)
        self.assertEqual(value["model_turns_submitted_here"], 0)
        self.assertFalse(value["parent_qualified"])
        self.assertFalse(value["private_audit_authorized"])
        for name in ("hia_maintenance_judge.py", "hia_agent_codex_transport.py",
                     "hia_macro_codex_provider.py", "hia_maintenance_provider.py"):
            self.assertIn("tools/" + name, value["source_closure"])
        self.assertEqual(cap.provider.original_deadline_ns, self.fixture.interval["deadline_ns"])

    def test_expired_original_owner_prevents_even_import(self):
        interval = dict(self.fixture.interval)
        interval["origin_ns"] -= 190_000_000_000
        interval["deadline_ns"] -= 190_000_000_000
        with patch.object(admission.importlib, "import_module", side_effect=AssertionError("must not import")):
            with self.assertRaisesRegex(ValueError, "exhausted"):
                self.admit(interval=interval)

    def test_original_clock_cannot_be_extended_or_typed_as_boolean(self):
        for change in ({"deadline_ns": True}, {"boot_id": "foreign"},
                       {"deadline_ns": self.fixture.interval["deadline_ns"] + 1}):
            with self.subTest(change=change), self.assertRaises(ValueError):
                self.admit(interval={**self.fixture.interval, **change})

    def test_original_home_must_equal_observed_environment(self):
        selected = self.selection()
        path = Path(selected["normal_environment"]["path"])
        normal = json.loads(path.read_bytes()); normal["variables"]["HOME"] = "/different-home"
        fixture.put(path, reader.encoded(normal)); selected["normal_environment"] = fixture.file_ref(path)
        with self.assertRaisesRegex(ValueError, "inherited unchanged"):
            self.admit(selected)

    def test_credential_environment_is_not_read_or_serialized(self):
        class NamesOnly(dict):
            def __getitem__(self, key):
                if key == "OPENAI_API_KEY":
                    raise AssertionError("credential value must not be read")
                return super().__getitem__(key)
        with self.assertRaisesRegex(ValueError, "credential"):
            admission.environment_matches({"variables": {}}, NamesOnly(OPENAI_API_KEY=None))

    def test_missing_home_is_not_filled_from_default(self):
        with self.assertRaisesRegex(ValueError, "inherited unchanged"):
            admission.environment_matches({"variables": {"PATH": "/bin"}}, {"PATH": "/bin"})

    def test_mcp_names_must_be_frozen_sorted_unique_and_injection_free(self):
        base = self.selection()
        for names in (["node_repl", "hepta-paper-cloud"], ["node_repl", "node_repl"],
                      ["node.repl"], [True], "node_repl"):
            selected = {**base, "disabled_mcp_servers": names}
            raw = reader.encoded(selected)
            with self.subTest(names=names), self.assertRaises(ValueError):
                admission.selected_document(raw, sha256(raw).hexdigest())

    def test_legacy_profile_or_missing_selection_cannot_enter_new_reader(self):
        selected = self.selection(); selected["profile"] = "codex-0.159.2"
        raw = reader.encoded(selected)
        with self.assertRaises(ValueError): admission.selected_document(raw, sha256(raw).hexdigest())
        selected = self.selection(); del selected["state_seed"]
        raw = reader.encoded(selected)
        with self.assertRaises(ValueError): admission.selected_document(raw, sha256(raw).hexdigest())

    def test_selection_raw_hash_suffix_and_boolean_extent_refused(self):
        raw = reader.encoded(self.selection())
        with self.assertRaises(ValueError): admission.selected_document(raw, "a" * 64)
        with self.assertRaises(ValueError): admission.selected_document(raw + b"\n", sha256(raw + b"\n").hexdigest())
        selected = self.selection(); selected["binary"]["bytes"] = True
        raw = reader.encoded(selected)
        with self.assertRaises(ValueError): admission.selected_document(raw, sha256(raw).hexdigest())

    def test_changed_seed_after_admission_invalidates_capability(self):
        cap = self.admit()
        fixture.put(self.root / "seed/queue_1.sqlite-wal", b"changed")
        with self.assertRaises(ValueError): cap.check_files()
        with self.assertRaises(ValueError): _ = cap.binding

    def test_provider_import_path_cannot_be_foreign(self):
        module = sys.modules[admission.LEGACY_PROMPT]
        captured = {"tools/hia_maintenance_provider.py": {}}
        with patch.object(module, "__file__", "/foreign/hia_maintenance_provider.py"):
            with self.assertRaises(ValueError): admission.imported_sources(self.fixture.source_root, captured)

    def test_provider_constructor_has_only_original_absolute_deadline(self):
        cap = self.admit(); description = cap.provider.description()
        self.assertEqual(description["original_cell_deadline_ns"], self.fixture.interval["deadline_ns"])
        self.assertEqual(description["disabled_mcp_servers"], ["hepta-paper-cloud", "node_repl"])
        self.assertEqual(description["requested_http_and_stream_retries"], 0)

    def test_unregistered_project_import_closure_refused(self):
        rows = full_rows(self.fixture.source_root)
        del rows["tools/hia_maintenance_judge.py"]
        files = reader.Files(read_deadline_ns=time.monotonic_ns() + 10_000_000_000)
        with self.assertRaisesRegex(ValueError, "unregistered"):
            admission.capture_provider_sources(self.fixture.source_root, rows, files)

    def test_source_parser_refuses_implicit_native_package_import(self):
        for raw in (b"import hepta.hia_safe_core\n", b"from hepta import hia_safe_core\n",
                    b"from . import foreign\n", b"from tools import *\n"):
            with self.subTest(raw=raw), self.assertRaises(ValueError): admission._dependencies(raw)

    def test_only_exact_legacy_storage_bytes_exclude_unused_old_cli(self):
        raw = (self.fixture.source_root / admission.LEGACY_STORAGE_SOURCE).read_bytes()
        self.assertIn("tools/qualify_hia_macro_campaign.py", admission._dependencies(raw))
        self.assertNotIn("tools/qualify_hia_macro_campaign.py",
                         admission._dependencies(raw, legacy_storage_only=True))
        with self.assertRaises(ValueError):
            admission._dependencies(raw + b"# changed\n", legacy_storage_only=True)

    def test_source_only_selection_cannot_mint_admission(self):
        with self.assertRaises(ValueError):
            admission.ProviderAdmission(None, provider=None, files=None, interval={}, binding={},
                                        normal={}, captured={}, source_root=self.root)


class CalibrationPromptControls(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory(prefix="hia-app-turn-neutral-")
        self.root = Path(self.temp.name)
        self.public = {key: "neutral-public-data" for key in prompt_module.PUBLIC_FIELDS}
        self.public["id"] = "neutral-not-a-registered-task"
        self.grammar = "neutral grammar only"
    def tearDown(self):
        self.temp.cleanup()

    def original(self, calibration):
        request = prompt_module.request_document(self.public, [], {}, self.grammar, calibration=calibration)
        original = fixture.NeutralOriginal(self.root, output_name="provider.1", request=request,
                                          prompt=prompt_module.prompt_bytes(request))
        turn = {"index": 1, "receipt": original.receipt,
                "receipt_sha256": sha256(original.receipt_raw).hexdigest()}
        return original, turn

    def test_complete_public_calibration_turn_reads_new_layout(self):
        original, turn = self.original([])
        value = self.call(original, turn)
        self.assertEqual(value["charged_model_tokens"], 17)
        self.assertFalse(value["private_audit_authorized"])
        self.assertFalse((self.root / "provider.1/transport/PROCESS.json").exists())

    def test_complete_heldout_prompt_uses_exact_two_closed_feedback_values(self):
        expected = [{"public": "first"}, {"public": "second"}]
        original, turn = self.original(expected)
        value = self.call(original, turn, expected)
        self.assertEqual(value["charged_model_tokens"], 17)
        self.assertFalse(value["provider_readback"].binding["cell_qualified"])

    def call(self, original, turn, expected=()):
        return admission.read_app_server_turn(cell_root=self.root, turn=turn, number=1,
            public=self.public, grammar=self.grammar, selection=original.selected,
            source_root=original.source_root, source_files=original.source_files,
            original_interval=original.interval, provider_parent_pid=original.parent_pid,
            interpreter=original.interpreter, read_deadline_ns=time.monotonic_ns() + 10_000_000_000,
            expected_calibration=expected)

    def test_wrong_missing_swapped_or_substituted_calibration_rejected_before_provider_read(self):
        expected = [{"public": "first"}, {"public": "second"}]
        original, turn = self.original(expected)
        for supplied in ([], expected[:1], list(reversed(expected)), [{"public": "foreign"}, expected[1]]):
            with self.subTest(supplied=supplied), patch.object(reader, "read_completed_attempt",
                    side_effect=AssertionError("cannot read provider before prompt closure")):
                with self.assertRaises(ValueError): self.call(original, turn, supplied)

    def test_public_foreign_field_refused_before_provider_read(self):
        original, turn = self.original([])
        request = json.loads(original.request_raw); request["private_oracle"] = True
        raw = reader.encoded(request); original.object(raw)
        original.receipt["request_sha256"] = sha256(raw).hexdigest(); original.publish()
        turn = {"index": 1, "receipt": original.receipt,
                "receipt_sha256": sha256(original.receipt_raw).hexdigest()}
        with patch.object(reader, "read_completed_attempt", side_effect=AssertionError("no read")):
            with self.assertRaises(ValueError): self.call(original, turn)

    def test_original_receipt_number_bool_and_changed_bytes_refused(self):
        original, turn = self.original([])
        for changed in ({**turn, "index": True}, {**turn, "receipt_sha256": "a" * 64}):
            with self.subTest(changed=changed["index"]), self.assertRaises((ValueError, FileNotFoundError)):
                self.call(original, changed)


if __name__ == "__main__":
    unittest.main()
