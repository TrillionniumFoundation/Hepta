"""Public slot observations: durable replay, one WAL view and actual native entries.

Source tests use the retained hosted owner. Native tests require a matching
current-source cold compiler and forbid the selected owners' hosted fallbacks.
"""
from __future__ import annotations

from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import json
import os
from pathlib import Path
import struct
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, AgentStore, wire
from hepta.hia_json_preflight_native import NativeHiaJsonImage

ROOT = Path(__file__).resolve().parents[1]
JOURNAL = "HEPTA_HIA_AGENT_JOURNAL_MANIFEST"
LEDGER = "HEPTA_HIA_SLOT_LEDGER_MANIFEST"
COLD = "HEPTA_HIA_SLOT_STATUS_COLD_REPORT"
MAX_U64 = (1 << 64) - 1
ORIGINAL_TOOL_OBJECTS_SHA256 = "796219fce02084eb28fb42a255130d71f9148eea96db85674d70cb69fb571ce1"


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"),
                      ensure_ascii=False, allow_nan=False).encode("utf-8")


def hosted_environment():
    return {key: value for key, value in os.environ.items()
            if not key.startswith("HEPTA_HIA_")}


def domain_rows(store):
    # Normal request/cost journal writes are deliberately outside this set.
    return {table: [tuple(row) for row in store.db.execute(
        "SELECT * FROM " + table + " ORDER BY rowid")]
        for table in ("slots", "versions", "leases", "artifacts", "contexts")}


