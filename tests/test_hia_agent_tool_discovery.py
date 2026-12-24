"""Discover exact tool contracts without a client-side catalog checkout.

This is a local service integration fixture, not a fresh-model or live-MCP
qualification. Its client learns schemas and verification shapes only through
describe/read; server setup still uses the actual installed implementation.
"""
from copy import deepcopy
from hashlib import sha256
import base64
import importlib.util
import inspect
import json
from pathlib import Path
import platform
import shutil
import tempfile
import unittest
from unittest.mock import patch

from jsonschema import Draft202012Validator, ValidationError

from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected


class DiscoveredClient:
    """Bootstrap with the public describe/read shapes, never a catalog file."""

    def __init__(self, call, *, page_bytes=65536):
        self._call = call
        self.tools = None
        self.records = []
        self.page_bytes = page_bytes
        self.sequence = 0
        discovery = self.call("hia_describe", {"section": "manifest"})["result"]
        self.catalog_sha256 = discovery["catalog_sha256"]
        self.manifest = json.loads(self.read(discovery["manifest"]))
        reference = self.manifest["resources"]["tool_catalog"]
        self.catalog_bytes = self.read(reference)
        if sha256(self.catalog_bytes).hexdigest() != self.catalog_sha256:
            raise AssertionError("published catalog does not match the discovery identity")
        self.catalog = json.loads(self.catalog_bytes)
        self.tools = {tool["name"]: tool for tool in self.catalog["tools"]}
        for record in self.records:
            self.validate_record(record)
        self.profiles = self.manifest["profiles"]
        self.verification_examples = json.loads(self.read(
            self.manifest["resources"]["verification_examples"]))

    def validate_record(self, record):
        tool = self.tools[record["tool"]]
        if record["input_schema_validated"]:
            Draft202012Validator(tool["inputSchema"]).validate(record["arguments"])
        Draft202012Validator(tool["outputSchema"]).validate(record["response"])

    def call(self, tool, arguments, *, expected_status="completed", validate_input=True):
        if self.tools is not None and validate_input:
            Draft202012Validator(self.tools[tool]["inputSchema"]).validate(arguments)
        response = self._call(tool, deepcopy(arguments))
        record = {"tool": tool, "arguments": deepcopy(arguments),
                  "response": deepcopy(response), "input_schema_validated": validate_input}
        self.records.append(record)
        if self.tools is not None:
            self.validate_record(record)
        if response["status"] != expected_status:
            raise AssertionError(response)
        return response

    def read(self, reference):
        output = bytearray()
        cursor = None
        while True:
            arguments = {"catalog_sha256": self.catalog_sha256,
                         "artifact": reference, "max_bytes": self.page_bytes}
            if cursor is not None:
                arguments["cursor"] = cursor
            page = self.call("hia_read", arguments)["result"]
            if page["artifact"] != reference:
                raise AssertionError("artifact identity changed between pages")
            output.extend(page["content"].encode() if page["encoding"] == "utf8"
                          else base64.b64decode(page["content"], validate=True))
            cursor = page["next_cursor"]
            if cursor is None:
                break
        if sha256(output).hexdigest() != reference["sha256"]:
            raise AssertionError("artifact digest differs from the complete read")
        return bytes(output)

    def arguments(self, **fields):
        self.sequence += 1
        return {"catalog_sha256": self.catalog_sha256,
                "request_key": "discovery-fixture/" + str(self.sequence), **fields}

    def artifact(self, value):
        return self.call("hia_artifact", self.arguments(
            artifact_profile=self.profiles["artifact"],
            source={"kind": "utf8", "text": json.dumps(value)}))["result"]["artifact"]

    def bind_verification(self, name, values):
        example = self.verification_examples["examples"][name]
        if set(values) != set(example["bindings"]):
            raise AssertionError("every advertised binding must be replaced exactly once")
        arguments = deepcopy(example["arguments"])
        for pointer, value in values.items():
            path = pointer.removeprefix("/").split("/")
            owner = arguments
            for part in path[:-1]:
                owner = owner[part]
            owner[path[-1]] = value
        return arguments


NATIVE_AVAILABLE = (platform.system() == "Linux"
    and platform.machine().lower() in {"x86_64", "amd64"}
    and shutil.which("ld") is not None and importlib.util.find_spec("z3") is not None)


class ToolDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix="hia-tool-discovery-")
        self.root = Path(self.temporary.name)
        self.service = HIAAgentService(self.root / "state")

    def tearDown(self):
        self.service.close()
        self.temporary.cleanup()

    def test_complete_paged_catalog_is_the_exact_server_contract(self):
        self.client = client = DiscoveredClient(self.service.call, page_bytes=8192)
        # This equality is a server-source assertion after discovery, never a
        # client bootstrap input or a replacement for paginated read/digest checks.
        from hepta.hia_agent_contract import CATALOG_PATH
        self.assertEqual(client.catalog_bytes, CATALOG_PATH.read_bytes())
        self.assertEqual(client.manifest["resources"]["tool_catalog"]["sha256"],
                         client.catalog_sha256)
        self.assertEqual(client.manifest["consumer_api"],
                         "HIAAgentService.acquire_slot/invoke_lease/release_slot")
        self.assertIn("expected 0/0", client.manifest["initial_slot"])
        catalog_reads = [record for record in client.records if record["tool"] == "hia_read"
            and record["arguments"]["artifact"] == client.manifest["resources"]["tool_catalog"]]
        self.assertGreater(len(catalog_reads), 1)
        self.assertIsNone(catalog_reads[-1]["response"]["result"]["next_cursor"])
        self.assertEqual(set(client.tools), set(self.service.tools))
        for tool in client.tools.values():
            for field in ("inputSchema", "outputSchema"):
                Draft202012Validator.check_schema(tool[field])
        verify = client.tools["hia_verify"]["inputSchema"]
        self.assertEqual(len(verify["allOf"]), 3)
        self.assertEqual(len(verify["properties"]["subject"]["oneOf"]), 4)
        response = client.call("hia_describe", {"section": "examples"})["result"]
        self.assertIn(client.manifest["resources"]["verification_examples"], response["resources"])

    def test_explicit_scalar_call_discovery_keeps_the_default_proof_profile(self):
        from hepta.hia_safe_core import (ARTIFACT_PROFILE, SCALAR_CALL_ARTIFACT_PROFILE,
            SCALAR_CALL_LAYOUT, SCALAR_CALL_LIMITS, _checker_source_identity)
        from hepta.hia_proof_contract import (SAFE_CORE_METHOD, SAFE_CORE_SERVICE_PROFILE,
            _safe_core_method)
        from hepta.hia_safe_core_discovery import scalar_call_validation_description
        standalone = scalar_call_validation_description()
        self.assertFalse(standalone["available_via_hia_verify"])
        self.assertFalse(standalone["proof_receipt_consumable_via_hia_evaluate_or_hia_adopt"])
        self.assertNotIn("agent_validation_profile", standalone)
        with patch("hepta.hia_safe_core.validate_safe_core_artifact",
                   side_effect=AssertionError("discovery invoked a proof")), \
             patch("hepta.hia_safe_core._solver_identity",
                   side_effect=AssertionError("discovery loaded solver identity")), \
             patch("hepta.hia_program_native.emit_program_machine",
                   side_effect=AssertionError("discovery invoked machine emission")), \
             patch("subprocess.Popen", side_effect=AssertionError("discovery started a child")):
            service = HIAAgentService(self.root / "calls-discovery-only")
            try:
                client = DiscoveredClient(service.call, page_bytes=8192)
                resources = client.manifest["resources"]
                backend = client.call("hia_describe", {"section": "backend"})["result"]
                for name in ("scalar_call_validation", "scalar_call_validation_guide"):
                    self.assertIn(resources[name], backend["resources"])
                metadata = json.loads(client.read(resources["scalar_call_validation"]))
                guide = client.read(resources["scalar_call_validation_guide"]).decode()
                self.assertEqual(metadata["guide"], resources["scalar_call_validation_guide"])
                self.assertEqual(metadata["artifact_profile"], SCALAR_CALL_ARTIFACT_PROFILE)
                self.assertEqual(metadata["selection"],
                    {"profile_version": 2, "artifact_layout": SCALAR_CALL_LAYOUT})
                self.assertEqual(metadata["limits"], SCALAR_CALL_LIMITS)
                self.assertEqual(metadata["checker"]["source_identity"], _checker_source_identity())
                self.assertTrue(metadata["available_via_hia_verify"])
                self.assertTrue(metadata["proof_receipt_consumable_via_hia_evaluate_or_hia_adopt"])
                selected = client.manifest["profiles"]["validation_scalar_calls"]
                self.assertEqual(metadata["agent_validation_profile"], selected)
                self.assertEqual(metadata["hia_verify_selection"]["validation_profile"], selected)
                self.assertIn(metadata["agent_validation_profile_artifact"], backend["resources"])
                self.assertEqual(json.loads(client.read(metadata["agent_validation_profile_artifact"]))[
                    "method"], metadata["agent_method"])
                self.assertFalse(metadata["execution_authority_granted"])
                self.assertFalse(metadata["whole_language_soundness_proved"])
                self.assertIn("validation_scalar_calls", guide)
                self.assertIn(SCALAR_CALL_LAYOUT, guide)
                self.assertIn(SCALAR_CALL_LAYOUT, metadata["source_tree_cli"]["argv_template"])
                self.assertEqual(metadata["python_api"]["required_keyword_arguments"],
                                 metadata["selection"])
                validation = json.loads(client.read(
                    client.manifest["profile_manifests"]["validation"]))
                old = validation["independent_native_refinement"]
                self.assertEqual(old["artifact_profile"], ARTIFACT_PROFILE)
                self.assertEqual(old["limits"]["functions"], 1)
                request = deepcopy(client.verification_examples["examples"]["emitted_native"]["arguments"])
                request["subject"]["artifact_layout"] = SCALAR_CALL_LAYOUT
                with self.assertRaises(ValidationError):
                    Draft202012Validator(client.tools["hia_verify"]["inputSchema"]).validate(request)
            finally:
                service.close()
        with self.assertRaisesRegex(AgentRejected, "profile differs"):
            _safe_core_method("proved", {}, {"method": SAFE_CORE_METHOD, "outcome": "proved",
                "profile": SCALAR_CALL_ARTIFACT_PROFILE, "service_profile": SAFE_CORE_SERVICE_PROFILE})

    def test_scalar_call_guide_is_packaged_and_changes_the_worker_source_identity(self):
        from hepta import hia_agent_contract as contract
        filename = "HIA_SAFE_CORE_SCALAR_CALLS_V1.md"
        self.assertIn(filename, contract.DISCOVERY_FILES)
        original = contract._agent_resource_path
        actual = original("docs/" + filename)
        changed = self.root / filename
        changed.write_bytes(actual.read_bytes() + b"\nChanged discovery text.\n")
        before = contract.installation_manifest()
        with patch.object(contract, "_agent_resource_path",
                side_effect=lambda path: changed if path == "docs/" + filename else original(path)):
            after = contract.installation_manifest()
        self.assertNotEqual(before["worker_sha256"], after["worker_sha256"])
        self.assertEqual(before["catalog_sha256"], after["catalog_sha256"])
        self.assertEqual(before["backend_sha256"], after["backend_sha256"])

    def test_discovered_examples_keep_conditional_and_identity_requirements(self):
        self.client = client = DiscoveredClient(self.service.call)
        examples = client.verification_examples
        self.assertFalse(examples["example_references_issued"])
        self.assertFalse(examples["execution_authority_granted"])
        self.assertEqual(examples["input_schema_resource"], client.manifest["resources"]["tool_catalog"])
        validator = Draft202012Validator(client.tools["hia_verify"]["inputSchema"])
        for example in examples["examples"].values():
            validator.validate(example["arguments"])
        cases = []
        no_base = deepcopy(examples["examples"]["core_equivalence"]["arguments"])
        no_base["base_program"] = None
        cases.append(no_base)
        no_build = deepcopy(examples["examples"]["emitted_native"]["arguments"])
        del no_build["subject"]["build_receipt"]
        cases.append(no_build)
        core_encoding = deepcopy(examples["examples"]["emitted_native"]["arguments"])
        core_encoding["subject"] = {"kind": "core"}
        cases.append(core_encoding)
        extra_field = deepcopy(examples["examples"]["canonical_lowering"]["arguments"])
        extra_field["verified"] = True
        cases.append(extra_field)
        for index, arguments in enumerate(cases):
            arguments["request_key"] = "discovery-invalid/" + str(index)
            with self.subTest(index=index):
                with self.assertRaises(ValidationError):
                    validator.validate(arguments)
                rejected = client.call("hia_verify", arguments,
                    expected_status="rejected", validate_input=False)
                self.assertEqual(rejected["error"]["code"], "E_HIA_SCHEMA")

    def test_catalog_changes_before_publication_are_not_relabelled(self):
        from hepta.hia_agent_service import _agent_resource_path
        changed = self.root / "changed-catalog.json"
        changed.write_bytes(_agent_resource_path("docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes() + b" ")

        def resource(path):
            return changed if path == "docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json" else _agent_resource_path(path)

        with patch("hepta.hia_agent_service._agent_resource_path", side_effect=resource):
            with self.assertRaises(AgentRejected) as failure:
                HIAAgentService(self.root / "changed-state")
        self.assertEqual(failure.exception.code, "E_HIA_CATALOG_STALE")

    @unittest.skipUnless(NATIVE_AVAILABLE, "Linux x86-64, GNU ld and pinned Z3 are required")
    def test_discovered_templates_bind_actual_core_and_emitted_native_results(self):
        self.client = client = DiscoveredClient(self.service.call)
        source_examples = json.loads(client.read(client.manifest["resources"]["examples"]))
        budget = {"max_candidates": 3, "max_model_tokens": 0, "max_total_wall_ms": 120000,
                  "max_native_wall_ms": 10000, "max_memory_bytes": "134217728",
                  "cost_policy": client.artifact(source_examples["cost_policy"])}
        context = client.call("hia_context", client.arguments(
            compiler_profile=client.profiles["compiler"], target_profile=client.profiles["target"],
            baseline_program=None, workload=client.artifact(source_examples["workload"]),
            objective=client.artifact(source_examples["objective"]), budget=budget))["result"]["context"]

        def candidate(document):
            return client.call("hia_candidate", client.arguments(context=context,
                change={"kind": "import", "format": "core-json",
                        "source": client.artifact(document)}))["result"]["candidate"]

        baseline = candidate(source_examples["core"])
        different = deepcopy(source_examples["core"])
        different["module"] += "_equivalent"
        revised = candidate(different)
        wrong = deepcopy(source_examples["core"])
        wrong["module"] += "_wrong"
        block = wrong["functions"][0]["blocks"][0]
        block["ops"] = [{"op": "const", "args": [], "out": [{"name": "zero", "type": "u8"}],
                         "attrs": {"value": 0}}]
        block["term"] = {"op": "ret", "values": ["zero"]}
        negative = candidate(wrong)

        def check(name, program, **extra):
            values = {"/request_key": client.arguments()["request_key"],
                      "/context": context, "/candidate": program, **extra}
            return client.call("hia_verify", client.bind_verification(name, values))["result"]

        canonical = check("canonical_lowering", revised)
        self.assertEqual([(item["claim"], item["status"]) for item in canonical["checks"]],
                         [("core_admission", "proved"), ("lowering_refinement", "unsupported")])
        equivalent = check("core_equivalence", revised, **{"/base_program": baseline})
        self.assertEqual(equivalent["checks"][1]["status"], "proved")
        self.assertEqual(equivalent["checks"][1]["checker"]["method"], "finite_domain")
        refuted = check("core_equivalence", negative, **{"/base_program": baseline})
        self.assertEqual(refuted["checks"][1]["status"], "refuted")
        built = client.call("hia_emit", client.arguments(context=context, candidate=revised,
            backend_profile=client.profiles["backend"], output_kind="shared",
            codegen={"kind": "canonical", "lowering_profile": client.profiles["lowering"]},
            verification_receipts=[equivalent["verification_receipt"]]))["result"]
        native = check("emitted_native", revised, **{
            "/subject/native_artifact": built["native_artifact"],
            "/subject/build_receipt": built["build_receipt"]})
        self.assertEqual([(item["claim"], item["status"]) for item in native["checks"]],
                         [("encoding_check", "proved"), ("lowering_refinement", "proved")])
        self.assertEqual(native["checks"][1]["checker"]["method"],
                         "independent_safe_core_machine_validation")
        self.assertTrue(all(not item["global_safety_proved"] and not item["execution_authority_granted"]
                            for result in (canonical, equivalent, refuted, native) for item in result["checks"]))
        self.assertFalse(built["native_execution_observed"])
        self.assertFalse(any(record["tool"] in {"hia_evaluate", "hia_adopt", "hia_rollback"}
                             for record in client.records))

    def test_discovered_upstream_workspace_API_calls_the_explicit_model_owner(self):
        import dataclasses
        from tests import test_hia_assembly_workspace_native as controls

        client = DiscoveredClient(self.service.call, page_bytes=8192)
        resources = client.manifest["resources"]
        description = json.loads(client.read(resources["assembly_workspace_authoring"]))
        self.assertEqual(description["guide"], resources["installed_word64_workspace_guide"])
        self.assertEqual(description["interface_kind"], "explicit-upstream-python-api")
        self.assertEqual(description["input_source_formats"], ["hia-asm.v1", "hia-asm.v2"])
        self.assertEqual(description["continuation"]["candidate_import_format"],
                         "core-workspace-json.v1")
        self.assertFalse(description["current_worker"]["selected_word64_consumer"])
        self.assertEqual(description["current_worker"]["backend_profile"], client.profiles["backend"])
        self.assertFalse(description["current_worker"]["direct_v2_input_to_word64_worker"])
        self.assertIsNone(description["current_worker"]["ordinary_MCP_workspace_import"])
        self.assertTrue(description["continuation"]["requires_explicit_installed_word64_consumer"])
        self.assertEqual(description["continuation"]["required_original_tools"],
                         ["hia_candidate", "hia_verify", "hia_emit"])
        self.assertEqual(len(client.tools), 12)
        self.assertFalse(description["claims"]["available_as_new_MCP_tool"])
        self.assertFalse(description["claims"]["execution_authority_granted"])
        self.assertFalse(description["claims"]["installed_Word64_profile_qualified_by_discovery"])
        for section in ("language", "backend", "examples"):
            result = client.call("hia_describe", {"section": section})["result"]
            self.assertIn(resources["assembly_workspace_authoring"], result["resources"])
            self.assertIn(resources["installed_word64_workspace_guide"], result["resources"])
        guide = client.read(resources["installed_word64_workspace_guide"]).decode("utf-8")
        self.assertIn(description["python_api"]["callable"], guide)
        self.assertIn("core-workspace-json.v1", guide)

        # The callable is learned from issued discovery. Its owner is an explicit
        # model fixture: this call does not qualify any native installation.
        api = description["python_api"]
        self.assertEqual(api["module"], "hepta.hia_assembly_workspace_native")
        self.assertEqual(api["callable"], "represent_assembly_workspace")
        implementation = importlib.import_module(api["module"])
        operation = getattr(implementation, api["callable"])
        self.assertTrue(callable(operation))
        signature = inspect.signature(operation)
        self.assertEqual([name for name in signature.parameters if name != "_owned"],
                         ["modules", *api["required_keyword_arguments"]])
        self.assertEqual(signature.parameters["_owned"].kind, inspect.Parameter.KEYWORD_ONLY)
        self.assertIsNone(signature.parameters["_owned"].default)
        for name in api["required_keyword_arguments"]:
            self.assertEqual(signature.parameters[name].kind, inspect.Parameter.KEYWORD_ONLY)
            self.assertIs(signature.parameters[name].default, inspect.Parameter.empty)
        record = getattr(implementation, api["module_input_class"])
        self.assertEqual([field.name for field in dataclasses.fields(record)],
                         api["module_record_fields"])
        self.assertEqual(description["output_source_format"], implementation.SOURCE_FORMAT)
        self.assertEqual(description["target"], implementation.TARGET)
        self.assertEqual(description["core_schemas"], sorted(implementation.CORE_SCHEMAS))
        self.assertEqual(description["limits"]["source_bytes_per_module"], implementation.MAX_SOURCE_BYTES)
        self.assertEqual(description["limits"]["native_Core_output_bytes_per_module"],
                         implementation.MAX_OUTPUT_BYTES)
        self.assertEqual(description["limits"]["retained_byte_fields"],
                         implementation.MAX_RETAINED_BYTES)
        with controls.model_producer() as (frontend, calls):
            producer = controls.producer_identity(frontend)
            represented = operation(controls.modules(), entry_module="app", entry="entry",
                target=description["target"], frontend=frontend, expected_producer=producer)
            self.assertEqual(calls, [controls.APP, controls.WORD])
        self.assertIsInstance(represented, getattr(implementation, api["result_class"]))
        self.assertEqual(json.loads(represented.workspace), controls.WORKSPACE)
        evidence = json.loads(represented.manifest_json)
        self.assertFalse(evidence["claims"]["whole_Core_admission_checked"])
        self.assertFalse(evidence["claims"]["native_process_custody_proved"])
        self.assertFalse(any(record["tool"] in {"hia_candidate", "hia_verify", "hia_emit",
                         "hia_evaluate", "hia_adopt", "hia_rollback"} for record in client.records))

    def test_upstream_authoring_discovery_never_constructs_or_calls_its_producer(self):
        from hepta import hia_assembly_core_native as native
        from hepta import hia_assembly_workspace_native as adapter

        def forbidden(*args, **kwargs):
            raise AssertionError("authoring discovery attempted upstream native production")

        # Existing default example generation and its hosted Core checks remain
        # intact. Only the new authoring producer/API and child start are barred.
        with patch.object(native.NativeAssemblyCoreFrontend, "__init__", side_effect=forbidden), \
             patch.object(native, "installed_frontend", side_effect=forbidden), \
             patch.object(adapter, "represent_assembly_workspace", side_effect=forbidden), \
             patch("subprocess.Popen", side_effect=forbidden):
            service = HIAAgentService(self.root / "authoring-discovery-only")
            try:
                client = DiscoveredClient(service.call, page_bytes=8192)
                resource = client.manifest["resources"]["assembly_workspace_authoring"]
                description = json.loads(client.read(resource))
                self.assertFalse(description["producer"]["discovery_selects_or_installs_producer"])
                self.assertFalse(description["producer"]["source_data_selects_producer"])
                self.assertTrue(description["producer"]["requires_independently_installed_owner"])
                self.assertEqual(description["producer"]["operator_identity_fields"],
                                 ["manifest_sha256", "source_sha256", "image_sha256"])
                self.assertFalse(description["claims"]["whole_Core_admission_granted"])
                self.assertFalse(description["claims"]["default_selection_changed"])
                self.assertTrue(client.read(description["guide"]))
            finally:
                service.close()

    def test_upstream_authoring_guide_and_new_source_are_in_original_release_closure(self):
        from hepta import hia_agent_contract as contract
        from tools.hia_selfhost_contract import bootstrap_source_files, _source_paths

        filename = "HIA_AGENT_INSTALLED_WORD64_WORKSPACE_V1.md"
        root = Path(__file__).resolve().parents[1]
        self.assertEqual(contract.DISCOVERY_FILES.count(filename), 1)
        declared = (root / "MANIFEST.in").read_text().splitlines()
        self.assertEqual(declared.count("include docs/" + filename), 1)
        bootstrap = bootstrap_source_files(root)
        self.assertIn("docs/" + filename, bootstrap)
        self.assertIn("tests/test_hia_assembly_workspace_native.py", bootstrap)
        self.assertIn("hepta/hia_assembly_workspace_native.py", _source_paths(root))
        resource_path = contract._agent_resource_path
        actual = resource_path("docs/" + filename)
        changed = self.root / filename
        changed.write_bytes(actual.read_bytes() + b"\nChanged upstream authoring guide.\n")
        before = contract.installation_manifest()
        with patch.object(contract, "_agent_resource_path",
                side_effect=lambda name: changed if name == "docs/" + filename else resource_path(name)):
            after = contract.installation_manifest()
        self.assertNotEqual(before["worker_sha256"], after["worker_sha256"])
        self.assertEqual(before["catalog_sha256"], after["catalog_sha256"])
        self.assertEqual(before["backend_sha256"], after["backend_sha256"])



if __name__ == "__main__":
    unittest.main()
