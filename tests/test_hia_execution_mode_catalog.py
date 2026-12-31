"""Finite explicit catalog projections preserve the complete native default."""
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta import hia_agent_contract as contract
from hepta.hia_agent_store import AgentRejected
from hepta.hia_language_registry import mcp_schema_projection, ordinary_execution_modes
from hepta.hia_macos_scalar_profile import MODE, TOOL, CATALOG_FILE, declaration
from tools.hia_mcp_service_tool_ordinals import PUBLIC_TOOLS, public_tool_names


class ExecutionModeCatalogTests(unittest.TestCase):
    def test_default_is_the_complete_original_native_catalog_and_ordinals(self):
        default, digest = contract.catalog()
        names = tuple(row["name"] for row in default["tools"])
        self.assertEqual(names, PUBLIC_TOOLS)
        self.assertEqual(public_tool_names(), names)
        self.assertNotIn(TOOL, names)
        raw = contract.CATALOG_PATH.read_bytes()
        self.assertEqual(digest, sha256(raw).hexdigest())
        self.assertEqual(json.loads(raw), default)
        projection = mcp_schema_projection()
        self.assertEqual(projection["tools"], default["tools"])
        self.assertEqual(projection["catalog_sha256"], digest)
        self.assertNotIn("execution_mode", projection)

    def test_explicit_mode_projects_only_its_declared_complete_tools(self):
        cap = declaration()
        self.assertEqual(ordinary_execution_modes(), [cap])
        selected, digest = contract.catalog(execution_mode=MODE)
        native, native_digest = contract.catalog()
        self.assertEqual(selected["execution_mode"], MODE)
        self.assertEqual(selected["execution_declaration"], cap)
        self.assertEqual([row["name"] for row in selected["tools"]], cap["agent"]["catalog_tools"])
        native_by_name = {row["name"]: row for row in native["tools"]}
        selected_by_name = {row["name"]: row for row in selected["tools"]}
        for name in cap["agent"]["common_tools"]:
            with self.subTest(tool=name):
                self.assertEqual(selected_by_name[name], native_by_name[name])
        self.assertEqual(set(selected_by_name) - set(native_by_name), {TOOL})
        self.assertEqual(selected["source_scope"]["default_catalog_sha256"], native_digest)
        self.assertNotEqual(digest, native_digest)

    def test_complete_selected_bytes_and_projection_share_one_digest(self):
        value, digest = contract.catalog(execution_mode=MODE)
        raw = contract._agent_resource_path("docs/" + CATALOG_FILE).read_bytes()
        self.assertEqual(json.loads(raw), value)
        self.assertEqual(sha256(raw).hexdigest(), digest)
        projection = mcp_schema_projection(execution_mode=MODE)
        self.assertEqual(projection["execution_mode"], MODE)
        self.assertEqual(projection["tools"], value["tools"])
        self.assertEqual(projection["transport"], value["transport"])
        self.assertEqual(projection["catalog_sha256"], digest)
        self.assertFalse(value["transport"]["mcp_qualification_inherited"])

    def test_unknown_modes_are_refused_before_any_resource_read(self):
        for mode in ("", "linux", MODE + "-unknown", 0, False, True, [], {}):
            with self.subTest(mode=mode):
                with patch.object(contract, "_agent_resource_path", side_effect=AssertionError("read unknown mode")):
                    with self.assertRaises(ValueError):
                        contract.catalog(execution_mode=mode)
                    with self.assertRaises(ValueError):
                        contract.installation_manifest(execution_mode=mode)

    def test_catalog_selection_never_infers_an_ambient_owner(self):
        from hepta import hia_macos_scalar_scope as scope
        expected_default = contract.catalog()
        expected_selected = contract.catalog(execution_mode=MODE)
        with patch.object(scope, "selected_macos_scalar_execution",
                          side_effect=AssertionError("catalog attempted ambient owner selection")):
            self.assertEqual(contract.catalog(), expected_default)
            self.assertEqual(contract.catalog(execution_mode=MODE), expected_selected)

    def test_installed_identity_binds_the_explicit_catalog_bytes(self):
        native = contract.installation_manifest()
        explicit = contract.installation_manifest(execution_mode=MODE)
        self.assertEqual(native["catalog_sha256"], contract.catalog()[1])
        self.assertEqual(explicit["catalog_sha256"], contract.catalog(execution_mode=MODE)[1])
        self.assertEqual(native["worker_sha256"], explicit["worker_sha256"])
        self.assertNotEqual(native["catalog_sha256"], explicit["catalog_sha256"])

    def test_wrong_mode_declaration_or_tool_domain_cannot_load(self):
        original, _ = contract.catalog(execution_mode=MODE)
        mutations = []
        wrong = deepcopy(original);wrong["execution_mode"] = "linux";mutations.append(wrong)
        wrong = deepcopy(original);wrong["execution_declaration"]["limits"]["native_cpu_seconds"] += 1;mutations.append(wrong)
        wrong = deepcopy(original);wrong["tools"].pop();mutations.append(wrong)
        wrong = deepcopy(original);wrong["tools"].append(deepcopy(wrong["tools"][0]));mutations.append(wrong)
        with tempfile.TemporaryDirectory(prefix="hia-mode-catalog-") as directory:
            target = Path(directory) / "catalog.json"
            for index, wrong in enumerate(mutations):
                with self.subTest(mutation=index):
                    target.write_text(json.dumps(wrong), encoding="utf-8")
                    with patch.object(contract, "_agent_resource_path", return_value=target):
                        with self.assertRaises(ValueError):
                            contract.catalog(execution_mode=MODE)

    def test_finite_actions_and_caller_selection_refusals_use_the_declaration(self):
        selected, _ = contract.catalog(execution_mode=MODE)
        cap = declaration()
        schema = next(row["inputSchema"] for row in selected["tools"] if row["name"] == TOOL)
        self.assertEqual([branch["properties"]["action"]["const"] for branch in schema["oneOf"]],
                         cap["agent"]["actions"])
        request = {"catalog_sha256": "d" * 64, "request_key": "fixture:mode",
                   "execution_profile": {"id": "fixture:profile", "sha256": "b" * 64},
                   "action": "status"}
        contract.validate(request, schema)
        for key, value in (("execution_mode", MODE), ("lease", {"generation": "0"}),
                           ("path", "/tmp/image"), ("memory_bytes", 268435456)):
            with self.subTest(field=key):
                with self.assertRaises(AgentRejected):
                    contract.validate({**request, key: value}, schema)

    def test_explicit_catalog_is_an_admitted_package_resource(self):
        import ast
        root = Path(__file__).resolve().parents[1]
        raw = (root / "setup.py").read_bytes()
        tree = ast.parse(raw)
        functions = [node for node in tree.body
                     if isinstance(node, ast.FunctionDef) and node.name == "agent_resources"]
        self.assertEqual(len(functions), 1)
        namespace = {"ROOT": root, "Path": Path, "ast": ast}
        exec(compile(ast.Module(body=functions, type_ignores=[]),
                     str(root / "setup.py"), "exec"), namespace)
        resources = namespace["agent_resources"]()
        self.assertEqual(resources.count("docs/" + CATALOG_FILE), 1)
        self.assertIn(CATALOG_FILE, contract.DISCOVERY_FILES)
        manifest_lines = (root / "MANIFEST.in").read_text().splitlines()
        self.assertEqual(manifest_lines.count("include docs/" + CATALOG_FILE), 1)
        self.assertTrue((root / "docs" / CATALOG_FILE).is_file())

    def test_actual_native_source_domain_captures_its_new_declaration_dependency(self):
        from tools.qualify_hia_mcp_author_closure import source_domain
        root = Path(__file__).resolve().parents[1]
        files, roles = source_domain(root)
        self.assertIn("hepta/hia_macos_scalar_profile.py", files)
        self.assertEqual(len(roles), 64)
        self.assertEqual(len(set(roles.values())), 62)
        self.assertNotIn("docs/" + CATALOG_FILE, files)
        self.assertEqual(len(public_tool_names()), 12)


    def test_every_selected_mcp_tool_input_explicitly_has_object_type(self):
        for mode in (None, MODE):
            value, _ = contract.catalog(execution_mode=mode)
            for row in value["tools"]:
                with self.subTest(mode=mode, tool=row["name"]):
                    self.assertEqual(row["inputSchema"].get("type"), "object")


    def test_invoke_function_schema_matches_core_identifier_lexical_domain(self):
        from hepta.hia_program import _IDENT
        selected, _ = contract.catalog(execution_mode=MODE)
        schema = next(row["inputSchema"] for row in selected["tools"] if row["name"] == TOOL)
        invoke = next(branch for branch in schema["oneOf"]
                      if branch["properties"]["action"]["const"] == "invoke")
        function = invoke["properties"]["function"]
        names = ("_f", "_", "f", "A0", "a" * 128, "1f", "a:b", "a/b",
                 "a-b", "a.b", "a" * 129, "", "f\n", " f", "é", "f\x00")
        for name in names:
            with self.subTest(name=repr(name)):
                if _IDENT.fullmatch(name) is not None:
                    contract.validate(name, function)
                else:
                    with self.assertRaises(AgentRejected):
                        contract.validate(name, function)
        # This projection does not broaden the original request-key domain.
        with self.assertRaises(AgentRejected):
            contract.validate("_f", invoke["properties"]["request_key"])



if __name__ == "__main__":
    unittest.main(verbosity=2)