class SlotStatusCases:
    native = False

    def setUp(self):
        env = hosted_environment()
        if self.native:
            env.update(self.selections)
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.stack.enter_context(patch.dict(os.environ, env, clear=True))
        temporary = self.stack.enter_context(tempfile.TemporaryDirectory(prefix="hia-slot-status-"))
        self.state = Path(temporary) / "state"
        self.service = HIAAgentService(self.state)
        self.addCleanup(self.service.close)
        self.peer = AgentStore(self.state)
        self.addCleanup(self.peer.close)
        self.before = {"id": "before", "sha256": "0" * 64,
                       "uri": "hia://artifacts/before"}
        self.after = {"id": "after", "sha256": "1" * 64,
                      "uri": "hia://artifacts/after"}
        with self.peer.transaction():
            self.peer.db.execute("INSERT INTO slots VALUES (?,?,?,?,?)",
                ("live", "context-before", "0", "0", "fixed-abi"))
            for generation, artifact in (("0", self.before), ("1", self.after)):
                self.peer.db.execute("INSERT INTO versions VALUES (?,?,?)",
                    ("live", generation, wire(artifact).decode()))

    def invoke(self, key, slot="live", *, arguments=None, service=None):
        service = self.service if service is None else service
        arguments = ({"catalog_sha256": service.catalog_sha256,
                      "request_key": key, "target_slot": slot}
                     if arguments is None else arguments)
        with ExitStack() as guards:
            if self.native and os.environ.get(JOURNAL):
                guards.enter_context(patch.object(HIAAgentService, "_reference_call",
                    side_effect=AssertionError("selected native journal fell back")))
            if self.native and service._slot_ledger is not None:
                for name in ("_reference_slot_snapshot", "_reference_slot_snapshot_with_presence"):
                    guards.enter_context(patch.object(HIAAgentService, name,
                        side_effect=AssertionError("selected native ledger fell back")))
            return service.call("hia_slot_status", arguments)

    def completed(self, key, slot="live", **kwargs):
        response = self.invoke(key, slot, **kwargs)
        self.assertEqual(response["status"], "completed", response)
        result = response["result"]
        self.assertEqual(result["catalog_sha256"], self.service.catalog_sha256)
        self.assertEqual(result["request_key"], key)
        self.assertEqual(result["target_slot"], slot)
        self.assertIs(result["snapshot_is_adoption_authority"], False)
        observation = result["native_observation"]
        self.assertEqual(observation["observation_scope"], "original_request")
        self.assertIs(observation["is_formal_proof"], False)
        self.assertIs(observation["execution_authority_granted"], False)
        if not self.native:
            self.assertIsNone(observation["journal"])
            self.assertIsNone(observation["slot_ledger"])
        return response

    def publish_after(self, *, generation="1", epoch="1"):
        with self.peer.transaction():
            self.peer.db.execute(
                "UPDATE slots SET generation=?,epoch=?,context_id='context-after' WHERE name='live'",
                (generation, epoch))
            self.peer.db.execute("INSERT INTO leases VALUES (?,?,?,?,?)",
                ("new-lease", "live", generation, wire(self.after).decode(), 1))

    def test_missing_slot_is_observed_without_domain_effects(self):
        before = domain_rows(self.service.store)
        response = self.completed("missing", "absent")
        result = response["result"]
        self.assertIs(result["present"], False)
        self.assertEqual(result["current"], {"generation": "0", "epoch": "0"})
        self.assertIsNone(result["active_artifact"])
        self.assertIsNone(result["context"])
        self.assertEqual(result["in_flight_leases"], 0)
        self.assertEqual(domain_rows(self.service.store), before)
        self.assertFalse(self.service.store.db.in_transaction)
        self.assertEqual(self.service.store.db.execute(
            "SELECT COUNT(*) FROM requests").fetchone()[0], 1)

    def test_generation_zero_is_present(self):
        before = domain_rows(self.service.store)
        result = self.completed("present-zero")["result"]
        self.assertIs(result["present"], True)
        self.assertEqual(result["current"], {"generation": "0", "epoch": "0"})
        self.assertEqual(result["active_artifact"], self.before)
        self.assertEqual(result["context"], "context-before")
        self.assertEqual(domain_rows(self.service.store), before)

    def test_same_key_replays_original_and_fresh_key_observes_change(self):
        original = self.completed("before")
        self.publish_after()
        before_replay = domain_rows(self.service.store)
        with patch.object(self.service, "_slot_status_snapshot",
                          side_effect=AssertionError("replay attempted a new observation")):
            self.assertEqual(self.invoke("before"), original)
        self.assertEqual(domain_rows(self.service.store), before_replay)
        fresh = self.completed("after")["result"]
        self.assertEqual(fresh["current"], {"generation": "1", "epoch": "1"})
        self.assertEqual(fresh["active_artifact"], self.after)
        self.assertEqual(fresh["in_flight_leases"], 1)
        self.assertEqual(original["result"]["current"], {"generation": "0", "epoch": "0"})

    def test_changed_target_under_same_key_conflicts_without_observation(self):
        self.completed("bound")
        before = domain_rows(self.service.store)
        with patch.object(self.service, "_slot_status_snapshot",
                          side_effect=AssertionError("conflict attempted observation")):
            response = self.invoke("bound", "different")
        self.assertEqual(response["status"], "rejected")
        self.assertEqual(response["error"]["code"], "E_HIA_REQUEST_CONFLICT")
        self.assertEqual(domain_rows(self.service.store), before)

    def test_changed_catalog_under_same_key_conflicts(self):
        self.completed("catalog-bound")
        response = self.invoke("catalog-bound", arguments={
            "catalog_sha256": "f" * 64, "request_key": "catalog-bound", "target_slot": "live"})
        self.assertEqual(response["status"], "rejected")
        self.assertEqual(response["error"]["code"], "E_HIA_REQUEST_CONFLICT")

    def test_completed_snapshot_replays_after_service_restart(self):
        original = self.completed("restart")
        self.publish_after()
        self.service.close()
        self.service = HIAAgentService(self.state)
        self.addCleanup(self.service.close)
        with patch.object(self.service, "_slot_status_snapshot",
                          side_effect=AssertionError("durable replay attempted observation")):
            self.assertEqual(self.invoke("restart"), original)

    def test_aba_keeps_generation_and_epoch_distinct(self):
        original = self.completed("aba-before")
        self.publish_after()
        with self.peer.transaction():
            self.peer.db.execute(
                "UPDATE slots SET generation='0',epoch='2',context_id='context-before' WHERE name='live'")
        fresh = self.completed("aba-after")
        self.assertEqual(fresh["result"]["current"], {"generation": "0", "epoch": "2"})
        self.assertEqual(fresh["result"]["active_artifact"], self.before)
        self.assertEqual(self.invoke("aba-before"), original)
        self.assertNotEqual(fresh["result"]["current"], original["result"]["current"])

    def test_public_snapshot_uses_one_real_wal_view(self):
        committed, errors = [], []

        def publish_between_reads(statement):
            if not statement.startswith("SELECT artifact FROM versions") or committed or errors:
                return
            try:
                self.publish_after()
                committed.append(True)
            except BaseException as error:
                errors.append(error)

        self.peer.db.execute("PRAGMA busy_timeout=250")
        self.service.store.db.set_trace_callback(publish_between_reads)
        try:
            result = self.completed("wal-before")["result"]
        finally:
            self.service.store.db.set_trace_callback(None)
        self.assertEqual(errors, [])
        self.assertEqual(committed, [True])
        self.assertEqual(result["current"], {"generation": "0", "epoch": "0"})
        self.assertEqual(result["active_artifact"], self.before)
        self.assertEqual(result["context"], "context-before")
        self.assertEqual(result["in_flight_leases"], 0)
        fresh = self.completed("wal-after")["result"]
        self.assertEqual(fresh["current"], {"generation": "1", "epoch": "1"})
        self.assertEqual(fresh["in_flight_leases"], 1)

    def test_public_journal_refuses_nested_transaction_without_rolling_it_back(self):
        with self.service.store.transaction():
            self.service.store.db.execute("UPDATE slots SET epoch='7' WHERE name='live'")
            response = self.invoke("nested")
            self.assertEqual(response["status"], "rejected", response)
            self.assertTrue(self.service.store.db.in_transaction)
            self.assertEqual(self.service.store.db.execute(
                "SELECT epoch FROM slots WHERE name='live'").fetchone()[0], "7")
            self.assertEqual(self.peer.db.execute(
                "SELECT epoch FROM slots WHERE name='live'").fetchone()[0], "0")
        self.assertEqual(self.peer.db.execute(
            "SELECT epoch FROM slots WHERE name='live'").fetchone()[0], "7")

    def test_failed_observation_cleans_its_owned_read_transaction(self):
        before = domain_rows(self.service.store)
        with patch.object(self.service, "_slot_status_snapshot", side_effect=OSError("read failed")):
            response = self.invoke("read-failed")
        self.assertEqual(response["status"], "rejected", response)
        self.assertFalse(self.service.store.db.in_transaction)
        self.assertEqual(domain_rows(self.service.store), before)
        self.completed("read-recovered")

    def test_shared_reader_preserves_callers_transaction_on_failure(self):
        with self.service.store.transaction():
            self.service.store.db.execute("UPDATE slots SET epoch='3' WHERE name='live'")
            with patch.object(self.service, "_slot_status_snapshot", side_effect=OSError("read failed")):
                with self.assertRaisesRegex(OSError, "read failed"):
                    self.service._hia_slot_status({
                        "catalog_sha256": self.service.catalog_sha256,
                        "request_key": "direct-helper", "target_slot": "live"})
            self.assertTrue(self.service.store.db.in_transaction)
            self.assertEqual(self.service.store.db.execute(
                "SELECT epoch FROM slots WHERE name='live'").fetchone()[0], "3")
        self.assertEqual(self.peer.db.execute(
            "SELECT epoch FROM slots WHERE name='live'").fetchone()[0], "3")

    def test_existing_slot_with_missing_version_is_rejected(self):
        with self.peer.transaction():
            self.peer.db.execute("DELETE FROM versions WHERE slot='live' AND generation='0'")
        before = domain_rows(self.service.store)
        response = self.invoke("missing-version")
        self.assertEqual(response["status"], "rejected", response)
        self.assertEqual(domain_rows(self.service.store), before)

    def test_existing_slot_with_null_artifact_is_rejected(self):
        with self.peer.transaction():
            self.peer.db.execute(
                "UPDATE versions SET artifact='null' WHERE slot='live' AND generation='0'")
        before = domain_rows(self.service.store)
        response = self.invoke("null-version")
        self.assertEqual(response["status"], "rejected", response)
        self.assertEqual(response["error"]["code"], "E_HIA_SLOT_STATUS")
        self.assertEqual(domain_rows(self.service.store), before)

    def test_current_u64_bounds_and_canonical_spelling(self):
        with self.peer.transaction():
            self.peer.db.execute("INSERT INTO versions VALUES (?,?,?)",
                ("live", str(MAX_U64), wire(self.before).decode()))
            self.peer.db.execute("UPDATE slots SET generation=?,epoch=? WHERE name='live'",
                (str(MAX_U64), str(MAX_U64)))
        result = self.completed("u64-max")["result"]
        self.assertEqual(result["current"], {"generation": str(MAX_U64), "epoch": str(MAX_U64)})
        for index, invalid in enumerate(("00", "-1", "+1", str(MAX_U64 + 1))):
            with self.subTest(invalid=invalid):
                with self.peer.transaction():
                    self.peer.db.execute("UPDATE slots SET epoch=? WHERE name='live'", (invalid,))
                response = self.invoke("bad-u64-" + str(index))
                self.assertEqual(response["status"], "rejected", response)
                self.assertEqual(response["error"]["code"], "E_HIA_RANGE")

    def test_invalid_observed_lease_count_cannot_complete(self):
        # This is an explicit foreign-result rejection fixture, not native
        # execution evidence for the substituted snapshot.
        snapshot = self.service.inspect_slot("live")
        for index, invalid in enumerate((-1, MAX_U64 + 1, True, "1", 1.5)):
            with self.subTest(invalid=invalid), patch.object(self.service, "_slot_status_snapshot",
                    return_value=({**snapshot, "in_flight_leases": invalid}, True, None)):
                response = self.invoke("bad-count-" + str(index))
                self.assertEqual(response["status"], "rejected", response)
                self.assertEqual(response["error"]["code"], "E_HIA_RANGE")

    def test_request_requires_all_three_fields_and_no_extra_authority(self):
        full = {"catalog_sha256": self.service.catalog_sha256,
                "request_key": "required", "target_slot": "live"}
        with patch.object(self.service, "_slot_status_snapshot",
                          side_effect=AssertionError("invalid request reached slot read")):
            for field in full:
                args = dict(full)
                del args[field]
                args["request_key"] = "missing-" + field if field != "request_key" else None
                if field == "request_key":
                    del args["request_key"]
                with self.subTest(field=field):
                    self.assertEqual(self.invoke("unused", arguments=args)["status"], "rejected")
            args = {**full, "request_key": "extra", "context": "foreign-authority"}
            self.assertEqual(self.invoke("unused", arguments=args)["status"], "rejected")

    def test_unconfirmed_original_request_is_not_reissued(self):
        self.completed("intent")
        self.service.store.db.execute("UPDATE requests SET state='running',response=NULL")
        before = domain_rows(self.service.store)
        with patch.object(self.service, "_slot_status_snapshot",
                          side_effect=AssertionError("unknown original was reissued")):
            response = self.invoke("intent")
        self.assertEqual(response["status"], "rejected", response)
        self.assertEqual(response["error"]["code"], "E_HIA_REQUEST_UNKNOWN")
        self.assertEqual(domain_rows(self.service.store), before)


