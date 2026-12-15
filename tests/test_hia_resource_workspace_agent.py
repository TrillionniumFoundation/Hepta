"""Source controls for the explicit resource workspace Agent selection.

Mock owner observations here are Source fixtures, not native results.
The real store, context, admission binding and retained-byte reader are used.
Separate installed/native and Runtime MCP gates remain necessary.
"""
from __future__ import annotations

from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_agent_contract as contract
from hepta import hia_agent_service as service_module
from hepta import hia_native_helpers as helpers
from hepta import hia_resource_workspace_agent as bridge
from hepta import hia_resource_workspace_producer as producer
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, wire
from hepta.hia_program import verify_program
from hepta.hia_resource_modules import _resource_frame_inputs, _resource_profile_source
from tests.test_hia_typed_workspace_installed_pipeline import no_target_processes

PROFILE = producer.PROFILE
FIELDS = (
    "resource_workspace_profile",
    "resource_workspace_graph_manifest", "resource_workspace_graph_manifest_sha256",
    "resource_workspace_object_manifest", "resource_workspace_object_manifest_sha256",
    "resource_workspace_linker_manifest", "resource_workspace_linker_manifest_sha256",
    "resource_workspace_frontend_manifest", "resource_workspace_frontend_manifest_sha256",
)


def private_example():
    examples = bridge.discovery_examples()
    workspace = examples["workspace"]
    functions, rows = [], []
    for index, module in enumerate(workspace["modules"]):
        for original in module["core"]["functions"]:
            function = deepcopy(original)
            linked = module["core"]["module"] + "_" + function["name"]
            rows.append({"module_index": index, "source_name": function["name"],
                         "linked_name": linked})
            function["name"] = linked
            for block in function["blocks"]:
                for operation in block["ops"]:
                    if operation["op"] == "call":
                        if operation["attrs"]["function"] != "copy_first":
                            raise AssertionError("the fixed example changed")
                        operation["attrs"]["function"] = "library_copy"
            functions.append(function)
    checked = verify_program({"schema": "hepta.hia.program.v8",
                              "module": "resource_agent_source_example", "functions": functions})
    raw = wire(workspace)
    graph = {
        "schema": "hepta.hia.borrowed-workspace-internal-core.v1",
        "status": "VERIFIED_INTERNAL_UNPUBLISHED",
        "workspace_sha256": sha256(raw).hexdigest(), "linked_core_sha256": checked.sha256,
        "native_image_sha256": "1" * 64, "function_names": rows,
        "entry_module_index": 0, "logical_entry_export_names": ["app_entry"],
        "core_scalar_exports": [], "core_scalar_export_eligibility_claimed": False,
        "external_borrowed_ABI_issued": False,
        "original_logical_entry_names_preserved": True,
        "whole_native_workspace_qualified": False, "production_activated": False,
    }
    return examples, raw, checked, graph


@contextmanager
def source_service(*, selected=False):
    with tempfile.TemporaryDirectory(prefix="hia-resource-agent-source-") as folder, \
            helpers.native_helpers_scope(), no_target_processes():
        service = HIAAgentService(Path(folder) / "state")
        chosen = None
        try:
            if selected:
                images = [{"role": role, "image_sha256": str(index + 1) * 64}
                          for index, role in enumerate(("graph", "object", "linker", "frontend"))]
                identity = {"native_images": images, "compiler_sha256": "5" * 64}
                chosen = SimpleNamespace(
                    profile=PROFILE, codegen_backend="hia-native-resource-modules",
                    composition=SimpleNamespace(identity=lambda: deepcopy(identity)),
                    check_selection=lambda: None)
                description = {
                    "profile": PROFILE, "target_triple": producer.TARGET,
                    "native_images": images, "compiler_sha256": identity["compiler_sha256"],
                    "module_object_profile": producer.MODULE_OBJECT_PROFILE,
                    "kernel_policy": producer.KERNEL_POLICY,
                    "memory_authority_required": producer.MEMORY_AUTHORITY_REQUIRED,
                    "resource_pointer_ownership_established": False,
                    "generated_program_executed": False,
                }
                chosen.description = lambda: deepcopy(description)
                service.resource_workspace = chosen
                service._profiles()
            with patch.object(bridge, "selected_resource_workspace_producer", return_value=chosen), \
                    patch.object(service_module, "selected_resource_workspace_producer", return_value=chosen):
                yield service, chosen
        finally:
            service.close()


