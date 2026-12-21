"""Independent instruction bytes and explicit main AArch64 object selection."""
from pathlib import Path
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from tests.hia_owned_manifest_environment import owned_manifest_environment
from hepta.hia_core_api import build_core
from hepta.hia_machine_aarch64_direct import A64Code
from hepta.hia_program import verify_program
from hepta.hia_program_aarch64_direct import (
    emit_program_aarch64_direct, HIAProgramAArch64DirectRejected, TARGET, PROFILE)
from hepta.object_symbols import inspect_object_symbols
ROOT = Path(__file__).resolve().parents[1]
SCALAR = ROOT/"examples/hia_safe_core/scalar_add.core.hepta"
FROZEN = ROOT/"tests/fixtures/hia_aarch64_main_encoding.json"

class AArch64MainProfileTests(unittest.TestCase):
    def test_matches_independent_assembler_instructions_and_relocations(self):
        fixture = json.loads(FROZEN.read_text())
        self.assertEqual(len(fixture["cases"]), 34)
        for row in fixture["cases"]:
            with self.subTest(name=row["name"]):
                code = A64Code()
                for operation in row["ops"]:
                    getattr(code, operation[0])(*operation[1:])
                code.ret()
                text, relocations = code.finalize()
                self.assertEqual(text.hex(), row["text_hex"])
                self.assertEqual(relocations, row["relocations"])

    def test_primitive_schemas_one_through_eight_are_deterministic(self):
        source = json.loads(SCALAR.read_text())
        for version in range(1, 9):
            with self.subTest(version=version):
                source["schema"] = "hepta.hia.program.v" + str(version)
                checked = verify_program(source)
                first = emit_program_aarch64_direct(checked)
                self.assertEqual(first, emit_program_aarch64_direct(checked))
                self.assertEqual(first.profile, PROFILE)
                self.assertEqual(struct.unpack_from("<H", first.object_bytes, 18)[0], 183)
                self.assertEqual(inspect_object_symbols(first.object_bytes, "ELF64", 183)["defined"],
                                 frozenset(first.exports))

    def test_public_api_and_default_x64_selection(self):
        with tempfile.TemporaryDirectory() as directory:
            a64, x64 = Path(directory)/"a64.o", Path(directory)/"x64.o"
            result = build_core(SCALAR.read_bytes(), a64, backend="aarch64-direct")
            default = build_core(SCALAR.read_bytes(), x64)
            self.assertEqual(result["target"], TARGET)
            self.assertEqual(default["target"], "x86_64-unknown-linux-gnu")
            self.assertEqual(struct.unpack_from("<H", a64.read_bytes(), 18)[0], 183)
            self.assertEqual(struct.unpack_from("<H", x64.read_bytes(), 18)[0], 62)
            self.assertTrue(result["claims"]["direct_machine_code"])
            for key in ("self_hosted", "native_execution_qualified",
                        "backend_refinement_proved", "whole_language_soundness_proved"):
                self.assertFalse(result["claims"][key])

    def test_publication_preserves_an_existing_artifact(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)/"existing.o"
            expected = b"existing caller artifact\n"
            output.write_bytes(expected)
            with self.assertRaises(HIAProgramAArch64DirectRejected):
                build_core(SCALAR.read_bytes(), output, backend="aarch64-direct")
            self.assertEqual(output.read_bytes(), expected)

    def test_native_helper_selections_are_rejected_before_core_admission(self):
        import os
        from unittest.mock import patch
        selectors = ("HEPTA_HIA_CORE_ADMISSION_MANIFEST",
                     "HEPTA_HIA_PROGRAM_SHAPE_MANIFEST",
                     "HEPTA_HIA_UNREVIEWED_MANIFEST")
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "unused.o"
            for selector in selectors:
                with self.subTest(selector=selector), owned_manifest_environment(os.environ, {selector: "selected"}):
                    with patch("hepta.hia_program.verify_program",
                               side_effect=AssertionError("unselected Core owner invoked")) as admission:
                        with self.assertRaisesRegex(HIAProgramAArch64DirectRejected,
                                                    "does not accept native helper selections"):
                            build_core(SCALAR.read_bytes(), output, backend="aarch64-direct")
                        admission.assert_not_called()
                self.assertFalse(output.exists())
            self.assertEqual(list(Path(directory).iterdir()), [])

    def test_explicit_target_kind_and_linker_contract(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)/"unused.o"
            for options in ({"target":"x86_64-unknown-linux-gnu"},
                            {"kind":"shared"}, {"linker":"ld"}):
                with self.subTest(options=options), self.assertRaises(ValueError):
                    build_core(SCALAR.read_bytes(), output, backend="aarch64-direct", **options)
            self.assertFalse(output.exists())

    def test_explicit_borrowed_read_and_mutable_profiles(self):
        with tempfile.TemporaryDirectory() as directory:
            for example, name in (("read_byte","read_byte"), ("guarded_update","update_byte")):
                source = (ROOT/"examples/hia_safe_core"/(example+".core.hepta")).read_bytes()
                receipt = build_core(source, Path(directory)/(name+".o"), backend="aarch64-direct",
                                     foreign_buffer_exports=((name, 64),))
                self.assertEqual(receipt["foreign_buffer_exports"], [[name,64]])
                self.assertIn(name, receipt["exports"])
                self.assertTrue(receipt["claims"]["foreign_buffer_entrypoints_exposed"])

    def test_fresh_public_build_cannot_use_llvm_x64_or_external_processes(self):
        child = r"""
import builtins,pathlib,subprocess,sys
original = builtins.__import__
def limited(name, *args, **kwargs):
    if any(part in name for part in ("llvm", "hia_program_native", "hia_machine_x64")):
        raise AssertionError("unselected producer import: " + name)
    return original(name, *args, **kwargs)
builtins.__import__ = limited
def no_process(*args, **kwargs):
    raise AssertionError("object producer launched an external process")
subprocess.Popen = no_process
from hepta.hia_core_api import build_core
receipt = build_core(pathlib.Path(sys.argv[1]).read_bytes(), sys.argv[2], backend="aarch64-direct")
assert not any("llvm" in name for name in sys.modules)
assert receipt["claims"]["direct_machine_code"]
assert not receipt["claims"]["assembler_used"]
print(receipt["artifact_sha256"])
"""
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)/"fresh.o"
            result = subprocess.run([sys.executable,"-B","-c",child,str(SCALAR),str(output)],
                                    cwd=ROOT,capture_output=True,text=True,timeout=30)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertTrue(output.is_file())

    def test_cli_selection_and_native_target_rejection(self):
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory)/"cli.o"
            base = [sys.executable,"-B","-m","hepta","build",str(SCALAR)]
            emitted = subprocess.run(base+["--backend","aarch64-direct","--target",TARGET,
                                           "--output",str(output)],
                                     cwd=ROOT,capture_output=True,text=True,timeout=30)
            self.assertEqual(emitted.returncode, 0, emitted.stderr)
            self.assertEqual(json.loads(emitted.stdout)["target"], TARGET)
            wrong = Path(directory)/"wrong.o"
            refused = subprocess.run(base+["--backend","native","--target",TARGET,
                                           "--output",str(wrong)],
                                     cwd=ROOT,capture_output=True,text=True,timeout=30)
            self.assertNotEqual(refused.returncode, 0)
            self.assertFalse(wrong.exists())
    def test_common_core_api_and_cli_preserve_each_narrow_platform_profile(self):
        from tools.qualify_hia_macos_arm64_scalar import fixtures
        source = fixtures()[0]["document"]
        cases = (("macos-arm64-scalar-object-hosted", "arm64-apple-macos13", bytes.fromhex("cffaedfe")),
                 ("android-arm64-scalar-object-hosted", "aarch64-linux-android", bytes.fromhex("7f454c46")))
        from hepta.hia_routes import route_inventory
        routes = {row["backend"]: row for row in route_inventory()["backends"]}
        self.assertIn("aarch64-direct", routes)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            input_path = root / "scalar.core.hepta"
            input_path.write_text(json.dumps(source))
            for backend, target, magic in cases:
                with self.subTest(backend=backend):
                    output = root / (backend + ".o")
                    receipt = build_core(source, output, backend=backend, target=target)
                    self.assertEqual(receipt["target"], target)
                    self.assertEqual(output.read_bytes()[:4], magic)
                    self.assertFalse(receipt["self_hosted"])
                    self.assertFalse(receipt["backend_refinement_proved"])
                    self.assertTrue(routes[backend]["mcp_producer_available"])
                    cli_output = root / (backend + "-cli.o")
                    cli = subprocess.run([sys.executable,"-B","-m","hepta","build",str(input_path),
                        "--backend",backend,"--target",target,"--output",str(cli_output)],
                        cwd=ROOT,capture_output=True,text=True,timeout=30)
                    self.assertEqual(cli.returncode, 0, cli.stderr)
                    self.assertEqual(output.read_bytes(), cli_output.read_bytes())
                    with self.assertRaises(ValueError):
                        build_core(source, root/(backend+"-shared"), backend=backend,
                                   kind="shared", target=target)

if __name__ == "__main__":
    unittest.main()
