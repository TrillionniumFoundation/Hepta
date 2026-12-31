"""Actual module/package continuation through one cold pinned HIA compiler.

These tests require the original source-matched cold report. The module graph
and Core JSON compiler are built from that same M3. Object consumers are
independent C executables; their execution does not enlarge the build receipt.
"""
from hashlib import sha256
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import unittest
from unittest.mock import patch

from hepta import hia_core_api as api
from hepta import hia_module_package as package
from hepta import hia_program_selfhost as selfhost
from hepta.hia_core_module_graph_native import NativeCoreModuleGraph, SCHEMA, SOURCE
from hepta.hia_module_interface import ModuleInterfaceRejected, TARGET
from hepta.hia_program_runtime import execute_program
from tests.test_hia_core_module_graph_native import project
from tests.test_hia_module_interface import returned_loan_workspace
import tests.test_hia_module_package as package_fixture
import tests.test_hia_program_selfhost as selfhost_fixture

ROOT = Path(__file__).resolve().parents[1]
_NATIVE = (platform.system() == "Linux" and platform.machine() == "x86_64"
           and shutil.which("cc") and shutil.which("ld"))
_C_TYPES = {"bool": "_Bool", "u8": "uint8_t", "u16": "uint16_t",
            "u32": "uint32_t", "u64": "uint64_t", "usize": "uint64_t",
            "i8": "int8_t", "i16": "int16_t", "i32": "int32_t",
            "i64": "int64_t", "isize": "int64_t"}