class SlotStatusSourceTests(SlotStatusCases, unittest.TestCase):
    def test_original_tool_objects_and_private_ordinal_are_preserved(self):
        from hepta.hia_agent_journal_native import TOOLS
        catalog = json.loads((ROOT / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes())
        self.assertEqual(len(catalog["tools"]), 12)
        original_tools = deepcopy(catalog["tools"][:11])
        # The separately selected leaf-immediates v2 adds exactly eight
        # closed enum entries. Check every complete current list before
        # removing only those reviewed tokens from the historical projection.
        # The original whole-object hash and private ordinals remain below.
        current_methods = [
            "core_admission", "canonical_core_identity", "finite_domain",
            "compositional_scalar_effect", "context_budget_exhausted",
            "checked_explicit_machine_choices", "canonical_lowering_unsupported",
            "complete_native_rederivation", "independent_safe_core_machine_validation",
            "independent_scalar_call_supplied_elf_validation",
            "independent_scalar_call_core_equivalence",
            "independent_selfhost_scalar_shared_validation",
            "independent_selfhost_scalar_leaf_validation",
            "independent_selfhost_scalar_leaf_immediates_validation",
            "arm64-scalar-supplied-object-smt-v1",
        ]
        for name in ("hia_verify", "hia_emit"):
            tool = next(item for item in original_tools if item["name"] == name)
            result = tool["outputSchema"]["properties"]["result"]
            branches = (result, result["allOf"][0]["else"],
                        result["allOf"][0]["else"]["allOf"][0]["else"])
            for branch in branches:
                if name == "hia_verify":
                    values = branch["properties"]["checks"]["items"]["properties"][
                        "checker"]["properties"]["method"]["enum"]
                    self.assertEqual(values, current_methods)
                    values.remove("independent_selfhost_scalar_leaf_immediates_validation")
                else:
                    values = branch["properties"]["selfhost_delivery_profile"]["enum"]
                    self.assertEqual(values, [
                        "selfhost-scalar-shared-v1", "selfhost-scalar-leaf-v1",
                        "selfhost-scalar-leaf-immediates-v2",
                    ])
                    values.remove("selfhost-scalar-leaf-immediates-v2")
        for name in ("hia_evaluate", "hia_adopt"):
            tool = next(item for item in original_tools if item["name"] == name)
            values = tool["outputSchema"]["properties"]["result"]["properties"][
                "selfhost_execution_profile"]["enum"]
            self.assertEqual(values, [
                "selfhost-scalar-shared-execution-v1",
                "selfhost-scalar-leaf-execution-v1",
                "selfhost-scalar-leaf-immediates-execution-v2",
            ])
            values.remove("selfhost-scalar-leaf-immediates-execution-v2")
        # Check the optional keyed observation extension before restoring
        # the complete historical tool objects guarded by the original hash.
        describe = next(tool for tool in original_tools if tool["name"] == "hia_describe")
        describe_input = describe["inputSchema"]
        describe_result = describe["outputSchema"]["properties"]["result"]
        self.assertNotIn("observation_key", describe_input.get("required", ()))
        self.assertNotIn("observation_key", describe_result.get("required", ()))
        self.assertEqual(describe_input["properties"].pop("observation_key"), {
            "type": "string", "pattern": "^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,191}$",
            "description": "One explicit read-only observation. ASCII identifier, "
                           "1-192 characters; no whitespace. Reuse only for an identical retry.",
        })
        self.assertEqual(describe_result["properties"].pop("observation_key"), {
            "type": "string", "pattern": "^[A-Za-z0-9][A-Za-z0-9_.:/-]{0,191}$",
        })
        observation_suffix = (
            " Use a new observation_key for an explicit current observation; retry the same "
            "key with identical arguments to observe its original result. Omitting the key "
            "preserves legacy discovery replay.")
        self.assertEqual(describe["description"].count(observation_suffix), 1)
        self.assertTrue(describe["description"].endswith(observation_suffix))
        describe["description"] = describe["description"][:-len(observation_suffix)]
        # Check the complete current enum before projecting only the reviewed
        # assembly and declared-module additions back to the historical wire.
        candidate = next(tool for tool in original_tools if tool["name"] == "hia_candidate")
        formats = candidate["inputSchema"]["properties"]["change"]["oneOf"][0]["properties"]["format"]["enum"]
        self.assertEqual(formats, ["hia-asm.v1", "hia-asm.v2", "core-json", "core-workspace-json.v1", "module-workspace-json.v1"])
        formats.remove("hia-asm.v2")
        formats.remove("module-workspace-json.v1")
        new_workspace_description = (
            "An explicitly selected Typed workspace producer accepts "
            "core-workspace-json.v1 or explicit module-workspace-json.v1 imports. The declared-module "
            "form checks exact interfaces through the same native graph and retains its original wrapper "
            "and deterministic legacy projection separately. It retains the original workspace separately from "
            "canonical Core, binds the compile-only context entry and actual installed three-owner "
            "identity, and invokes no module-object or linker entry during admission. Other producers "
            "reject those formats; patches do not carry authority to replace this binding.")
        original_workspace_description = (
            "An explicitly selected Typed workspace producer accepts "
            "only core-workspace-json.v1 imports. It retains the original workspace separately from "
            "canonical Core, binds the compile-only context entry and actual installed three-owner "
            "identity, and invokes no module-object or linker entry during admission. Other producers "
            "reject that format; patches do not carry authority to replace this binding.")
        self.assertEqual(candidate["description"].count(new_workspace_description), 1)
        candidate["description"] = candidate["description"].replace(
            new_workspace_description, original_workspace_description, 1)
        # The source-object extension has an explicit selected branch. Restore
        # only its complete original else and exact appended descriptions so
        # the same historical object hash still guards all default contracts.
        suffixes = {
            "hia_candidate": " A separate operator-pinned complete-pipeline source profile imports primitive-v8 core-json only and retains one closed workspace with the exact source, cold report, pipeline manifest and executable originals. No tool argument selects these paths or grants execution authority.",
            "hia_verify": " The complete-pipeline source object profile supports only Core admission with a core subject and no base. This performs no native entry and proves no machine refinement.",
            "hia_emit": " The complete-pipeline source object profile calls build_core_pipeline_object under its unchanged public deadline, returning hia-native-complete-pipeline-source for an unexecuted canonical object. Both original output files and all inner limitations survive in the outer build receipt. Inner capture metadata is retained without inventing stderr bodies. Replay does not recompile; evaluate, adopt and rollback remain unsupported.",
        }
        for tool in original_tools:
            if tool["name"] in suffixes:
                suffix = suffixes[tool["name"]]
                self.assertTrue(tool["description"].endswith(suffix))
                tool["description"] = tool["description"][:-len(suffix)]
            if tool["name"] in ("hia_verify", "hia_emit"):
                selected = tool["outputSchema"]["properties"]["result"]
                self.assertEqual(len(selected["allOf"]), 1)
                branch = selected["allOf"][0]
                self.assertEqual(set(branch), {"if", "then", "else"})
                self.assertEqual(branch["if"], {"required": ["complete_pipeline_source_profile"]})
                self.assertEqual(branch["then"]["required"],
                                 ["complete_pipeline_source_profile", "target_triple", "object_format"])
                self.assertNotIn("complete_pipeline_source_profile", branch["else"]["properties"])
                tool["outputSchema"]["properties"]["result"] = branch["else"]
        # The scalar-call execution extension changes only these two output
        # fields, exact exclusivity clauses and exact appended descriptions.
        # Assert each allowed addition before restoring the complete old tool
        # objects. The historical whole-object hash below remains unchanged.
        execution_suffixes = {
            "hia_evaluate": " The separately selected scalar-call-loaded-execution-v1 applies original scalar-call SMT before loading and before/after complete RX observation in each owned child. No retained proof skips future same-child validation.",
            "hia_adopt": " The explicit scalar-call-loaded-execution-v1 retains the same two-subject requirement and fresh future execution checks for its finite unsigned nontrapping call DAG.",
        }
        for tool in original_tools:
            if tool["name"] not in execution_suffixes:
                continue
            suffix = execution_suffixes[tool["name"]]
            self.assertTrue(tool["description"].endswith(suffix))
            self.assertEqual(tool["description"].count(suffix), 1)
            tool["description"] = tool["description"][:-len(suffix)]
            result = tool["outputSchema"]["properties"]["result"]
            self.assertEqual(result["properties"].pop("scalar_call_execution_profile"),
                             {"type": "string", "enum": ["scalar-call-loaded-execution-v1"]})
            self.assertNotIn("scalar_call_execution_profile", result["required"])
            self.assertEqual(result.pop("not"),
                             {"required": ["selfhost_execution_profile", "scalar_call_execution_profile"]})
        verify = next(tool for tool in original_tools if tool["name"] == "hia_verify")
        result = verify["outputSchema"]["properties"]["result"]
        # Restore only the exact new Core-equivalence method and its closed
        # scope constraint. The old whole-object hash still guards every other
        # schema field; it is not replaced with a newly convenient digest.
        verification_paths = (
            result["properties"]["checks"]["items"],
            result["allOf"][0]["else"]["properties"]["checks"]["items"],
        )
        core_method = "independent_scalar_call_core_equivalence"
        for verification in verification_paths:
            methods = verification["properties"]["checker"]["properties"]["method"]["enum"]
            self.assertEqual(methods.count(core_method), 1)
            methods.remove(core_method)
            core_subject = verification["properties"]["subject"]["oneOf"][0]["properties"]
            self.assertEqual(core_subject["kind"], {"const": "core"})
            self.assertEqual(verification.pop("allOf"), [{
                "if": {"properties": {"checker": {"properties": {"method": {"const": core_method}}}}},
                "then": {"properties": {
                    "claim": {"const": "behavior_equivalence"},
                    "property": {"properties": {"id": {"const": "behavior_equivalence"}}},
                    "subject": {"properties": {"kind": {"const": "core"},
                        "base_program": core_subject["base_program"]["anyOf"][0],
                        "base_core_sha256": {"type": "string", "pattern": "^[0-9a-f]{64}$"}}},
                    "checker": {"properties": {"name": {
                        "const": "hepta.hia_scalar_call_equivalence.validate_equivalence"}}},
                }},
            }])
        method_paths = (
            result["properties"]["checks"]["items"]["properties"]["checker"]
                ["properties"]["method"]["enum"],
            result["allOf"][0]["else"]["properties"]["checks"]["items"]
                ["properties"]["checker"]["properties"]["method"]["enum"],
        )
        # The scalar-call validator adds exactly one method at each explicit
        # schema path. Every other byte of the original tool objects is pinned.
        method = "independent_scalar_call_supplied_elf_validation"
        for methods in method_paths:
            self.assertEqual(methods.count(method), 1)
            methods.remove(method)
        self.assertEqual(sha256(canonical(original_tools)).hexdigest(),
                         ORIGINAL_TOOL_OBJECTS_SHA256)
        self.assertEqual(TOOLS[11:], ("hia_resource_read", "hia_slot_status"))
        self.assertEqual(tuple(row["name"] for row in catalog["tools"]),
                         tuple(name for name in TOOLS if name != "hia_resource_read"))

    def test_leaf_immediates_projection_rejects_missing_duplicate_unknown_or_moved_tokens(self):
        catalog_path = ROOT / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"
        catalog = json.loads(catalog_path.read_bytes())
        original_read = Path.read_bytes
        branch_paths = (
            ("outputSchema", "properties", "result"),
            ("outputSchema", "properties", "result", "allOf", 0, "else"),
            ("outputSchema", "properties", "result", "allOf", 0, "else",
             "allOf", 0, "else"),
        )
        locations = [
            ("hia_verify", branch + ("properties", "checks", "items", "properties",
             "checker", "properties", "method", "enum"),
             "independent_selfhost_scalar_leaf_immediates_validation")
            for branch in branch_paths
        ] + [
            ("hia_emit", branch + ("properties", "selfhost_delivery_profile", "enum"),
             "selfhost-scalar-leaf-immediates-v2")
            for branch in branch_paths
        ] + [
            (name, ("outputSchema", "properties", "result", "properties",
                    "selfhost_execution_profile", "enum"),
             "selfhost-scalar-leaf-immediates-execution-v2")
            for name in ("hia_evaluate", "hia_adopt")
        ]
        self.assertEqual(len(locations), 8)
        for name, path, token in locations:
            for mutation in ("missing", "duplicate", "unknown", "moved"):
                changed = deepcopy(catalog)
                values = next(tool for tool in changed["tools"] if tool["name"] == name)
                for component in path:
                    values = values[component]
                if mutation == "missing":
                    values.remove(token)
                elif mutation == "duplicate":
                    values.append(token)
                elif mutation == "unknown":
                    values[values.index(token)] = token + "-unreviewed"
                else:
                    values.remove(token)
                    values.insert(0, token)
                raw = canonical(changed)
                with self.subTest(tool=name, path=path, mutation=mutation), patch.object(
                        Path, "read_bytes", lambda item: raw if item == catalog_path
                        else original_read(item)):
                    with self.assertRaises(AssertionError):
                        self.test_original_tool_objects_and_private_ordinal_are_preserved()

    def test_historical_whole_objects_and_private_ordinals_still_reject_unreviewed_changes(self):
        from hepta.hia_agent_journal_native import TOOLS
        catalog_path = ROOT / "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json"
        catalog = json.loads(catalog_path.read_bytes())
        original_read = Path.read_bytes
        for mutation in ("unrelated-description", "unreviewed-property", "tool-order"):
            changed = deepcopy(catalog)
            tool = next(item for item in changed["tools"] if item["name"] == "hia_read")
            if mutation == "unrelated-description":
                tool["description"] += " Unreviewed contract change."
            elif mutation == "unreviewed-property":
                tool["unreviewed_authority"] = True
            else:
                changed["tools"][0], changed["tools"][1] = (
                    changed["tools"][1], changed["tools"][0])
            raw = canonical(changed)
            with self.subTest(mutation=mutation), patch.object(
                    Path, "read_bytes", lambda item: raw if item == catalog_path
                    else original_read(item)):
                with self.assertRaises(AssertionError):
                    self.test_original_tool_objects_and_private_ordinal_are_preserved()
        for changed in (TOOLS[:11] + ("hia_slot_status", "hia_resource_read"),
                        TOOLS + ("hia_unreviewed",)):
            with self.subTest(private_ordinals=changed[11:]), patch(
                    "hepta.hia_agent_journal_native.TOOLS", changed):
                with self.assertRaises(AssertionError):
                    self.test_original_tool_objects_and_private_ordinal_are_preserved()

    def test_typed_workspace_still_refuses_before_any_store_read(self):
        service = HIAAgentService.__new__(HIAAgentService)
        service.typed_workspace = object()
        service.hosted_scalar = None
        service.complete_pipeline_source = None
        with self.assertRaises(AgentRejected) as error:
            service._observe_slot("live", lambda _slot: self.fail("unsupported profile read a slot"))
        self.assertEqual(error.exception.code, "E_HIA_TYPED_WORKSPACE_PROFILE")

    def test_native_fixture_requires_explicit_cold_before_build_or_files(self):
        with patch.dict(os.environ, hosted_environment(), clear=True), patch(
                "tools.build_hia_json_preflight.build", side_effect=AssertionError("implicit build")):
            with self.assertRaisesRegex(ValueError, "matching current-source cold report"):
                SlotStatusNativeTests.setUpClass()

    def test_unadmitted_image_cannot_supply_observation_identity(self):
        image = NativeHiaJsonImage.__new__(NativeHiaJsonImage)
        image.image_sha256 = "1" * 64
        with self.assertRaisesRegex(ValueError, "captured loader identities"):
            image._observation_identity()

    def test_direct_loader_records_the_exact_original_manifest(self):
        from hepta.hia_json_preflight_native import _load_manifest
        class FakeImage(NativeHiaJsonImage):
            def __init__(self, image, expected_sha256):
                self.image_sha256 = sha256(image).hexdigest()
                if self.image_sha256 != expected_sha256:
                    raise ValueError("foreign image bytes")
        with tempfile.TemporaryDirectory(prefix="hia-slot-loader-") as name:
            folder = Path(name)
            image = b"explicit nonexecutable loader fixture"
            (folder / "image.bin").write_bytes(image)
            source_hash = sha256(b"source fixture").hexdigest()
            manifest = {"schema": "fixture", "source_sha256": source_hash,
                        "image_path": "image.bin", "image_sha256": sha256(image).hexdigest(),
                        "compiler_sha256": "2" * 64}
            raw = canonical(manifest)
            path = folder / "manifest.json"
            path.write_bytes(raw)
            loaded = _load_manifest(str(path), raw, source_hash, "fixture", FakeImage)
            path.write_bytes(b"later unrelated bytes")
            self.assertEqual(loaded._observation_identity(), {
                "manifest_sha256": sha256(raw).hexdigest(), "source_sha256": source_hash,
                "image_sha256": sha256(image).hexdigest()})

    def test_pinned_bundle_uses_the_same_captured_loader_identity(self):
        from hepta import hia_native_helpers as helpers
        class FakeImage(NativeHiaJsonImage):
            def __init__(self, image, expected_sha256):
                self.image_sha256 = sha256(image).hexdigest()
                if self.image_sha256 != expected_sha256:
                    raise ValueError("foreign image bytes")
        with tempfile.TemporaryDirectory(prefix="hia-slot-bundle-") as name:
            folder = Path(name)
            source = folder / "source.hepta"
            source.write_bytes(b"explicit source identity fixture")
            image = b"explicit nonexecutable mapping fixture"
            (folder / "image.bin").write_bytes(image)
            raw = canonical({"schema": "fixture", "source_sha256": sha256(source.read_bytes()).hexdigest(),
                "image_path": "image.bin", "image_sha256": sha256(image).hexdigest(),
                "compiler_sha256": "3" * 64})
            manifest = folder / "manifest.json"
            manifest.write_bytes(raw)
            bundle_raw = canonical({"schema": helpers.SCHEMA, "target": helpers.TARGET,
                "abi": helpers.ABI, "helpers": [{"selector": LEDGER,
                    "manifest_path": str(manifest), "manifest_sha256": sha256(raw).hexdigest()}]})
            bundle = folder / "bundle.json"
            bundle.write_bytes(bundle_raw)
            module = SimpleNamespace(SCHEMA="fixture", SOURCE=source, NativeSlotLedger=FakeImage)
            with patch.object(helpers.importlib, "import_module", return_value=module):
                binding = helpers.NativeHelpersBinding(str(bundle), sha256(bundle_raw).hexdigest())
            loaded, = binding.images.values()
            self.assertEqual(loaded._observation_identity(), {
                "manifest_sha256": sha256(raw).hexdigest(),
                "source_sha256": sha256(source.read_bytes()).hexdigest(),
                "image_sha256": sha256(image).hexdigest()})
            manifest.write_bytes(b"changed manifest")
            with self.assertRaises(ValueError):
                binding.check_files()


class SlotStatusNativeTests(SlotStatusCases, unittest.TestCase):
    native = True

    @classmethod
    def setUpClass(cls):
        cold = os.environ.get(COLD)
        if not cold:
            raise ValueError("slot status native tests require a matching current-source cold report")
        from tools.build_hia_json_preflight import admit_cold_build, build
        from tools.build_hia_slot_ledger import build as build_ledger
        cold_path = Path(cold).resolve(strict=True)
        cold_bytes = cold_path.read_bytes()
        outer = json.loads(cold_bytes)
        nested_bytes = Path(outer["nested_report"]).read_bytes()
        nested = json.loads(nested_bytes)
        compiler = Path(nested["generations"][-1]["produced_image"])
        compiler_bytes = compiler.read_bytes()
        admitted = admit_cold_build(compiler_bytes, cold_bytes)
        evidence = os.environ.get("HEPTA_HIA_SLOT_STATUS_EVIDENCE")
        cls.temporary = None
        if evidence:
            cls.folder = Path(evidence) / cls.__name__
            cls.folder.mkdir(mode=0o700, parents=True)
        else:
            cls.temporary = tempfile.TemporaryDirectory(prefix="hia-slot-status-native-")
            cls.addClassCleanup(cls.temporary.cleanup)
            cls.folder = Path(cls.temporary.name)
        cls.journal_manifest = build(cls.folder / "journal", compiler, cold_path,
                                     candidate="agent-journal")
        cls.ledger_manifest = build_ledger(cls.folder / "ledger", compiler, cold_path)
        if (cold_path.read_bytes() != cold_bytes
                or Path(outer["nested_report"]).read_bytes() != nested_bytes
                or admit_cold_build(compiler_bytes, cold_bytes) != admitted):
            raise AssertionError("slot status fixture cold evidence changed")
        cls.selections = {JOURNAL: str(cls.journal_manifest), LEDGER: str(cls.ledger_manifest)}
        (cls.folder / "selection.json").write_bytes(canonical({
            "mode": "MATCHING_CURRENT_SOURCE_COLD_BUILD", "cold_report": str(cold_path),
            "cold_sha256": sha256(cold_bytes).hexdigest(), "compiler": str(compiler),
            "compiler_sha256": sha256(compiler_bytes).hexdigest(),
            "manifests": {key: {"path": path, "sha256": sha256(Path(path).read_bytes()).hexdigest()}
                          for key, path in cls.selections.items()},
            "hosted_journal_fallback_allowed": False, "hosted_slot_fallback_allowed": False}) + b"\n")

    def test_actual_native_entry_receipts_bind_this_snapshot_and_replay(self):
        from hepta.hia_agent_journal_native import JournalSession
        from hepta.hia_slot_ledger_native import NativeSlotLedger
        run, transition = JournalSession._run, NativeSlotLedger.transition
        journal_returns, ledger_returns = [], []

        def record_journal(session, stage, *args, **kwargs):
            result = run(session, stage, *args, **kwargs)
            if stage == 5 and session.tool == "hia_slot_status":
                journal_returns.append((bytes(session._state), session.image._observation_identity()))
            return result

        def record_ledger(image, request, state=None):
            result = transition(image, request, state)
            if struct.unpack_from("<Q", request, 8)[0] == 2:
                ledger_returns.append((result.raw, image._observation_identity()))
            return result

        with patch.object(JournalSession, "_run", record_journal), patch.object(
                NativeSlotLedger, "transition", record_ledger):
            original = self.completed("actual-entries")
            self.assertEqual(len(journal_returns), 1)
            self.assertEqual(len(ledger_returns), 1)
            result = original["result"]
            observed = result["native_observation"]
            journal_state, journal_identity = journal_returns[0]
            ledger_raw, ledger_identity = ledger_returns[0]
            self.assertEqual(struct.unpack_from("<Q", journal_state, 16)[0], 13)
            self.assertEqual(struct.unpack_from("<Q", journal_state, 8)[0], 10)
            self.assertEqual(struct.unpack_from("<Q", ledger_raw, 56)[0], 2)
            self.assertEqual(observed["journal"]["state_sha256"], sha256(journal_state).hexdigest())
            self.assertEqual(observed["slot_ledger"]["receipt_sha256"], sha256(ledger_raw).hexdigest())
            args = {"catalog_sha256": self.service.catalog_sha256,
                    "request_key": "actual-entries", "target_slot": "live"}
            expected_digest = sha256(canonical(
                self.service._journal_request_binding("hia_slot_status", args))).hexdigest()
            self.assertEqual(observed["journal"]["request_digest"], expected_digest)
            self.assertEqual(observed["journal"]["stage"], 5)
            self.assertEqual(observed["journal"]["action"], 1)
            for component, identity, path in (
                    ("journal", journal_identity, self.journal_manifest),
                    ("slot_ledger", ledger_identity, self.ledger_manifest)):
                manifest_bytes = Path(path).read_bytes()
                manifest = json.loads(manifest_bytes)
                self.assertEqual(identity["manifest_sha256"], sha256(manifest_bytes).hexdigest())
                self.assertEqual(identity["source_sha256"], manifest["source_sha256"])
                self.assertEqual(identity["image_sha256"], manifest["image_sha256"])
                for key, value in identity.items():
                    self.assertEqual(observed[component][key], value)
            self.publish_after()
            self.assertEqual(self.invoke("actual-entries"), original)
            self.assertEqual(len(journal_returns), 1)
            self.assertEqual(len(ledger_returns), 1)
            fresh = self.completed("actual-new")
            self.assertEqual(len(journal_returns), 2)
            self.assertEqual(len(ledger_returns), 2)
            self.assertNotEqual(fresh["result"]["native_observation"]["journal"]["request_digest"],
                                observed["journal"]["request_digest"])
            self.assertEqual(self.invoke("actual-entries"), original)

    def test_mixed_component_selections_are_explicit(self):
        for journal, ledger in ((True, False), (False, True)):
            with self.subTest(journal=journal, ledger=ledger):
                env = hosted_environment()
                if journal:
                    env[JOURNAL] = str(self.journal_manifest)
                if ledger:
                    env[LEDGER] = str(self.ledger_manifest)
                with patch.dict(os.environ, env, clear=True), tempfile.TemporaryDirectory(
                        prefix="hia-slot-status-mixed-") as temporary:
                    service = HIAAgentService(Path(temporary) / "state")
                    try:
                        result = self.invoke("mixed", "absent", service=service)
                        self.assertEqual(result["status"], "completed", result)
                        observed = result["result"]["native_observation"]
                        self.assertEqual(observed["journal"] is not None, journal)
                        self.assertEqual(observed["slot_ledger"] is not None, ledger)
                    finally:
                        service.close()

    def test_pinned_worker_bundle_exposes_actual_both_component_entries(self):
        from hepta.hia_native_helpers import native_helpers_scope, SCHEMA, TARGET, ABI
        raw = canonical({"schema": SCHEMA, "target": TARGET, "abi": ABI,
            "helpers": [{"selector": key, "manifest_path": path,
                         "manifest_sha256": sha256(Path(path).read_bytes()).hexdigest()}
                        for key, path in self.selections.items()]})
        with tempfile.TemporaryDirectory(prefix="hia-slot-status-worker-") as temporary:
            folder = Path(temporary)
            bundle = folder / "helpers.json"
            bundle.write_bytes(raw)
            with patch.dict(os.environ, hosted_environment(), clear=True), native_helpers_scope(
                    str(bundle), sha256(raw).hexdigest()):
                service = HIAAgentService(folder / "state")
                try:
                    response = self.invoke("pinned", "absent", service=service)
                    self.assertEqual(response["status"], "completed", response)
                    observation = response["result"]["native_observation"]
                    self.assertEqual(observation["journal"]["tool_ordinal"], 13)
                    self.assertEqual(observation["slot_ledger"]["opcode"], 2)
                    for name, key in (("journal", JOURNAL), ("slot_ledger", LEDGER)):
                        self.assertEqual(observation[name]["manifest_sha256"],
                                         sha256(Path(self.selections[key]).read_bytes()).hexdigest())
                finally:
                    service.close()


if __name__ == "__main__":
    unittest.main()
