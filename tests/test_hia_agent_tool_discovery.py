"""Discover exact tool contracts without a client-side catalog checkout.

This is a local service integration fixture, not a fresh-model or live-MCP
qualification. Its client learns schemas and verification shapes only through
describe/read; server setup still uses the actual installed implementation.
"""
from copy import deepcopy
from hashlib import sha256
import base64
import importlib.util
import json
import os
from pathlib import Path
import platform
import shutil
import tempfile
import unittest
from unittest.mock import patch

from jsonschema import Draft202012Validator, ValidationError

from hepta.hia_agent_service import HIAAgentService, reject
from hepta.hia_agent_store import AgentRejected

# The native bootstrap fixture retains the C703 resource domain. This oracle is
# the original C703 method; only its function name, indentation and package import
# are adapted for this test module. The later Extended reference adds Typed/ARM
# resources and cannot be the oracle for this retained native bootstrap.
# Source: c70309069c56a222cd08d1cea93c6a50d159deb7/hepta/hia_agent_service.py
# Original method UTF-8 SHA-256: bfed8acb543c9234c553c3e01ff37bfa24233c1a8b57adae3215a2839fc6c481
def _retained_c703_describe_reference(self, args):
    from hepta.hia_opcodes import opcode_catalog
    if "cursor" in args:
        reject("E_HIA_CURSOR", "discovery has no further page for this bounded manifest")
    if "backend_profile" in args and args["backend_profile"] != self.profiles["backend"]["id"]:
        reject("E_HIA_PROFILE", "requested backend profile is unavailable")
    language_schema = args.get("language_schema", "hepta.hia.program.v8")
    language = opcode_catalog(language_schema)
    profile, language_ref = self.store.profile(language_schema, language)
    section = args["section"]
    resources = {
        "manifest": [self.manifest],
        "language": [self.resources["schema_registry"], self.resources["assembly_grammar"], self.resources["core_language"], language_ref],
        "backend": [self.profile_artifacts["backend"], self.profile_artifacts["lowering"], self.profile_artifacts["target"],
                    self.resources["byte_bootstrap_guide"], self.resources["self_hosting_core_guide"],
                    self.resources["self_hosting_core_support"], self.profile_artifacts["validation"],
                    self.resources["machine_validation_guide"], self.resources["proof_contract_guide"],
                    self.resources["buffer_lifecycle_guide"]],
        "examples": [self.resources["examples"]], "diagnostics": [self.resources["diagnostics"]],
        "plans": [self.profile_artifacts["plan"], self.resources["plan_schema"],
                  self.resources["machine_plan_guide"], self.resources["macro_policy"],
                  self.resources["macro_policy_guide"]],
    }[section]
    return {"catalog_sha256": self.catalog_sha256, "manifest": self.manifest,
        "language_catalogs": [profile], "backend_profiles": [self.profiles["backend"]],
        "artifact_profiles": [self.profiles["artifact"]], "resources": resources, "next_cursor": None}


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


class RetainedBootstrapDiscoveryTests(unittest.TestCase):
    """Real bootstrap HIA policy, with explicit Core-VM or native entry lane."""
    native_image = None

    @classmethod
    def setUpClass(cls):
        from hepta import hia_service_bootstrap_native as native
        from tests.hia_service_bootstrap_observer import EntryCounter, VMEntry
        if cls.native_image is None:
            from hepta.hia_agent_assembly import assemble_program
            from hepta.hia_program_runtime_prepared import prepare_runtime_program
            cls.image = object.__new__(native.NativeServiceBootstrap)
            cls.image.image_sha256 = "independent-VM-not-executable"
            cls.image.admitted_source_sha256 = sha256(native.SOURCE.read_bytes()).hexdigest()
            cls.image._entry = VMEntry(prepare_runtime_program(assemble_program(native.SOURCE.read_bytes())))
        else:
            cls.image = cls.native_image
            cls.image._entry = EntryCounter(cls.image._entry)

    def setUp(self):
        from hepta import hia_agent_service as api, hia_service_bootstrap_native as native
        environment = {k: v for k, v in os.environ.items() if not k.startswith("HEPTA_HIA_")}
        environment["HEPTA_HIA_SERVICE_BOOTSTRAP_MANIFEST"] = "explicit-policy-fixture"
        selection = patch.dict(os.environ, environment, clear=True)
        selection.start(); self.addCleanup(selection.stop)
        loader = patch.object(native, "installed_service_bootstrap", return_value=self.image)
        loader.start(); self.addCleanup(loader.stop)
        def forbidden(*args, **kwargs):
            raise AssertionError("selected bootstrap entered the complete hosted profile body")
        profiles = patch.dict(api._SERVICE_BOOTSTRAP_REFERENCES, {3: forbidden})
        profiles.start(); self.addCleanup(profiles.stop)
        temporary = tempfile.TemporaryDirectory(prefix="hia-retained-bootstrap-discovery-")
        self.addCleanup(temporary.cleanup)
        before = self.image._entry.calls
        self.service = HIAAgentService(Path(temporary.name) / "state")
        self.addCleanup(self.service.close)
        self.assertGreater(self.image._entry.calls, before)
        self.assertNotIn("tool_catalog", self.service.resources)
        self.assertNotIn("verification_examples", self.service.resources)

    def test_all_six_sections_keep_exact_retained_results_with_bootstrap_only(self):
        self.assertNotIn("typed_scalar_modules_guide", self.service.resources)
        for section in ("manifest", "language", "backend", "examples", "diagnostics", "plans"):
            with self.subTest(section=section):
                arguments = {"section": section}
                expected = _retained_c703_describe_reference(self.service, arguments)
                actual = self.service.call("hia_describe", arguments)
                self.assertEqual(actual["status"], "completed")
                self.assertEqual(actual["result"], expected)

    def test_partial_extension_pair_is_never_silently_downgraded(self):
        for name in ("tool_catalog", "verification_examples"):
            with self.subTest(name=name):
                self.service.resources[name] = self.service.manifest
                try:
                    with self.assertRaises(KeyError):
                        self.service.call("hia_describe", {"section": "manifest"})
                finally:
                    del self.service.resources[name]


if __name__ == "__main__":
    unittest.main()
