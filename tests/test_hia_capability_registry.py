"""Discovery follows actual producers; capacity checks follow admitted source."""
from __future__ import annotations

from contextlib import ExitStack, redirect_stderr, redirect_stdout
from hashlib import sha256
import io
import json
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_assembly import assembly_tool_capabilities, render_assembly
from hepta.hia_agent_contract import PLAN_SCHEMA, catalog
from hepta.hia_capability_registry import capability_registry
from hepta.hia_core_api import build_profiles
from hepta.hia_program_selfhost import KEYWORD_SOURCE_FILES, SOURCE_FILES
from hepta.hia_schema import PRIMITIVE_PROFILES
from tools.generate_hia_capability_registry import (
    BEGIN, CURRENT_PATH, END, JSON_PATH, MARKDOWN_PATH, ROOT,
    generated_outputs, main, replace_current, source_inventory,
)
from tools.hia_selfhost_limits import MAX_BLOCKS, MAX_FUNCTIONS, MAX_INSTRUCTIONS


def source_fixture():
    value = {"name": "answer", "type": "u32"}
    return render_assembly({
        "schema": "hepta.hia.program.v8", "module": "registry_fixture",
        "functions": [{"name": "calculate", "params": [], "returns": ["u32"],
                       "effects": [], "entry": "entry", "blocks": [
            {"id": "entry", "params": [], "ops": [
                {"op": "const", "args": [], "out": [value], "attrs": {"value": 7}}],
             "term": {"op": "ret", "values": ["answer"]}},
        ]}],
    })


class CapabilityRegistryTests(unittest.TestCase):
    def test_descriptors_match_real_dispatch_catalog_and_proof_contracts(self):
        registry = capability_registry()
        tools, digest = catalog()
        self.assertEqual(registry["build_profiles"], build_profiles())
        self.assertEqual(registry["machine_plans"]["schema"], PLAN_SCHEMA)
        self.assertEqual(registry["assembly"]["tools"], assembly_tool_capabilities())
        self.assertEqual([row["schema"] for row in registry["language"]["primitive"]],
                         list(PRIMITIVE_PROFILES))
        self.assertEqual(registry["agent_tools"]["names"], [row["name"] for row in tools["tools"]])
        self.assertEqual(registry["agent_tools"]["count"], len(tools["tools"]))
        self.assertEqual(registry["agent_tools"]["catalog_sha256"], digest)
        self.assertFalse(registry["discovery_grants_admission"])
        self.assertFalse(registry["discovery_grants_execution"])
        self.assertFalse(registry["verification"]["proof_performed"])
        self.assertFalse(registry["verification"]["execution_authority"])
        from hepta import hia_proof_contract as proof
        description = proof.proof_contract_description()
        self.assertEqual(registry["verification"]["agent_contract"], description)
        for profile in registry["verification"]["service_profiles"]:
            for key, value in description[profile["contract_entry"]].items():
                self.assertEqual(profile[key], value)
            self.assertEqual(profile["checker"], proof._CHECKERS[profile["method"]])
            self.assertEqual(profile["property"], proof._PROPERTIES[profile["method"]])
            self.assertIn(profile["profile"], profile["domain"])
        self.assertEqual(json.loads(json.dumps(registry)), registry)

    def test_discovery_is_detached_and_does_not_build_select_or_prove(self):
        registry = capability_registry()
        registry["language"]["instruction_catalog"]["instructions"].clear()
        registry["build_profiles"]["native"]["core_schemas"].clear()
        registry["machine_plans"]["schema"]["oneOf"].clear()
        registry["verification"]["safe_core_unproved_obligations"].clear()
        registry["agent_tools"]["names"].clear()
        with ExitStack() as stack:
            for target in (
                "hepta.hia_program_native.build_program_machine",
                "hepta.hia_program_selfhost.build_program_selfhost",
                "hepta.hia_safe_core.validate_safe_core_artifact",
                "hepta.hia_optimization.verify_optimization",
                "hepta.hia_json_preflight_native.NativeHiaJsonImage.__init__",
                "subprocess.Popen",
            ):
                stack.enter_context(patch(target, side_effect=AssertionError("discovery executed " + target)))
            fresh = capability_registry()
        self.assertTrue(fresh["language"]["instruction_catalog"]["instructions"])
        self.assertTrue(fresh["build_profiles"]["native"]["core_schemas"])
        self.assertTrue(fresh["machine_plans"]["schema"]["oneOf"])
        self.assertTrue(fresh["verification"]["safe_core_unproved_obligations"])
        self.assertTrue(fresh["agent_tools"]["names"])

    def test_cli_discovery_needs_no_development_tools_or_foreign_codegen(self):
        script = '''
import importlib.abc, sys
class ProductOnly(importlib.abc.MetaPathFinder):
    def find_spec(self, fullname, path=None, target=None):
        if fullname == "tools" or fullname.startswith("tools.") or fullname in {
            "hepta.hia_program_llvm", "hepta.backend", "hepta.pipeline",
            "hepta.parser", "hepta.checker", "z3",
        }:
            raise AssertionError("unexpected discovery dependency: " + fullname)
sys.meta_path.insert(0, ProductOnly())
from hepta.cli import hia_main
raise SystemExit(hia_main(["capabilities"]))
'''
        result = subprocess.run([sys.executable, "-c", script], cwd=ROOT,
                                text=True, capture_output=True, timeout=30)
        self.assertEqual(result.returncode, 0, result.stderr)
        actual = json.loads(result.stdout)
        self.assertEqual(actual["authoring"]["registry"], capability_registry())
        self.assertEqual(actual["authoring"]["assembly_tools"],
                         actual["authoring"]["registry"]["assembly"]["tools"])
        self.assertEqual(actual["build"]["profiles"], actual["authoring"]["registry"]["build_profiles"])

    def test_mcp_language_discovery_reads_the_exact_registry_through_paged_tools(self):
        from hepta.hia_agent_service import HIAAgentService
        from tests.test_hia_agent_tool_discovery import DiscoveredClient
        with tempfile.TemporaryDirectory() as temporary:
            service = HIAAgentService(Path(temporary) / "state")
            try:
                # This client discovers the exact input/output JSON schemas and
                # validates every public request/reply, including paged reads.
                client = DiscoveredClient(service.call, page_bytes=8192)
                before = client.profiles["backend"]
                response = client.call("hia_describe", {"section": "language"})["result"]
                reference = client.manifest["resources"]["capability_registry"]
                self.assertIn(reference, response["resources"])
                raw = client.read(reference)
                self.assertEqual(sha256(raw).hexdigest(), reference["sha256"])
                self.assertEqual(json.loads(raw), capability_registry())
                self.assertEqual(response["backend_profiles"], [before])
                pages = [record for record in client.records if record["tool"] == "hia_read"
                         and record["arguments"]["artifact"] == reference]
                self.assertGreater(len(pages), 1)
                self.assertIsNone(pages[-1]["response"]["result"]["next_cursor"])
            finally:
                service.close()


class CapabilityGenerationTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = source_fixture().encode()
        for name in set(SOURCE_FILES) | set(KEYWORD_SOURCE_FILES):
            if name.endswith(".hepta"):
                path = self.root / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_bytes(self.source)
        (self.root / "docs").mkdir()
        (self.root / CURRENT_PATH).write_text("before\n" + BEGIN + "\nstale\n" + END + "\nafter\n")

    def generate(self, *args):
        stdout, stderr = io.StringIO(), io.StringIO()
        with redirect_stdout(stdout), redirect_stderr(stderr):
            status = main(list(args), root=self.root)
        return status, stdout.getvalue(), stderr.getvalue()

    def test_capacity_measures_actual_admitted_core_and_excludes_terminators(self):
        inventory = source_inventory(self.root)
        capacity = inventory["compiler_capacity"]
        self.assertFalse(capacity["native_build_performed"])
        self.assertFalse(capacity["self_generation_performed"])
        self.assertFalse(capacity["qualification_granted"])
        for image in capacity["images"]:
            self.assertEqual(image["source_sha256"], sha256(self.source).hexdigest())
            self.assertEqual(image["measured"], {"source_bytes": len(self.source),
                                               "functions": 1, "blocks": 1, "operations": 1})
            self.assertEqual(image["remaining"]["functions"], MAX_FUNCTIONS - 1)
            self.assertEqual(image["remaining"]["blocks"], MAX_BLOCKS - 1)
            self.assertEqual(image["remaining"]["operations"], MAX_INSTRUCTIONS - 1)
            self.assertTrue(image["within_structural_limits"])
        original = capacity["images"]
        path = self.root / original[0]["source"]
        path.write_bytes(self.source + b"\n")
        changed = source_inventory(self.root)["compiler_capacity"]["images"][0]
        self.assertNotEqual(changed["source_sha256"], original[0]["source_sha256"])
        for key in ("functions", "blocks", "operations"):
            self.assertEqual(changed["measured"][key], original[0]["measured"][key])

    def test_check_finds_drift_without_writing_and_regeneration_preserves_history(self):
        self.assertEqual(self.generate()[0], 0)
        self.assertEqual(self.generate("--check")[0], 0)
        current = self.root / CURRENT_PATH
        current.write_text(current.read_text().replace("before", "independent historical observation"))
        self.assertEqual(self.generate("--check")[0], 0)
        for name in (JSON_PATH, MARKDOWN_PATH, CURRENT_PATH):
            with self.subTest(name=name):
                path = self.root / name
                modified = path.read_text().replace(BEGIN, BEGIN + "\nstale") if name == CURRENT_PATH else "stale\n"
                path.write_text(modified)
                status, _, error = self.generate("--check")
                self.assertEqual(status, 1)
                self.assertIn(name, error)
                self.assertEqual(path.read_text(), modified)
                self.assertEqual(self.generate()[0], 0)
        self.assertTrue(current.read_text().startswith("independent historical observation\n"))
        self.assertTrue(current.read_text().endswith("\nafter\n"))
        self.assertEqual(self.generate("--check")[0], 0)

    def test_missing_or_ambiguous_markers_refuse_document_replacement(self):
        for text in ("unmarked", BEGIN + END + END, END + BEGIN):
            with self.subTest(text=text), self.assertRaises(ValueError):
                replace_current(text, "replacement")

    def test_checked_in_outputs_match_current_real_compiler_sources(self):
        for name, expected in generated_outputs(ROOT).items():
            with self.subTest(name=name):
                self.assertEqual((ROOT / name).read_text(), expected)


if __name__ == "__main__":
    unittest.main()
