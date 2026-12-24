"""Five explicit source profiles are discoverable without compiling/executing."""
from hashlib import sha256
import inspect
import json
from pathlib import Path
from unittest.mock import patch
import unittest

from hepta import hia_core_api as api
from hepta.hia_selected_machine_plan_profiles import selected_machine_plan_source_profiles

ROOT = Path(__file__).resolve().parents[1]


class SelectedMachinePlanSourceProfilesTests(unittest.TestCase):
    def test_readonly_descriptor_is_detached_and_exact(self):
        with patch("subprocess.Popen", side_effect=AssertionError("discovery launched process")):
            first = selected_machine_plan_source_profiles()
            second = api.selected_machine_plan_source_profiles()
        self.assertEqual(first, second)
        self.assertEqual(first, json.loads((ROOT/"docs/HIA_SELECTED_MACHINE_PLAN_SOURCE_PROFILES.json").read_bytes()))
        data = first["catalog"]
        raw = json.dumps(data, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()
        self.assertEqual(first["catalog_sha256"], sha256(raw).hexdigest())
        self.assertTrue(data["source_tree_only"])
        self.assertFalse(data["adds_installed_tools"])
        self.assertFalse(data["default_build_profiles_changed"])
        self.assertEqual(len(data["profiles"]),5)
        self.assertEqual(len({r["plan_schema"] for r in data["profiles"]}),5)
        data["profiles"][0]["targets"].append("not-supported")
        self.assertNotEqual(first, selected_machine_plan_source_profiles())

    def test_api_signatures_and_actual_versioned_fixtures(self):
        catalog = selected_machine_plan_source_profiles()["catalog"]["profiles"]
        for row in catalog:
            with self.subTest(schema=row["plan_schema"]):
                for kind, keys in [("build","required_keywords"),("validate","validate_required_keywords")]:
                    f = getattr(api,row["source_api"][kind])
                    signature = inspect.signature(f)
                    required = [p.name for p in signature.parameters.values()
                                if p.kind == inspect.Parameter.KEYWORD_ONLY and p.default == inspect.Parameter.empty]
                    self.assertEqual(set(required),set(row["source_api"][keys]))
                self.assertTrue(row["independent_supplied_byte_proof_required"])
                self.assertFalse(row["execution_authorized"])
                self.assertFalse(row["installed_mcp_route"])
                self.assertFalse(row["descriptor_is_admission"])
        for path in (
            "hia_x64_scaled_affine/selected.plan.json",
            "hia_x64_acyclic_branch/branch.plan.json",
            "hia_x64_acyclic_branch/cmov.plan.json",
        ):
            data = json.loads((ROOT/"tests/fixtures"/path).read_bytes())
            row = next(r for r in catalog if r["plan_schema"]==data["schema"])
            self.assertIn(set(data),[set(v["keys"]) for v in row["exact_plan_shapes"]])

    def test_does_not_expand_published_mcp_tool_catalog_or_ordinary_build(self):
        catalog = json.loads((ROOT/"docs/HIA_AGENT_NATIVE_TOOL_CATALOG.json").read_bytes())
        names = {x["name"] for x in catalog["tools"]}
        source = selected_machine_plan_source_profiles()["catalog"]
        for p in source["profiles"]:
            self.assertNotIn(p["source_api"]["build"],names)
            self.assertNotIn(p["source_api"]["validate"],names)
        ordinary = api.build_profiles()
        for p in source["profiles"]:
            self.assertNotIn(p["plan_schema"],ordinary)

if __name__ == "__main__":
    unittest.main()
