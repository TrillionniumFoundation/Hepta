"""Source contracts for the original-f0 Agent source-export compile route.

Full current_sources, the original f0 constructor, service/store/schema/worker
logic and retained-byte joins are real. Four image mappings, one graph callback,
the public-builder callback and binary representation consumers are controlled
Source boundaries. These controls do not execute native images or qualify f0.
"""
from __future__ import annotations

import ast
import base64
from contextlib import ExitStack, contextmanager
from copy import deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
if __package__ in {None, ""}:
    sys.path.insert(0, str(ROOT))

from hepta import hia_agent_contract as contract
from hepta import hia_agent_worker as worker
from hepta import hia_compiler_owned_source_agent as bridge
from hepta import hia_compiler_owned_source_producer as producer
from hepta import hia_compiler_owned_profile as policy
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, wire, decode_data
from tests import test_hia_compiler_owned_source_producer as original_controls
from tests.test_hia_typed_workspace_installed_pipeline import no_target_processes

OPERATOR_FIELDS = (
    "compiler_owned_source_profile", "compiler_owned_source_root",
    "compiler_owned_source_graph_manifest", "compiler_owned_source_graph_manifest_sha256",
    "compiler_owned_source_object_manifest", "compiler_owned_source_object_manifest_sha256",
    "compiler_owned_source_linker_manifest", "compiler_owned_source_linker_manifest_sha256",
    "compiler_owned_source_frontend_manifest", "compiler_owned_source_frontend_manifest_sha256",
)
CALLER_INPUT_SCHEMAS_SHA256 = "b0ac42f38b9ec81cb55e95fc1f7ae3c4c61482494ee9ac815b3a710b1f9e815b"


def _canonical(value):
    return json.dumps(value, sort_keys=True, ensure_ascii=False, allow_nan=False,
                      separators=(",", ":")).encode()


class CompilerOwnedSourceAgentSourceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Deliberately require the actual new official source authority. No
        # positive control patches current_sources or uses an older SUPPORT.
        original_controls.CompilerOwnedSourceProducerSourceTests.setUpClass()
        cls.fixture = original_controls.CompilerOwnedSourceProducerSourceTests("runTest")
        cls.original_sources = cls.fixture.original_sources
        for path in ("hepta/hia_compiler_owned_source_agent.py",
                     "tests/test_hia_compiler_owned_source_agent.py",
                     "tools/run_hia_compiler_owned_source_worker.py"):
            if cls.original_sources.get(path) != sha256((ROOT / path).read_bytes()).hexdigest():
                raise AssertionError("the complete current source registration is required: " + path)

    def tearDown(self):
        self.assertIsNone(producer.selected_compiler_owned_source_producer())
        self.assertFalse(producer.native_helpers_scope_active())

    @contextmanager
    def selected_service(self):
        with ExitStack() as stack:
            stack.enter_context(no_target_processes())
            selected, kwargs, directory, mappings = stack.enter_context(self.fixture.selection())
            service = HIAAgentService(directory / "agent-state", artifact_roots=(directory,))
            stack.callback(service.close)
            yield service, selected, kwargs, directory, mappings

    def call(self, service, name, args, status="completed"):
        response = service.call(name, deepcopy(args))
        self.assertEqual(response["status"], status, response)
        return response

    def context(self, service, key="compiler-context", **workload_changes):
        example = bridge.discovery_examples()
        workload = {**example["workload"], **workload_changes}
        args = {
            "catalog_sha256": service.catalog_sha256, "request_key": key,
            "compiler_profile": service.profiles["compiler"],
            "target_profile": service.profiles["target"], "baseline_program": None,
            "workload": service.store.put(wire(workload), "input"),
            "objective": service.store.put(wire(example["objective"]), "input"),
            "budget": {"max_candidates": 16, "max_model_tokens": 0,
                "max_total_wall_ms": 60000, "max_native_wall_ms": 10000,
                "max_memory_bytes": str(256 << 20),
                "cost_policy": service.store.put(wire(example["cost_policy"]), "input")},
        }
        return args

    def candidate_request(self, service, context, *, raw=None, key="compiler-candidate"):
        raw = self.fixture.workspace_raw if raw is None else raw
        return {"catalog_sha256": service.catalog_sha256, "request_key": key,
            "context": context, "change": {"kind": "import",
                "format": "core-workspace-json.v1", "source": service.store.put(raw, "input")}}

    def test_default_discovery_and_original_profiles_remain_unselected(self):
        with tempfile.TemporaryDirectory(prefix="compiler-agent-default-") as folder, no_target_processes():
            service = HIAAgentService(Path(folder) / "state")
            try:
                self.assertIsNone(service.compiler_owned_source)
                self.assertEqual(bridge.selection_fields(service), {})
                self.assertEqual(len(service.tools), 11)
                described = self.call(service, "hia_describe", {"section": "backend"})["result"]
                self.assertEqual(described["backend_profiles"], [service.profiles["backend"]])
                body, _ = service.store.get_json(service.resources["compiler_owned_rww_contract"])
                self.assertTrue(body["availability"]["agent_route_implemented"])
                self.assertFalse(body["availability"]["compile_enabled"])
                self.assertFalse(body["availability"]["backend_profile_issued"])
                self.assertFalse(body["availability"]["native_execution_qualified"])
                with self.assertRaises(AgentRejected):
                    bridge.check_current(service)
            finally:
                service.close()

    def test_actual_worker_source_branch_preserves_report_and_avoids_helper_scope(self):
        with self.selected_service() as (service, selected, kwargs, directory, mappings):
            identities = contract.installation_manifest()
            request = {"schema": "hia-agent-worker-request-v1", "tool": "hia_describe",
                "arguments": {"section": "manifest"}, "profile_sha256": "a" * 64,
                "catalog_sha256": identities["catalog_sha256"]}
            request["request_sha256"] = sha256(wire(request)).hexdigest()
            argv = ["--compiler-owned-source-profile", producer.PROFILE,
                    "--compiler-owned-source-root", str(ROOT),
                    "--state-root", str(directory / "worker-state"), "--request-json-stdin"]
            for name, value in kwargs.items():
                argv.extend(("--compiler-owned-source-" + name.replace("_", "-"), value))
            for name in ("worker", "backend", "catalog"):
                argv.extend(("--expected-" + name + "-sha256", identities[name + "_sha256"]))
            observed_scope = []

            @contextmanager
            def already_selected(profile, **actual):
                # Source-only forwarding boundary; the real producer scope is
                # already held by this fixture with actual same-FD owner files.
                self.assertEqual(profile, producer.PROFILE)
                self.assertEqual(actual, kwargs)
                self.assertIs(producer.selected_compiler_owned_source_producer(), selected)
                observed_scope.append(actual)
                yield selected

            output, errors = io.BytesIO(), io.StringIO()
            with patch.object(producer, "compiler_owned_source_producer_scope", already_selected), \
                    patch("hepta.hia_native_helpers.native_helpers_scope",
                          side_effect=AssertionError("new route entered the old helper scope")), \
                    patch.object(worker.sys, "stdin", SimpleNamespace(buffer=io.BytesIO(wire(request)))), \
                    patch.object(worker.sys, "stdout", SimpleNamespace(buffer=output)), \
                    patch.object(worker.sys, "stderr", errors):
                code = worker.main(argv)
            self.assertEqual(code, 0, errors.getvalue())
            self.assertEqual(len(observed_scope), 1)
            report = decode_data(output.getvalue())
            self.assertEqual(report["schema"], "hia-agent-worker-report-v1")
            self.assertEqual(report["request_sha256"], request["request_sha256"])
            self.assertEqual(report["profile_sha256"], request["profile_sha256"])
            self.assertEqual(report["backend_sha256"], identities["backend_sha256"])
            self.assertEqual(report["worker_sha256"], identities["worker_sha256"])
            self.assertEqual(report["catalog_sha256"], identities["catalog_sha256"])
            self.assertIs(report["complete"], True)
            self.assertEqual(report["response"]["status"], "completed")
            self.assertEqual(len(mappings), 4)
            self.assertFalse(producer.native_helpers_scope_active())

    def test_operator_partial_or_mixed_selection_is_rejected_before_any_owner(self):
        full = ["--compiler-owned-source-profile", producer.PROFILE,
                "--compiler-owned-source-root", str(ROOT)]
        for role in ("graph", "object", "linker", "frontend"):
            full.extend(("--compiler-owned-source-" + role + "-manifest", "/missing/" + role,
                         "--compiler-owned-source-" + role + "-manifest-sha256", "1" * 64))
        from hepta.hia_typed_workspace_producer import PROFILE as typed_profile
        from hepta.hia_resource_workspace_producer import PROFILE as resource_profile
        controls = (
            ["--compiler-owned-source-profile", producer.PROFILE],
            ["--compiler-owned-source-root", str(ROOT)],
            [*full, "--typed-scalar-workspace-profile", typed_profile],
            [*full, "--native-helpers-manifest", "/missing/helper"],
            [*full, "--resource-workspace-profile", resource_profile],
        )
        with no_target_processes(), \
                patch.object(producer, "compiler_owned_source_producer_scope",
                             side_effect=AssertionError("invalid CLI reached producer construction")), \
                patch("hepta.hia_native_helpers.native_helpers_scope",
                      side_effect=AssertionError("invalid CLI reached helper selection")), \
                patch.object(worker.sys, "stderr", io.StringIO()):
            for argv in controls:
                with self.subTest(argv=argv):
                    self.assertEqual(worker.main(argv), 2)

    def test_complete_service_route_retains_originals_and_replays_without_owners(self):
        from hepta import hia_resource_module_native_v2 as representation
        with self.selected_service() as (service, selected, kwargs, directory, _):
            graph = self.fixture.controlled_graph(selected)
            admission = self.fixture.admission(selected)
            files, original, abi = self.fixture.payload(admission, selected)
            calls = {"graph": 0, "builder": 0}

            def controlled_graph(raw, *, native):
                self.assertEqual(raw, self.fixture.workspace_raw)
                self.assertEqual(native.image_sha256, graph["native_image_sha256"])
                calls["graph"] += 1
                return self.fixture.program, deepcopy(graph)

            def controlled_builder(output, **actual):
                self.assertEqual(actual, {"memory_authority": policy.MEMORY_AUTHORITY, **kwargs})
                self.assertFalse(output.exists())
                output.mkdir(mode=0o700)
                for name, raw in files.items():
                    original_controls.write_owned(output / name, raw)
                calls["builder"] += 1
                return output / "linked.elf"

            with patch("hepta.hia_borrowed_modules._link_borrowed_internal_core",
                       side_effect=controlled_graph), \
                    patch("hepta.hia_compiler_owned_modules.build_compiler_workspace",
                          side_effect=controlled_builder), \
                    patch.object(representation, "packet_assembly", return_value=files["module-0.hepta"]), \
                    patch.object(representation, "unpack_linked",
                                 return_value=(files["linked.elf"], files["entry-abi.bin"], abi)):
                context = self.call(service, "hia_context", self.context(service))["result"]["context"]
                candidate_args = self.candidate_request(service, context)
                candidate_response = self.call(service, "hia_candidate", candidate_args)
                candidate = candidate_response["result"]["candidate"]
                verify_args = {"catalog_sha256": service.catalog_sha256, "context": context,
                    "request_key": "compiler-verify", "candidate": candidate, "base_program": None,
                    "validation_profile": service.profiles["validation"],
                    "subject": {"kind": "core"}, "claims": ["core_admission"]}
                verify_response = self.call(service, "hia_verify", verify_args)
                emit_args = {"catalog_sha256": service.catalog_sha256, "context": context,
                    "request_key": "compiler-emit", "candidate": candidate,
                    "backend_profile": service.profiles["backend"], "output_kind": "executable",
                    "codegen": {"kind": "canonical", "lowering_profile": service.profiles["lowering"]},
                    "verification_receipts": [verify_response["result"]["verification_receipt"]]}
                emitted = self.call(service, "hia_emit", emit_args)
                self.assertEqual(calls, {"graph": 3, "builder": 1})
                result = emitted["result"]
                self.assertEqual(result["codegen_backend"], selected.codegen_backend)
                self.assertEqual(result["compiler_owned_source_profile"], producer.PROFILE)
                self.assertFalse(result["native_execution_observed"])
                self.assertFalse(result["adopted"])
                # Keep the original requests and their real deadline contiguous;
                # the independent raw-byte audits below do not advance the route.
                before = dict(calls)
                for name, args, response in (("hia_candidate", candidate_args, candidate_response),
                                            ("hia_verify", verify_args, verify_response),
                                            ("hia_emit", emit_args, emitted)):
                    self.assertEqual(self.call(service, name, args), response)
                self.assertEqual(calls, before)
                retained, image, objects, checked = bridge.read_build(
                    service, result["build_receipt"], context, result["native_artifact"], candidate)
                info = bridge.candidate_inputs(service, candidate, context, fresh_admission=False)
                self.assertEqual(image, files["linked.elf"])
                self.assertEqual(objects, (files["module-0.o"],))
                self.assertEqual(checked.canonical_bytes, self.fixture.program.canonical_bytes)
                self.assertEqual(retained["producer_receipt"], original)
                recovered, inventory = bridge._load_payload(service, retained["raw_build_files"])
                self.assertEqual(recovered, files)
                self.assertEqual(set(recovered), set(producer.FILE_LIMITS))
                self.assertEqual(len(recovered), 12)
                self.assertEqual(inventory["files"]["build.json"]["artifact"],
                                 retained["producer_receipt_artifact"])
                self.assertEqual(decode_data(recovered["build.json"])["memory_authority_requested"],
                                 policy.CODE_AUTHORITY)
                separate = decode_data(recovered["compiler-owned-policy.json"])
                self.assertEqual(separate["memory_authority_requested"], policy.MEMORY_AUTHORITY)
                self.assertFalse(separate["memory_authority_established_by_build"])
                self.assertFalse(separate["target_executed"])
                self.assertEqual(service.store.get(retained["compiler_provenance_artifact"])[0],
                                 self.fixture.provenance_raw)
                page = self.call(service, "hia_read", {
                    "catalog_sha256": service.catalog_sha256,
                    "artifact": retained["compiler_policy_artifact"], "max_bytes": 65536})["result"]
                self.assertIsNone(page["next_cursor"])
                self.assertEqual(page["content"].encode(), files["compiler-owned-policy.json"])
                changed = dict(files)
                altered = decode_data(changed["compiler-owned-policy.json"])
                altered["target_executed"] = True
                changed["compiler-owned-policy.json"] = original_controls.wire(altered)
                with self.assertRaises(ValueError):
                    bridge._validate_payload(service, info, changed)
                incomplete = bridge._retain_payload(service, files, complete=False)
                with self.assertRaises(AgentRejected):
                    bridge._load_payload(service, incomplete)
                self.assertEqual(calls, before)

    def test_complete_candidate_and_fresh_binding_precede_byte_production(self):
        # Failure preservation must stop after the thirteenth direct name,
        # before reading any body. This is a finite controlled iterator only.
        observed = []
        permitted = list(producer.FILE_LIMITS) + ["unexpected-thirteenth"]
        def controlled_names():
            for name in permitted + ["must-not-be-observed"]:
                observed.append(name)
                if len(observed) > len(producer.FILE_LIMITS) + 1:
                    raise AssertionError("partial inventory consumed beyond the fixed extra item")
                yield SimpleNamespace(name=name)
        with patch.object(bridge, "stable_read",
                          side_effect=AssertionError("oversized inventory read a body")):
            with self.assertRaises(AgentRejected):
                bridge._read_partial_payload(SimpleNamespace(iterdir=controlled_names))
        self.assertEqual(observed, permitted)
        with self.selected_service() as (service, selected, _kwargs, _directory, _):
            context = self.call(service, "hia_context", self.context(service))["result"]["context"]
            with patch("hepta.hia_borrowed_modules._link_borrowed_internal_core",
                       side_effect=AssertionError("a different candidate reached graph")), \
                    patch("hepta.hia_compiler_owned_modules.build_compiler_workspace",
                          side_effect=AssertionError("a different candidate reached builder")):
                for key, raw in (("extra-whitespace", self.fixture.workspace_raw + b" "),
                                 ("different-workspace", b'{"schema":"hepta.hia.core-workspace.v1"}')):
                    response = self.call(service, "hia_candidate",
                        self.candidate_request(service, context, raw=raw, key=key), "rejected")
                    self.assertNotEqual(response["error"]["code"], "")
            graph = self.fixture.controlled_graph(selected)
            with patch("hepta.hia_borrowed_modules._link_borrowed_internal_core",
                       return_value=(self.fixture.program, graph)) as graph_call:
                candidate = self.call(service, "hia_candidate",
                    self.candidate_request(service, context))["result"]["candidate"]
                self.assertEqual(graph_call.call_count, 1)
                info = bridge.candidate_inputs(service, candidate, context, fresh_admission=False)
                self.assertIsNone(info["fresh_admission"])
                self.assertEqual(graph_call.call_count, 1)
                with self.assertRaises(AgentRejected):
                    bridge.core_admission_evidence(info)
                raw, metadata = service.store.get(candidate)
                changed = dict(metadata)
                changed["context"] = {"id": "other", "sha256": "0" * 64}
                other = service.store.put(raw, "core", changed)
                with self.assertRaises(AgentRejected):
                    bridge.candidate_inputs(service, other, context, fresh_admission=False)
                self.assertEqual(graph_call.call_count, 1)

    def test_compile_only_refusals_precede_execution_and_direct_emitter_consumers(self):
        service = object.__new__(HIAAgentService)
        service.complete_pipeline_source = None
        service.compiler_owned_source = SimpleNamespace(profile=producer.PROFILE)
        service.resource_workspace = service.typed_workspace = service.hosted_scalar = service.producer = None
        with no_target_processes():
            for invoke in (
                    lambda: service._hia_evaluate({}), lambda: service._hia_adopt({}),
                    lambda: service._hia_rollback({}), lambda: service.inspect_slot("unused"),
                    lambda: service.acquire_slot("unused"), lambda: service.invoke_lease({}, "unused", []),
                    lambda: service.release_slot({}), lambda: service._compile(None, "shared", None, 1)):
                with self.subTest(route=invoke), self.assertRaises(AgentRejected) as denied:
                    invoke()
                self.assertEqual(denied.exception.code, "E_HIA_COMPILER_OWNED_SOURCE_PROFILE")
            for args in (
                    {"subject": {"kind": "core"}, "claims": ["encoding_check"], "base_program": None},
                    {"subject": {"kind": "core"}, "claims": ["core_admission"], "base_program": {}},
                    {"subject": {"kind": "native_artifact"}, "claims": ["core_admission"], "base_program": None}):
                with self.subTest(proof=args), self.assertRaises(AgentRejected) as denied:
                    service._hia_verify(args)
                self.assertEqual(denied.exception.code, "E_HIA_COMPILER_OWNED_SOURCE_PROFILE")
        with self.selected_service() as (selected_service, _selected, _kwargs, _directory, _):
            for field in ("cases", "buffers", "pointers", "memory_authority", "execute"):
                arguments = self.context(selected_service, key="wrong-workload-" + field, **{field: []})
                self.call(selected_service, "hia_context", arguments, "rejected")
            bad_entry = self.context(selected_service, key="wrong-entry", entry="f1")
            response = self.call(selected_service, "hia_context", bad_entry, "rejected")
            self.assertEqual(response["error"]["code"], "E_HIA_COMPILER_OWNED_SOURCE_PROFILE")

    def test_full_caller_schema_and_formal_source_gate_registration_are_preserved(self):
        actual, _ = contract.catalog()
        inputs = {row["name"]: row["inputSchema"] for row in actual["tools"]}
        self.assertEqual(len(inputs), 11)
        self.assertEqual(sha256(_canonical(inputs)).hexdigest(), CALLER_INPUT_SCHEMAS_SHA256)
        for name in ("hia_verify", "hia_emit"):
            result = next(row for row in actual["tools"] if row["name"] == name)["outputSchema"]["properties"]["result"]
            pipeline_branch = result["allOf"][0]
            self.assertEqual(pipeline_branch["if"], {"required": ["complete_pipeline_source_profile"]})
            result = pipeline_branch["else"]
            selected = result["allOf"][0]
            self.assertEqual(selected["if"], {"required": ["compiler_owned_source_profile"]})
            old = selected["else"]
            self.assertNotIn("compiler_owned_source_profile", old["properties"])
            self.assertEqual(old["allOf"][0]["if"], {"required": ["resource_workspace_profile"]})
        workflow = (ROOT / ".github/workflows/hia-core.yml").read_text()
        for selector in (
                "tests.test_hia_compiler_owned_agent_contract.CompilerOwnedAgentDiscoverySourceTests",
                "tests.test_hia_compiler_owned_source_producer.CompilerOwnedSourceProducerSourceTests",
                "tests.test_hia_compiler_owned_source_agent.CompilerOwnedSourceAgentSourceTests"):
            self.assertEqual(workflow.count("'" + selector + "'"), 1)
        self.assertIn("result.testsRun == expected", workflow)
        self.assertIn("result.errors or result.failures or result.skipped", workflow)
        self.assertNotIn("tests.test_hia_compiler_owned_source_agent.CompilerOwnedSourceAgentNativeTests", workflow)
        for name in OPERATOR_FIELDS:
            request = {"section": "manifest", name: "caller-selection"}
            with self.subTest(field=name), self.assertRaises(AgentRejected):
                contract.validate(request, inputs["hia_describe"])
        # The new launcher must explicitly restore its own source root under -I;
        # it does not install tools or borrow an ambient PYTHONPATH.
        launcher = ast.parse((ROOT / "tools/run_hia_compiler_owned_source_worker.py").read_text())
        self.assertTrue(any(isinstance(node, ast.ImportFrom)
            and node.module == "hepta.hia_agent_worker" for node in launcher.body))


if __name__ == "__main__":
    unittest.main()
