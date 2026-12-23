"""Real file custody with inert records; no compiler, image mapping or child."""
from __future__ import annotations
import ast
from contextlib import contextmanager
from copy import deepcopy
from hashlib import sha256
import importlib.util
import json
import os
from pathlib import Path
import shutil
import struct
import sys
import tempfile
import time
import types
import unittest
from unittest.mock import patch
from hepta import hia_installed_m3_core_producer as installed
from hepta import hia_program_selfhost as compiler
from hepta.hia_program_selfhost import SelfhostBuildRejected

ROOT = Path(__file__).resolve().parents[1]
spec = importlib.util.spec_from_file_location("prepare_m3_fixture", ROOT / "tools/prepare_hia_installed_m3_core.py")
prepare_module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(prepare_module)
wire = installed.canonical
digest = installed.digest


def inert_elf():
    raw = bytearray(177)
    raw[:16] = b"\x7fELF\x02\x01\x01" + bytes(9)
    struct.pack_into("<HHIQQQIHHHHHH", raw, 16, 2, 62, 1, 0x4000b0, 64, 0, 0, 64, 56, 2, 0, 0, 0)
    struct.pack_into("<IIQQQQQQ", raw, 64, 1, 5, 0, 0x400000, 0x400000, 177, 177, 4096)
    struct.pack_into("<IIQQQQQQ", raw, 120, 0x6474e551, 6, 0, 0, 0, 0, 0, 16)
    raw[-1] = 0xc3
    return bytes(raw)  # only the existing ELF-header inspector consumes this


