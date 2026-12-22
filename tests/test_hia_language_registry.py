"""CLI and Agent discovery agree with the implementation declarations."""
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from hepta.cli import agent_capabilities
from hepta.hia_agent_contract import catalog
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_core_api import build_profiles
from hepta.hia_language_registry import language_registry, mcp_schema_projection
from hepta.hia_module_interface import module_interface_profile
from hepta.hia_optimization import optimization_profiles
from hepta.hia_routes import route_inventory


class LanguageRegistryTests(unittest.TestCase):
    def test_live_profiles_without_native_execution(self):
        with patch("subprocess.Popen", side_effect=AssertionError("discovery launched a process")):
            value = language_registry()
            self.assertEqual(value["build_profiles"], build_profiles())
            self.assertEqual(value["module_interfaces"], module_interface_profile())
            self.assertEqual(value["optimization_profiles"], optimization_profiles())
            self.assertEqual(agent_capabilities()["language_registry"], value)
            self.assertEqual(route_inventory()["optimization_profiles"][1:], optimization_profiles())
        expected = value.pop("registry_sha256")
        self.assertEqual(expected, sha256(json.dumps(value,sort_keys=True,
            separators=(",",":"),allow_nan=False).encode()).hexdigest())

    def test_mcp_projection_preserves_all_application_contracts(self):
        current, digest = catalog()
        projected = mcp_schema_projection()
        self.assertEqual(projected["tools"], current["tools"])
        self.assertEqual(projected["catalog_sha256"], digest)
        self.assertEqual(len(projected["tools"]), 12)
        projected["tools"].clear()
        self.assertEqual(len(mcp_schema_projection()["tools"]), 12)

    def test_actual_agent_describe_contains_exact_registry_bytes(self):
        with tempfile.TemporaryDirectory(prefix="hia-language-registry-") as folder:
            service = HIAAgentService(Path(folder) / "state")
            try:
                response = service.call("hia_describe", {"section":"language"})
                self.assertEqual(response["status"],"completed",response)
                reference = service.resources["language_registry"]
                self.assertIn(reference,response["result"]["resources"])
                raw,_ = service.store.get(reference)
                self.assertEqual(sha256(raw).hexdigest(),reference["sha256"])
                self.assertEqual(json.loads(raw),language_registry())
            finally:
                service.close()


if __name__ == "__main__":
    unittest.main()
