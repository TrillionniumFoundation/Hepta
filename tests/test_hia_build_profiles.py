"""Public discovery must describe build arguments that produce real target objects."""
from __future__ import annotations

from contextlib import redirect_stderr, redirect_stdout
import io
import json
import os
from pathlib import Path
import struct
import tempfile
import unittest
from unittest.mock import patch

from hepta.cli import agent_capabilities, hia_main
from hepta.hia_program_tools import verify_program_input
from hepta.hia_core_api import BUILD_BACKENDS, build_core, build_profiles
from hepta.hia_agent_assembly import render_assembly
from hepta.hia_routes import route_inventory
from hepta.object_symbols import inspect_object_symbols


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
            self.assertEqual(row["cli_kinds"], ["object", "shared"] if row["backend"] == "native" else ["object"])
            self.assertEqual(row["api_default_selected"], row["backend"] == "native")
            self.assertFalse(row["cli_default_selection_described"])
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
                verify_program_input(raw)
            assembly.assert_called_once_with(raw)
        document = portable_core()
        assembly = render_assembly(document).replace("hia-asm.v1 ", "hia-asm.v1\u00a0", 1)
        self.assertEqual(verify_program_input(assembly.encode()).as_dict(), document)
        with patch("hepta.hia_agent_assembly.assemble_program", side_effect=AssertionError("guessed assembly")):
            self.assertEqual(verify_program_input(json.dumps(document).encode()).as_dict(), document)
        # The native parser owns every explicit assembly version header.
        # Unsupported versions must be rejected without invoking a JSON fallback.
        with patch("hepta.hia_program.verify_program", side_effect=AssertionError("retried JSON")):
            for version in (10, 99):
                with self.subTest(version=version), self.assertRaises(ValueError):
                    verify_program_input(f"hia-asm.v{version} hepta.hia.program.v8 unrelated\n".encode())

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

    def test_backend_target_mismatches_refuse_before_core_admission(self):
        profiles = build_profiles()
        for backend, row in profiles.items():
            with self.subTest(backend=backend):
                wrong = profiles["native" if backend == "aarch64-direct" else "aarch64-direct"]["target"]
                options = {"manifest": "/not-read/compiler.json", "manifest_sha256": "0" * 64} \
                    if backend == "selfhost" else {}
                target = self.root / (backend + ".refused.o")
                with patch("hepta.hia_core_api.verify_core", side_effect=AssertionError("admitted wrong target")), \
                     self.assertRaises(ValueError):
                    build_core(None, target, backend=backend, target=wrong, **options)
                self.assertFalse(target.exists())


if __name__ == "__main__":
    unittest.main()

