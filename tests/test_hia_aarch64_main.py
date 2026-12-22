"""Independent instruction bytes and explicit main AArch64 object selection."""
from pathlib import Path
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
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
                with self.subTest(selector=selector), patch.dict(os.environ, {selector: "selected"}):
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

class NativePlatformQualificationControls(unittest.TestCase):
    @staticmethod
    def _shared_scalar_inputs(root, scalar):
        inputs = root / "fixtures"
        inputs.mkdir()
        for name, raw in scalar.fixture_files().items():
            (inputs / name).write_bytes(raw)
        names = ("hepta/hia_program.py", "hepta/clang_capture.py", "hepta/hia_program_native.py",
                 "docs/HIA_SELFHOST_CORE_SUPPORT.json", "hepta/hia_program_aarch64_direct.py",
                 "hepta/hia_machine_aarch64_direct.py", "hepta/hia_machine_aarch64_elf.py",
                 "hepta/hia_native_aarch64_byte_abi.py")
        manifest = root / "source-manifest.json"
        manifest.write_bytes(scalar.canonical({name: scalar.file_hash(ROOT / name) for name in names}))
        return inputs, manifest

    def test_common_scalar_arm64_selects_actual_linux_objects_before_independent_linker(self):
        """Source-only producer observation; no host or native execution qualification."""
        from tools import qualify_hia_macos_arm64_scalar as scalar
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inputs, manifest = self._shared_scalar_inputs(root, scalar)
            output = root / "evidence"
            forbidden = AssertionError("unselected producer or process")
            with patch("sys.platform", "linux"), patch("platform.machine", return_value="aarch64"), \
                 patch.object(scalar.shutil, "which", return_value=None), \
                 patch("subprocess.Popen", side_effect=forbidden), \
                 patch("hepta.hia_program_native.emit_program_machine", side_effect=forbidden), \
                 patch("hepta.hia_arm64_scalar.emit_macos_arm64_scalar_object", side_effect=forbidden):
                with self.assertRaisesRegex(ValueError, "ordinary pre-existing platform C compiler"):
                    scalar.main(["--mode", "linux-aarch64-reference", "--fixtures", str(inputs),
                                 "--source-root", str(ROOT), "--source-manifest", str(manifest),
                                 "--output", str(output)])
            report = json.loads((output / "summary.json").read_text())
            self.assertEqual(report["status"], "FAIL")
            self.assertEqual(report["commands"], [])
            self.assertNotIn("observation", report)
            self.assertFalse(report["self_hosted"])
            self.assertFalse(report["whole_release_qualified"])
            self.assertEqual(len(report["builds"]), 11)
            self.assertEqual(sum(len(row["cases"]) for row in scalar.fixtures()), 868)
            for fixture, built in zip(scalar.fixtures(), report["builds"]):
                with self.subTest(program=fixture["name"]):
                    self.assertEqual(built["target"], TARGET)
                    self.assertEqual(built["profile"], PROFILE)
                    self.assertEqual(built["exports"], [fixture["name"]])
                    self.assertTrue(built["claims"]["direct_machine_code"])
                    for claim in ("assembler_used", "llvm_codegen_used", "fallback_used"):
                        self.assertFalse(built["claims"][claim])
                    image = (output / (fixture["name"] + ".o")).read_bytes()
                    self.assertEqual(struct.unpack_from("<H", image, 18)[0], 183)
                    self.assertEqual(scalar.file_hash(output / (fixture["name"] + ".o")),
                                     built["artifact_sha256"])
            self.assertEqual({p.name: p.read_bytes() for p in inputs.iterdir()}, scalar.fixture_files())

    def test_common_scalar_arm64_requires_its_selected_producer_source_binding(self):
        from tools import qualify_hia_macos_arm64_scalar as scalar
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            inputs, manifest = self._shared_scalar_inputs(root, scalar)
            selected = json.loads(manifest.read_bytes())
            del selected["hepta/hia_program_aarch64_direct.py"]
            manifest.write_bytes(scalar.canonical(selected))
            output = root / "evidence"
            with patch("sys.platform", "linux"), patch("platform.machine", return_value="aarch64"), \
                 patch("hepta.hia_program_aarch64_direct.emit_program_aarch64_direct",
                       side_effect=AssertionError("unbound producer executed")):
                with self.assertRaisesRegex(ValueError, "manifest binds the explicit hosted Linux AArch64"):
                    scalar.main(["--mode", "linux-aarch64-reference", "--fixtures", str(inputs),
                                 "--source-root", str(ROOT), "--source-manifest", str(manifest),
                                 "--output", str(output)])
            self.assertEqual(list(output.glob("*.o")), [])
            self.assertEqual(json.loads((output / "summary.json").read_text())["status"], "FAIL")

    def test_common_scalar_arm64_wrong_host_refuses_before_output_or_tool_lookup(self):
        from tools import qualify_hia_macos_arm64_scalar as scalar
        from tools.hia_platform_evidence import require_host
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            output = root / "uncreated"
            for system, machine, system_name in (
                    ("linux", "x86_64", "Linux"), ("darwin", "arm64", "Darwin"),
                    ("win32", "ARM64", "Windows"), ("linux", "armv7l", "Linux")):
                with self.subTest(system=system, machine=machine), \
                     patch("sys.platform", system), patch("platform.machine", return_value=machine), \
                     patch("platform.system", return_value=system_name), \
                     patch.object(scalar.shutil, "which", side_effect=AssertionError("unadmitted tool lookup")):
                    with self.assertRaisesRegex(ValueError, "actual matching native host"):
                        scalar.main(["--mode", "linux-aarch64-reference", "--fixtures", str(root / "absent-fixtures"),
                                     "--source-manifest", str(root / "absent-manifest"), "--output", str(output)])
                    with self.assertRaisesRegex(ValueError, "actual native host differs"):
                        require_host("linux-aarch64-reference")
                    self.assertFalse(output.exists())

    def test_common_scalar_arm64_host_selection_does_not_replace_resource_domain(self):
        from tools.hia_platform_evidence import require_host
        for machine in ("aarch64", "arm64"):
            with self.subTest(machine=machine), patch("platform.system", return_value="Linux"), \
                 patch("platform.machine", return_value=machine):
                require_host("linux-aarch64-reference")
                require_host("linux-aarch64-native")
                with self.assertRaisesRegex(ValueError, "actual native host differs"):
                    require_host("linux-x86_64-reference")
                with self.assertRaisesRegex(ValueError, "actual native host differs"):
                    require_host("macos-arm64-scalar-object-hosted")

    def test_native_wrong_host_refuses_before_output_or_tool_lookup(self):
        from tools.qualify_hia_aarch64_main import Gate
        from tools.hia_platform_evidence import require_host
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory) / "uncreated"
            for system, machine in (("Linux", "x86_64"), ("Darwin", "arm64"), ("Windows", "ARM64")):
                with self.subTest(system=system, machine=machine), \
                     patch("platform.system", return_value=system), \
                     patch("platform.machine", return_value=machine), \
                     patch.object(Gate, "tool", side_effect=AssertionError("tool lookup before host admission")):
                    with self.assertRaisesRegex(ValueError, "actual Linux AArch64"):
                        Gate(output, "clang", "ld.lld", "qemu-aarch64", execution="native")
                    with self.assertRaisesRegex(ValueError, "actual native host differs"):
                        require_host("linux-aarch64-native")
                    self.assertFalse(output.exists())

    def test_native_command_never_resolves_or_uses_emulator(self):
        from tools.qualify_hia_aarch64_main import Gate
        looked_up = []
        def tool(name):
            looked_up.append(name)
            if "qemu" in name:
                raise AssertionError("native path selected an emulator")
            return sys.executable
        with tempfile.TemporaryDirectory() as directory, \
             patch("platform.system", return_value="Linux"), \
             patch("platform.machine", return_value="aarch64"), \
             patch.object(Gate, "tool", side_effect=tool):
            gate = Gate(Path(directory) / "evidence", "clang", "ld.lld", "forbidden-qemu", execution="native")
            self.assertEqual(looked_up, ["clang", "ld.lld"])
            image = Path(directory) / "actual.elf"
            self.assertEqual(gate.target_command(image), [str(image)])
            self.assertIsNone(gate.qemu)
            self.assertFalse(gate.report["native_runner_execution"])
            self.assertFalse(gate.report["physical_device_execution"])

    def test_default_emulated_contract_is_preserved(self):
        from tools.qualify_hia_aarch64_main import Gate
        with tempfile.TemporaryDirectory() as directory, patch.object(Gate, "tool", side_effect=lambda name: name):
            gate = Gate(Path(directory) / "evidence", "clang", "ld.lld", "qemu-aarch64")
            self.assertEqual(gate.report["schema"], "hepta.hia.aarch64-main-finite-emulated.v1")
            self.assertEqual(gate.target_command(Path("sample.elf")), ["qemu-aarch64", "sample.elf"])

    def test_original_capture_failure_retains_exact_bytes_and_exit(self):
        from hepta.clang_capture import CaptureFailure, CaptureRejected
        from tools.qualify_hia_aarch64_main import Gate
        error = CaptureRejected("E_TEST_TIMEOUT", "original command timeout")
        error.capture = CaptureFailure(("controlled",), -9, b"before\r\n\xff", b"failure\x00", 9, 8)
        with tempfile.TemporaryDirectory() as directory, patch.object(Gate, "tool", return_value=sys.executable):
            gate = Gate(Path(directory) / "evidence", "clang", "ld.lld", "qemu")
            with patch("tools.qualify_hia_aarch64_main.run_bounded", side_effect=error):
                with self.assertRaises(CaptureRejected) as caught:
                    gate.run("controlled-timeout", ["controlled"], timeout=30)
            self.assertIs(caught.exception, error)
            self.assertEqual((gate.output / "000-controlled-timeout.stdout").read_bytes(), error.capture.stdout)
            self.assertEqual((gate.output / "000-controlled-timeout.stderr").read_bytes(), error.capture.stderr)
            report = json.loads((gate.output / "REPORT.json").read_text())
            self.assertEqual(report["commands"][0]["returncode"], -9)
            self.assertEqual(report["commands"][0]["timeout_seconds"], 30)
            self.assertFalse(report["passed"])

    def test_real_failed_child_is_retained_without_pass_or_fallback(self):
        from tools.qualify_hia_aarch64_main import Gate
        with tempfile.TemporaryDirectory() as directory, patch.object(Gate, "tool", return_value=sys.executable):
            gate = Gate(Path(directory) / "evidence", "clang", "ld.lld", "qemu")
            with self.assertRaisesRegex(ValueError, "controlled-child failed"):
                gate.run("controlled-child", [sys.executable, "-B", "-c",
                    "import os;os.write(1,b'original\\r\\n');os.write(2,b'failed\\n');raise SystemExit(7)"], timeout=10)
            self.assertEqual((gate.output / "000-controlled-child.stdout").read_bytes(), b"original\r\n")
            self.assertEqual(gate.report["commands"][0]["returncode"], 7)
            self.assertEqual(len(gate.report["commands"]), 1)
            self.assertFalse(gate.report["passed"])

    def test_source_bytes_modes_and_symlinks_cannot_inherit_commit_identity(self):
        from hashlib import sha1, sha256
        from tools.hia_platform_evidence import checked_files
        raw = b"reviewed source\n"
        blob = sha1(b"blob " + str(len(raw)).encode() + b"\0" + raw).hexdigest()
        entry = ("100644 blob " + blob + "\tsource.py\0").encode()
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            path = root / "source.py"
            path.write_bytes(raw);path.chmod(0o644)
            self.assertEqual(checked_files(root, entry), {"source.py": sha256(raw).hexdigest()})
            path.write_bytes(raw + b"changed")
            with self.assertRaisesRegex(ValueError, "differs from committed"):
                checked_files(root, entry)
            path.write_bytes(raw);path.chmod(0o755)
            with self.assertRaisesRegex(ValueError, "bytes/mode"):
                checked_files(root, entry)
            target = root / "target.py";target.write_bytes(raw)
            path.unlink();path.symlink_to(target)
            with self.assertRaisesRegex(ValueError, "ordinary tracked source"):
                checked_files(root, entry)


if __name__ == "__main__":
    unittest.main()