def context_arguments(service, prefix="resource"):
    example = bridge.discovery_examples()
    return {
        "catalog_sha256": service.catalog_sha256, "request_key": prefix + "-context",
        "compiler_profile": service.profiles["compiler"], "target_profile": service.profiles["target"],
        "baseline_program": None,
        "workload": service.store.put(wire(example["workload"]), "input"),
        "objective": service.store.put(wire(example["objective"]), "input"),
        "budget": {"max_candidates": 16, "max_model_tokens": 0,
                   "max_total_wall_ms": 60000, "max_native_wall_ms": 10000,
                   "max_memory_bytes": str(256 << 20),
                   "cost_policy": service.store.put(wire(example["cost_policy"]), "input")},
    }


class ResourceWorkspaceAgentSourceTests(unittest.TestCase):
    def test_default_service_keeps_eleven_tools_and_no_resource_selection(self):
        with source_service() as (service, _):
            self.assertIsNone(service.resource_workspace)
            self.assertIsNone(service.typed_workspace)
            self.assertEqual(len(service.tools), 11)
            self.assertEqual(bridge.selection_fields(service), {})
            self.assertNotIn("resource_workspace_elf_guide", service.resources)
            body, _ = service.store.get_json(service.profile_artifacts["backend"])
            self.assertNotEqual(body.get("profile"), PROFILE)
            with self.assertRaises(AgentRejected) as denied:
                bridge.check_current(service)
            self.assertEqual(denied.exception.code, "E_HIA_RESOURCE_WORKSPACE_PROFILE")

    def test_discovered_workspace_has_valid_whole_private_core_and_real_resource_edges(self):
        examples, raw, checked, graph = private_example()
        self.assertNotIn("exports", checked.as_dict())
        _resource_profile_source(checked)
        _, frames = _resource_frame_inputs(raw, checked, graph)
        self.assertEqual(len(frames), 2)
        self.assertEqual(frames[0]["imports"], [{
            "alias": "library_copy", "module": "library", "symbol": "copy",
            "params": ["readbuf", "mutbuf"], "returns": ["u64"],
            "effects": ["read", "write", "trap"]}])
        self.assertEqual(frames[1]["imports"], [])
        self.assertEqual([item["output_profile"] for item in frames], ["elf", "flat"])
        operations = checked.as_dict()["functions"][1]["blocks"][0]["ops"]
        self.assertEqual([item["op"] for item in operations],
                         ["const", "buffer.load", "buffer.store", "const"])
        self.assertEqual(operations[2]["out"], [])
        self.assertFalse(examples["examples_admitted_or_executed"])
        self.assertFalse(examples["memory_authority_established"])
        self.assertFalse(examples["live_buffers_or_pointers_accepted"])
        contract.validate(examples["workload"], contract.TYPED_COMPILE_WORKLOAD_SCHEMA)

    def test_caller_schemas_do_not_select_owners_or_supply_live_resource_inputs(self):
        catalog, digest = contract.catalog()
        tools = {item["name"]: item for item in catalog["tools"]}
        self.assertEqual(len(tools), 11)
        ref = {"id": "source", "sha256": "a" * 64, "uri": "hia://artifacts/source"}
        request = {"catalog_sha256": digest, "request_key": "resource",
                   "context": {"id": "context", "sha256": "b" * 64},
                   "change": {"kind": "import", "format": "core-workspace-json.v1", "source": ref}}
        contract.validate(request, tools["hia_candidate"]["inputSchema"])
        for name in FIELDS:
            for where in ("outer", "change"):
                changed = deepcopy(request)
                (changed if where == "outer" else changed["change"])[name] = "caller-selection"
                with self.subTest(field=name, where=where), self.assertRaises(ValueError):
                    contract.validate(changed, tools["hia_candidate"]["inputSchema"])
        workload = bridge.discovery_examples()["workload"]
        for name in ("cases", "buffers", "pointers", "memory_authority", "execute"):
            changed = {**workload, name: []}
            with self.subTest(field=name), self.assertRaises(ValueError):
                contract.validate(changed, contract.TYPED_COMPILE_WORKLOAD_SCHEMA)

    def test_context_records_compile_only_scope_and_requires_exact_objective(self):
        with source_service(selected=True) as (service, _):
            args = context_arguments(service)
            result = service._hia_context(deepcopy(args))
            context = service._context(result["context"])
            self.assertEqual(context["resource_workspace_profile"], PROFILE)
            self.assertEqual(context["resource_workspace_entry"], "entry")
            self.assertTrue(context["compile_only"])
            self.assertFalse(context["execution_workload"])
            self.assertEqual(context["foreign_buffer_exports"], [])
            self.assertFalse(context["context_is_execution_authority"])
            self.assertEqual(len(service.tools), 11)
            self.assertIn("resource_workspace_elf_guide", service.resources)
            backend, _ = service.store.get_json(service.profile_artifacts["backend"])
            self.assertEqual(backend["output_kinds"], ["executable"])
            self.assertFalse(backend["memory_authority_established"])
            self.assertFalse(backend["evaluate_supported"])
            wrong_baseline = deepcopy(args)
            wrong_baseline["baseline_program"] = args["workload"]
            with self.assertRaises(AgentRejected) as denied:
                service._hia_context(wrong_baseline)
            self.assertEqual(denied.exception.code, "E_HIA_RESOURCE_WORKSPACE_PROFILE")
            for field, value in (("metric", "runtime_ns"),
                                 ("required_claims", ["core_admission", "encoding_check"]),
                                 ("require_net_benefit", True)):
                changed = deepcopy(args)
                objective = bridge.discovery_examples()["objective"]
                objective[field] = value
                changed["objective"] = service.store.put(wire(objective), "input")
                with self.subTest(field=field), self.assertRaises(AgentRejected):
                    service._hia_context(changed)

    def test_selected_execution_and_non_core_proof_routes_refuse_before_consumers(self):
        service = object.__new__(HIAAgentService)
        service.complete_pipeline_source = None
        service.resource_workspace = SimpleNamespace(profile=PROFILE)
        service.compiler_owned_source = None
        service.typed_workspace = None
        service.hosted_scalar = None
        service.producer = None
        methods = (
            lambda: service._hia_evaluate({}),
            lambda: service._hia_adopt({}),
            lambda: service._hia_rollback({}),
            lambda: service.inspect_slot("unused"),
            lambda: service.acquire_slot("unused"),
            lambda: service.invoke_lease({}, "unused", []),
            lambda: service.release_slot({}),
        )
        for index, invoke in enumerate(methods):
            with self.subTest(route=index), self.assertRaises(AgentRejected) as denied:
                invoke()
            self.assertEqual(denied.exception.code, "E_HIA_RESOURCE_WORKSPACE_PROFILE")
        for args in (
                {"subject": {"kind": "native_artifact"}, "claims": ["core_admission"],
                 "base_program": None},
                {"subject": {"kind": "core"}, "claims": ["encoding_check"], "base_program": None},
                {"subject": {"kind": "core"}, "claims": ["core_admission"], "base_program": {}}):
            with self.subTest(proof=args), self.assertRaises(AgentRejected) as denied:
                service._hia_verify(args)
            self.assertEqual(denied.exception.code, "E_HIA_RESOURCE_WORKSPACE_PROFILE")

    def test_actual_candidate_store_replays_core_without_reissuing_mock_graph(self):
        examples, raw, checked, graph = private_example()
        with source_service(selected=True) as (service, selected):
            context = service._hia_context(context_arguments(service))["context"]
            source = service.store.put(raw, "input")
            calls = []
            def admit(actual, *, entry):
                self.assertEqual(actual, raw)
                self.assertEqual(entry, "entry")
                calls.append((actual, entry))
                return checked, deepcopy(graph), bridge.current_binding(service)
            selected.admit_workspace = admit
            result = service._hia_candidate({"context": context, "change": {
                "kind": "import", "format": "core-workspace-json.v1", "source": source}})
            self.assertEqual(len(calls), 1)
            replay = bridge.candidate_inputs(service, result["candidate"], context, fresh_admission=False)
            self.assertEqual(len(calls), 1)
            self.assertEqual(replay["canonical"], checked.canonical_bytes)
            self.assertEqual(replay["workspace_raw"], raw)
            self.assertIsNone(replay["fresh_graph_receipt"])
            fresh = bridge.candidate_inputs(service, result["candidate"], context, fresh_admission=True)
            self.assertEqual(len(calls), 2)
            self.assertEqual(fresh["fresh_graph_receipt"], graph)
            observation = bridge.core_admission_evidence(fresh)
            bridge.check_core_admission_evidence({"resource_workspace_admission": observation}, fresh)
            with self.assertRaises(AgentRejected):
                bridge.core_admission_evidence(replay)
            self.assertFalse(result["behavior_equivalence_proved"])
            self.assertFalse(result["adopted"])

    def test_raw_reader_retains_exact_four_per_module_plus_six_and_rejects_changed_rows(self):
        names = ["workspace.json", "linked-core.json", "linked.elf", "build.json",
                 "linked.resource.bin", "entry-abi.bin"]
        for index in range(2):
            names.extend("module-%d.%s" % (index, suffix)
                         for suffix in ("hepta", "packet.bin", "packet.json", "o"))
        # Arbitrary Source bytes exercise retention only; they are not an ELF build.
        files = {name: (name + "\n").encode() for name in names}
        with source_service() as (service, _):
            with tempfile.TemporaryDirectory(prefix="hia-resource-payload-source-") as folder:
                root = Path(folder)
                for name, data in files.items():
                    (root / name).write_bytes(data)
                observed = bridge._read_payload(root)
                self.assertEqual(observed, files)
                self.assertEqual(len(observed), 4 * 2 + 6)
                (root / "unexpected.txt").write_bytes(b"not retained")
                with self.assertRaises(AgentRejected):
                    bridge._read_payload(root)
            ref = bridge._retain_payload(service, observed)
            self.assertEqual(bridge._load_payload(service, ref), files)
            manifest, _ = service.store.get_json(ref, kind="resource-workspace-build-files")
            changed = deepcopy(manifest)
            changed["files"]["module-0.packet.json"]["sha256"] = "0" * 64
            changed_ref = service.store.json(changed, "resource-workspace-build-files")
            with self.assertRaises(AgentRejected):
                bridge._load_payload(service, changed_ref)
            incomplete = deepcopy(manifest)
            incomplete["files"] = dict(list(incomplete["files"].items())[:9])
            with self.assertRaises(AgentRejected):
                bridge._load_payload(service, service.store.json(incomplete, "resource-workspace-build-files"))
            self.assertEqual(bridge.MAX_FILES, 64 * 4 + 6)
            self.assertEqual(bridge.MAX_RETAINED_BYTES, 64 << 20)

    def test_new_result_schema_preserves_unselected_schema_and_has_no_execution_claim(self):
        catalog, _ = contract.catalog()
        tools = {item["name"]: item for item in catalog["tools"]}
        for name in ("hia_verify", "hia_emit"):
            result = tools[name]["outputSchema"]["properties"]["result"]
            pipeline_branch = result["allOf"][0]
            self.assertEqual(pipeline_branch["if"], {"required": ["complete_pipeline_source_profile"]})
            result = pipeline_branch["else"]
            self.assertEqual(result["properties"]["resource_workspace_profile"], {"const": PROFILE})
            compiler_branch = result["allOf"][0]
            self.assertEqual(compiler_branch["if"], {"required": ["compiler_owned_source_profile"]})
            result = compiler_branch["else"]
            condition = result["allOf"][0]
            self.assertEqual(condition["if"], {"required": ["resource_workspace_profile"]})
            self.assertEqual(condition["then"]["properties"]["object_format"], {"const": "elf"})
            old = condition["else"]
            self.assertNotIn("resource_workspace_profile", old["properties"])
            self.assertIn("typed_scalar_workspace_profile", old["properties"])
        emit = tools["hia_emit"]["outputSchema"]["properties"]["result"]["allOf"][0]["else"]
        emit = emit["allOf"][0]["else"]
        self.assertEqual(emit["allOf"][0]["then"]["properties"]["codegen_backend"],
                         {"const": "hia-native-resource-modules"})
        self.assertEqual(emit["properties"]["native_execution_observed"], {"const": False})
        self.assertEqual(emit["properties"]["adopted"], {"const": False})


if __name__ == "__main__":
    unittest.main()
