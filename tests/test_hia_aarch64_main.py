"""Independent instruction bytes and explicit main AArch64 object selection."""
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
from pathlib import Path
import json
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
from hepta.hia_core_api import build_core, build_profiles
from hepta.hia_machine_plan_aarch64 import (
    ALIGNMENTS, SCHEMA, TARGET as PLAN_TARGET, AArch64MachinePlanRejected, canonical)
from hepta.hia_machine_aarch64_direct import A64Code
from hepta.hia_program import verify_program
from hepta.hia_program_aarch64_direct import (
    _Emitter, compile_program_aarch64_direct, emit_program_aarch64_direct,
    HIAProgramAArch64DirectRejected, TARGET, PROFILE)
from hepta.object_symbols import inspect_object_symbols
ROOT = Path(__file__).resolve().parents[1]
SCALAR = ROOT/"examples/hia_safe_core/scalar_add.core.hepta"
FROZEN = ROOT/"tests/fixtures/hia_aarch64_main_encoding.json"
BASELINE = ROOT/"tests/fixtures/hia_aarch64_plan_baseline.json"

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


def plan_for(checked, *, reverse=True, alignment=64):
    functions = checked.as_dict()["functions"]
    return {"schema": SCHEMA, "target": PLAN_TARGET, "core_sha256": checked.sha256,
            "function_order": [fn["name"] for fn in (reversed(functions) if reverse else functions)],
            "block_order": {fn["name"]: [b["id"] for b in
                            (reversed(fn["blocks"]) if reverse else fn["blocks"])] for fn in functions},
            "function_alignment": alignment}


def object_tables(image):
    """Independent ordinary ELF table reader for these actual emitted objects."""
    offset = struct.unpack_from("<Q", image, 40)[0]
    width, count, names = struct.unpack_from("<HHH", image, 58)
    assert width == 64
    sections = [struct.unpack_from("<IIQQQQIIQQ", image, offset + i * width) for i in range(count)]
    def data(row):
        return image[row[4]:row[4] + row[5]]
    def string(table, index):
        return table[index:table.index(b"\0", index)].decode()
    names_table = data(sections[names])
    by_name = {string(names_table, row[0]): row for row in sections}
    symbols = []
    row = by_name[".symtab"]
    strings = data(sections[row[6]])
    for i in range(0, row[5], row[9]):
        name, info, _, index, value, size = struct.unpack_from("<IBBHQQ", image, row[4] + i)
        symbols.append({"name": string(strings, name), "info": info, "index": index,
                        "offset": value, "bytes": size})
    relocations = []
    row = by_name[".rela.text"]
    for i in range(0, row[5], row[9]):
        site, info, addend = struct.unpack_from("<QQq", image, row[4] + i)
        relocations.append((site, symbols[info >> 32]["name"], info & 0xffffffff, addend))
    return data(by_name[".text"]), symbols, relocations