class PortableFixture:
    def __init__(self, root):
        self.root = root
        self.payload, self.source_root = root / "originals-fixture", root / "source-fixture"
        self.payload.mkdir(mode=0o700)
        self.source_root.mkdir(mode=0o700)
        names = set(compiler.SOURCE_FILES) | {v[2] for v in installed.COMPONENTS.values()}
        names |= {"docs/HIA_SELFHOST_CORE_SUPPORT.json", "docs/HIA_LANGUAGE_REGISTRY.json",
                  "hepta/hia_installed_m3_core_producer.py"}
        self.source_paths = {}
        for name in names:
            path = self.source_root / name
            path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
            path.write_bytes(("inert source: " + name).encode())
            path.chmod(0o600)
            self.source_paths[name] = path
        schemas = ["hepta.hia.program.v8", "hepta.hia.program.v9"]
        self.source_paths["docs/HIA_LANGUAGE_REGISTRY.json"].write_bytes(wire({"registry_sha256": "f" * 64,
            "grammar": {"accepted_headers": ["hia-asm.v1", "hia-asm.v2"], "syntax_limits": {"source_bytes": 1 << 20}},
            "build_profiles": {"selfhost": {"core_schemas": schemas, "target": "x86_64-unknown-linux-gnu",
                "max_core_wire_bytes": 8 << 20, "max_source_bytes": 1 << 20, "max_artifact_bytes": 1 << 20}},
            "capability_layers": {"frontend": {"assembly": {"api": "hepta.hia_agent_assembly.assemble_program_with_map",
                "parser_owner": "hosted-python", "source_formats": ["hia-asm.v1", "hia-asm.v2"],
                "native_compiler_text_contract": "canonical hia-asm.v1 after public frontend admission"},
                "native_assembly_core": {"core_schemas": schemas,
                "source_formats": ["hia-asm.v1", "hia-asm.v2"], "syntax_owner": "hia-native",
                "source_positions_owner": "hia-native", "host_position_presentation": True,
                "all_input_refinement_proved": False,
                "source_byte_limit": 1 << 20, "core_output_byte_limit": 8 << 20},
                "native_assembly_renderer": {"core_schemas": schemas, "core_input_byte_limit": 8 << 20,
                    "assembly_output_byte_limit": 1 << 20, "output_format": "hia-asm.v1"}}}}))
        self.source_paths["docs/HIA_SELFHOST_CORE_SUPPORT.json"].write_bytes(wire({
            "core_admission_application": {"maximum_bytes": 8 << 20, "maximum_nodes": 262144,
                "maximum_depth": 64, "maximum_functions": 1024, "maximum_blocks_per_function": 4096},
            "limits": {"functions": 128, "blocks_total": 1536, "blocks_per_function": 256,
                "instructions": 8192, "parameters_or_arguments": 16, "function_results": 3,
                "explicit_exports": 128, "workspace_required_bytes": 1 << 20}}))
        self.package = {name: {"bytes": len(p.read_bytes()), "sha256": digest(p.read_bytes())}
                        for name, p in self.source_paths.items()}
        self.source = {"commit": "a" * 40, "tree": "b" * 40,
            "support_sha256": self.package["docs/HIA_SELFHOST_CORE_SUPPORT.json"]["sha256"]}
        self.files = {}
        for group, members in (("baseline", installed.BASELINE_MEMBERS),
                              ("generation", installed.GENERATION_MEMBERS), ("core", installed.CORE_MEMBERS)):
            for name in members:
                self.put("originals/" + group + "/" + name, ("inert retained " + name).encode())
        self.b3, self.m3 = b"inert B3 not mapped", b"inert M3 not mapped"
        self.put(installed.ORIGINALS["b3"], self.b3)
        self.cold_sources = {name: v["sha256"] for name, v in self.package.items()}
        self.cold = {"schema": "hepta.hia.selfhost-cold-replay.v1", "status": "COLD_SELFHOST_REPLAY_PASS",
            "returncode": 0, "generation_sha256": [digest(self.b3)] * 3,
            "checks": {k: True for k in installed.COLD_CHECKS}, "source_manifest": self.cold_sources}
        self.put(installed.ORIGINALS["cold"], wire(self.cold))
        self.put("originals/baseline/cold-report.json", wire(self.cold))
        for name, raw in (("compiled.elf", self.m3), ("compiled.abi", b"inert ABI"),
                          ("compiled.linked", self.m3 + b"inert ABI")):
            self.put("originals/generation/generation.m3-modules." + name, raw)
        m3 = {"stage": "m3-modules", "status": "ADMITTED", "artifacts": {name: self.short_pin(
            "originals/generation/generation.m3-modules." + name)
            for name in ("compiled.elf", "compiled.abi", "compiled.linked")}}
        self.put("originals/generation/generation.m3-modules.admission.json", wire(m3))
        self.generation = {"head": self.source["commit"], "tree": self.source["tree"], "generation": 3,
            "native_calls": 175, **{key: digest(self.raw("originals/generation/" + name)) for key, name in (
                ("inputs_sha256", "generation.inputs.json"), ("result_sha256", "generation.result.json"),
                ("report_sha256", "generation.report.json"), ("m3_admission_sha256", "generation.m3-modules.admission.json"))}}
        self.put("originals/generation/installation-native.json", wire({"stage": "generation-installation",
            "source_unchanged": True, "completed_native_calls": 16, "observations": ["inert"] * 16}))
        self.put("originals/generation/installation-build.json", wire({
            "schema": "hepta.audit.current-v9-generation-installation-build.v1",
            "status": "CURRENT_V9_GENERATION_INSTALLATION_PASS", "source_unchanged": True,
            "original_guarded_storage_reconciled_after_ECHILD": True,
            "physical_custody_restored_by_publication": False, "generation": self.generation,
            "installation_request_sha256": digest(self.raw("originals/generation/installation-request.json")),
            "installation_native_sha256": digest(self.raw("originals/generation/installation-native.json"))}))
        executable = inert_elf()
        self.put("originals/generation/hia-core-json", executable, 0o700)
        self.compiler_manifest = {"schema": compiler.SCHEMA, "profile": compiler.PROFILE,
            "target": compiler.TARGET, "output_profile": "elf", "executable_path": "hia-core-json",
            "executable_sha256": digest(executable), "executable_bytes": len(executable),
            "compiler_sha256": digest(self.raw("originals/generation/adapted-compiler.image.bin")),
            "frontend_sha256": digest(self.raw("originals/generation/frontend.image.bin")),
            "packer_sha256": digest(self.raw("originals/generation/cli-packer.image.bin")),
            "source_sha256": {n: self.package[n]["sha256"] for n in compiler.SOURCE_FILES}, "cold_report_sha256": None}
        for group in ("baseline", "generation"):
            self.put("originals/" + group + "/compiler-manifest.json", wire(self.compiler_manifest))
        self.components, self.adapters, self.helper_builds, self.helper_manifests = {}, {}, {}, {}
        schemas = {"identity": "agent-identity", "assembly-core": "assembly-core",
                   "assembly-renderer": "assembly-renderer", "core": "core-admission"}
        for role, (selector, module_name, source, origin) in installed.COMPONENTS.items():
            folder = "originals/core" if role == "core" else "originals/helpers/" + role
            image_name = "core-admission.image.bin" if role == "core" else role + ".image.bin"
            manifest_name = "core-admission.manifest.json" if role == "core" else "manifest.json"
            image = ("inert helper " + role).encode()
            self.put(folder + "/" + image_name, image)
            record = {"schema": "hepta.hia." + schemas[role] + "-native.v1",
                "source_sha256": self.package[source]["sha256"], "image_path": image_name,
                "image_sha256": digest(image), "compiler_sha256": digest(self.m3 if role == "core" else self.b3)}
            self.put(folder + "/" + manifest_name, wire(record))
            self.components[role] = {"selector": selector, "manifest_path": folder + "/" + manifest_name,
                                    "compiler_origin": origin}
            self.adapters[module_name] = types.SimpleNamespace(SCHEMA=record["schema"], SOURCE=self.source_paths[source])
            if role != "core":
                receipt = {"status": "returned", "abi_status": 0, "core_u32": len(image),
                    "artifact_sha256": digest(self.b3), "format": "flat-x86-64",
                    "input_sha256": record["source_sha256"], "input_bytes": self.package[source]["bytes"],
                    "produced_sha256": digest(image), "produced_bytes": len(image),
                    "source_unchanged": True, "forbidden_compiler_modules_loaded": []}
                self.put(folder + "/" + image_name[:-10] + ".receipt.json", wire(receipt))
                self.put(folder + "/stderr.raw", b"")
                self.put(folder + "/build.json", wire({"schema": "hepta.hia." + schemas[role] + "-build.v1",
                    "status": "NATIVE_CANDIDATE_BUILT", "manifest": record, "source_manifest": self.cold_sources,
                    "cold_report_sha256": digest(wire(self.cold)), "native_compile_receipt": receipt,
                    "production_activated": False, "all_input_equivalence_proved": False,
                    "whole_stack_rewritten_in_hia": False}))
                self.helper_builds[role] = folder + "/build.json"
                self.helper_manifests[role] = self.payload / folder / "manifest.json"
        self.finish()

    def raw(self, name):
        return (self.payload / name).read_bytes()

    def short_pin(self, name):
        return {key: self.files[name][key] for key in ("bytes", "sha256")}

    def put(self, name, raw, mode=0o600):
        path = self.payload / name
        path.parent.mkdir(mode=0o700, parents=True, exist_ok=True)
        path.write_bytes(raw)
        path.chmod(mode)
        self.files[name] = installed._pin(raw, mode)

    def publish(self):
        self.path = self.payload / installed.MANIFEST_NAME
        self.path.write_bytes(wire(self.manifest))
        self.path.chmod(0o600)
        self.sha = digest(self.path.read_bytes())

    def finish(self):
        from hepta import hia_native_helpers as helpers
        self.bundle = {"schema": helpers.SCHEMA, "target": helpers.TARGET, "abi": helpers.ABI,
            "helpers": [{"selector": entry["selector"], "manifest_path": entry["manifest_path"],
                "manifest_sha256": digest(self.raw(entry["manifest_path"]))} for entry in self.components.values()]}
        self.put("native-helpers.json", wire(self.bundle))
        self.put("originals/core/core-helpers.json", wire({"schema": helpers.SCHEMA, "target": helpers.TARGET,
            "abi": helpers.ABI, "helpers": [{"selector": installed.COMPONENTS["core"][0],
                "manifest_path": "core-admission.manifest.json",
                "manifest_sha256": digest(self.raw(self.components["core"]["manifest_path"]))}]}))
        self.checkout = {"root": str(self.source_root), "head": self.source["commit"], "tree": self.source["tree"], "status": ""}
        def original_manifest(group, schema, members, **extra):
            record = {"schema": schema, "target": "x86_64-unknown-linux-gnu", "qualification": "development",
                "files": {n: self.short_pin("originals/" + group + "/" + n) for n in members}, **extra}
            self.put(installed.ORIGINALS[group], wire(record))
            return record
        self.baseline_value = original_manifest("baseline", "hepta.audit.current-v9-module-worker-installation.v1",
                                                installed.BASELINE_MEMBERS)
        self.generation_value = original_manifest("generation", "hepta.audit.current-v9-generation-worker-installation.v1",
            installed.GENERATION_MEMBERS, baseline_module_manifest_sha256=digest(self.raw(installed.ORIGINALS["baseline"])),
            compiler_manifest_sha256=digest(self.raw("originals/generation/compiler-manifest.json")))
        self.core_value = original_manifest("core", "hepta.audit.current-v9-generation-native-core-installation.v1",
            installed.CORE_MEMBERS, module_manifest_pin={"sha256": digest(self.raw(installed.ORIGINALS["generation"]))},
            source_map_sha256=digest(self.raw("originals/core/core-source-map.json")), checkout=self.checkout)
        core = json.loads(self.raw(self.components["core"]["manifest_path"]))
        self.original_selection = {"schema": self.core_value["schema"],
            "manifest_sha256": digest(self.raw(installed.ORIGINALS["core"])),
            "source_map_sha256": self.core_value["source_map_sha256"],
            "module_installation": {"manifest_sha256": digest(self.raw(installed.ORIGINALS["generation"])),
                                     "generation": self.generation},
            "core_admission": {"schema": core["schema"],
                "manifest_sha256": digest(self.raw(self.components["core"]["manifest_path"])),
                **{key: core[key] for key in ("source_sha256", "image_sha256", "compiler_sha256")}}}
        self.admission = {"schema": installed.ADMISSION_SCHEMA, "status": "SOURCE_SELECTION_ADMITTED",
            "source": self.source, "original_selection": self.original_selection,
            "original_files": {name: prepare_module._copy_pin(installed.capture_file(self.payload / name))
                               for name in self.files if name.startswith("originals/")},
            "helper_builds": self.helper_builds, "package_sources_sha256": digest(wire(self.package)),
            "cold_sources_sha256": digest(wire(self.cold_sources)), "scope": installed.scope()}
        self.put(installed.ORIGINALS["admission"], wire(self.admission))
        self.manifest = {"schema": installed.SCHEMA, "profile": installed.PROFILE, "target": installed.TARGET,
            "qualification": "source-prepared-not-installed-qualified", "scope": installed.scope(),
            "source": self.source, "compiler": {"path": "originals/generation/compiler-manifest.json",
                "sha256": digest(self.raw("originals/generation/compiler-manifest.json"))},
            "native_helpers": {"path": "native-helpers.json", "sha256": digest(self.raw("native-helpers.json"))},
            "components": self.components, "originals": installed.ORIGINALS,
            "package_sources": self.package, "files": self.files}
        self.publish()

    @contextmanager
    def inert_adapters(self):
        actual = installed.importlib.import_module
        def importer(name, package=None):
            module = name.removeprefix(".")
            return self.adapters[module] if module in self.adapters else actual(name, package)
        with patch.object(installed, "package_source_paths", side_effect=lambda **kw: dict(self.source_paths)), \
             patch.object(compiler, "_source_resource_path", side_effect=lambda name: self.source_paths[name]), \
             patch.object(installed.importlib, "import_module", side_effect=importer):
            yield

    def selection(self):
        return installed.InstalledM3Selection(self.path, self.sha)

    def fake_original_selection(self):
        def snap(path):
            return ((installed.capture_file(path), installed.MAX_FILE_BYTES),)
        baseline = types.SimpleNamespace(value=self.baseline_value,
            snapshots=snap(self.payload / installed.ORIGINALS["baseline"]),
            base_path=self.payload / "originals/baseline/compiler-manifest.json")
        generation = types.SimpleNamespace(value=self.generation_value,
            snapshots=snap(self.payload / installed.ORIGINALS["generation"]),
            base_path=self.payload / "originals/generation/compiler-manifest.json",
            baseline=baseline, checkout=self.checkout)
        return types.SimpleNamespace(value=self.core_value, module_selection=generation,
            snapshots=snap(self.payload / installed.ORIGINALS["core"]), root=self.payload / "originals/core",
            check=lambda: None, identity=lambda: deepcopy(self.original_selection))

    @contextmanager
    def inert_source(self):
        original = self.fake_original_selection()
        source_module = types.ModuleType("hepta.hia_module_compiler_v9_generation_core_producer")
        source_module.ModuleV9GenerationCoreSelection = lambda *args: original
        cold_module = types.ModuleType("tools.build_hia_json_preflight")
        cold_module.admit_cold_build = lambda image, cold: deepcopy(self.cold_sources)
        cold_module.current_sources = lambda: deepcopy(self.cold_sources)
        with self.inert_adapters(), patch.dict(sys.modules, {
            source_module.__name__: source_module, cold_module.__name__: cold_module}), \
             patch.object(prepare_module, "ROOT", self.source_root):
            yield original

    def prepare(self, output):
        return prepare_module.prepare(output, module_manifest=self.payload / installed.ORIGINALS["core"],
            module_manifest_sha256=digest(self.raw(installed.ORIGINALS["core"])),
            helper_manifests=self.helper_manifests, compiler=self.payload / installed.ORIGINALS["b3"],
            cold_report=self.payload / installed.ORIGINALS["cold"], deadline=time.monotonic() + 30)