@unittest.skipUnless(_NATIVE, "actual module selfhost consumers require Linux x86-64 and C tools")
class ModuleSelfhostNativeTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        if (not os.environ.get("HEPTA_HIA_SOURCE_BUILD_COLD_REPORT")
                or os.environ.get("HEPTA_HIA_SELFHOST_BUILD_DEVELOPMENT_COMPILER")):
            raise ValueError("one actual source-matched cold report is required; no development compiler")
        # Reuse the complete original cold fixture, including its independent
        # manifest/source pins and registered class cleanup.
        selfhost_fixture.SelfhostBuildNativeTests.setUpClass.__func__(cls)
        if cls.manifest_value["cold_report_sha256"] is None:
            raise AssertionError("the selected Core JSON compiler lacks its actual cold report")
        from tools.qualify_hia_selfhost import compile_stage
        cls.graph_image, cls.graph_compiler_receipt = compile_stage(
            cls.folder, "module-selfhost-graph", cls.compiler, SOURCE.read_bytes(),
            image_format="flat-x86-64")
        graph_bytes = cls.graph_image.read_bytes()
        cls.graph = NativeCoreModuleGraph(graph_bytes, sha256(graph_bytes).hexdigest())
        cls.graph_manifest = cls.folder / "graph-manifest.json"
        graph_manifest_value = {
            "schema": SCHEMA, "source_sha256": sha256(SOURCE.read_bytes()).hexdigest(),
            "image_path": cls.graph_image.name, "image_sha256": cls.graph.image_sha256,
            "compiler_sha256": sha256(cls.compiler.read_bytes()).hexdigest(),
        }
        cls.graph_manifest.write_text(json.dumps(graph_manifest_value, sort_keys=True) + "\n")
        cls.graph_manifest_sha256 = sha256(cls.graph_manifest.read_bytes()).hexdigest()
        cls.typed, _ = api.adapt_workspace_interfaces(project(), native=cls.graph, target=TARGET)

    def setUp(self):
        selfhost_fixture.SelfhostBuildNativeTests.setUp(self)

    def typed_workspace(self, value):
        return api.adapt_workspace_interfaces(value, native=self.graph, target=TARGET)[0]

    def build_workspace(self, value, output, **options):
        return api.build_module_workspace(
            value, output, native=self.graph, target=TARGET, backend="selfhost",
            manifest=self.manifest, manifest_sha256=self.pin, **options)

    def write_package(self, directory, value):
        return package_fixture.NativeModulePackageTests.write_package(self, directory, value)

    def create_package(self, directory):
        return package_fixture.NativeModulePackageTests.package(self, directory)

    def assert_compiler_relation(self, report, checked, output):
        self.assertEqual(report["status"], "VERIFIED_CORE_SELFHOST_BUILD")
        self.assertEqual(report["binding"]["linked_core_sha256"], checked.sha256)
        self.assertEqual(report["binding"]["native_graph_image_sha256"], self.graph.image_sha256)
        self.assertEqual(report["binding"]["compiler_manifest_sha256"], self.pin)
        self.assertEqual(report["binding"]["compiler_executable_sha256"],
                         self.manifest_value["executable_sha256"])
        self.assertEqual(report["native"]["compiler_cold_report_sha256"],
                         self.manifest_value["cold_report_sha256"])
        digest = sha256(output.read_bytes()).hexdigest()
        self.assertEqual(report["binding"]["artifact_sha256"], digest)
        self.assertEqual(report["binding"]["object_sha256"], digest)
        self.assertEqual(report["native"]["capture"]["returncode"], 0)
        self.assertTrue(report["native"]["capture"]["stdout_complete"])
        self.assertTrue(report["native"]["capture"]["stderr_complete"])
        self.assertTrue(report["native"]["capture"]["leader_reaped"])
        for claim in ("python_emitter_used", "llvm_codegen_used", "external_linker_used",
                      "module_adapter_inlining_used", "fallback_used", "source_map_emitted",
                      "machine_map_emitted", "backend_refinement_proved", "generated_program_executed"):
            self.assertFalse(report["claims"][claim])

    def call_object(self, checked, output, name, arguments, label):
        value = checked.as_dict()
        function = next(row for row in value["functions"] if row["name"] == name)
        self.assertEqual(len(function["returns"]), 1)
        result_type = _C_TYPES[function["returns"][0]]
        parameter_types = [_C_TYPES[row["type"]] for row in function["params"]]
        self.assertTrue(name.isascii() and name.isidentifier())
        checks = []
        for values in arguments:
            self.assertEqual(len(values), len(parameter_types))
            observation = execute_program(checked, name, values)
            self.assertEqual(observation["status"], "returned")
            self.assertEqual(observation["resources"]["live_owners"], 0)
            expected = observation["result"]
            self.assertIsInstance(expected, (int, bool))
            self.assertTrue(0 <= int(expected) < (1 << 64))
            actual = []
            for typ, number in zip(parameter_types, values, strict=True):
                self.assertTrue(0 <= int(number) < (1 << 64))
                actual.append("(" + typ + ")UINT64_C(" + str(int(number)) + ")")
            checks.append("if (" + name + "(" + ",".join(actual) + ") != (" +
                          result_type + ")UINT64_C(" + str(int(expected)) + ")) return " +
                          str(len(checks) + 1) + ";")
        source = self.root / (label + ".c")
        source.write_text("#include <stdint.h>\nextern " + result_type + " " + name +
                          "(" + (",".join(parameter_types) or "void") + ");\n" +
                          "int main(void) {\n" + "\n".join(checks) +
                          "\nreturn 0;\n}\n")
        executable = self.root / (label + ".exe")
        before = output.read_bytes()
        subprocess.run(["cc", "-std=c11", "-Werror", str(source), str(output),
                        "-Wl,-z,defs,-z,noexecstack", "-o", str(executable)],
                       check=True, capture_output=True, timeout=20)
        observed = subprocess.run([str(executable)], capture_output=True, timeout=5)
        self.assertEqual((observed.returncode, observed.stdout, observed.stderr), (0, b"", b""))
        self.assertEqual(output.read_bytes(), before)

    def test_complete_cross_module_core_builds_and_runs_without_host_codegen(self):
        workspace = self.typed_workspace(project(increment=7))
        checked, _ = api.link_module_workspace(workspace, native=self.graph, target=TARGET)
        output = self.root / "cross-module.o"
        with (patch.object(self.graph, "run", wraps=self.graph.run) as graph,
              patch("hepta.hia_program_native.emit_program_machine",
                    side_effect=AssertionError("Python emitter")),
              patch("hepta.hia_machine_elf.write_elf_object",
                    side_effect=AssertionError("Python ELF")),
              patch("hepta.hia_program_llvm.build_program_native",
                    side_effect=AssertionError("LLVM route")),
              patch("subprocess.run", side_effect=AssertionError("external compilation tool"))):
            report = self.build_workspace(workspace, output)
            self.assertEqual(graph.call_count, 1)
        self.assert_compiler_relation(report, checked, output)
        self.call_object(checked, output, "work",
                         [[0], [1], [41], [0xFFFFFFFE], [0xFFFFFFFF]], "cross-module")
        from hepta.hia_agent_assembly import render_assembly
        from tools.qualify_hia_selfhost import compile_stage
        direct, _ = compile_stage(self.root, "same-linked-assembly", self.compiler,
                                  render_assembly(checked.as_dict()).encode("utf-8"), output_extension=".o")
        self.assertEqual(output.read_bytes(), direct.read_bytes())

    def test_internal_returned_loans_keep_formal_origins_and_release_all_owners(self):
        from tests.test_hia_program import ret
        for version in (8, 9):
            for right in (False, True):
                with self.subTest(version=version, right=right):
                    workspace = self.typed_workspace(returned_loan_workspace(version))
                    if right:
                        provider = workspace["modules"][1]["core"]["functions"][0]
                        provider["return_loans"] = ["right"]
                        provider["blocks"][0]["term"] = ret("right")
                        workspace["modules"][0]["interface"]["imports"][0]["return_loans"] = [1]
                        workspace["modules"][1]["interface"]["exports"][0]["return_loans"] = [1]
                    checked, _ = api.link_module_workspace(workspace, native=self.graph, target=TARGET)
                    observation = execute_program(checked, "entrypoint", [])
                    self.assertEqual(observation["result"], 29 if right else 17)
                    self.assertEqual(observation["resources"]["live_owners"], 0)
                    label = "loan-v" + str(version) + ("-right" if right else "-left")
                    output = self.root / (label + ".o")
                    with (patch.object(self.graph, "run", wraps=self.graph.run) as graph,
                          patch("hepta.hia_program_native.emit_program_machine",
                                side_effect=AssertionError("Python emitter")),
                          patch("hepta.hia_machine_elf.write_elf_object",
                                side_effect=AssertionError("Python ELF"))):
                        report = self.build_workspace(workspace, output)
                        self.assertEqual(graph.call_count, 1)
                    self.assert_compiler_relation(report, checked, output)
                    self.call_object(checked, output, "entrypoint", [[]], label)

    def test_locked_package_api_and_cli_use_the_same_complete_source_and_compiler(self):
        directory = self.root / "package"
        directory.mkdir()
        self.create_package(directory)
        lock, _ = package.create_module_package_lock(
            directory, "hia.package.json", native=self.graph, target=TARGET)
        (directory / "hia.lock.json").write_text(json.dumps(lock, sort_keys=True) + "\n")
        checked, _ = package.link_locked_module_package(
            directory, lock, native=self.graph, target=TARGET)
        output = self.root / "package-api.o"
        with (patch.object(self.graph, "run", wraps=self.graph.run) as graph,
              patch("hepta.hia_program_native.emit_program_machine",
                    side_effect=AssertionError("Python emitter")),
              patch("hepta.hia_machine_elf.write_elf_object",
                    side_effect=AssertionError("Python ELF"))):
            report = api.build_locked_module_package(
                directory, lock, output, native=self.graph, target=TARGET,
                backend="selfhost", manifest=self.manifest, manifest_sha256=self.pin)
            self.assertEqual(graph.call_count, 1)
        self.assertEqual(report["status"], "VERIFIED_PACKAGE_SELFHOST_BUILD")
        self.assertEqual(report["binding"]["lock_sha256"], report["package"]["lock_sha256"])
        self.assertEqual(report["binding"]["package_input_sha256"],
                         report["package"]["package"]["sha256"])
        self.assert_compiler_relation(report["build"], checked, output)
        cli_output = self.root / "package-cli.o"
        command = [
            sys.executable, "-B", "-m", "hepta.hia_module_package", "build",
            "--directory", str(directory), "--target", TARGET,
            "--graph-manifest", str(self.graph_manifest),
            "--graph-manifest-sha256", self.graph_manifest_sha256,
            "--backend", "selfhost", "--selfhost-manifest", str(self.manifest),
            "--selfhost-manifest-sha256", self.pin,
            "--output", str(cli_output), "--timeout-seconds", "60",
        ]
        result = subprocess.run(command, cwd=ROOT, capture_output=True, timeout=65)
        self.assertEqual(result.returncode, 0, result.stderr.decode("utf-8", "replace"))
        cli = json.loads(result.stdout)
        self.assertEqual(cli["status"], "VERIFIED_PACKAGE_SELFHOST_BUILD")
        self.assertEqual(cli["binding"], report["binding"])
        self.assertEqual(cli_output.read_bytes(), output.read_bytes())
        self.assert_compiler_relation(cli["build"], checked, cli_output)
        self.call_object(checked, cli_output, "work", [[0], [41], [0xFFFFFFFF]], "package-cli")

    def test_valid_but_mismatched_return_origin_refuses_before_compiler_execution(self):
        from tests.test_hia_program import ret
        workspace = self.typed_workspace(returned_loan_workspace(9))
        provider = workspace["modules"][1]["core"]["functions"][0]
        provider["return_loans"] = ["right"]
        provider["blocks"][0]["term"] = ret("right")
        workspace["modules"][1]["interface"]["exports"][0]["return_loans"] = [1]
        output = self.root / "wrong-origin.o"
        with patch.object(selfhost, "_run", side_effect=AssertionError("unexpected compiler")) as child:
            with self.assertRaisesRegex(ModuleInterfaceRejected, "imports.*return_loans"):
                self.build_workspace(workspace, output)
            child.assert_not_called()
        self.assertFalse(output.exists())

    def test_external_borrow_export_keeps_the_original_scalar_abi_refusal(self):
        from hepta.hia_program import HIAProgramRejected

        value = returned_loan_workspace(8)
        value["entry"] = "lib"
        output = self.root / "external-loan.o"
        with patch.object(selfhost, "_run", side_effect=AssertionError("unexpected compiler")) as child:
            # The original checked-Core export guard rejects this resource ABI
            # during graph adaptation, before a compiler can be selected.
            with self.assertRaises(HIAProgramRejected) as caught:
                self.typed_workspace(value)
            self.assertEqual(caught.exception.code, "E_HIA_TYPE")
            self.assertEqual(
                str(caught.exception),
                "E_HIA_TYPE: public exports cannot carry resource descriptors")
            child.assert_not_called()
        self.assertFalse(output.exists())

    def test_wrong_compiler_pin_never_falls_back_or_publishes_an_object(self):
        workspace = self.typed_workspace(project())
        output = self.root / "wrong-compiler.o"
        with (patch.object(self.graph, "run", wraps=self.graph.run) as graph,
              patch.object(selfhost, "_run", side_effect=AssertionError("unexpected compiler")) as child,
              patch("hepta.hia_program_native.emit_program_machine",
                    side_effect=AssertionError("fallback emitter"))):
            with self.assertRaises(selfhost.SelfhostBuildRejected):
                api.build_module_workspace(
                    workspace, output, native=self.graph, target=TARGET,
                    backend="selfhost", manifest=self.manifest, manifest_sha256="0" * 64)
            self.assertEqual(graph.call_count, 1)
            child.assert_not_called()
        self.assertFalse(output.exists())


if __name__ == "__main__":
    unittest.main()