class AArch64MachinePlanTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.baseline = json.loads(BASELINE.read_bytes())
        cls.rows = cls.baseline["rows"]
        cls.document = cls.rows[-1]["document"]

    def setUp(self):
        self.checked = verify_program(self.document)

    def test_default_none_preserves_every_original_9078_object_and_text_byte(self):
        self.assertEqual(self.baseline["source_commit"], "9078a0db3e129403629dd068b556f2c3d6b77dc2")
        self.assertEqual(self.baseline["producer_blob"], "672ec975523655b231dc92efc588d10cfe2479fb")
        self.assertEqual(len(self.rows), 12)
        self.assertFalse(self.baseline["native_execution"])
        for row in self.rows:
            with self.subTest(name=row["name"]):
                checked = verify_program(row["document"])
                image = emit_program_aarch64_direct(checked)
                self.assertEqual(image, emit_program_aarch64_direct(checked, machine_plan=None))
                self.assertEqual(image.object_bytes, bytes.fromhex(row["object_hex"]))
                self.assertEqual(image.text_bytes, bytes.fromhex(row["text_hex"]))
                self.assertEqual(image.core_sha256, row["canonical_core_sha256"])
                self.assertEqual(list(image.exports), row["exports"])
                self.assertEqual(dict(image.function_frames), dict(row["function_frames"]))
                self.assertIsNone(image.machine_plan_sha256)
                self.assertIsNone(image.machine_plan_bytes)
                self.assertIsNone(image.machine_layout_bytes)

    def test_layout_binds_actual_object_functions_blocks_padding_and_frames(self):
        for reverse in (False, True):
            for alignment in sorted(ALIGNMENTS):
                with self.subTest(reverse=reverse, alignment=alignment):
                    plan = plan_for(self.checked, reverse=reverse, alignment=alignment)
                    image = emit_program_aarch64_direct(self.checked, machine_plan=plan)
                    self.assertEqual(image, emit_program_aarch64_direct(self.checked, machine_plan=deepcopy(plan)))
                    self.assertEqual(image.machine_plan_bytes, canonical(plan))
                    self.assertEqual(image.machine_plan_sha256, sha256(canonical(plan)).hexdigest())
                    layout = json.loads(image.machine_layout_bytes)
                    text, symbols, _ = object_tables(image.object_bytes)
                    self.assertEqual(text, image.text_bytes)
                    self.assertEqual(layout["text_sha256"], sha256(text).hexdigest())
                    self.assertEqual(layout["object_sha256"], sha256(image.object_bytes).hexdigest())
                    self.assertEqual(layout["core_sha256"], self.checked.sha256)
                    self.assertEqual(layout["machine_plan_sha256"], image.machine_plan_sha256)
                    self.assertEqual(layout["coordinate"], "text-section-relative-byte-offset")
                    self.assertFalse(layout["source_byte_positions"])
                    self.assertFalse(layout["operation_positions"])
                    self.assertFalse(layout["linked_or_loaded_addresses"])
                    emitted = {row["name"]: row for row in symbols if row["index"] and row["info"] & 15 == 2}
                    self.assertEqual({r["symbol"] for r in layout["functions"]}, set(emitted))
                    for row in layout["functions"]:
                        self.assertEqual((row["offset"], row["bytes"]),
                                         (emitted[row["symbol"]]["offset"], emitted[row["symbol"]]["bytes"]))
                        self.assertEqual(row["offset"] % alignment, 0)
                    parts = sorted([(r["offset"], r["bytes"]) for r in layout["functions"]]
                                   + [(r["offset"], r["bytes"]) for r in layout["padding"]])
                    end = 0
                    for start, size in parts:
                        self.assertEqual(start, end)
                        end += size
                    self.assertEqual(end, len(text))
                    for row in layout["padding"]:
                        self.assertEqual(text[row["offset"]:row["offset"] + row["bytes"]],
                                         b"\x1f\x20\x03\xd5" * (row["bytes"] // 4))
                    self.assertEqual([(row["function"], row["block"]) for row in layout["blocks"]],
                                     [(name, block) for name in plan["function_order"] for block in plan["block_order"][name]])
                    self.assertEqual(dict(image.function_frames), dict(self.rows[-1]["function_frames"]))

    def test_padded_forward_backedges_and_internal_call26_retain_exact_targets(self):
        directions = set()
        for reverse in (False, True):
            image = emit_program_aarch64_direct(self.checked, machine_plan=plan_for(self.checked, reverse=reverse))
            layout = json.loads(image.machine_layout_bytes)
            text, symbols, relocations = object_tables(image.object_bytes)
            by_symbol = {row["name"]: row for row in symbols if row["index"]}
            blocks = {(row["function"], row["block"]): row for row in layout["blocks"]}
            for fn in self.document["functions"]:
                for block in fn["blocks"]:
                    span = blocks[fn["name"], block["id"]]
                    transfers = set()
                    for site in range(span["offset"], span["offset"] + span["bytes"], 4):
                        word = struct.unpack_from("<I", text, site)[0]
                        if word & 0xfc000000 == 0x14000000:
                            value = word & 0x3ffffff
                            signed = value - (1 << 26) if value & (1 << 25) else value
                            target = site + signed * 4
                            self.assertTrue(0 <= target < len(text))
                            transfers.add(target)
                    term = block["term"]
                    targets = ([term["target"]] if term["op"] == "jump" else
                               [term["then"]["target"], term["else"]["target"]] if term["op"] == "branch" else [])
                    for target in targets:
                        self.assertIn(blocks[fn["name"], target]["offset"], transfers)
            for site, name, kind, addend in relocations:
                self.assertEqual((kind, addend, struct.unpack_from("<I", text, site)[0]), (283, 0, 0x94000000))
                if name in by_symbol:
                    distance = by_symbol[name]["offset"] - site
                    self.assertEqual(distance % 4, 0)
                    self.assertTrue(-(1 << 27) <= distance < (1 << 27))
                    directions.add(distance > 0)
        self.assertEqual(directions, {False, True})

    def test_plan_is_detached_before_emission_and_image_retains_only_immutable_bytes(self):
        plan = plan_for(self.checked)
        expected = deepcopy(plan)
        original = _Emitter.render
        def render(emitter):
            plan["function_order"].clear()
            plan["block_order"]["sum"].clear()
            return original(emitter)
        with patch.object(_Emitter, "render", render):
            image = emit_program_aarch64_direct(self.checked, machine_plan=plan)
        self.assertEqual(image.machine_plan_bytes, canonical(expected))
        self.assertIs(type(image.machine_plan_bytes), bytes)
        self.assertIs(type(image.machine_layout_bytes), bytes)
        self.assertEqual(image, emit_program_aarch64_direct(self.checked, machine_plan=expected))

    def test_wrong_target_core_schema_and_unknown_fields_are_refused_before_publication(self):
        mutations = [
            lambda p: p.update(target="arm64-apple-macos13"),
            lambda p: p.update(target="x86_64-unknown-linux-gnu"),
            lambda p: p.update(core_sha256="0" * 64),
            lambda p: p.update(schema="hepta.hia.agent.machine-plan.v4"),
            lambda p: p.update(scratch_registers={"x9": "x10"}),
            lambda p: p.update(bytes="d503201f"),
            lambda p: p.pop("target"),
        ]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory).resolve() / "refused.o"
            for change in mutations:
                plan = plan_for(self.checked); change(plan)
                with self.subTest(plan=plan), self.assertRaises(AArch64MachinePlanRejected):
                    build_core(self.document, output, backend="aarch64-direct", machine_plan=plan)
                self.assertFalse(output.exists())

    def test_complete_permutations_cannot_duplicate_omit_or_add_functions_or_blocks(self):
        mutations = [
            lambda p: p.update(function_order=["sum", "sum"]),
            lambda p: p.update(function_order=["sum"]),
            lambda p: p["function_order"].append("unknown"),
            lambda p: p["block_order"].pop("invoke"),
            lambda p: p["block_order"].update(unknown=[]),
            lambda p: p["block_order"].update(sum=["entry", "loop", "step", "step"]),
            lambda p: p["block_order"]["sum"].pop(),
            lambda p: p["block_order"]["sum"].append("unknown"),
            lambda p: p["block_order"].update(invoke="entry"),
        ]
        for change in mutations:
            plan = plan_for(self.checked); change(plan)
            with self.subTest(plan=plan), self.assertRaises(AArch64MachinePlanRejected):
                emit_program_aarch64_direct(self.checked, machine_plan=plan)

    def test_alignment_requires_exact_supported_integer(self):
        for value in (False, True, 0, 1, 8, 128, -4, 16.0, "16", None):
            plan = plan_for(self.checked); plan["function_alignment"] = value
            with self.subTest(value=value), self.assertRaises(AArch64MachinePlanRejected):
                emit_program_aarch64_direct(self.checked, machine_plan=plan)

    def test_nonplain_nested_values_and_cycles_refuse_without_copy_hooks(self):
        class HookList(list):
            def __iter__(self):
                raise AssertionError("caller iteration hook executed")
            def __deepcopy__(self, memo):
                raise AssertionError("caller copy hook executed")
        plan = plan_for(self.checked); plan["function_order"] = HookList(plan["function_order"])
        with self.assertRaises(AArch64MachinePlanRejected):
            emit_program_aarch64_direct(self.checked, machine_plan=plan)
        plan = plan_for(self.checked); plan["block_order"]["sum"] = plan
        with self.assertRaises(AArch64MachinePlanRejected):
            emit_program_aarch64_direct(self.checked, machine_plan=plan)

    def test_publication_reverifies_whole_image_plan_and_layout_without_replacing_outputs(self):
        image = emit_program_aarch64_direct(self.checked, machine_plan=plan_for(self.checked))
        altered = [replace(image, machine_plan_sha256="0" * 64),
                   replace(image, machine_layout_bytes=b"{}"),
                   replace(image, object_bytes=image.object_bytes[:-1] + b"x"),
                   replace(image, machine_plan_bytes=bytearray(image.machine_plan_bytes)),
                   replace(image, machine_plan_bytes=image.machine_plan_bytes + b" ",
                           machine_plan_sha256=sha256(image.machine_plan_bytes + b" ").hexdigest())]
        with tempfile.TemporaryDirectory() as directory:
            output = Path(directory).resolve() / "image.o"
            for changed in altered:
                with self.subTest(changed=changed.machine_plan_sha256), self.assertRaises(ValueError):
                    compile_program_aarch64_direct(changed, program=self.checked, output=output)
                self.assertFalse(output.exists())
            receipt = compile_program_aarch64_direct(image, program=self.checked, output=output)
            self.assertEqual(output.read_bytes(), image.object_bytes)
            self.assertEqual(receipt["machine_plan"], json.loads(image.machine_plan_bytes))
            self.assertEqual(receipt["machine_layout"], json.loads(image.machine_layout_bytes))
            self.assertFalse(receipt["claims"]["native_execution_qualified"])
            self.assertFalse(receipt["claims"]["backend_refinement_proved"])
            with self.assertRaises(ValueError):
                compile_program_aarch64_direct(image, program=self.checked, output=output)
            self.assertEqual(output.read_bytes(), image.object_bytes)

    def test_a64_plan_cannot_expand_other_target_or_shared_library_selection(self):
        plan = plan_for(self.checked)
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve()
            for backend, options in (
                    ("aarch64-direct", {"kind": "shared"}),
                    ("aarch64-direct", {"target": "aarch64-linux-android"}),
                    ("macos-arm64-scalar-object-hosted", {}),
                    ("android-arm64-scalar-object-hosted", {})):
                with self.subTest(backend=backend, options=options), self.assertRaises(ValueError):
                    build_core(self.document, root / "refused.o", backend=backend,
                               machine_plan=plan, **options)
                self.assertEqual(list(root.iterdir()), [])

    def test_discovery_adds_only_the_explicit_aarch64_plan_and_returns_detached_data(self):
        profiles = build_profiles()
        descriptor = profiles["aarch64-direct"].pop("machine_plan")
        # Retain the historical baseline exactly, distinguishing the two already
        # published hosted scalar-module routes at #1464 and this explicit v9
        # Linux-only source extension. Do not regenerate the old baseline.
        previous_modules = {
            "macos-arm64-scalar-module-object-hosted":
                "ffc4a28f9b1583f38481f99cf7bb21ae57139c4d834dc136d1a2f3d1bc4a374f",
            "android-arm64-scalar-module-object-hosted":
                "a212fd2ccc92e69e3f24d3de42007416dad1917bae32b6f53f4a4264e440d6fb",
        }
        for name,digest in previous_modules.items():
            value=profiles.pop(name)
            self.assertEqual(sha256(json.dumps(value,sort_keys=True,
                separators=(",",":")).encode()).hexdigest(),digest)
        a64=profiles["aarch64-direct"]
        for key in ("core_schemas","assembly_core_schemas"):
            self.assertEqual(a64[key].count("hepta.hia.program.v9"),1)
            a64[key].remove("hepta.hia.program.v9")
        from tools.hia_word_memory_cases import WORD_OPS
        for opcode in WORD_OPS:
            self.assertEqual(a64["opcodes"].count(opcode),1)
            a64["opcodes"].remove(opcode)
        self.assertEqual(profiles, self.baseline["build_profiles"])
        self.assertEqual(descriptor["schemas"], [SCHEMA])
        self.assertEqual(descriptor["function_alignment"], sorted(ALIGNMENTS))
        self.assertEqual(descriptor["api_option"], "machine_plan")
        self.assertIsNone(descriptor["cli_option"])
        self.assertIsNone(descriptor["default"])
        self.assertFalse(descriptor["register_assignment"])
        descriptor["schemas"].clear()
        self.assertEqual(build_profiles()["aarch64-direct"]["machine_plan"]["schemas"], [SCHEMA])




class AArch64HostedOwnerSelectionTests(unittest.TestCase):
    """Inert owner-state controls; no selected image is constructed or entered."""

    @staticmethod
    def _clean_environment():
        import os
        return {name: value for name, value in os.environ.items()
                if not name.startswith("HEPTA_HIA_")}

    def _assert_refused_before_admission(self, raw, checked, directory, message):
        from hepta.hia_program_aarch64_direct import build_program_aarch64_direct
        calls = (
            ("api", lambda path: build_core(raw, path, backend="aarch64-direct")),
            ("builder", lambda path: build_program_aarch64_direct(raw, path)),
            ("emitter", lambda path: emit_program_aarch64_direct(checked)),
        )
        for name, call in calls:
            with self.subTest(entry=name):
                output = directory / (name + ".o")
                unexpected = AssertionError("hosted route reached the selected Core admission")
                with patch("hepta.hia_program.verify_program",
                           side_effect=unexpected) as admission:
                    observed = None
                    try:
                        call(output)
                    except Exception as error:
                        observed = error
                    self.assertIsInstance(observed, HIAProgramAArch64DirectRejected)
                    self.assertIn(message, str(observed))
                    admission.assert_not_called()
                self.assertFalse(output.exists())
        self.assertEqual(list(directory.iterdir()), [])

    def test_inprocess_core_composition_is_refused_before_core_admission(self):
        import os
        from types import SimpleNamespace
        from unittest.mock import Mock
        from hepta import hia_native_helpers as helpers
        with patch.dict(os.environ, self._clean_environment(), clear=True):
            raw = SCALAR.read_bytes()
            checked = verify_program(raw)
            binding = SimpleNamespace(check=Mock(),
                admit_core=Mock(side_effect=AssertionError("native admission entered")))
            with tempfile.TemporaryDirectory() as directory:
                for selected_field, value in (
                        ("_CORE_ARM64_BINDING", binding),
                        ("_CORE_ARM64_BUILD", object())):
                    with self.subTest(state=selected_field), helpers.native_helpers_scope():
                        with patch.object(helpers, selected_field, value):
                            self.assertTrue(helpers.core_arm64_composition_selected())
                            self._assert_refused_before_admission(
                                raw, checked, Path(directory), "native Core ARM64 composition")
            binding.admit_core.assert_not_called()

    def test_private_module_intake_is_refused_before_core_admission(self):
        import os
        from types import SimpleNamespace
        from unittest.mock import Mock
        from hepta.hia_module_core_json_intake import (
            ModuleRawCoreArtifactIntake, PROFILE as INTAKE_PROFILE, current_intake)
        from hepta.hia_producer_scope_state import MODULE_CORE_JSON_INTAKE
        with patch.dict(os.environ, self._clean_environment(), clear=True):
            raw = SCALAR.read_bytes()
            checked = verify_program(raw)
            binding = SimpleNamespace(
                profile=INTAKE_PROFILE, check=Mock(), checkpoint=Mock(return_value=None),
                identity=Mock(return_value={}), _observation_scope="a" * 32,
                admit_core=Mock(side_effect=AssertionError("native admission entered")))
            intake = ModuleRawCoreArtifactIntake(binding, raw, {
                "id": "inert-core", "sha256": sha256(raw).hexdigest(),
                "uri": "inert:core"}, "agent_program", 1)
            binding._json_intake = intake
            token = MODULE_CORE_JSON_INTAKE.set(intake)
            try:
                self.assertIs(current_intake(), intake)
                with intake.phase("core_verify"), tempfile.TemporaryDirectory() as directory:
                    self._assert_refused_before_admission(
                        raw, checked, Path(directory), "private module Core JSON intake")
                binding.admit_core.assert_not_called()
            finally:
                MODULE_CORE_JSON_INTAKE.reset(token)
            self.assertIsNone(MODULE_CORE_JSON_INTAKE.get())

    def test_clean_and_empty_worker_scope_keep_the_same_hosted_object_bytes(self):
        import os
        from hepta import hia_native_helpers as helpers
        with patch.dict(os.environ, self._clean_environment(), clear=True):
            raw = SCALAR.read_bytes()
            with tempfile.TemporaryDirectory() as directory:
                outside = Path(directory) / "outside.o"
                inside = Path(directory) / "inside.o"
                original = build_core(raw, outside, backend="aarch64-direct")
                with helpers.native_helpers_scope():
                    self.assertFalse(helpers.core_arm64_composition_selected())
                    scoped = build_core(raw, inside, backend="aarch64-direct")
                self.assertEqual(outside.read_bytes(), inside.read_bytes())
                for field in ("profile", "target", "kind", "object_sha256", "core_sha256",
                              "machine_text_sha256", "source_identity", "claims"):
                    self.assertEqual(original[field], scoped[field])
                self.assertFalse(scoped["claims"]["native_execution_qualified"])

    def test_v9_actual_object_republication_preserves_native_owner_guard(self):
        import os
        from hepta import hia_native_helpers as helpers
        from hepta.hia_producer_scope_state import MODULE_CORE_JSON_INTAKE
        from tests.test_hia_aarch64_word_memory import micro_source, inspect_word_windows
        with patch.dict(os.environ, self._clean_environment(), clear=True):
            raw = json.dumps(micro_source()).encode()
            checked = verify_program(raw)
            image = emit_program_aarch64_direct(checked)
            self.assertEqual(len(inspect_word_windows(image.object_bytes, checked)), 4)
            with tempfile.TemporaryDirectory() as directory:
                root = Path(directory)
                output = root / "original.o"
                compile_program_aarch64_direct(image, program=checked, output=output)
                self.assertEqual(output.read_bytes(), image.object_bytes)
                with helpers.native_helpers_scope(), patch.object(helpers, "_CORE_ARM64_BUILD", object()):
                    self._assert_refused_v9_publish(image, checked, root / "composition.o",
                                                    "native Core ARM64 composition")
                token = MODULE_CORE_JSON_INTAKE.set(object())
                try:
                    self._assert_refused_v9_publish(image, checked, root / "intake.o",
                                                    "private module Core JSON intake")
                finally:
                    MODULE_CORE_JSON_INTAKE.reset(token)
                self.assertEqual(list(root.iterdir()), [output])
                self.assertEqual(output.read_bytes(), image.object_bytes)

    def _assert_refused_v9_publish(self, image, checked, output, message):
        with patch("hepta.hia_program.verify_program",
                   side_effect=AssertionError("hosted route reached selected Core admission")) as admission:
            with self.assertRaisesRegex(HIAProgramAArch64DirectRejected, message):
                compile_program_aarch64_direct(image, program=checked, output=output)
            admission.assert_not_called()
        self.assertFalse(output.exists())

    def test_selected_composition_check_keeps_its_original_exception(self):
        import os
        from types import SimpleNamespace
        from unittest.mock import Mock
        from hepta import hia_native_helpers as helpers
        with patch.dict(os.environ, self._clean_environment(), clear=True):
            raw = SCALAR.read_bytes()
            failure = ValueError("selected composition original custody refusal")
            binding = SimpleNamespace(check=Mock(side_effect=failure),
                admit_core=Mock(side_effect=AssertionError("native admission entered")))
            with tempfile.TemporaryDirectory() as directory, helpers.native_helpers_scope():
                output = Path(directory) / "unused.o"
                with patch.object(helpers, "_CORE_ARM64_BINDING", binding), patch(
                        "hepta.hia_program.verify_program",
                        side_effect=AssertionError("Core admission reached after refusal")) as admission:
                    observed = None
                    try:
                        build_core(raw, output, backend="aarch64-direct")
                    except Exception as error:
                        observed = error
                    self.assertIs(observed, failure)
                    admission.assert_not_called()
                    binding.check.assert_called_once_with()
                    binding.admit_core.assert_not_called()
                self.assertEqual(list(Path(directory).iterdir()), [])


if __name__ == "__main__":
    unittest.main()
