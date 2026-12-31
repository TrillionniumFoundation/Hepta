"""Discovery stays a detached projection of the explicit module compiler route."""
import unittest
from unittest.mock import patch

from hepta import hia_module_interface as module
from hepta import hia_module_package as package
from hepta import hia_program_selfhost as selfhost
from hepta.hia_language_registry import language_registry, render_language_reference


class ModuleSelfhostDiscoveryTests(unittest.TestCase):
    def test_one_descriptor_reaches_module_package_registry_and_reference(self):
        with (patch.object(selfhost, "_Selection", side_effect=AssertionError("compiler selection")),
              patch.object(selfhost, "_run", side_effect=AssertionError("compiler execution")),
              patch("hepta.hia_core_module_graph_native.NativeCoreModuleGraph.__init__",
                    side_effect=AssertionError("native graph selection")),
              patch("subprocess.Popen", side_effect=AssertionError("process execution"))):
            declaration = module.module_selfhost_continuation_profile()
            interface = module.module_interface_profile()
            locked = package.module_package_profile()
            registry = language_registry()
            reference = render_language_reference()
        self.assertEqual(interface["selfhost_continuation"], declaration)
        self.assertEqual(locked["selfhost_continuation"], declaration)
        self.assertEqual(registry["module_interfaces"]["selfhost_continuation"], declaration)
        self.assertEqual(registry["module_packages"]["selfhost_continuation"], declaration)
        layer = registry["capability_layers"]["frontend"]["module_interfaces"]
        self.assertEqual(layer["selfhost_continuation"], declaration)
        compiler = registry["build_profiles"]["selfhost"]
        for key in ("target", "core_schemas", "kinds"):
            self.assertEqual(declaration[key], compiler[key])
        self.assertEqual(declaration["compiler_profile"], compiler["profile"])
        self.assertEqual(declaration["compiler_scope_reference"], "#/build_profiles/selfhost")
        self.assertEqual(declaration["target"], module.TARGET)
        self.assertEqual(interface["build_backend"], "native")
        self.assertEqual(interface["target_build_profiles"][module.TARGET]["backend"], "native")
        self.assertIn("### Explicit pinned selfhost module compilation", reference)
        for expected in ("hepta.hia_core_api.build_module_workspace",
                         "hepta.hia_core_api.build_locked_module_package",
                         "--graph-manifest-sha256", "--selfhost-manifest-sha256"):
            self.assertIn(expected, reference)

    def test_discovery_mutation_never_changes_scope_or_selects_an_owner(self):
        baseline = module.module_selfhost_continuation_profile()
        changed = module.module_interface_profile()["selfhost_continuation"]
        changed["core_schemas"].clear()
        changed["required_api_options"].append("implicit-context")
        changed["MCP_available"] = True
        self.assertEqual(module.module_selfhost_continuation_profile(), baseline)
        self.assertEqual(package.module_package_profile()["selfhost_continuation"], baseline)
        for field in ("default_selected", "module_adapter_inlining_used", "external_linker_used",
                      "fallback_used", "source_map_emitted", "machine_map_emitted",
                      "MCP_available", "ordinary_module_hia_cli_available",
                      "backend_refinement_proved", "generated_program_executed",
                      "whole_native_delivery_qualified"):
            self.assertFalse(baseline[field], field)
        self.assertEqual(baseline["required_api_options"], ["native", "target", "backend", "manifest", "manifest_sha256"])
        self.assertTrue(baseline["complete_linked_core_required"])
        self.assertTrue(baseline["interface_effects_and_returned_loans_checked"])


if __name__ == "__main__":
    unittest.main()
