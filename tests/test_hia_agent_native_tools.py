"""HIA tool qualification from an independent client boundary.

These tests exercise records, actual direct code, native calls and conditional
publication. A successful checker invocation is never assumed to prove another
claim, an unrelated artifact, or an unbounded input domain.
"""
from __future__ import annotations

from copy import deepcopy
from datetime import datetime
from hashlib import sha256
import builtins
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import time
import unittest
from unittest.mock import patch

from jsonschema import Draft202012Validator

from hepta.hia_agent_service import HIAAgentService
from tools.hia_agent_native_qualification import (
    CATALOG_PATH, Session, ToolClient, add_program, branch_program,
    exhaustive_u8_workload, json_bytes, scripted_loop,
)


class AgentToolCase(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-agent-test-")
        self.root = Path(self.temporary.name)
        self.state_root = self.root / "state"
        self.files_root = self.root / "files"
        self.files_root.mkdir()
        self.service = HIAAgentService(self.state_root, artifact_roots=(self.files_root,))
        self.client = ToolClient(self.service.call)
        self.session = Session(self.client, prefix=self._testMethodName)

    def tearDown(self):
        self.service.close()
        self.temporary.cleanup()

    def reject(self, tool, arguments):
        """Send malformed input through the server, bypassing client validation."""
        result = self.service.call(tool, deepcopy(arguments))
        Draft202012Validator(self.client.tools[tool]["outputSchema"]).validate(result)
        self.assertEqual(result["status"], "rejected", result)
        self.assertIn("error", result)
        self.assertNotIn("result", result)
        return result

    def build_pair(self, *, document=None, candidate=None, workload=None, budget=None,
                   objective=None):
        session = self.session
        document = document or add_program()
        candidate = candidate or add_program(optimized=True)
        workload = workload or exhaustive_u8_workload()
        session.freeze(workload, budget=budget, objective=objective)
        base = session.import_program(document)
        session.freeze(workload, baseline=base, budget=budget, objective=objective)
        revised = session.import_program(candidate)
        base_check = session.verify(base)
        check = session.verify(revised)
        baseline_build = session.emit(base, receipts=[base_check["verification_receipt"]])
        build = session.emit(revised, receipts=[check["verification_receipt"]])
        encoding = session.encoding(revised, build)
        receipts = [check["verification_receipt"], encoding["verification_receipt"]]
        return base, revised, baseline_build, build, receipts


class ArtifactContractTests(AgentToolCase):
    def test_compact_discovery_preserves_every_request_and_response_schema(self):
        session = self.session
        resource = session.manifest["resources"]["tool_input_catalog"]
        discovery = self.client.result("hia_describe", {"section": "manifest"})
        self.assertIn(resource, discovery["resources"])
        original = session.read(session.manifest["resources"]["tool_catalog"])
        compact = session.read(resource)
        self.assertLessEqual(len(compact), 65536)
        self.assertLess(len(compact), len(original) // 4)
        index = json.loads(compact)
        self.assertEqual(index["schema"], "hepta.hia.agent.tool-input-catalog.v1")
        self.assertEqual(index["catalog_sha256"], sha256(original).hexdigest())
        self.assertEqual(index["source_catalog"],
                         session.manifest["resources"]["tool_catalog"])
        catalog_tools = json.loads(original)["tools"]
        self.assertEqual([row["name"] for row in index["tools"]],
                         [row["name"] for row in catalog_tools])
        with patch.object(subprocess, "Popen", side_effect=AssertionError("discovery executed a child")):
            for row, original_tool in zip(index["tools"], catalog_tools):
                with self.subTest(tool=row["name"]):
                    self.assertEqual(set(row), {"name", "description", "inputSchema",
                                                "annotations", "output_schema"})
                    for name in ("name", "description", "inputSchema", "annotations"):
                        self.assertEqual(row[name], original_tool[name])
                    self.assertEqual(session.read_json(row["output_schema"]),
                                     original_tool["outputSchema"])
        self.assertFalse(session.manifest["cold_start_learning_or_net_benefit_proved"])
        self.assertIn("tool_input_catalog", session.manifest["cold_start"][0])

    def test_compact_verifier_schema_keeps_conditional_subject_and_base_requirements(self):
        index = self.session.read_json(self.session.manifest["resources"]["tool_input_catalog"])
        schema = next(row["inputSchema"] for row in index["tools"] if row["name"] == "hia_verify")
        validator = Draft202012Validator(schema)
        examples = self.session.read_json(self.service.resources["verification_examples"])
        request = deepcopy(examples["examples"]["core_equivalence"]["arguments"])
        validator.validate(request)
        request["base_program"] = None
        self.assertFalse(validator.is_valid(request))
        request = deepcopy(examples["examples"]["emitted_native"]["arguments"])
        validator.validate(request)
        request["subject"] = {"kind": "core"}
        self.assertFalse(validator.is_valid(request))
        request = deepcopy(examples["examples"]["core_equivalence"]["arguments"])
        request["verified"] = True
        self.assertFalse(validator.is_valid(request))

    def test_compact_client_discovers_without_reading_the_full_catalog(self):
        client = ToolClient(self.service.call, catalog_path=None)
        self.assertIsNone(client.catalog)
        self.assertEqual(set(client.tools), set(self.client.tools))
        self.assertEqual({name for name, row in client.tools.items() if "outputSchema" in row},
                         {"hia_describe", "hia_read"})
        for name, row in client.tools.items():
            self.assertEqual(row["inputSchema"], self.client.tools[name]["inputSchema"])
        session = Session(client, prefix="compact-client")
        artifact = session.artifact("discovered request and response contracts")
        self.assertEqual(session.read(artifact), b"discovered request and response contracts")
        self.assertEqual(client.tools["hia_artifact"]["outputSchema"],
                         self.client.tools["hia_artifact"]["outputSchema"])
        full = session.manifest["resources"]["tool_catalog"]
        self.assertFalse(any(row["arguments"].get("artifact") == full
                             for row in client.records if row["tool"] == "hia_read"))

    def test_compact_client_revalidates_bootstrap_before_mutating_calls(self):
        called = []
        def corrupted_describe(tool, arguments):
            called.append(tool)
            response = deepcopy(self.service.call(tool, arguments))
            if tool == "hia_describe":
                response["unadvertised_authority"] = True
            return response
        from jsonschema.exceptions import ValidationError
        with self.assertRaises(ValidationError):
            ToolClient(corrupted_describe, catalog_path=None)
        self.assertTrue(called)
        self.assertTrue(set(called) <= {"hia_describe", "hia_read"})

    def test_compact_client_rejects_changed_resource_bytes_before_mutation(self):
        called = []
        def corrupted_read(tool, arguments):
            called.append(tool)
            response = deepcopy(self.service.call(tool, arguments))
            if tool == "hia_read" and arguments["artifact"] == self.service.resources["tool_input_catalog"]:
                result = response["result"]
                self.assertEqual(result["encoding"], "utf8")
                result["content"] = result["content"].replace("hia_describe", "hia_describf", 1)
            return response
        from tools.hia_agent_native_transport import QualificationFailure
        with self.assertRaisesRegex(QualificationFailure, "issued digest"):
            ToolClient(corrupted_read, catalog_path=None)
        self.assertTrue(set(called) <= {"hia_describe", "hia_read"})

    def test_tools_listing_matches_complete_schemas_in_both_discovery_modes(self):
        listing = [{"name": name, "inputSchema": deepcopy(row["inputSchema"])}
                   for name, row in self.client.tools.items()]
        listing.append({"name": "unrelated_tool", "inputSchema": {"type": "object"}})
        listing.reverse()
        for row in listing:
            row["inputSchema"] = dict(reversed(list(row["inputSchema"].items())))
        compact = ToolClient(self.service.call, catalog_path=None)
        for client in (self.client, compact):
            with self.subTest(compact=client.catalog is None):
                before = deepcopy(client.records)
                result = client.verify_tool_listing(listing)
                self.assertEqual(result["hia_tools"], sorted(client.tools))
                self.assertEqual(result["total_tools"], len(client.tools) + 1)
                self.assertIs(result["request_schemas_exact"], True)
                self.assertEqual(client.records, before)

    def test_tools_listing_refuses_missing_duplicate_and_malformed_members(self):
        from tools.hia_agent_native_transport import QualificationFailure
        listing = [{"name": name, "inputSchema": deepcopy(row["inputSchema"])}
                   for name, row in self.client.tools.items()]
        before = deepcopy(self.client.records)
        malformed = (None, {}, listing + [deepcopy(listing[0])], listing + [None],
                     listing + [{"name": ""}],
                     listing + [{"name": "hia_unadvertised", "inputSchema": {}}],
                     [row for row in listing if row["name"] != "hia_slot_status"])
        for index, changed in enumerate(malformed):
            with self.subTest(case=index), self.assertRaises(QualificationFailure):
                self.client.verify_tool_listing(changed)
        self.assertEqual(self.client.records, before)

    def test_tools_listing_refuses_conditional_numeric_and_unknown_field_drift(self):
        from tools.hia_agent_native_transport import QualificationFailure
        listing = [{"name": name, "inputSchema": deepcopy(row["inputSchema"])}
                   for name, row in self.client.tools.items()]
        before = deepcopy(self.client.records)
        for change in ("conditional", "byte-bound", "unknown-field", "boolean-as-number", "nonfinite"):
            altered = deepcopy(listing)
            rows = {row["name"]: row["inputSchema"] for row in altered}
            if change == "conditional":
                del rows["hia_verify"]["allOf"]
            elif change == "byte-bound":
                rows["hia_read"]["properties"]["max_bytes"]["maximum"] -= 1
            elif change == "unknown-field":
                rows["hia_read"]["additionalProperties"] = True
            elif change == "nonfinite":
                rows["hia_read"]["properties"]["max_bytes"]["maximum"] = float("nan")
            else:
                rows["hia_read"]["additionalProperties"] = 0
                self.assertEqual(rows["hia_read"], self.client.tools["hia_read"]["inputSchema"])
            with self.subTest(change=change), self.assertRaisesRegex(
                    QualificationFailure, "request schema"):
                self.client.verify_tool_listing(altered)
        self.assertEqual(self.client.records, before)

    def test_cli_checks_paginated_listing_before_business_in_both_modes(self):
        from tools import hia_agent_native_qualification as qualification
        from tools.hia_agent_native_transport import MCPStdio, QualificationFailure
        base = [{"name": name, "inputSchema": deepcopy(row["inputSchema"])}
                for name, row in self.client.tools.items()]
        for contract_source in ("retained-catalog", "compact-discovery"):
            for variant in ("exact", "missing-slot", "conditional"):
                with self.subTest(contract_source=contract_source, variant=variant):
                    listing = deepcopy(base)
                    if variant == "missing-slot":
                        listing = [row for row in listing if row["name"] != "hia_slot_status"]
                    elif variant == "conditional":
                        verify = next(row for row in listing if row["name"] == "hia_verify")
                        del verify["inputSchema"]["allOf"]
                    transport = object.__new__(MCPStdio)
                    transport.timeout = 5
                    transport.protocol_records = []
                    transport.initialized = {"fixture_transport": True}
                    page_requests, tool_calls = [], []

                    def rpc(method, params, *, deadline=None):
                        if method == "tools/list":
                            page_requests.append(deepcopy(params))
                            if params == {}:
                                result = {"tools": listing[:6], "nextCursor": "page-two"}
                            else:
                                self.assertEqual(params, {"cursor": "page-two"})
                                result = {"tools": listing[6:]}
                        else:
                            self.assertEqual(method, "tools/call")
                            tool_calls.append(params["name"])
                            # This fixture refuses business tools independently
                            # of the boundary being tested.
                            self.assertIn(params["name"], ("hia_describe", "hia_read"))
                            result = {"structuredContent": self.service.call(
                                params["name"], deepcopy(params["arguments"]))}
                        transport.protocol_records.append({
                            "request": {"method": method, "params": deepcopy(params)},
                            "response": {"result": deepcopy(result)}})
                        return result

                    output = self.root / (contract_source + "-" + variant + ".json")
                    expected_error = RuntimeError if variant == "exact" else QualificationFailure
                    expected_text = "business boundary reached" if variant == "exact" else (
                        "missing HIA tool" if variant == "missing-slot" else "request schema differs")
                    with patch.object(transport, "rpc", side_effect=rpc), \
                         patch.object(transport, "close") as close, \
                         patch.object(qualification, "MCPStdio", return_value=transport), \
                         patch.object(qualification, "scripted_loop",
                                      side_effect=RuntimeError("business boundary reached")) as business:
                        with self.assertRaisesRegex(expected_error, expected_text):
                            qualification.main([
                                "--output", str(output), "--campaign-id", "listing-" + variant,
                                "--mcp-command-json", '["controlled-mcp-fixture"]',
                                "--contract-source", contract_source])
                    # The original list_tools and call methods run against a
                    # controlled RPC peer; no subprocess or native code runs.
                    self.assertEqual(page_requests, [{}, {"cursor": "page-two"}])
                    self.assertTrue(set(tool_calls) <= {"hia_describe", "hia_read"})
                    close.assert_called_once_with()
                    recorded = json.loads(output.read_bytes())
                    self.assertEqual(recorded["status"], "failed")
                    self.assertEqual(recorded["tools_list"], listing)
                    self.assertFalse(recorded["formal_endpoint_qualified"])
                    self.assertFalse(recorded["current_agent_tool_discovery_established"])
                    if variant == "exact":
                        business.assert_called_once()
                        self.assertTrue(recorded["tools_list_contract"]["request_schemas_exact"])
                    else:
                        business.assert_not_called()
                        self.assertIsNone(recorded["tools_list_contract"])
                        if contract_source == "retained-catalog":
                            self.assertEqual(tool_calls, [])
                        else:
                            self.assertIn("hia_describe", tool_calls)
                            self.assertIn("hia_read", tool_calls)

    def test_discovery_is_readable_and_source_bound(self):
        session = self.session
        self.assertEqual(session.catalog_sha256, sha256(CATALOG_PATH.read_bytes()).hexdigest())
        self.assertTrue(set(("compiler", "target", "artifact", "validation", "lowering", "plan"))
                        <= set(session.profiles))
        for section in ("language", "backend", "examples", "diagnostics", "plans"):
            result = self.client.result("hia_describe", {"section": section})
            self.assertEqual(result["catalog_sha256"], session.catalog_sha256)
            for artifact in result["resources"]:
                self.assertTrue(session.read(artifact))
        support = json.loads(session.read(self.service.resources["self_hosting_core_support"]))
        self.assertEqual(support["schema"], "hepta.hia.selfhost-core-support.v1")
        from tools.hia_selfhost_contract import validate_contract
        # Discovery must expose the exact current source-bound contract, not
        # merely a historically hard-coded profile label.
        self.assertEqual(support, validate_contract())
        self.assertEqual(support["limits"]["function_results"], 3)
        self.assertEqual(support["limits"]["tail_self_call_additional_frames"], 0)
        backend = self.client.result("hia_describe", {"section": "backend"})
        self.assertIn(self.service.resources["self_hosting_core_support"], backend["resources"])

    def test_utf8_pagination_preserves_bytes_and_rejects_cross_artifact_cursor(self):
        content = "x" * 511 + "雪🧪" * 1200 + "end"
        artifact = self.session.artifact(content)
        self.assertEqual(self.session.read(artifact, max_bytes=512), content.encode("utf-8"))
        first = self.client.result("hia_read", {
            "catalog_sha256": self.session.catalog_sha256, "artifact": artifact, "max_bytes": 512})
        self.assertIsNotNone(first["next_cursor"])
        another = self.session.artifact("unrelated content" * 100)
        self.reject("hia_read", {"catalog_sha256": self.session.catalog_sha256,
            "artifact": another, "cursor": first["next_cursor"], "max_bytes": 512})

    def test_high_escape_pages_obey_serialized_response_bound(self):
        content = "\0" * 65536
        artifact = self.session.artifact(content)
        self.assertEqual(self.session.read(artifact), content.encode())
        pages = [row["response"] for row in self.client.records
                 if row["tool"] == "hia_read" and row["arguments"]["artifact"] == artifact]
        self.assertTrue(pages)
        self.assertTrue(all(len(json_bytes(page)) < 512 * 1024 for page in pages))

    def test_issued_reference_fields_and_actual_bytes_are_verified(self):
        artifact = self.session.artifact("untrusted source data")
        for field, value in (("id", "../../escape"), ("sha256", "0" * 64),
                             ("uri", "hia://artifacts/not-the-issued-uri")):
            forged = {**artifact, field: value}
            with self.subTest(field=field):
                self.reject("hia_read", {"catalog_sha256": self.session.catalog_sha256,
                                         "artifact": forged})
        stored = self.state_root / "artifacts" / artifact["sha256"]
        self.assertTrue(stored.is_file())
        stored.chmod(0o600)
        stored.write_bytes(b"changed behind the artifact reference")
        self.reject("hia_read", {"catalog_sha256": self.session.catalog_sha256,
                                 "artifact": artifact})

    def test_file_capture_enforces_roots_regular_identity_and_expected_hash(self):
        target = self.files_root / "input.json"
        target.write_text("bounded file contents")
        payload = {"kind": "path", "path": str(target),
                   "expected_sha256": sha256(target.read_bytes()).hexdigest(), "max_bytes": 4096}
        args = self.session.arguments(context=False,
            artifact_profile=self.session.profiles["artifact"], source=payload)
        result = self.client.result("hia_artifact", args)
        self.assertEqual(self.session.read(result["artifact"]), target.read_bytes())
        self.assertFalse(result["content_admitted_as_program"])
        self.assertFalse(result["execution_authority_granted"])
        outside = self.root / "not-authorized.txt"
        outside.write_text("outside capture roots")
        link = self.files_root / "symlink"
        link.symlink_to(outside)
        for path, digest, limit in ((outside, None, 4096), (link, None, 4096),
                                    (target, "0" * 64, 4096), (target, None, 4)):
            with self.subTest(path=path, digest=digest, limit=limit):
                self.reject("hia_artifact", self.session.arguments(context=False,
                    artifact_profile=self.session.profiles["artifact"], source={
                        "kind": "path", "path": str(path), "expected_sha256": digest,
                        "max_bytes": limit}))

    def test_exact_request_replay_survives_restart_and_changed_body_rejects(self):
        args = self.session.arguments(context=False,
            artifact_profile=self.session.profiles["artifact"],
            source={"kind": "utf8", "text": "one durable effect"})
        first = self.client.call("hia_artifact", args)
        second = self.client.call("hia_artifact", args)
        self.assertEqual(first, second)
        restarted = HIAAgentService(self.state_root, artifact_roots=(self.files_root,))
        self.assertEqual(restarted.call("hia_artifact", args), first)
        changed = deepcopy(args)
        changed["source"]["text"] = "different effect under same key"
        self.reject("hia_artifact", changed)
        self.assertEqual(restarted.call("hia_artifact", args), first)
        restarted.close()

        # A cached response is still tied to this service's helper selection.
        # Stub only the identity observation, retaining the actual persisted
        # request and public call path; no business effect may be reissued.
        retained = [tuple(row) for row in self.service.store.db.execute(
            "SELECT * FROM requests ORDER BY key")]
        for expected, observed in ((None, "a" * 64), ("a" * 64, None),
                                   ("a" * 64, "b" * 64)):
            identities = dict(self.service.identities)
            if expected is None:
                identities.pop("native_helpers_sha256", None)
            else:
                identities["native_helpers_sha256"] = expected
            current = {} if observed is None else {"native_helpers_sha256": observed}
            with self.subTest(expected=expected, observed=observed), \
                    patch.object(self.service, "identities", identities), \
                    patch("hepta.hia_native_helpers.native_helpers_identity", return_value=current), \
                    patch.object(self.service, "_hia_artifact", side_effect=AssertionError("reissued cached effect")):
                refused = self.reject("hia_artifact", args)
                self.assertEqual(refused["error"]["code"], "E_HIA_IMPLEMENTATION_STALE")
        with patch.object(self.service, "identities", {
                **self.service.identities, "native_helpers_sha256": "a" * 64}), \
                patch("hepta.hia_native_helpers.native_helpers_identity",
                      return_value={"native_helpers_sha256": "a" * 64}), \
                patch.object(self.service, "_hia_artifact", side_effect=AssertionError("reissued stable cached effect")):
            self.assertEqual(self.service.call("hia_artifact", args), first)
        self.assertEqual(self.service.call("hia_artifact", args), first)
        self.assertEqual([tuple(row) for row in self.service.store.db.execute(
            "SELECT * FROM requests ORDER BY key")], retained)

    def test_unknown_fields_stale_catalog_and_profile_do_not_gain_admission(self):
        self.reject("hia_describe", {"section": "manifest", "verified": True})
        self.reject("hia_describe", {"section": "manifest", "max_bytes": 10 ** 400})
        for change in ({"catalog_sha256": "0" * 64},
                       {"artifact_profile": {"id": "invented", "sha256": "0" * 64}},
                       {"principal": "administrator"}):
            args = self.session.arguments(context=False,
                artifact_profile=self.session.profiles["artifact"],
                source={"kind": "utf8", "text": "does not grant authority"})
            args.update(change)
            self.reject("hia_artifact", args)

    def test_process_killed_after_effect_leaves_unknown_intent_and_never_replays(self):
        """Interrupt the real process between retained artifact and result commit."""
        args = self.session.arguments(context=False,
            artifact_profile=self.session.profiles["artifact"],
            source={"kind": "utf8", "text": "durably stored before interrupted report"})
        marker = self.root / "effect-visible"
        script = r'''
import json,pathlib,sys,time
from hepta.hia_agent_service import HIAAgentService
service=HIAAgentService(sys.argv[1],artifact_roots=(sys.argv[2],))
original=service._hia_artifact
def stop_after_effect(arguments):
    result=original(arguments)
    pathlib.Path(sys.argv[3]).write_text(json.dumps(result))
    time.sleep(300)
    return result
service._hia_artifact=stop_after_effect
print(json.dumps(service.call("hia_artifact",json.loads(sys.argv[4]))),flush=True)
'''
        child = subprocess.Popen([sys.executable, "-c", script, str(self.state_root),
            str(self.files_root), str(marker), json.dumps(args)],
            cwd=CATALOG_PATH.parents[1], stdout=subprocess.PIPE, stderr=subprocess.PIPE)
        try:
            deadline = time.monotonic() + 10
            while not marker.exists() and child.poll() is None and time.monotonic() < deadline:
                time.sleep(0.01)
            self.assertTrue(marker.exists(), "fault injection did not reach the post-effect checkpoint")
            child.kill()
            child.communicate(timeout=5)
        finally:
            if child.poll() is None:
                child.kill()
                child.communicate(timeout=5)
        retained = json.loads(marker.read_text())["artifact"]
        self.assertEqual(self.session.read(retained), args["source"]["text"].encode())
        first = self.reject("hia_artifact", args)
        self.assertEqual(first["error"]["code"], "E_HIA_REQUEST_UNKNOWN")
        self.assertEqual(first["error"]["retry_action"], "observe_original")
        second = self.reject("hia_artifact", args)
        self.assertEqual(second["error"]["code"], "E_HIA_REQUEST_UNKNOWN")
        changed = deepcopy(args)
        changed["source"]["text"] = "attempt to replace interrupted request"
        conflict = self.reject("hia_artifact", changed)
        self.assertEqual(conflict["error"]["code"], "E_HIA_REQUEST_CONFLICT")


class CandidateAndVerificationTests(AgentToolCase):
    def test_core_rejection_phase_is_independent_of_import_representation(self):
        from hepta.hia_agent_assembly import render_assembly

        session = self.session
        session.freeze(exhaustive_u8_workload())
        valid = add_program()
        valid["schema"] = "hepta.hia.program.v8"
        assembly = render_assembly(valid)
        invalid = deepcopy(valid)
        invalid["functions"][0]["returns"] = ["u32"]
        sources = (("core-json", invalid),
                   ("hia-asm.v1", assembly.replace("-> (u8)", "-> (u32)")))
        for form, content in sources:
            with self.subTest(format=form):
                source = session.artifact(content)
                args = session.arguments(change={"kind": "import", "format": form,
                                                 "source": source})
                response = self.reject("hia_candidate", args)
                self.assertEqual(response["error"]["code"], "E_HIA_TYPE")
                self.assertEqual(response["error"]["phase"], "core_verification")
                self.assertEqual(response["error"]["message"],
                                 "E_HIA_TYPE: return type/arity mismatch")
                self.assertEqual(self.service.call("hia_candidate", args), response)
                repaired = session.artifact(valid if form == "core-json" else assembly)
                changed = deepcopy(args)
                changed["change"]["source"] = repaired
                conflict = self.reject("hia_candidate", changed)
                self.assertEqual(conflict["error"]["code"], "E_HIA_REQUEST_CONFLICT")
                result = self.client.result("hia_candidate", session.arguments(change={
                    "kind": "import", "format": form, "source": repaired}))
                self.assertTrue(result["core_admitted"])

        malformed = session.artifact(assembly.replace("ret(answer)", "ret("))
        syntax = self.reject("hia_candidate", session.arguments(change={
            "kind": "import", "format": "hia-asm.v1", "source": malformed}))
        self.assertEqual(syntax["error"]["code"], "E_HIA_ASSEMBLY")
        self.assertEqual(syntax["error"]["phase"], "syntax")
        schema = self.reject("hia_candidate", session.arguments(change={
            "kind": "import", "format": "unsupported", "source": malformed}))
        self.assertEqual(schema["error"]["code"], "E_HIA_SCHEMA")
        self.assertEqual(schema["error"]["phase"], "admission")

    def test_core_import_preserves_an_explicit_checker_phase(self):
        from hepta.hia_program import HIAProgramRejected

        session = self.session
        session.freeze(exhaustive_u8_workload())
        source = session.artifact(add_program())
        for phase in ("target", "representation"):
            with self.subTest(phase=phase):
                failure = HIAProgramRejected("selected profile refused", "E_HIA_PROFILE")
                failure.phase = phase
                with patch("hepta.hia_agent_service.verify_program", side_effect=failure):
                    response = self.reject("hia_candidate", session.arguments(change={
                        "kind": "import", "format": "core-json", "source": source}))
                self.assertEqual(response["error"]["code"], "E_HIA_PROFILE")
                self.assertEqual(response["error"]["phase"], phase)

    def test_invalid_candidate_is_repaired_with_an_explicit_new_request(self):
        session = self.session
        session.freeze(exhaustive_u8_workload())
        invalid = add_program()
        invalid["functions"][0]["blocks"][0]["ops"][-1]["args"] = ["x", "undefined"]
        source = session.artifact(invalid)
        args = session.arguments(change={"kind": "import", "format": "core-json", "source": source})
        rejection = self.reject("hia_candidate", args)
        self.assertEqual(self.service.call("hia_candidate", args), rejection)
        candidate = session.import_program(add_program())
        result = session.verify(candidate)
        self.assertEqual(result["checks"][0]["claim"], "core_admission")
        self.assertEqual(result["checks"][0]["status"], "proved")
        self.assertFalse(result["adopted"])

    def test_patch_binds_canonical_base_and_whole_candidate_is_rechecked(self):
        session = self.session
        session.freeze(exhaustive_u8_workload())
        original = session.import_program(add_program())
        operation = deepcopy(add_program()["functions"][0]["blocks"][0]["ops"][0])
        operation["attrs"]["value"] = 7
        patch = {"schema": "hepta.hia.patch.v1", "expected_sha256": original["sha256"],
            "edits": [{"action": "replace_operation", "function": "transform", "block": "entry",
                       "index": 0, "operation": operation}]}
        patch_ref = session.artifact(patch)
        args = session.arguments(change={"kind": "patch", "base_program": original,
            "patch_schema": patch["schema"], "patch": patch_ref})
        result = self.client.result("hia_candidate", args)
        self.assertNotEqual(result["candidate"]["sha256"], original["sha256"])
        self.assertFalse(result["behavior_equivalence_proved"])
        self.assertEqual(result["base_program"], original)
        stale = session.arguments(change={"kind": "patch", "base_program": result["candidate"],
            "patch_schema": patch["schema"], "patch": patch_ref})
        self.reject("hia_candidate", stale)
        self.assertEqual(session.read_json(original)["functions"][0]["blocks"][0]["ops"][0]["attrs"]["value"], 6)

    def test_stale_context_and_foreign_validation_profile_are_rejected(self):
        session = self.session
        session.freeze(exhaustive_u8_workload())
        candidate = session.import_program(add_program())
        for field, value in (("context", {**session.context, "sha256": "0" * 64}),
                             ("validation_profile", {**session.profiles["validation"], "sha256": "0" * 64})):
            args = session.arguments(candidate=candidate, base_program=None,
                validation_profile=session.profiles["validation"], subject={"kind": "core"},
                claims=["core_admission"])
            args[field] = value
            self.reject("hia_verify", args)

    def test_unknown_or_refuted_equivalence_cannot_be_reported_as_core_admission(self):
        session = self.session
        session.freeze(exhaustive_u8_workload())
        base = session.import_program(add_program())
        changed = session.import_program(add_program(optimized=True, increment=8))
        result = session.verify(changed, base=base, claims=["core_admission", "behavior_equivalence"])
        checks = {check["claim"]: check for check in result["checks"]}
        self.assertEqual(checks["core_admission"]["status"], "proved")
        self.assertIn(checks["behavior_equivalence"]["status"], ("refuted", "unknown", "unsupported"))
        self.assertTrue(checks["behavior_equivalence"]["domain"])

    def test_matching_return_values_do_not_hide_different_first_trap(self):
        session = self.session
        session.freeze(exhaustive_u8_workload())
        original = add_program(optimized=True)
        fn = original["functions"][0]
        fn["effects"] = ["trap"]
        fn["blocks"][0]["ops"] = [
            {"op": "const", "args": [], "out": [{"name": "one", "type": "u8"}], "attrs": {"value": 1}},
            {"op": "const", "args": [], "out": [{"name": "zero", "type": "u8"}], "attrs": {"value": 0}},
            {"op": "int.add.checked", "args": ["x", "one"],
             "out": [{"name": "sum", "type": "u8"}], "attrs": {}},
            {"op": "int.div.checked", "args": ["x", "zero"],
             "out": [{"name": "answer", "type": "u8"}], "attrs": {}},
        ]
        reordered = deepcopy(original)
        operations = reordered["functions"][0]["blocks"][0]["ops"]
        operations[2], operations[3] = operations[3], operations[2]
        base = session.import_program(original)
        candidate = session.import_program(reordered)
        result = session.verify(candidate, base=base, claims=["behavior_equivalence"])
        check = result["checks"][0]
        self.assertIn(check["status"], ("refuted", "unknown", "unsupported"), check)

    def test_allocation_resource_trace_difference_is_not_value_equivalence(self):
        session = self.session
        session.freeze(exhaustive_u8_workload())
        original = add_program(optimized=True)
        original["functions"][0]["effects"] = ["alloc", "trap"]
        operations = original["functions"][0]["blocks"][0]["ops"]
        operations[0:0] = [
            {"op": "const", "args": [], "out": [{"name": "size", "type": "usize"}], "attrs": {"value": 1}},
            {"op": "buffer.new", "args": ["size"], "out": [{"name": "owner", "type": "buffer"}], "attrs": {}},
            {"op": "owner.drop", "args": ["owner"], "out": [], "attrs": {}},
        ]
        removed = add_program(optimized=True)
        removed["functions"][0]["effects"] = ["alloc", "trap"]
        base = session.import_program(original)
        candidate = session.import_program(removed)
        result = session.verify(candidate, base=base, claims=["behavior_equivalence"])
        self.assertIn(result["checks"][0]["status"], ("refuted", "unknown", "unsupported"))

    def test_changed_cfg_and_alpha_names_do_not_implicitly_expand_validator_domain(self):
        session = self.session
        workload = {"schema": "hepta.hia.agent.workload.v1", "cases": [
            {"function": "select_value", "arguments": [True]}],
            "warmup_iterations": 0, "repetitions": 1}
        session.freeze(workload)
        original = branch_program()
        # Rename one block and its reference; this is legal Core. A supported
        # exhaustive bool profile may prove it. A structural-only validator
        # must report its narrower domain instead of trusting matching names.
        renamed = deepcopy(original)
        renamed["functions"][0]["blocks"][1]["id"] = "renamed_yes"
        renamed["functions"][0]["blocks"][0]["term"]["then"]["target"] = "renamed_yes"
        base = session.import_program(original)
        candidate = session.import_program(renamed)
        result = session.verify(candidate, base=base, claims=["behavior_equivalence"])
        check = result["checks"][0]
        if check["status"] == "proved":
            self.assertTrue(check["domain"])
            self.assertIsNotNone(check["evidence_artifact"])
        else:
            self.assertIn(check["status"], ("unknown", "unsupported"))
        diverged = deepcopy(renamed)
        diverged["functions"][0]["blocks"][0]["term"]["else"]["target"] = "renamed_yes"
        # The no block is now unreachable and may be rejected at Core admission;
        # if admitted, the False input refutes behavioral equivalence.
        source = session.artifact(diverged)
        response = self.client.call("hia_candidate", session.arguments(change={
            "kind": "import", "format": "core-json", "source": source}), expected_status=None)
        if response["status"] == "completed":
            candidate = response["result"]["candidate"]
            checked = session.verify(candidate, base=base, claims=["behavior_equivalence"])
            self.assertIn(checked["checks"][0]["status"], ("refuted", "unknown", "unsupported"))
        else:
            self.assertEqual(response["status"], "rejected")

    def test_encoding_receipt_for_another_candidate_does_not_authorize_evaluation(self):
        base, candidate, baseline_build, build, receipts = self.build_pair()
        encoded_base = self.session.encoding(base, baseline_build)
        args = self.session.arguments(baseline_artifact=baseline_build["native_artifact"],
            candidate_artifact=build["native_artifact"], build_receipt=build["build_receipt"],
            verification_receipts=[receipts[0], encoded_base["verification_receipt"]])
        self.reject("hia_evaluate", args)

    def test_equivalence_search_uses_remaining_frozen_context_budget(self):
        session = self.session
        frozen = session.freeze(exhaustive_u8_workload(),
            budget={"max_total_wall_ms": 3000, "max_native_wall_ms": 1000})
        original = session.import_program(add_program(redundant_additions=128))
        candidate = session.import_program(add_program(optimized=True))
        deadline = datetime.fromisoformat(frozen["sampled_at"]).timestamp() + 3.0
        context_row = self.service.store.db.execute("SELECT created_ns FROM contexts WHERE id=?",
            (session.context["id"],)).fetchone()
        context_deadline_ns = int(context_row["created_ns"]) + 3_000_000_000
        wall_reads, entered_verification, searches = [], [], []
        real_time_ns = time.time_ns
        subject = self.service._subject
        equivalence = self.service._behavior_equivalence

        def observe_wall_time():
            observed = real_time_ns()
            wall_reads.append(observed)
            return observed

        def wait_after_subject(*arguments):
            result = subject(*arguments)
            entered_verification.append(True)
            # Keep the original deadline, but let actual admission and Core
            # checks finish before spending the remaining fixture time.
            remaining = deadline - time.time() - 0.100
            self.assertGreater(remaining, 0, "fixture preparation exhausted the original context budget")
            time.sleep(remaining)
            return result

        def observe_equivalence(base, revised, timeout_ms):
            self.assertTrue(wall_reads)
            remaining_ms = max(0, (context_deadline_ns - wall_reads[-1]) // 1_000_000)
            self.assertEqual(timeout_ms, remaining_ms)
            self.assertGreater(timeout_ms, 0)
            result = equivalence(base, revised, timeout_ms)
            searches.append(result)
            return result

        arguments = session.arguments(candidate=candidate,
            base_program=original, validation_profile=session.profiles["validation"],
            subject={"kind": "core"}, claims=["behavior_equivalence"])
        with patch("hepta.hia_agent_service.time.time_ns", side_effect=observe_wall_time), \
             patch.object(self.service, "_subject", side_effect=wait_after_subject), \
             patch.object(self.service, "_behavior_equivalence", side_effect=observe_equivalence):
            response = self.client.call("hia_verify", arguments)
        # Preserve the old absolute bound: 0.75s from deadline minus 0.100s.
        self.assertLess(time.time(), deadline + 0.650)
        self.assertEqual(entered_verification, [True])
        self.assertEqual(len(searches), 1)
        self.assertEqual(searches[0][0], "unknown")
        self.assertEqual(response["status"], "completed")
        self.assertEqual(response["result"]["checks"][0]["status"], "unknown")

    def test_expired_equivalence_publication_retains_exact_checker_evidence(self):
        from hepta.hia_agent_service import proof_result
        for changed in (False, True):
            with self.subTest(changed=changed):
                self.session.freeze(exhaustive_u8_workload())
                original = self.session.import_program(add_program(optimized=True))
                candidate = (self.session.import_program(add_program(optimized=True, increment=8))
                             if changed else original)
                context = self.service._context(self.session.context)
                row = self.service.store.db.execute("SELECT created_ns FROM contexts WHERE id=?",
                    (self.session.context["id"],)).fetchone()
                deadline_ns = int(row["created_ns"]) + context["budget"]["max_total_wall_ms"] * 1_000_000
                real_time_ns, completed = time.time_ns, []

                def clock_after_check():
                    return deadline_ns if completed else real_time_ns()

                def observe_proof(**arguments):
                    result = proof_result(**arguments)
                    if arguments["status"] in {"proved", "refuted"}:
                        completed.append(deepcopy(arguments["evidence"]))
                    return result

                with patch("hepta.hia_agent_service.time.time_ns", side_effect=clock_after_check), \
                     patch("hepta.hia_agent_service.proof_result", side_effect=observe_proof):
                    result = self.session.verify(candidate, base=original, claims=["behavior_equivalence"])
                check = result["checks"][0]
                self.assertEqual(check["status"], "unknown")
                self.assertEqual(check["checker"]["method"], "context_budget_exhausted")
                self.assertEqual(len(completed), 1)
                evidence = self.session.read_json(check["evidence_artifact"])
                self.assertFalse(evidence["deadline_met"])
                self.assertEqual(evidence["checker_evidence"], completed[0])
                self.assertEqual(completed[0]["method"], "finite_domain" if changed else "canonical_core_identity")


class EquivalenceBudgetTests(unittest.TestCase):
    """Real Core and VM observations with a controlled monotonic clock."""

    def setUp(self):
        from hepta.hia_program import verify_program
        self.original = verify_program(add_program())
        self.revised = verify_program(add_program(optimized=True))
        self.now_ns = 1_000_000_000
        clock = patch("hepta.hia_agent_service.time.monotonic_ns", side_effect=lambda: self.now_ns)
        clock.start()
        self.addCleanup(clock.stop)

    def equivalence(self, timeout_ms=100, *, original=None, revised=None):
        # This decision needs only already-admitted Core, not a worker store.
        return HIAAgentService._behavior_equivalence(None, original or self.original,
            revised or self.revised, timeout_ms)

    def test_each_materialization_spends_the_original_deadline(self):
        from hepta.hia_program import VerifiedProgram
        materialize = VerifiedProgram.as_dict
        for expired_call in (1, 2):
            with self.subTest(expired_call=expired_call):
                calls = []

                def observe(program):
                    result = materialize(program)
                    calls.append(program)
                    if len(calls) == expired_call:
                        self.now_ns += 100_000_000
                    return result

                with patch.object(VerifiedProgram, "as_dict", new=observe), \
                     patch("hepta.hia_agent_service._vm_observation") as vm, \
                     patch("hepta.hia_optimization.verify_optimization") as fallback:
                    status, _, evidence = self.equivalence()
                self.assertEqual(status, "unknown")
                self.assertFalse(evidence["deadline_met"])
                self.assertEqual(len(calls), expired_call)
                vm.assert_not_called()
                fallback.assert_not_called()

    def test_zero_budget_and_ten_second_cap_do_not_restart_at_enumeration(self):
        from hepta.hia_program import VerifiedProgram
        materialize = VerifiedProgram.as_dict

        def spend_cap(program):
            result = materialize(program)
            self.now_ns += 10_000_000_000
            return result

        with patch.object(VerifiedProgram, "as_dict", new=spend_cap), \
             patch("hepta.hia_agent_service._vm_observation") as vm, \
             patch("hepta.hia_optimization.verify_optimization") as fallback:
            for timeout_ms in (0, 20000):
                with self.subTest(timeout_ms=timeout_ms):
                    status, _, evidence = self.equivalence(timeout_ms)
                    self.assertEqual(status, "unknown")
                    self.assertFalse(evidence["deadline_met"])
            vm.assert_not_called()
            fallback.assert_not_called()

    def test_first_vm_expiry_prevents_starting_the_second_vm(self):
        from hepta.hia_agent_service import _vm_observation
        observations = []

        def observe(*arguments, **options):
            result = _vm_observation(*arguments, **options)
            observations.append(result)
            self.now_ns += 100_000_000
            return result

        with patch("hepta.hia_agent_service._vm_observation", side_effect=observe):
            status, _, evidence = self.equivalence()
        self.assertEqual(status, "unknown")
        self.assertEqual(len(observations), 1)
        self.assertEqual(observations[0]["status"], "returned")
        self.assertEqual(evidence["checked"], 0)
        self.assertFalse(evidence["complete"])

    def test_late_second_vm_cannot_publish_an_actual_counterexample(self):
        from hepta.hia_agent_service import _vm_observation
        from hepta.hia_program import verify_program
        revised = verify_program(add_program(optimized=True, increment=8))
        observations = []

        def observe(*arguments, **options):
            result = _vm_observation(*arguments, **options)
            observations.append(result)
            if len(observations) == 2:
                self.now_ns += 100_000_000
            return result

        with patch("hepta.hia_agent_service._vm_observation", side_effect=observe):
            status, _, evidence = self.equivalence(revised=revised)
        self.assertEqual(len(observations), 2)
        self.assertNotEqual(observations[0]["values"], observations[1]["values"])
        self.assertEqual(status, "unknown")
        self.assertEqual(evidence["checked"], 0)
        self.assertNotIn("counterexample", evidence)

    def test_observation_encoding_cannot_restart_a_late_refutation(self):
        from hepta.hia_agent_service import wire
        from hepta.hia_program import verify_program
        revised = verify_program(add_program(optimized=True, increment=8))

        def spend_encoding(value):
            result = wire(value)
            self.now_ns += 100_000_000
            return result

        with patch("hepta.hia_agent_service.wire", side_effect=spend_encoding) as encode:
            status, _, evidence = self.equivalence(revised=revised)
        self.assertEqual(encode.call_count, 1)
        self.assertEqual(status, "unknown")
        self.assertEqual(evidence["checked"], 0)
        self.assertNotIn("counterexample", evidence)

    def test_final_identity_hashing_cannot_publish_late_complete_enumeration(self):
        from hepta.hia_agent_service import _vm_observation
        from hepta.hia_program import VerifiedProgram
        identity = VerifiedProgram.sha256.fget
        observations = []

        def observe(*arguments, **options):
            result = _vm_observation(*arguments, **options)
            observations.append(result)
            return result

        def spend_identity(program):
            result = identity(program)
            # VM ledgers also hash their Core. Spend the final budget only
            # after both real observations for all 256 inputs have returned.
            if len(observations) == 512:
                self.now_ns += 100_000_000
            return result

        with patch.object(VerifiedProgram, "sha256", new=property(spend_identity)), \
             patch("hepta.hia_agent_service._vm_observation", side_effect=observe):
            status, _, evidence = self.equivalence()
        self.assertEqual(len(observations), 512)
        self.assertEqual(status, "unknown")
        self.assertEqual(evidence["checked"], 256)
        self.assertEqual(evidence["required"], 256)
        self.assertFalse(evidence["complete"])
        self.assertFalse(evidence["deadline_met"])

    def test_fallback_receives_only_remaining_whole_milliseconds_and_its_cap(self):
        from hepta.hia_program import VerifiedProgram, verify_program
        original = verify_program(add_program(typ="u32"))
        revised = verify_program(add_program(optimized=True, typ="u32"))
        materialize = VerifiedProgram.as_dict
        for timeout_ms, preparation_ns, expected_ms in ((100, 25_000_000, 75),
                (20000, 25_000_000, 5000), (100, 99_500_000, 0)):
            with self.subTest(timeout_ms=timeout_ms, preparation_ns=preparation_ns):
                calls = []

                def spend_preparation(program):
                    result = materialize(program)
                    if not calls:
                        self.now_ns += preparation_ns
                    calls.append(program)
                    return result

                report = {"status": "unknown", "reason": "observer makes no equivalence claim",
                          "domain": "Controlled fallback budget observation; no equivalence claim"}
                with patch.object(VerifiedProgram, "as_dict", new=spend_preparation), \
                     patch("hepta.hia_optimization.verify_optimization", return_value=report) as fallback:
                    status, domain, evidence = self.equivalence(timeout_ms, original=original, revised=revised)
                self.assertEqual(status, "unknown")
                if expected_ms:
                    fallback.assert_called_once()
                    self.assertEqual(fallback.call_args.args[2]["timeout_ms"], expected_ms)
                    self.assertIs(evidence, report)
                    self.assertEqual(domain, report["domain"])
                else:
                    fallback.assert_not_called()
                    self.assertFalse(evidence["deadline_met"])

    def test_late_fallback_report_is_retained_without_rewriting_its_digest(self):
        from hepta.hia_program import verify_program
        original = verify_program(add_program(typ="u32"))
        revised = verify_program(add_program(optimized=True, typ="u32"))
        report = {"status": "unknown", "reason": "observer makes no equivalence claim",
                  "domain": "Controlled fallback budget observation; no equivalence claim"}
        report["verification_sha256"] = sha256(json_bytes(report)).hexdigest()
        retained = deepcopy(report)

        def spend_fallback(*arguments):
            self.now_ns += 100_000_000
            return report

        with patch("hepta.hia_optimization.verify_optimization", side_effect=spend_fallback):
            status, _, evidence = self.equivalence(original=original, revised=revised)
        self.assertEqual(status, "unknown")
        self.assertFalse(evidence["deadline_met"])
        self.assertIs(evidence["checker_report"], report)
        self.assertEqual(report, retained)

    def test_timely_real_finite_checks_still_prove_and_refute(self):
        from hepta.hia_program import verify_program
        for increment, expected in ((7, "proved"), (8, "refuted")):
            with self.subTest(increment=increment):
                revised = verify_program(add_program(optimized=True, increment=increment))
                status, _, evidence = self.equivalence(revised=revised)
                self.assertEqual(status, expected)
                self.assertEqual(evidence["method"], "finite_domain")
                self.assertEqual(evidence["checked"], 256 if expected == "proved" else 1)


class MachinePlanTests(AgentToolCase):
    def prepare(self):
        session = self.session
        workload = {"schema": "hepta.hia.agent.workload.v1", "cases": [
            {"function": "select_value", "arguments": [True],
             "expected": {"status": "returned", "values": [19]}},
            {"function": "select_value", "arguments": [False],
             "expected": {"status": "returned", "values": [83]}}],
            "warmup_iterations": 0, "repetitions": 1}
        session.freeze(workload)
        program = session.import_program(branch_program())
        plan = {"schema": "hepta.hia.agent.block-layout.v1", "core_sha256": program["sha256"],
                "block_order": {"select_value": ["entry", "no", "yes"]}}
        return program, plan

    def plan_verify(self, program, plan):
        plan_ref = self.session.artifact(plan)
        subject = {"kind": "agent_machine_plan", "backend_profile": self.session.backend,
                   "plan_profile": self.session.profiles["plan"], "plan": plan_ref}
        result = self.session.verify(program, subject=subject, claims=["lowering_refinement"])
        return plan_ref, result

    def test_explicit_layout_changes_bytes_preserves_observations_and_core_anchor(self):
        program, plan = self.prepare()
        session = self.session
        plan_ref, checked = self.plan_verify(program, plan)
        self.assertEqual(checked["subject"]["plan"], plan_ref)
        self.assertEqual(checked["checks"][0]["status"], "proved")
        canonical = session.emit(program)
        planned = session.emit(program, codegen={"kind": "agent_plan",
            "plan_profile": session.profiles["plan"], "plan": plan_ref,
            "verification_receipt": checked["verification_receipt"]})
        self.assertNotEqual(canonical["native_artifact"]["sha256"], planned["native_artifact"]["sha256"])
        self.assertEqual(planned["candidate"], program)
        core = session.verify(program)
        encoded = session.encoding(program, planned)
        evaluated = session.evaluate(canonical, planned,
            receipts=[core["verification_receipt"], encoded["verification_receipt"]])
        self.assertTrue(evaluated["planned_workload_complete"])
        self.assertNotEqual(evaluated["outcome"], "incorrect")
        self.assertFalse(planned["llvm_codegen_used"])
        self.assertFalse(planned["external_assembler_used"])

    def test_plan_with_duplicate_missing_unknown_blocks_and_machine_bytes_is_refused(self):
        program, plan = self.prepare()
        variants = []
        for blocks in (["entry", "yes", "yes"], ["entry", "yes"], ["entry", "no", "foreign"]):
            bad = deepcopy(plan)
            bad["block_order"]["select_value"] = blocks
            variants.append(bad)
        variants.append({**plan, "bytes": "4831c0c3"})
        variants.append({**plan, "core_sha256": "0" * 64})
        for bad in variants:
            with self.subTest(plan=bad):
                ref = self.session.artifact(bad)
                result = self.client.call("hia_verify", self.session.arguments(candidate=program,
                    base_program=None, validation_profile=self.session.profiles["validation"],
                    subject={"kind": "agent_machine_plan", "backend_profile": self.session.backend,
                        "plan_profile": self.session.profiles["plan"], "plan": ref},
                    claims=["lowering_refinement"]), expected_status=None)
                if result["status"] == "completed":
                    self.assertTrue(all(check["status"] != "proved" for check in result["result"]["checks"]))
                else:
                    self.assertEqual(result["status"], "rejected")

    def test_one_plan_receipt_cannot_authorize_different_layout(self):
        program, plan = self.prepare()
        original_ref, checked = self.plan_verify(program, plan)
        alternate = deepcopy(plan)
        alternate["block_order"]["select_value"] = ["entry", "yes", "no"]
        alternate_ref = self.session.artifact(alternate)
        self.assertNotEqual(original_ref, alternate_ref)
        self.reject("hia_emit", self.session.arguments(candidate=program,
            backend_profile=self.session.backend, output_kind="object",
            codegen={"kind": "agent_plan", "plan_profile": self.session.profiles["plan"],
                "plan": alternate_ref, "verification_receipt": checked["verification_receipt"]},
            verification_receipts=[]))


class NativeLifecycleTests(AgentToolCase):
    def test_tool_object_emission_needs_no_llvm_import_or_external_process(self):
        session = self.session
        session.freeze(exhaustive_u8_workload())
        candidate = session.import_program(add_program(optimized=True))
        original_import = builtins.__import__

        def guarded_import(name, *args, **kwargs):
            if "llvm" in name.lower():
                raise AssertionError("native tool imported LLVM: " + name)
            return original_import(name, *args, **kwargs)

        original_popen = subprocess.Popen
        def no_external_object_emitter(argv, *args, **kwargs):
            # An explicitly selected artifact byte store is a separate native
            # filesystem operation, not an external object compiler. Permit
            # only that admitted/sealed executable; retain the original ban
            # for default runs and every other child (including LLVM/ld).
            import fcntl, os
            selector = os.environ.get('HEPTA_HIA_AGENT_ARTIFACT_STORE_MANIFEST')
            if (not selector or not isinstance(argv, (list, tuple)) or len(argv) != 4
                    or argv[1] not in ('store-put','store-get','store-hash')
                    or not str(argv[0]).startswith('/proc/self/fd/')):
                raise AssertionError('object emission launched an external process')
            fd = int(str(argv[0]).rsplit('/',1)[1])
            self.assertIn(fd, kwargs.get('pass_fds', ()))
            required = (getattr(fcntl,'F_SEAL_WRITE',8)|getattr(fcntl,'F_SEAL_GROW',4)
                        |getattr(fcntl,'F_SEAL_SHRINK',2)|getattr(fcntl,'F_SEAL_SEAL',1))
            self.assertEqual(fcntl.fcntl(fd,getattr(fcntl,'F_GET_SEALS',1034))&required,required)
            from hepta.artifact_publication_native import _admitted_code
            expected = _admitted_code(selector)
            self.assertEqual(os.pread(fd,len(expected)+1,0),expected)
            return original_popen(argv,*args,**kwargs)
        with patch("builtins.__import__", guarded_import), \
                patch("subprocess.Popen", side_effect=no_external_object_emitter):
            build = session.emit(candidate, kind="object")
        self.assertFalse(build["linker_used"])
        self.assertFalse(build["llvm_codegen_used"])
        self.assertFalse(build["external_assembler_used"])
        self.assertTrue(session.read(build["native_artifact"]).startswith(b"\x7fELF\x02\x01"))

    def test_all_tools_and_full_u8_native_workload(self):
        # Discovery now includes the public slot observer. Exercise that tool
        # through the same client/wire as the original lifecycle, retaining
        # the full discovered-tool coverage assertion below.
        before_args = self.session.arguments(context=False, target_slot="qualification")
        before = self.client.result("hia_slot_status", before_args)
        self.assertIs(before["present"], False)
        self.assertEqual(before["current"], {"generation": "0", "epoch": "0"})
        self.assertIsNone(before["active_artifact"])
        self.assertIsNone(before["context"])
        self.assertEqual(before["in_flight_leases"], 0)
        self.assertIs(before["snapshot_is_adoption_authority"], False)
        result = scripted_loop(self.session)
        after = self.client.result("hia_slot_status",
            self.session.arguments(context=False, target_slot="qualification"))
        self.assertIs(after["present"], True)
        self.assertEqual(after["current"], result["rollback"]["current"])
        self.assertEqual(after["active_artifact"], result["rollback"]["active_artifact"])
        self.assertEqual(after["context"], self.session.context["id"])
        self.assertEqual(after["in_flight_leases"], 0)
        self.assertIs(after["snapshot_is_adoption_authority"], False)
        # An old request remains the original observation after adoption and
        # rollback; a fresh key above is required to observe the new epoch.
        self.assertEqual(self.client.result("hia_slot_status", before_args), before)
        self.assertNotEqual(after["current"], before["current"])
        self.assertEqual(set(self.client.tools), {row["tool"] for row in self.client.records})
        self.assertTrue(result["evaluation"]["termination_confirmed"])
        self.assertTrue(result["evaluation"]["planned_workload_complete"])
        self.assertEqual(result["evaluation"]["outcome"], "improved")
        self.assertTrue(result["adoption"]["future_calls_only"])
        self.assertFalse(result["rollback"]["past_effects_reversed"])
        for name in ("baseline_build", "candidate_build"):
            build = result[name]
            self.assertEqual(build["codegen_backend"], "hia-direct")
            self.assertFalse(build["native_execution_observed"])
            self.assertFalse(build["llvm_codegen_used"])
            self.assertFalse(build["external_assembler_used"])

    def test_real_native_wrong_answer_is_incorrect_and_cannot_be_adopted(self):
        _base, _candidate, baseline, build, receipts = self.build_pair(
            candidate=add_program(optimized=True, increment=8))
        evaluation = self.session.evaluate(baseline, build, receipts=receipts)
        self.assertEqual(evaluation["outcome"], "incorrect")
        self.reject("hia_adopt", self.session.arguments(target_slot="wrong-answer",
            expected_current={"generation": "0", "epoch": "0"},
            candidate_artifact=build["native_artifact"],
            evaluation_receipt=evaluation["evaluation_receipt"], verification_receipts=receipts))

    def test_published_version_lease_survives_rollback_and_release_is_checked(self):
        _base, _candidate, baseline, build, receipts = self.build_pair()
        evaluation = self.session.evaluate(baseline, build, receipts=receipts)
        adopted = self.client.result("hia_adopt", self.session.arguments(target_slot="leased",
            expected_current={"generation": "0", "epoch": "0"},
            candidate_artifact=build["native_artifact"],
            evaluation_receipt=evaluation["evaluation_receipt"], verification_receipts=receipts))
        lease = self.service.acquire_slot("leased")
        rolled_back = self.client.result("hia_rollback", self.session.arguments(target_slot="leased",
            expected_current=adopted["current"], retained_generation=adopted["previous"]["generation"],
            reason="retain in-flight candidate lease"))
        self.assertNotEqual(rolled_back["active_artifact"], build["native_artifact"])
        observation = self.service.invoke_lease(lease, "transform", [250])
        self.assertEqual(observation["status"], "returned")
        self.assertEqual(observation.get("values", observation.get("result")), [1])
        self.assertEqual(observation["artifact"], build["native_artifact"])
        self.assertEqual(observation["generation"], adopted["current"]["generation"])
        new_lease = self.service.acquire_slot("leased")
        restored = self.service.invoke_lease(new_lease, "transform", [250])
        self.assertEqual(restored["artifact"], baseline["native_artifact"])
        forged_lease = {**lease, "artifact": baseline["native_artifact"]}
        with self.assertRaises(ValueError):
            self.service.invoke_lease(forged_lease, "transform", [0])
        self.service.release_slot(lease)
        self.service.release_slot(new_lease)
        with self.assertRaises(ValueError):
            self.service.invoke_lease(lease, "transform", [0])

    def test_native_timeout_is_incomplete_terminated_and_not_adoptable(self):
        _base, _candidate, baseline, build, receipts = self.build_pair(
            budget={"max_native_wall_ms": 1})
        started = time.monotonic()
        evaluation = self.session.evaluate(baseline, build, receipts=receipts)
        self.assertLess(time.monotonic() - started, 5)
        self.assertEqual(evaluation["outcome"], "budget_exceeded")
        self.assertTrue(evaluation["report_complete"])
        self.assertTrue(evaluation["termination_confirmed"])
        self.assertFalse(evaluation["planned_workload_complete"])
        self.reject("hia_adopt", self.session.arguments(target_slot="timed-out",
            expected_current={"generation": "0", "epoch": "0"},
            candidate_artifact=build["native_artifact"],
            evaluation_receipt=evaluation["evaluation_receipt"], verification_receipts=receipts))

    def test_reference_loop_cannot_restart_or_overrun_frozen_context_deadline(self):
        looping = {"schema": "hepta.hia.program.v1", "module": "budget_loop", "functions": [{
            "name": "spin", "params": [], "returns": ["u8"], "effects": [], "entry": "entry",
            "blocks": [
                {"id": "entry", "params": [], "ops": [], "term": {"op": "jump", "target": "loop", "args": []}},
                {"id": "loop", "params": [], "ops": [], "term": {"op": "jump", "target": "loop", "args": []}},
            ]}]}
        workload = {"schema": "hepta.hia.agent.workload.v1", "cases": [
            {"function": "spin", "arguments": []}], "warmup_iterations": 0, "repetitions": 1}
        budget = {"max_total_wall_ms": 3000, "max_native_wall_ms": 1000}
        self.session.freeze(workload, budget=budget)
        program = self.session.import_program(looping)
        frozen = self.session.freeze(workload, baseline=program, budget=budget)
        # Both sides are the same loop. Build it once in the target context so
        # duplicate fixture work cannot consume the reference runner's budget.
        # Verification, emission and the independent encoding check still run
        # inside that original three-second context; no old receipt is reused.
        check = self.session.verify(program)
        build = self.session.emit(program, receipts=[check["verification_receipt"]])
        encoding = self.session.encoding(program, build)
        receipts = [check["verification_receipt"], encoding["verification_receipt"]]
        deadline = datetime.fromisoformat(frozen["sampled_at"]).timestamp() + 3.0
        context_row = self.service.store.db.execute("SELECT created_ns FROM contexts WHERE id=?",
            (self.session.context["id"],)).fetchone()
        context_deadline_ns = int(context_row["created_ns"]) + 3_000_000_000
        from hepta.hia_agent_runner import run_reference_batch
        references, wall_reads, entered_evaluation = [], [], []
        real_time_ns = time.time_ns
        required_claims = self.service._required_claims

        def observe_wall_time():
            observed = real_time_ns()
            wall_reads.append(observed)
            return observed

        def wait_inside_evaluation(*arguments):
            result = required_claims(*arguments)
            entered_evaluation.append(True)
            # Admission and the real retained-artifact/claim checks have now
            # completed. Wait inside that admitted evaluation, not in front of
            # request validation. This also makes the wall limit win over the
            # VM's independent instruction-count limit.
            remaining = deadline - time.time() - 0.100
            self.assertGreater(remaining, 0, "fixture preparation exhausted the original context budget")
            time.sleep(remaining)
            return result

        def observe_reference(program, cases, **options):
            # Record actual clock reads without changing them. The last read
            # supplied the remaining_total_ms argument at this exact boundary.
            # Compare the same integer-millisecond rounding with no tolerance.
            self.assertTrue(wall_reads)
            remaining_ms = max(0, (context_deadline_ns - wall_reads[-1]) // 1_000_000)
            self.assertEqual(options["timeout_ms"], remaining_ms)
            self.assertGreater(options["timeout_ms"], 0)
            observed = run_reference_batch(program, cases, **options)
            references.append(observed)
            return observed

        # Start while admission still has the original context budget. Waiting
        # before dispatch left only 100ms for schema, source-identity and
        # context I/O, so a valid rejection could bypass the reference test.
        with patch("hepta.hia_agent_service.time.time_ns", side_effect=observe_wall_time), \
             patch.object(self.service, "_required_claims", side_effect=wait_inside_evaluation), \
             patch("hepta.hia_agent_runner.run_reference_batch", side_effect=observe_reference):
            evaluation = self.session.evaluate(build, build, receipts=receipts)
        # The old bound was 0.75s after a start at deadline-0.100s. Keep that
        # same absolute deadline+0.650s bound without the admission race.
        self.assertLess(time.time(), deadline + 0.650)
        self.assertEqual(entered_evaluation, [True])
        self.assertEqual(len(references), 1)
        self.assertTrue(references[0]["started"])
        self.assertEqual(references[0]["status"], "budget_exceeded")
        self.assertTrue(references[0]["termination_confirmed"])
        self.assertEqual(evaluation["outcome"], "budget_exceeded")
        self.assertFalse(evaluation["planned_workload_complete"])
        self.assertTrue(evaluation["termination_confirmed"])
        measurements = self.session.read_json(evaluation["measurements"])
        self.assertEqual(measurements["reference_runs"]["baseline"]["status"], "budget_exceeded")
        self.assertTrue(all(run["normal"] is None for run in measurements["native_runs"].values()))

    def test_expired_evaluation_is_rejected_before_any_reference_or_native_runner(self):
        budget = {"max_total_wall_ms": 3000, "max_native_wall_ms": 1000}
        workload = exhaustive_u8_workload()
        self.session.freeze(workload, budget=budget)
        program = self.session.import_program(add_program())
        self.session.freeze(workload, baseline=program, budget=budget)
        # One valid artifact suffices for both sides of the expired request.
        # Issue every native artifact and receipt in this new bounded context.
        check = self.session.verify(program)
        build = self.session.emit(program, receipts=[check["verification_receipt"]])
        encoding = self.session.encoding(program, build)
        receipts = [check["verification_receipt"], encoding["verification_receipt"]]
        context = dict(self.session.context)
        context_row = self.service.store.db.execute("SELECT created_ns FROM contexts WHERE id=?",
            (context["id"],)).fetchone()
        created_ns = context_row["created_ns"]
        deadline_ns = int(created_ns) + 3_000_000_000
        time.sleep(max(0, (deadline_ns - time.time_ns()) / 1_000_000_000 + 0.010))
        with patch("hepta.hia_agent_runner.run_reference_batch", side_effect=AssertionError("expired reference started")), \
             patch("hepta.hia_agent_runner.run_native_batch", side_effect=AssertionError("expired native started")):
            response = self.reject("hia_evaluate", self.session.arguments(
                baseline_artifact=build["native_artifact"], candidate_artifact=build["native_artifact"],
                build_receipt=build["build_receipt"], verification_receipts=receipts))
        self.assertEqual(response["error"]["code"], "E_HIA_BUDGET")
        self.assertEqual(response["error"]["phase"], "context")
        self.assertEqual(self.session.context, context)
        self.assertEqual(self.service.store.db.execute("SELECT created_ns FROM contexts WHERE id=?",
            (context["id"],)).fetchone()["created_ns"], created_ns)
        execution = self.service.store.db.execute("SELECT used_native_ns,owner FROM execution_budgets WHERE context_id=?",
            (context["id"],)).fetchone()
        self.assertEqual(execution["used_native_ns"], "0")
        self.assertIsNone(execution["owner"])

    def test_fresh_context_can_advance_existing_slot_and_stale_error_is_readable(self):
        _base, previous_core, baseline, build, receipts = self.build_pair()
        evaluation = self.session.evaluate(baseline, build, receipts=receipts)
        adopted = self.client.result("hia_adopt", self.session.arguments(target_slot="continued",
            expected_current={"generation": "0", "epoch": "0"},
            candidate_artifact=build["native_artifact"],
            evaluation_receipt=evaluation["evaluation_receipt"], verification_receipts=receipts))
        previous_context = self.session.context
        self.session.freeze(exhaustive_u8_workload(), baseline=previous_core)
        self.assertNotEqual(previous_context, self.session.context)
        check = self.session.verify(previous_core)
        new_build = self.session.emit(previous_core, receipts=[check["verification_receipt"]])
        encoded = self.session.encoding(previous_core, new_build)
        new_receipts = [check["verification_receipt"], encoded["verification_receipt"]]
        measured = self.session.evaluate(new_build, new_build, receipts=new_receipts)
        args = self.session.arguments(target_slot="continued", expected_current=adopted["current"],
            candidate_artifact=new_build["native_artifact"],
            evaluation_receipt=measured["evaluation_receipt"], verification_receipts=new_receipts)
        revised = self.client.result("hia_adopt", args)
        self.assertNotEqual(revised["current"], adopted["current"])
        stale_args = {**args, "request_key": self.session.key("stale")}
        stale = self.reject("hia_adopt", stale_args)
        self.assertEqual(stale["error"]["code"], "E_HIA_GENERATION_STALE")
        details = self.session.read_json(stale["error"]["details_artifact"])
        self.assertEqual(details["current"], revised["current"])
        self.assertEqual(details["active_artifact"], new_build["native_artifact"])
        self.assertFalse(details["snapshot_is_adoption_authority"])

    def test_u64_generation_boundary_rejects_out_of_range_strings(self):
        self.session.freeze(exhaustive_u8_workload())
        for invalid in ("18446744073709551616", "99999999999999999999"):
            self.reject("hia_rollback", self.session.arguments(target_slot="does-not-exist",
                expected_current={"generation": invalid, "epoch": "0"},
                retained_generation="0", reason="integer range must be checked"))


if __name__ == "__main__":
    unittest.main()


class AgentStoreDirectoryPermissionTests(unittest.TestCase):
    def test_preexisting_world_writable_artifact_directory_is_rejected(self):
        with tempfile.TemporaryDirectory(prefix="hia-store-permission-") as directory:
            root = Path(directory) / "state"
            root.mkdir(mode=0o700)
            artifacts = root / "artifacts"
            artifacts.mkdir(mode=0o700)
            artifacts.chmod(0o777)

            # A pre-existing shared artifact directory lets another local user
            # unlink or replace content-addressed files despite the private
            # state-root check. Store initialization must fail closed.
            with self.assertRaisesRegex(ValueError, "artifact directory"):
                HIAAgentService(root)
