"""Public discovery must describe build arguments that produce real target objects."""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
from copy import deepcopy
from hashlib import sha256
import io
import json
import os
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from hepta.cli import _admit_program_input, agent_capabilities, hia_main
from hepta.hia_core_api import BUILD_BACKENDS, build_core, build_profiles
from hepta.hia_agent_assembly import HIAAssemblyRejected, assemble_program, render_assembly
from hepta.hia_opcodes import opcode_catalog, render_opcode_reference
from hepta.hia_program import verify_program
from hepta.hia_schema import PRIMITIVE_PROFILES, SCHEMA_V8, schema_registry
from hepta.hia_routes import route_inventory
from hepta.object_symbols import inspect_object_symbols

ROOT = Path(__file__).resolve().parents[1]


class AuthoringDiscoverySourceTests(unittest.TestCase):
    """Public authoring data, without target emission or native execution."""

    def setUp(self):
        selected = {key: value for key, value in os.environ.items()
                    if not key.startswith("HEPTA_HIA_")}
        environment = patch.dict(os.environ, selected, clear=True)
        environment.start()
        self.addCleanup(environment.stop)

    def test_exact_version_examples_keep_existing_assembly_scope(self):
        for number, schema in enumerate(PRIMITIVE_PROFILES, 1):
            with self.subTest(schema=schema):
                catalog = opcode_catalog(schema)
                authoring = catalog["authoring"]
                core = authoring["example_core"]
                self.assertEqual(core["schema"], schema)
                checked = verify_program(core)
                self.assertEqual(checked.as_dict(), core)
                function = core["functions"][0]
                block = function["blocks"][0]
                self.assertEqual(set(block), set(authoring["object_fields"]["block"]["required"]))
                self.assertEqual(block["params"], function["params"])
                self.assertEqual(set(block["ops"][0]),
                                 set(authoring["object_fields"]["instruction"]["required"]))
                self.assertEqual(block["ops"][0]["out"], [{"name": "answer", "type": "u32"}])
                self.assertEqual(authoring["object_fields"]["function"]["optional"],
                                 ["return_loans"] if number >= 8 else [])
                self.assertEqual(authoring["assembly_supported"], number >= 6)
                if number >= 6:
                    self.assertEqual(assemble_program(authoring["example_assembly"]).sha256,
                                     checked.sha256)
                else:
                    self.assertIsNone(authoring["example_assembly"])
                self.assertFalse(catalog["safety_certificate"])

    def test_existing_document_sum_and_core_example_are_the_same_program(self):
        text = (ROOT / "docs/HIA_AGENT_ASSEMBLY.md").read_text()
        assembly = text.split("```text\n", 1)[1].split("```", 1)[0]
        core = json.loads(text.split("```json\n", 1)[1].split("```", 1)[0])
        authoring = opcode_catalog(SCHEMA_V8)["authoring"]
        self.assertEqual(assembly, authoring["example_assembly"])
        self.assertEqual(core, authoring["example_core"])
        self.assertEqual(assemble_program(assembly).sha256, verify_program(core).sha256)

    def test_catalog_hash_registry_and_generated_outputs_include_authoring(self):
        catalog = opcode_catalog()
        self.assertEqual(schema_registry()["instruction_catalog"], catalog)
        expected = catalog.pop("catalog_sha256")
        raw = json.dumps(catalog, sort_keys=True, separators=(",", ":")).encode()
        self.assertEqual(sha256(raw).hexdigest(), expected)
        self.assertEqual(json.loads((ROOT / "docs/hia-opcode-catalog.v8.json").read_text()),
                         json.loads(json.dumps(opcode_catalog(SCHEMA_V8))))
        self.assertEqual(json.loads((ROOT / "docs/hia-opcode-catalog.v9.json").read_text()),
                         json.loads(json.dumps(opcode_catalog("hepta.hia.program.v9"))))
        self.assertEqual((ROOT / "docs/HIA_OPCODE_REFERENCE.md").read_text(),
                         render_opcode_reference())

    def test_authoring_catalog_and_capabilities_are_detached(self):
        catalog = opcode_catalog()
        catalog["authoring"]["object_fields"]["block"]["required"].clear()
        catalog["authoring"]["example_core"]["functions"][0]["params"][0]["type"] = "u64"
        fresh = opcode_catalog()["authoring"]
        self.assertEqual(fresh["object_fields"]["block"]["required"], ["id", "params", "ops", "term"])
        self.assertEqual(fresh["example_core"]["functions"][0]["params"][0]["type"], "u32")
        capabilities = agent_capabilities()
        capabilities["authoring"]["catalog_command"].clear()
        capabilities["authoring"]["documents"]["assembly_grammar"]["sha256"] = "0" * 64
        fresh = agent_capabilities()["authoring"]
        self.assertEqual(fresh["catalog_command"], ["hia", "catalog", "--schema", "hepta.hia.program.v9"])
        self.assertNotEqual(fresh["documents"]["assembly_grammar"]["sha256"], "0" * 64)

    def test_public_discovery_example_verifies_without_codegen(self):
        def command(argv):
            output, errors = io.StringIO(), io.StringIO()
            with redirect_stdout(output), redirect_stderr(errors):
                self.assertEqual(hia_main(argv), 0, errors.getvalue())
            return json.loads(output.getvalue())
        with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("discovery emitted")), \
             patch("subprocess.Popen", side_effect=AssertionError("discovery launched a process")):
            capabilities = command(["capabilities"])
            catalog = command(capabilities["authoring"]["catalog_command"][1:])
            with tempfile.TemporaryDirectory(prefix="hia-authoring-example-") as folder:
                source = Path(folder) / "sum.core.hepta"
                source.write_text(json.dumps(catalog["authoring"]["example_core"]))
                verified = command(["verify", str(source)])
            self.assertTrue(verified["ok"])
            self.assertFalse(capabilities["native_only_delivery_qualified"])
            self.assertFalse(capabilities["production_activated"])

    def test_document_locations_and_hashes_describe_actual_resources(self):
        from hepta.hia_json_preflight_native import _source_resource_path
        documents = agent_capabilities()["authoring"]["documents"]
        self.assertEqual(set(documents), {"assembly_grammar", "core_language"})
        for document in documents.values():
            path = Path(document["path"])
            self.assertTrue(path.is_absolute())
            self.assertEqual(path, _source_resource_path(document["resource"]))
            raw = path.read_bytes()
            self.assertEqual(document["sha256"], sha256(raw).hexdigest())
            self.assertEqual(document["byte_length"], len(raw))

    def test_installed_document_resolution_keeps_existing_resource_boundary(self):
        import hepta.hia_json_preflight_native as resources
        import hepta.hia_agent_contract as contract
        from hepta.hia_macos_scalar_profile import CATALOG_FILE
        from hepta.hia_language_registry import ordinary_execution_modes
        names = ("HIA_AGENT_ASSEMBLY.md", "HIA_PROGRAM.md")
        catalogs = tuple(contract._catalog_filename(mode) for mode in
                         (None, *(item["execution_mode"] for item in ordinary_execution_modes())))
        with tempfile.TemporaryDirectory(prefix="hia-authoring-resources-") as folder:
            installed = Path(folder) / "installed"
            docs = installed / "hepta/_data/docs"
            docs.mkdir(parents=True)
            for name in (*names, *catalogs):
                (docs / name).write_bytes((ROOT / "docs" / name).read_bytes())
            with (patch.object(resources, "__file__", str(installed / "hepta/hia_json_preflight_native.py")),
                  patch.object(contract, "CATALOG_PATH", docs / catalogs[0])):
                described = agent_capabilities()["authoring"]["documents"]
                self.assertEqual({Path(item["path"]) for item in described.values()},
                                 {docs / name for name in names})
                for item in described.values():
                    self.assertEqual(item["sha256"], sha256(Path(item["path"]).read_bytes()).hexdigest())
                # Discovery resolves all declared catalogs from this same
                # installed resource root and must not borrow a checkout copy.
                (docs / CATALOG_FILE).unlink()
                with self.assertRaises(FileNotFoundError):
                    agent_capabilities()
                (docs / CATALOG_FILE).write_bytes((ROOT / "docs" / CATALOG_FILE).read_bytes())
                for name in catalogs:
                    if name == CATALOG_FILE:
                        continue
                    (docs / name).unlink()
                    with self.assertRaises(FileNotFoundError):
                        agent_capabilities()
                    (docs / name).write_bytes((ROOT / "docs" / name).read_bytes())
                (docs / "HIA_PROGRAM.md").unlink()
                with self.assertRaises(FileNotFoundError):
                    agent_capabilities()