class InstalledM3CustodyTests(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory(prefix="hia-installed-m3-inert-")
        self.addCleanup(temp.cleanup)
        self.root = Path(temp.name)
        self.fixture = PortableFixture(self.root)

    def test_original_module_target_is_separate_from_installed_abi(self):
        for role in ("baseline", "generation", "core"):
            record = json.loads(self.fixture.raw(installed.ORIGINALS[role]))
            self.assertEqual(record["target"], "x86_64-unknown-linux-gnu")
            self.assertEqual(record["qualification"], "development")
        self.assertEqual(self.fixture.manifest["target"], "linux-x86_64-lp64")
        self.assertEqual(self.fixture.bundle["target"], "linux-x86_64-lp64")
        with self.fixture.inert_adapters():
            selected = self.fixture.selection()
            selected.check()
            identity = selected.identity()
        self.assertEqual(identity["target"], "linux-x86_64-lp64")
        self.assertFalse(identity["scope"]["installed_MCP_verified"])

    def test_each_original_manifest_rejects_installed_abi_and_wrong_target(self):
        missing = object()
        for role in ("baseline", "generation", "core"):
            name = installed.ORIGINALS[role]
            original = self.fixture.raw(name)
            for target in ("linux-x86_64-lp64", "aarch64-unknown-linux-gnu",
                           "x86_64-unknown-linux-musl", True, 1, None, missing):
                with self.subTest(role=role, target="missing" if target is missing else target):
                    record = json.loads(original)
                    if target is missing:
                        record.pop("target")
                    else:
                        record["target"] = target
                    self.fixture.put(name, wire(record))
                    self.fixture.publish()
                    try:
                        with self.fixture.inert_adapters(), self.assertRaisesRegex(
                                SelfhostBuildRejected, "wrong original M0/M3/Core source profile"):
                            self.fixture.selection()
                    finally:
                        self.fixture.put(name, original)
                        self.fixture.publish()
        with self.fixture.inert_adapters():
            self.fixture.selection().check()

    def test_installed_manifest_and_helper_bundle_reject_original_module_target(self):
        self.fixture.manifest["target"] = "x86_64-unknown-linux-gnu"
        self.fixture.publish()
        with self.fixture.inert_adapters(), self.assertRaisesRegex(
                SelfhostBuildRejected, "closed explicit installed M3 development manifest required"):
            self.fixture.selection()
        self.fixture.manifest["target"] = "linux-x86_64-lp64"
        bundle = json.loads(self.fixture.raw("native-helpers.json"))
        bundle["target"] = "x86_64-unknown-linux-gnu"
        self.fixture.put("native-helpers.json", wire(bundle))
        self.fixture.manifest["native_helpers"]["sha256"] = digest(self.fixture.raw("native-helpers.json"))
        self.fixture.publish()
        with self.fixture.inert_adapters(), self.assertRaisesRegex(
                SelfhostBuildRejected, "installed helper bundle is not the exact internal four-role composition"):
            self.fixture.selection()

    def test_read_only_positive_has_separate_b3_m3_and_null_cli_cold(self):
        with self.fixture.inert_adapters():
            selected = self.fixture.selection()
            identity = selected.identity()
            self.assertEqual(identity["component_compilers"], {
                "cold_B3_sha256": digest(self.fixture.b3), "M3_modules_sha256": digest(self.fixture.m3)})
            self.assertIsNone(selected.compiler_selection.value["cold_report_sha256"])
            self.assertFalse(identity["scope"]["original_physical_custody_restored"])
            self.assertFalse(identity["scope"]["installed_MCP_verified"])

    def test_public_inspector_reports_actual_four_helper_pin(self):
        with self.fixture.inert_adapters():
            value = installed.inspect_installation(self.fixture.path, self.fixture.sha)
            self.assertEqual(value["native_helpers_sha256"], digest(self.fixture.raw("native-helpers.json")))
            self.assertEqual(value["status"], "INSTALLED_BYTES_ADMITTED_NOT_QUALIFIED")
            self.assertEqual(value["profile"], "installed-module-m3-native-core-object-v1")
            self.assertFalse(value["default_selected"])

    def test_missing_extra_and_retyped_manifest_fields_fail(self):
        for change in (lambda v: v.pop("source"), lambda v: v.update(extra=True),
                       lambda v: v["scope"].update(native_helpers=4.0),
                       lambda v: v["scope"].update(default_selected=0)):
            with self.subTest(change=repr(change)):
                original = deepcopy(self.fixture.manifest)
                change(self.fixture.manifest)
                self.fixture.publish()
                with self.fixture.inert_adapters(), self.assertRaises(SelfhostBuildRejected): self.fixture.selection()
                self.fixture.manifest = original
                self.fixture.publish()

    def test_missing_extra_duplicate_and_wrong_origin_roles_fail(self):
        for change in (lambda c: c.pop("core"), lambda c: c.update(extra=deepcopy(c["core"])),
                       lambda c: c["core"].update(compiler_origin="cold-B3"),
                       lambda c: c["assembly-core"].update(selector=c["identity"]["selector"])):
            with self.subTest(change=repr(change)):
                original = deepcopy(self.fixture.manifest)
                change(self.fixture.manifest["components"])
                self.fixture.publish()
                with self.fixture.inert_adapters(), self.assertRaises(SelfhostBuildRejected): self.fixture.selection()
                self.fixture.manifest = original
                self.fixture.publish()

    def test_directory_replacement_and_extra_file_refused(self):
        with self.fixture.inert_adapters():
            selected = self.fixture.selection()
            extra = self.fixture.payload / "unlisted"
            extra.write_bytes(b"x")
            with self.assertRaises(SelfhostBuildRejected): selected.check()
            extra.unlink()
            folder = self.fixture.payload / "originals/helpers/identity"
            parked = self.root / "parked"
            folder.rename(parked)
            shutil.copytree(parked, folder)
            with self.assertRaises(SelfhostBuildRejected): selected.check()

    def test_hardlink_and_symlink_refused_before_component_loading(self):
        for link in ("hard", "sym"):
            with self.subTest(link=link):
                path = self.fixture.payload / ("extra-" + link)
                if link == "hard": os.link(self.fixture.path, path)
                else: path.symlink_to(self.fixture.path)
                with self.fixture.inert_adapters(), self.assertRaises(SelfhostBuildRejected): self.fixture.selection()
                path.unlink()

    def test_source_change_even_unloaded_module_is_refused(self):
        with self.fixture.inert_adapters():
            selected = self.fixture.selection()
            self.fixture.source_paths["hepta/hia_installed_m3_core_producer.py"].write_bytes(b"changed source")
            with self.assertRaises(SelfhostBuildRejected): selected.check()

    def test_original_file_change_and_identity_owner_change_refused(self):
        with self.fixture.inert_adapters():
            selected = self.fixture.selection()
            with patch.object(installed.threading, "get_ident", return_value=-1):
                with self.assertRaises(SelfhostBuildRejected): selected.check()
            with patch.object(installed.os, "getpid", return_value=-1):
                with self.assertRaises(SelfhostBuildRejected): selected.check()
            (self.fixture.payload / "originals/generation/generation.m3-modules.compiled.elf").write_bytes(b"changed")
            with self.assertRaises(SelfhostBuildRejected): selected.check()

    def test_ambiguous_relative_paths_and_duplicate_json_refused(self):
        for value in ("/tmp/x", "../x", "a/../x", "a//x", "a/./x", "a\\x", "a\nx", ".", ""):
            with self.subTest(value=value), self.assertRaises(SelfhostBuildRejected): installed.relative(value)
        with self.assertRaises(SelfhostBuildRejected): installed.decode(b'{"a":1,"a":1}')
        with self.assertRaises(SelfhostBuildRejected): installed.decode(b'{"a":NaN}')

    def test_payload_integer_lengths_do_not_accept_bool_or_float(self):
        name = next(iter(self.fixture.files))
        for changed in (True, 1.0):
            original = self.fixture.files[name]["bytes"]
            self.fixture.files[name]["bytes"] = changed
            self.fixture.publish()
            with self.fixture.inert_adapters(), self.assertRaises(SelfhostBuildRejected): self.fixture.selection()
            self.fixture.files[name]["bytes"] = original
            self.fixture.publish()

    def test_incomplete_original_roster_refused_after_repin(self):
        path = installed.ORIGINALS["generation"]
        value = json.loads(self.fixture.raw(path))
        value["files"].pop("generation.m2-modules.owner-request.json")
        self.fixture.put(path, wire(value))
        self.fixture.publish()
        with self.fixture.inert_adapters(), self.assertRaisesRegex(SelfhostBuildRejected, "closed file inventory"):
            self.fixture.selection()

    def test_real_source_checkout_is_not_an_installed_resource_root(self):
        with self.assertRaises(SelfhostBuildRejected): installed.package_source_paths(installed=True)

    def test_prepare_preserves_original_bytes_and_copies_have_independent_identity(self):
        original = {name: self.fixture.raw(name) for name in self.fixture.files if name.startswith("originals/")}
        out = self.root / "prepared"
        with self.fixture.inert_source():
            report = self.fixture.prepare(out)
            self.assertEqual(report["status"], "PREPARED_NOT_QUALIFIED")
            for name, raw in original.items(): self.assertEqual((out / "native" / name).read_bytes(), raw)
            self.assertFalse(report["installed_MCP_verified"])
            self.assertFalse(report["original_physical_custody_restored"])
            moved = self.root / "relocated"
            shutil.copytree(out / "native", moved)
            selected = installed.InstalledM3Selection(moved / installed.MANIFEST_NAME, report["manifest_sha256"])
            self.assertNotEqual(selected.snapshots["native-helpers.json"].identity,
                                installed.capture_file(out / "native/native-helpers.json").identity)
            shutil.rmtree(self.fixture.payload)
            selected.check()  # old physical provenance paths are not dereferenced

    def test_prepare_retains_partial_files_but_no_success_after_io_error(self):
        original_write = prepare_module._write
        count = [0]
        def fail_second(*args):
            count[0] += 1
            if count[0] == 2: raise OSError("inert publication refusal")
            return original_write(*args)
        out = self.root / "refused"
        with self.fixture.inert_source(), patch.object(prepare_module, "_write", side_effect=fail_second):
            with self.assertRaises(OSError): self.fixture.prepare(out)
        self.assertTrue(any(p.is_file() for p in (out / "native").rglob("*")))
        self.assertFalse((out / "preparation.json").exists())
        self.assertFalse((out / "native" / installed.MANIFEST_NAME).exists())

    def test_expired_deadline_and_active_scope_refuse_before_output(self):
        out = self.root / "deadline"
        with self.assertRaises(SelfhostBuildRejected):
            prepare_module.prepare(out, module_manifest="unused", module_manifest_sha256="0" * 64,
                helper_manifests={}, compiler="unused", cold_report="unused", deadline=time.monotonic() - 1)
        self.assertFalse(out.exists())
        from hepta import hia_native_helpers
        with patch.object(hia_native_helpers, "native_helpers_scope_active", return_value=True):
            with self.assertRaises(SelfhostBuildRejected): self.fixture.prepare(out)
        self.assertFalse(out.exists())

    def test_create_only_publication_and_full_readback_failure(self):
        path = self.root / "created"
        path.write_bytes(b"old")
        with self.assertRaises(FileExistsError): prepare_module._write(path, b"new", 0o600, time.monotonic() + 10)
        self.assertEqual(path.read_bytes(), b"old")
        path.unlink()
        with patch.object(installed, "capture_file", side_effect=ValueError("readback refused")):
            with self.assertRaises(ValueError): prepare_module._write(path, b"original", 0o600, time.monotonic() + 10)
        self.assertEqual(path.read_bytes(), b"original")

    def test_runtime_has_no_repository_import_or_process_launch(self):
        tree = ast.parse((ROOT / "hepta/hia_installed_m3_core_producer.py").read_text())
        imports = [node.module or "" for node in ast.walk(tree) if isinstance(node, ast.ImportFrom)]
        imports.extend(a.name for n in ast.walk(tree) if isinstance(n, ast.Import) for a in n.names)
        self.assertFalse(any(n.split(".")[0] in {"tools", "experiments", "tests"} for n in imports))
        self.assertFalse(any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
            and n.func.attr in {"Popen", "run", "system"} for n in ast.walk(tree)))
        tree = ast.parse((ROOT / "tools/prepare_hia_installed_m3_core.py").read_text())
        self.assertFalse(any(isinstance(n, ast.Call) and isinstance(n.func, ast.Attribute)
            and n.func.attr in {"Popen", "compile_stage", "admit", "status"} for n in ast.walk(tree)))

    def test_worker_selection_uses_real_branch_and_keeps_external_helper_refusal(self):
        tree = ast.parse((ROOT / "hepta/hia_agent_worker.py").read_text())
        main = next(n for n in tree.body if isinstance(n, ast.FunctionDef) and n.name == "main")
        block = next(n for n in ast.walk(main) if isinstance(n, ast.If)
                     and isinstance(n.test, ast.Name) and n.test.id == "module_selected")
        attributes = {n.attr for n in ast.walk(block) if isinstance(n, ast.Attribute)
                      and isinstance(n.value, ast.Name) and n.value.id == "args"}
        function = ast.FunctionDef(name="route", args=ast.arguments(posonlyargs=[], args=[ast.arg(arg="args")],
            kwonlyargs=[], kw_defaults=[], defaults=[]), body=[deepcopy(block)], decorator_list=[])
        namespace = {"__name__": "hepta._installed_m3_worker_fixture", "__package__": "hepta",
            "module_selected": True, "parser": object(), "_reference_run": lambda p, a: "real-branch-entered"}
        for name in ("owner_fields", "core_fields", "json_fields", "packet_fields", "typed_fields"):
            namespace[name] = ()
        exec(compile(ast.fix_missing_locations(ast.Module(body=[function], type_ignores=[])), "worker-branch", "exec"), namespace)
        calls = []
        @contextmanager
        def inert_scope(path, pin):
            calls.append((path, pin))
            yield None
        args = types.SimpleNamespace(**{key: None for key in attributes})
        args.selfhost_module_profile = installed.PROFILE
        args.selfhost_compiler_manifest, args.selfhost_compiler_sha256 = "/operator/manifest", "a" * 64
        with patch.object(installed, "installed_m3_core_scope", side_effect=inert_scope):
            self.assertEqual(namespace["route"](args), "real-branch-entered")
            self.assertEqual(calls, [("/operator/manifest", "a" * 64)])
            for field in ("native_helpers_manifest", "expected_native_helpers_sha256", "selfhost_delivery_profile",
                          "selfhost_execution_profile", "hosted_scalar_object_profile"):
                setattr(args, field, "refused")
                with self.subTest(field=field), self.assertRaisesRegex(ValueError, "exclusive"):
                    namespace["route"](args)
                setattr(args, field, None)
            self.assertEqual(len(calls), 1)
            args.selfhost_compiler_sha256 = None
            with self.assertRaisesRegex(ValueError, "administrator manifest pins"): namespace["route"](args)

    def test_producer_keeps_original_budget_custody_and_object_only_boundary(self):
        producer = object.__new__(installed.InstalledM3CoreProducer)
        subject = object()
        producer.require_core = lambda value: subject
        producer.core_admission_evidence = lambda value: {"inert": "observation"}
        producer.check_selection = lambda: None
        producer.composition = types.SimpleNamespace(identity=lambda: {"inert": "installed-copy-identity"})
        calls, custody = [], object()
        def build(_self, value, output, **kwargs):
            calls.append((value, output, kwargs))
            return {"inert": "base receipt"}
        with patch.object(installed.SelfhostProducer, "build", new=build):
            result = producer.build(subject, self.root / "unused", kind="object", machine_plan=None,
                                    timeout_seconds=20, stdin_custody=custody)
            self.assertIs(calls[0][2]["stdin_custody"], custody)
            self.assertGreater(calls[0][2]["timeout_seconds"], 0)
            self.assertLessEqual(calls[0][2]["timeout_seconds"], 20)
            self.assertEqual(result["native_core_admission"], {"inert": "observation"})
            for kwargs in ({"kind": "shared", "machine_plan": None},
                           {"kind": "object", "machine_plan": {}},
                           {"kind": "object", "machine_plan": None, "foreign_buffer_exports": ("f0",)}):
                with self.subTest(kwargs=kwargs), self.assertRaises(SelfhostBuildRejected):
                    producer.build(subject, self.root / "unused", timeout_seconds=20, **kwargs)
            self.assertEqual(len(calls), 1)

    def test_existing_compiler_or_native_scope_cannot_be_borrowed(self):
        from hepta import hia_native_helpers
        token = installed.COMPILER_PRODUCER.set(object())
        try:
            with patch.object(installed, "InstalledM3CoreProducer") as constructor:
                with self.assertRaises(SelfhostBuildRejected):
                    with installed.installed_m3_core_scope("unused", "a" * 64): pass
                constructor.assert_not_called()
        finally:
            installed.COMPILER_PRODUCER.reset(token)
        with patch.object(hia_native_helpers, "native_helpers_scope_active", return_value=True), \
             patch.object(installed, "InstalledM3CoreProducer") as constructor:
            with self.assertRaises(SelfhostBuildRejected):
                with installed.installed_m3_core_scope("unused", "a" * 64): pass
            constructor.assert_not_called()

    def test_layer_limits_are_projected_from_pinned_resources_without_merging(self):
        with self.fixture.inert_adapters():
            domains = self.fixture.selection().identity()["domains"]
        self.assertEqual(domains["source_formats"], ["core-json", "hia-asm.v1", "hia-asm.v2"])
        self.assertEqual(domains["assembly_frontend"]["source_bytes"], 1 << 20)
        self.assertEqual(domains["assembly_frontend"]["core_output_bytes"], 8 << 20)
        self.assertEqual(domains["backend"]["max_core_wire_bytes"], 8 << 20)
        self.assertEqual(domains["backend"]["max_artifact_bytes"], 1 << 20)
        self.assertEqual(domains["backend"]["limits"]["functions"], 128)
        self.assertEqual(domains["backend"]["limits"]["instructions"], 8192)
        self.assertEqual(domains["backend"]["machine_plan_schemas"], [])

    def test_original_final_recheck_refusal_leaves_no_published_manifest(self):
        output = self.root / "last-recheck-refused"
        with self.fixture.inert_source() as selected:
            calls = [0]
            def check():
                calls[0] += 1
                if calls[0] == 2: raise ValueError("original selection changed during copying")
            selected.check = check
            with self.assertRaises(ValueError): self.fixture.prepare(output)
        self.assertTrue((output / "native/source-admission.json").is_file())
        self.assertFalse((output / "native" / installed.MANIFEST_NAME).exists())
        self.assertFalse((output / "preparation.json").exists())

    def test_description_satisfies_the_existing_native_core_discovery_branch(self):
        tree = ast.parse((ROOT / "hepta/hia_agent_service.py").read_text())
        profiles = next(n for n in ast.walk(tree) if isinstance(n, ast.FunctionDef) and n.name == "_profiles")
        branch = next(n for n in ast.walk(profiles) if isinstance(n, ast.If)
            and isinstance(n.test, ast.Call) and isinstance(n.test.func, ast.Name)
            and n.test.func.id == "getattr" and len(n.test.args) == 3
            and isinstance(n.test.args[1], ast.Constant) and n.test.args[1].value == "native_core_admission")
        producer = object.__new__(installed.InstalledM3CoreProducer)
        with self.fixture.inert_adapters():
            producer.composition = self.fixture.selection()
            producer.selection = producer.composition.compiler_selection
            producer.delivery_profile = producer.execution_profile = None
            producer.check_selection = lambda: None  # do not map an inert image
            description = producer.description()
        namespace = {"self": types.SimpleNamespace(producer=producer), "producer": description,
                     "bodies": {"backend": {}, "validation": {}}}
        exec(compile(ast.fix_missing_locations(ast.Module(body=[branch], type_ignores=[])),
                     "existing-agent-native-core-discovery", "exec"), namespace)
        backend = namespace["bodies"]["backend"]
        self.assertIs(backend["native_core_admission"], True)
        self.assertIs(backend["hosted_primitive_core_declaration_and_body_policy"], False)
        self.assertEqual(backend["hosted_boundaries"], installed.scope()["hosted_boundaries"])
        self.assertEqual(description["native_core_installation"], description["installed_m3_native_core"])
        self.assertEqual(description["native_core_installation"]["profile"], installed.PROFILE)

    def test_original_rosters_match_existing_repository_source_definitions(self):
        def declarations(name, required, namespace=None):
            tree = ast.parse((ROOT / "hepta" / name).read_text())
            nodes = []
            for node in tree.body:
                declared = ({n.id for target in node.targets for n in ast.walk(target) if isinstance(n, ast.Name)}
                    if isinstance(node, ast.Assign) else {node.name} if isinstance(node, ast.FunctionDef) else set())
                if declared & required:
                    self.assertTrue(declared <= required)
                    nodes.append(node)
            values = {} if namespace is None else dict(namespace)
            exec(compile(ast.Module(body=nodes, type_ignores=[]), "inert-original-roster", "exec"), values)
            self.assertTrue(required <= values.keys())
            return values
        baseline = declarations("hia_module_compiler_v9_producer.py",
            {"OWNER_ROLES", "STAGE_CALLS", "IMAGE_FILES", "RECORD_FILES"})
        self.assertEqual(installed.BASELINE_MEMBERS, baseline["IMAGE_FILES"] + baseline["RECORD_FILES"])
        generation = declarations("hia_module_compiler_v9_generation_producer.py",
            {"INSTALL_IMAGES", "INSTALL_RECORDS", "fixed_plan", "PLAN", "stage_products",
             "generation_roster", "GENERATION_ROSTER", "FILES"},
            {"module": types.SimpleNamespace(OWNER_ROLES=baseline["OWNER_ROLES"])})
        self.assertEqual(installed.GENERATION_MEMBERS, generation["FILES"])
        core = declarations("hia_module_compiler_v9_generation_core_producer.py",
                            {"CALL_NAME", "STORAGE_FILES", "FILES"})
        self.assertEqual(tuple(sorted(installed.CORE_MEMBERS)), core["FILES"])

    def test_equal_image_bytes_do_not_replace_m3_stage_or_generation_identity(self):
        for change in (lambda f: f.generation.update(generation=2),
                       lambda f: f.generation.update(generation=3.0),
                       lambda f: f.generation.update(native_calls=175.0),
                       lambda f: f.generation.update(head="d" * 40),
                       lambda f: f.generation.update(tree="e" * 40)):
            with self.subTest(change=repr(change)), tempfile.TemporaryDirectory(prefix="hia-m3-stage-refusal-") as tmp:
                fixture = PortableFixture(Path(tmp))
                change(fixture)
                fixture.finish()
                with fixture.inert_adapters(), self.assertRaises(SelfhostBuildRejected): fixture.selection()
        path = "originals/generation/generation.m3-modules.admission.json"
        record = json.loads(self.fixture.raw(path))
        record["stage"] = "m2-modules"
        self.fixture.put(path, wire(record))
        self.fixture.generation["m3_admission_sha256"] = digest(self.fixture.raw(path))
        self.fixture.finish()
        with self.fixture.inert_adapters(), self.assertRaisesRegex(SelfhostBuildRejected, "exact M3 admission"):
            self.fixture.selection()

    def test_helper_compiler_origin_cannot_be_swapped_after_complete_repin(self):
        for role in installed.COMPONENTS:
            with self.subTest(role=role), tempfile.TemporaryDirectory(prefix="hia-m3-helper-refusal-") as tmp:
                fixture = PortableFixture(Path(tmp))
                name = fixture.components[role]["manifest_path"]
                record = json.loads(fixture.raw(name))
                record["compiler_sha256"] = digest(fixture.b3 if role == "core" else fixture.m3)
                fixture.put(name, wire(record))
                fixture.finish()
                with fixture.inert_adapters(), self.assertRaisesRegex(SelfhostBuildRejected, "separate B3/M3"):
                    fixture.selection()

    def test_unlisted_empty_directory_refused_in_installed_and_source_payloads(self):
        extra = self.fixture.payload / "unlisted-empty"
        extra.mkdir(mode=0o700)
        with self.fixture.inert_adapters(), self.assertRaisesRegex(SelfhostBuildRejected, "empty directory"):
            self.fixture.selection()
        extra.rmdir()
        extra = self.fixture.helper_manifests["identity"].parent / "unlisted-empty"
        extra.mkdir(mode=0o700)
        output = self.root / "no-empty-directories"
        with self.fixture.inert_source(), self.assertRaisesRegex(SelfhostBuildRejected, "empty directory"):
            self.fixture.prepare(output)
        self.assertFalse(output.exists())

    def test_actual_directory_count_boundary_is_independent_of_file_limit(self):
        folder = self.root / "directory-limit"
        folder.mkdir(mode=0o700)
        for number in range(installed.MAX_PACKAGE_DIRECTORIES - 1):
            member = folder / ("d%04d" % number)
            member.mkdir(mode=0o700)
            (member / "member").write_bytes(b"retained")
        files, directories = installed._directory_tree(folder)
        self.assertEqual(len(directories), installed.MAX_PACKAGE_DIRECTORIES)
        self.assertEqual(len(files), installed.MAX_PACKAGE_DIRECTORIES - 1)
        extra = folder / "one-more"
        extra.mkdir(mode=0o700)
        (extra / "member").write_bytes(b"retained")
        self.assertLessEqual(len(files) + 1, installed.MAX_PACKAGE_FILES)
        with self.assertRaisesRegex(SelfhostBuildRejected, "directory inventory exceeds"):
            installed._directory_tree(folder)

    def test_native_formats_do_not_inherit_public_only_syntax_or_proof_claims(self):
        path = self.fixture.source_paths["docs/HIA_LANGUAGE_REGISTRY.json"]
        registry = json.loads(path.read_bytes())
        registry["grammar"]["accepted_headers"].append("public-only-syntax")
        registry["capability_layers"]["frontend"]["assembly"]["source_formats"].append("public-only-syntax")
        snapshots = {name: installed.capture_file(member) for name, member in self.fixture.source_paths.items()}
        snapshots["docs/HIA_LANGUAGE_REGISTRY.json"] = types.SimpleNamespace(raw=wire(registry))
        domains = installed.capability_domains(snapshots)
        self.assertNotIn("public-only-syntax", domains["source_formats"])
        self.assertEqual(domains["public_frontend"]["default_parser_owner"], "hosted-python")
        self.assertEqual(domains["assembly_frontend"]["syntax_owner"], "hia-native")
        self.assertEqual(domains["assembly_frontend"]["source_positions_owner"], "hia-native")
        self.assertIs(domains["assembly_frontend"]["host_position_presentation"], True)
        self.assertIs(domains["assembly_frontend"]["all_input_refinement_proved"], False)
        registry["capability_layers"]["frontend"]["native_assembly_core"]["all_input_refinement_proved"] = True
        snapshots["docs/HIA_LANGUAGE_REGISTRY.json"] = types.SimpleNamespace(raw=wire(registry))
        with self.assertRaises(SelfhostBuildRejected): installed.capability_domains(snapshots)