def portable_core():
    def value(name):
        return {"name": name, "type": "u32"}
    return {
        "schema": "hepta.hia.program.v8", "module": "portable_profile", "exports": ["calculate"],
        "functions": [{
            "name": "calculate", "params": [value("x")], "returns": ["u32"],
            "effects": [], "entry": "entry", "blocks": [{
                "id": "entry", "params": [value("x")],
                "ops": [
                    {"op": "const", "args": [], "out": [value("three")], "attrs": {"value": 3}},
                    {"op": "int.mul.wrap", "args": ["x", "three"], "out": [value("scaled")], "attrs": {}},
                    {"op": "const", "args": [], "out": [value("one")], "attrs": {"value": 1}},
                    {"op": "int.add.wrap", "args": ["scaled", "one"], "out": [value("answer")], "attrs": {}},
                ],
                "term": {"op": "ret", "values": ["answer"]},
            }],
        }],
    }


class BuildProfileTests(unittest.TestCase):
    def setUp(self):
        selected = {key: value for key, value in os.environ.items()
                    if not key.startswith("HEPTA_HIA_")}
        self.environment = patch.dict(os.environ, selected, clear=True)
        self.environment.start()
        self.addCleanup(self.environment.stop)
        temporary = tempfile.TemporaryDirectory(prefix="hia-build-profiles-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name).resolve()

    def test_discovery_is_detached_and_route_aliases_map_to_public_selectors(self):
        with patch("hepta.hia_program_native.emit_program_machine", side_effect=AssertionError("discovery emitted")), \
             patch("hepta.hia_program_selfhost.build_program_selfhost", side_effect=AssertionError("discovery compiled")), \
             patch("subprocess.Popen", side_effect=AssertionError("discovery launched a process")):
            profiles = build_profiles()
            capabilities = agent_capabilities()
            routes = route_inventory()
        self.assertEqual(tuple(profiles), BUILD_BACKENDS)
        self.assertEqual(capabilities["build"]["profiles"], profiles)
        public = [row for row in routes["backends"] if "build_backend" in row]
        self.assertEqual({row["build_backend"] for row in public}, set(BUILD_BACKENDS))
        for route in public:
            self.assertEqual(route["build_profile"], profiles[route["build_backend"]])
        direct = next(row for row in public if row["backend"] == "direct-machine")
        self.assertEqual(direct["build_backend"], "native")
        self.assertFalse(any("build_backend" in row for row in routes["backends"]
                             if row["backend"] in {"direct-llvm", "interpreter"}))
        for row in profiles.values():
            self.assertEqual(row["cli_kinds"], ["object"])
            self.assertFalse(row["native_execution_qualified"])
            self.assertFalse(row["backend_refinement_proved"])
            self.assertFalse(row["whole_native_delivery_qualified"])
            self.assertFalse(row["target_selects_backend"])
        profiles["native"]["core_schemas"].clear()
        profiles["selfhost"]["required_api_options"].clear()
        self.assertTrue(build_profiles()["native"]["core_schemas"])
        self.assertEqual(build_profiles()["selfhost"]["required_api_options"],
                         ["manifest", "manifest_sha256"])

    def test_same_core_builds_real_objects_with_discovered_api_and_cli_arguments(self):
        document = portable_core()
        before = json.dumps(document, sort_keys=True)
        assembly = self.root / "portable.hepta"
        assembly.write_text(render_assembly(document))
        core_json = self.root / "portable.core.json"
        core_json.write_text(json.dumps(document))
        actual_machines = {
            "native": 62, "aarch64-direct": 183,
            "macos-arm64-scalar-object-hosted": 0x0100000c,
            "android-arm64-scalar-object-hosted": 183,
        }
        for backend, machine in actual_machines.items():
            with self.subTest(backend=backend):
                row = build_profiles()[backend]
                self.assertIn(document["schema"], row["assembly_core_schemas"])
                self.assertTrue(assembly.read_text().startswith(row["assembly_header"] + " "))
                output = self.root / (backend + ".api.o")
                receipt = build_core(document, output, backend=row["backend"],
                                     target=row["target"], kind=row["default_kind"])
                raw = output.read_bytes()
                inventory = inspect_object_symbols(raw, row["format"], machine)
                self.assertEqual(inventory["defined"], frozenset({"calculate"}))
                self.assertLessEqual(inventory["undefined"], set(row["permitted_imports"]))
                if "scalar-object-hosted" in backend:
                    self.assertFalse(inventory["undefined"])
                if row["format"] == "ELF64":
                    self.assertEqual(struct.unpack_from("<H", raw, 18)[0], machine)
                else:
                    self.assertEqual(struct.unpack_from("<I", raw, 4)[0], machine)
                self.assertEqual(receipt["target"], row["target"])
                for source in (assembly, core_json):
                    cli_output = self.root / (backend + "." + source.name + ".o")
                    with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()):
                        code = hia_main(["build", str(source), *row["cli_arguments"],
                                         "--output", str(cli_output)])
                    self.assertEqual(code, 0)
                    self.assertEqual(cli_output.read_bytes(), raw)
        self.assertEqual(json.dumps(document, sort_keys=True), before)

    def test_declared_assembly_grammar_is_selected_once_with_no_json_retry(self):
        raw = b" \t\r\nhia-asm.v1 incomplete\n"
        with patch("hepta.hia_agent_assembly.assemble_program", side_effect=ValueError("assembly rejected")) as assembly, \
             patch("hepta.hia_program.verify_program", side_effect=AssertionError("retried JSON")):
            with self.assertRaisesRegex(ValueError, "assembly rejected"):
                _admit_program_input(raw)
            assembly.assert_called_once_with(raw)
        document = portable_core()
        assembly = render_assembly(document).replace("hia-asm.v1 ", "hia-asm.v1\u00a0", 1)
        self.assertEqual(_admit_program_input(assembly.encode()).as_dict(), document)
        with patch("hepta.hia_agent_assembly.assemble_program", side_effect=AssertionError("guessed assembly")):
            self.assertEqual(_admit_program_input(json.dumps(document).encode()).as_dict(), document)
        # An explicit assembly marker selects its parser even when the version
        # is unknown. The real syntax refusal must never retry the JSON parser.
        with patch("hepta.hia_program.verify_program", side_effect=AssertionError("retried JSON")):
            with self.assertRaises(HIAAssemblyRejected) as caught:
                _admit_program_input(b"hia-asm.v10 hepta.hia.program.v8 unrelated\n")
        self.assertEqual((caught.exception.code, caught.exception.phase, caught.exception.line),
                         ("E_HIA_ASSEMBLY", "syntax", 1))

    def test_selfhost_descriptor_keeps_required_pins_and_missing_pins_publish_nothing(self):
        row = build_profiles()["selfhost"]
        self.assertTrue(row["self_hosted_compiler"])
        self.assertTrue(row["hosted_admission_and_publication"])
        self.assertFalse(row["whole_language_self_hosted"])
        self.assertEqual(row["required_cli_options"],
                         ["--selfhost-manifest", "--selfhost-manifest-sha256"])
        target = self.root / "not-published.o"
        with self.assertRaisesRegex(ValueError, "manifest and manifest_sha256"):
            build_core(None, target, backend=row["backend"], target=row["target"])
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), \
             self.assertRaises(SystemExit) as failure:
            hia_main(["build", str(self.root / "not-read.hepta"),
                      *row["cli_arguments"], "--output", str(target)])
        self.assertEqual(failure.exception.code, 2)
        self.assertFalse(target.exists())

    def test_selfhost_capacity_is_available_in_api_and_cli_without_compilation(self):
        from tools.hia_selfhost_limits import (
            MAX_FUNCTIONS, MAX_BLOCKS, MAX_INSTRUCTIONS, MAX_CORE_NODES, MAX_RELOCATIONS,
        )
        expected = {
            "functions_total": MAX_FUNCTIONS,
            "blocks_total": MAX_BLOCKS,
            "blocks_per_function": 256,
            "instructions_total_excluding_terminators": MAX_INSTRUCTIONS,
            "ssa_names_per_function": 2048,
            "parameters_or_arguments": 16,
            "internal_function_results": 3,
            "instruction_results": 3,
            "explicit_scalar_exports": 128,
            "core_structural_nodes": MAX_CORE_NODES,
            "relative_relocations": MAX_RELOCATIONS,
        }
        with patch("hepta.hia_program_selfhost.build_program_selfhost",
                   side_effect=AssertionError("capacity discovery compiled")), \
             patch("subprocess.Popen", side_effect=AssertionError("capacity discovery launched a process")):
            row = build_profiles()["selfhost"]
            output, errors = io.StringIO(), io.StringIO()
            with redirect_stdout(output), redirect_stderr(errors):
                self.assertEqual(hia_main(["capabilities"]), 0, errors.getvalue())
            described = json.loads(output.getvalue())["build"]["profiles"]["selfhost"]
        self.assertEqual(row["structural_limits"], expected)
        self.assertEqual(described["structural_limits"], expected)
        support = json.loads((ROOT / row["support_contract"]).read_bytes())
        self.assertEqual(row["support_profile"], support["profile"])
        self.assertFalse(described["whole_language_self_hosted"])
        row["structural_limits"]["functions_total"] = 0
        self.assertEqual(build_profiles()["selfhost"]["structural_limits"], expected)

    def test_selfhost_discovery_is_source_free_in_a_fresh_process(self):
        script = '''
from pathlib import Path
from unittest.mock import patch
with (patch.object(Path, "read_bytes", side_effect=AssertionError("discovery read source")),
      patch.object(Path, "read_text", side_effect=AssertionError("discovery read source")),
      patch("subprocess.Popen", side_effect=AssertionError("discovery started a process"))):
    from hepta.hia_core_api import build_profiles
    from hepta.hia_program_selfhost import compiler_capacity_profile
    first = build_profiles()["selfhost"]
    expected = compiler_capacity_profile()
    assert first["structural_limits"] == expected["structural_limits"]
    first["structural_limits"].clear()
    expected["structural_limits"].clear()
    assert compiler_capacity_profile()["structural_limits"]
    assert build_profiles()["selfhost"]["structural_limits"]
'''
        result = subprocess.run([sys.executable, "-B", "-c", script], cwd=ROOT,
                                capture_output=True, text=True, timeout=30)
        self.assertEqual(result.returncode, 0, (result.stdout, result.stderr))

    def test_selfhost_capacity_metadata_matches_original_author_and_complete_identity(self):
        from tools.generate_hia_selfhost_contract import (
            CAPACITY_FIELDS, CAPACITY_MODULE_PATH, capacity_module_source,
        )
        from tools.hia_selfhost_contract import CONTRACT_PATH, file_digests
        support = json.loads((ROOT / CONTRACT_PATH).read_bytes())
        module = (ROOT / CAPACITY_MODULE_PATH).read_bytes()
        self.assertEqual(module, capacity_module_source(support))
        self.assertEqual(build_profiles()["selfhost"]["structural_limits"],
                         {name: support["limits"][source] for name, source in CAPACITY_FIELDS})
        self.assertEqual(support["source_identity"]["files"][CAPACITY_MODULE_PATH],
                         sha256(module).hexdigest())
        self.assertEqual(file_digests(ROOT)[CAPACITY_MODULE_PATH], sha256(module).hexdigest())
        for invalid in (True, 0, -1, "8192", None):
            with self.subTest(invalid=invalid):
                changed = deepcopy(support)
                changed["limits"]["instructions"] = invalid
                with self.assertRaisesRegex(ValueError, "invalid selfhost compiler capacity"):
                    capacity_module_source(changed)

    def test_installed_capacity_is_admitted_before_executable_selection(self):
        from hepta import hia_program_selfhost as native
        from hepta import hia_json_preflight_native as resources
        from tests.test_hia_program_selfhost import _test_executable
        installed = self.root / "installed"
        data = installed / "hepta/_data"
        sources = {}
        for name in native.SOURCE_FILES:
            path = data / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes((ROOT / name).read_bytes())
            sources[name] = sha256(path.read_bytes()).hexdigest()
        executable = self.root / "inert-compiler-descriptor"
        executable.write_bytes(_test_executable(b"inert selection bytes; never executed"))
        value = native.manifest_value(executable, compiler_sha256="1" * 64,
            frontend_sha256="2" * 64, packer_sha256="3" * 64,
            source_sha256=sources, cold_report_sha256=None)
        manifest = self.root / "inert-manifest.json"
        support = data / native.SUPPORT_CONTRACT
        original = support.read_bytes()
        contract = json.loads(original)

        def write_manifest(selected):
            raw = (json.dumps(selected, sort_keys=True) + "\n").encode()
            manifest.write_bytes(raw)
            return sha256(raw).hexdigest()

        original_read = native._read

        def before_executable(path, maximum):
            self.assertNotEqual(Path(path), executable, "invalid support reached executable selection")
            return original_read(path, maximum)

        invalids = [("missing", None), ("malformed", b"{")]
        for label, change in (
                ("boolean", lambda row: row["limits"].update(instructions=True)),
                ("negative", lambda row: row["limits"].update(instructions=-1)),
                ("capacity-mismatch", lambda row: row["limits"].update(
                    instructions=row["limits"]["instructions"] + 1)),
                ("missing-bound", lambda row: row["limits"].pop("instructions")),
                ("profile-mismatch", lambda row: row.update(profile="another-compiler")),
                ("target-mismatch", lambda row: row["target"].update(triple="aarch64-linux-gnu")),
                ("schema-mismatch", lambda row: row.update(schema="another-contract"))):
            changed = deepcopy(contract)
            change(changed)
            invalids.append((label, json.dumps(changed).encode()))
        with (patch.object(resources, "__file__", str(installed / "hepta/hia_json_preflight_native.py")),
              patch("subprocess.Popen", side_effect=AssertionError("admission executed compiler"))):
            # Valid captured sources still select their original inert descriptor.
            selected = native._Selection(manifest, write_manifest(value))
            self.assertEqual(selected.value["source_sha256"], sources)
            for label, raw in invalids:
                with self.subTest(label=label):
                    altered = deepcopy(value)
                    if raw is None:
                        support.unlink()
                    else:
                        support.write_bytes(raw)
                        # Re-pin the changed source so this exercises semantic
                        # admission, not only the existing digest mismatch gate.
                        altered["source_sha256"][native.SUPPORT_CONTRACT] = sha256(raw).hexdigest()
                    pin = write_manifest(altered)
                    with patch.object(native, "_read", side_effect=before_executable):
                        if raw is None:
                            with self.assertRaises(FileNotFoundError):
                                native._Selection(manifest, pin)
                        else:
                            with self.assertRaises(native.SelfhostBuildRejected) as caught:
                                native._Selection(manifest, pin)
                            self.assertEqual(caught.exception.code, "E_HIA_SELFHOST_SOURCE")
                            self.assertIn("invalid compiler capacity contract", str(caught.exception))
                    support.write_bytes(original)

    def test_selfhost_instruction_limit_counts_all_functions_but_not_terminators(self):
        from tools.hia_selfhost_capacity import instruction_capacity_source
        limit = build_profiles()["selfhost"]["structural_limits"][
            "instructions_total_excluding_terminators"]
        source, _ = instruction_capacity_source(limit)
        functions = assemble_program(source).as_dict()["functions"]
        blocks = [block for function in functions for block in function["blocks"]]
        self.assertGreater(len(functions), 1)
        self.assertEqual(sum(len(block["ops"]) for block in blocks), limit)
        self.assertGreater(sum(len(block["ops"]) + 1 for block in blocks), limit)
        self.assertTrue(all(sum(len(block["ops"]) for block in function["blocks"]) < limit
                            for function in functions))


    def test_complete_pipeline_descriptor_requires_source_export_and_new_output_directory(self):
        row = build_profiles()["complete-pipeline-source-object"]
        self.assertTrue(row["source_export_only"])
        self.assertTrue(row["self_hosted_compiler"])
        self.assertEqual(row["core_schemas"], [SCHEMA_V8])
        self.assertEqual(row["required_api_options"], ["manifest", "manifest_sha256"])
        self.assertEqual(row["required_cli_options"],
                         ["--selfhost-manifest", "--selfhost-manifest-sha256"])
        self.assertEqual(row["max_timeout_seconds"], 20)
        self.assertIn("new directory", row["output_contract"])
        self.assertEqual(row["native_helper_selection"], "rejected")
        self.assertFalse(row["mcp_producer_available"])
        self.assertFalse(row["installed_worker_qualified"])
        target = self.root / "not-published-directory"
        with self.assertRaisesRegex(ValueError, "manifest and manifest_sha256"):
            build_core(None, target, backend=row["backend"])
        with redirect_stdout(io.StringIO()), redirect_stderr(io.StringIO()), \
             self.assertRaises(SystemExit) as failure:
            hia_main(["build", str(self.root / "not-read.hepta"),
                      *row["cli_arguments"], "--output", str(target)])
        self.assertEqual(failure.exception.code, 2)
        self.assertFalse(target.exists())

    def test_backend_target_mismatches_refuse_before_core_admission(self):
        profiles = build_profiles()
        for backend, row in profiles.items():
            with self.subTest(backend=backend):
                wrong = profiles["native" if backend == "aarch64-direct" else "aarch64-direct"]["target"]
                options = {"manifest": "/not-read/compiler.json", "manifest_sha256": "0" * 64} \
                    if backend in {"selfhost", "complete-pipeline-source-object"} else {}
                target = self.root / (backend + ".refused.o")
                with patch("hepta.hia_core_api.verify_core", side_effect=AssertionError("admitted wrong target")), \
                     self.assertRaises(ValueError):
                    build_core(None, target, backend=backend, target=wrong, **options)
                self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()

