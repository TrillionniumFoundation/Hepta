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


class InstalledWord64OwnedSourceControls(unittest.TestCase):
    """Pure protocol/source controls; never construct an owner or map an image."""

    def setUp(self):
        self.entry_path = ROOT / "hepta/hia_installed_word64_workspace_owner.py"
        self.entry_source = self.entry_path.read_text(encoding="utf-8")
        self.entry_tree = ast.parse(self.entry_source)
        names = {
            "require", "digest", "wire", "same", "integer", "hash_value", "child_command",
            "validate_request", "validate_owner_terminal", "bind_current_child", "closed_output_names",
            "operation_output_names",
        }
        nodes = [node for node in self.entry_tree.body
                 if isinstance(node, ast.FunctionDef) and node.name in names]
        self.assertEqual({node.name for node in nodes}, names)
        constants = {}
        wanted = {"SCHEMA", "OPERATION_SCHEMA", "BINDING_SCHEMA", "CLEAN_ENV", "IMPLEMENTATION_FILES",
                  "MAX_OUTPUT_FILES", "MAX_CALLS", "NATIVE_SCHEMA"}
        for node in self.entry_tree.body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                name = node.targets[0].id
                if name in wanted:
                    constants[name] = ast.literal_eval(node.value)
                elif name == "FIXED_OUTPUT_FILES":
                    self.assertIsInstance(node.value, ast.Call)
                    self.assertEqual(ast.dump(node.value.func), ast.dump(ast.Name(id="frozenset", ctx=ast.Load())))
                    constants[name] = frozenset(ast.literal_eval(node.value.args[0]))
        self.assertEqual(set(constants), wanted | {"FIXED_OUTPUT_FILES"})
        import re
        self.ns = {"json": json, "sha256": sha256, "Path": Path, "re": re, "os": os,
                   "process_owner": types.SimpleNamespace(
                       SCHEMA="hepta.hia.selfhost-process-owner.v1", MAX_EVENTS=16384,
                       MAX_REQUEST_BYTES=262144), **constants}
        exec(compile(ast.Module(body=nodes, type_ignores=[]), str(self.entry_path), "exec"), self.ns)

    def fixture(self):
        folder = Path("/inert/owned")
        implementation = {name: {"path": "/inert/package/" + name, "bytes": 1,
                                "sha256": "3" * 64, "identity": [1] * 8}
                          for name in sorted(self.ns["IMPLEMENTATION_FILES"])}
        parent = {"pid": 20, "ppid": 10, "pgid": 20, "sid": 20, "start_ticks": 900}
        child = {"pid": 22, "ppid": 21, "pgid": 21, "sid": 21, "start_ticks": 902}
        supervisor = {"pid": 21, "ppid": 20, "pgid": 21, "sid": 21, "start_ticks": 901}
        request = {"schema": self.ns["SCHEMA"], "invocation": "1" * 32,
            "manifest": "/inert/installed/installed-m3-manifest.json", "manifest_sha256": "2" * 64,
            "selection": {"fixture": "unexecuted"}, "implementation": implementation,
            "workspace": {"name": "workspace.json", "bytes": 1, "sha256": "4" * 64},
            "entry": "f0", "directory_identity": [1, 2, 0o40700, 1000, 1000], "parent": parent,
            "boot": {"fixture": "unexecuted"},
            "interpreter": {"launch": "/inert/python"},
            "controller_deadline_ns": 180_000_000_000,
            "budgets": {"stage_seconds": 20, "cleanup_seconds": 3, "cpu_seconds": 10,
                        "address_space_bytes": 256 << 20, "stack_bytes": 8 << 20, "core_bytes": 0}}
        request_sha = self.ns["digest"](self.ns["wire"](request))
        process = {"schema": self.ns["process_owner"].SCHEMA,
            "command": self.ns["child_command"](request, request_sha, folder),
            "cwd": str(folder), "env": dict(self.ns["CLEAN_ENV"]),
            "stdout_path": str(folder / "child.stdout.raw"), "stderr_path": str(folder / "child.stderr.raw"),
            "receipt_path": str(folder / "owner.json"), "parent_pid": 20,
            "started_ns": 10_000_000_000, "deadline_ns": 30_000_000_000,
            "qualification_seconds": 20, "cleanup_seconds": 3, "implementation_sha256": "3" * 64}
        raw_owner = {"schema": self.ns["process_owner"].SCHEMA, "status": "OWNED_PROCESS_COMPLETED",
            "returncode": 0, "qualification_started": True, "subreaper_enabled": True,
            "timed_out": False, "exit_observed_before_deadline": True,
            "qualification_seconds": 20, "cleanup_seconds": 3, "event_overflow": False,
            "interrupted_signals": [], "parent_pid": 20, "supervisor_pid": 21, "qualification_pid": 22,
            "implementation_sha256": "3" * 64, "request_sha256": self.ns["digest"](self.ns["wire"](process)),
            "cleanup": {"complete": True, "observed_echild": True, "leader_reaped": True,
                        "deadline_exceeded": False, "errors": [], "remaining_direct_children": [],
                        "elapsed_ns": 1_000_000},
            "direct_and_adopted_children": [child],
            "events": [
                {"kind": "qualification_exit_observed", "pid": 22, "si_code": os.CLD_EXITED,
                 "si_status": 0, "monotonic_ns": 20_000_000_000},
                {"kind": "owned_child_reaped", "pid": 22, "start_ticks": 902, "returncode": 0,
                 "monotonic_ns": 20_000_100_000}]}
        owner = {**deepcopy(raw_owner), "supervisor_returncode": 0,
                 "receipt_sha256": self.ns["digest"](self.ns["wire"](raw_owner))}
        binding = {"schema": self.ns["BINDING_SCHEMA"], "invocation": request["invocation"],
            "request_sha256": request_sha, "process_request_sha256": owner["request_sha256"],
            "child": child, "supervisor": supervisor, "parent": parent, "boot": request["boot"],
            "implementation_sha256": "3" * 64,
            "installed_selection_sha256": self.ns["digest"](self.ns["wire"](request["selection"])),
            "started_ns": process["started_ns"], "deadline_ns": process["deadline_ns"],
            "actual_environment": dict(self.ns["CLEAN_ENV"])}
        return request, request_sha, process, raw_owner, owner, binding, types.SimpleNamespace(path=folder)

    def test_complete_inert_owner_protocol_requires_original_terminal_and_new_binding(self):
        request, pin, process, raw, owner, binding, directory = self.fixture()
        self.ns["validate_request"](request)
        self.ns["validate_owner_terminal"](owner, raw, process, request, pin, directory)
        self.assertEqual(self.ns["bind_current_child"](owner, process, binding, request, pin),
                         20_000_000_000)
        for field, value in (("status", "HOLD"), ("status", "UNKNOWN"),
                             ("status", "OWNER_UNCONFIRMED_HOLD"), ("timed_out", True),
                             ("exit_observed_before_deadline", False), ("event_overflow", True)):
            changed_raw, changed_owner = deepcopy(raw), deepcopy(owner)
            changed_raw[field] = changed_owner[field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                self.ns["validate_owner_terminal"](changed_owner, changed_raw, process, request, pin, directory)
        for field, value in (("complete", False), ("observed_echild", False),
                             ("leader_reaped", False), ("remaining_direct_children", [22]),
                             ("errors", ["unknown cleanup"]), ("deadline_exceeded", True)):
            changed_raw, changed_owner = deepcopy(raw), deepcopy(owner)
            changed_raw["cleanup"][field] = changed_owner["cleanup"][field] = value
            with self.subTest(cleanup=field), self.assertRaises(ValueError):
                self.ns["validate_owner_terminal"](changed_owner, changed_raw, process, request, pin, directory)

    def test_terminal_and_kernel_status_reject_boolean_or_float_substitution(self):
        request, pin, process, raw, owner, binding, directory = self.fixture()
        for field, value in (("returncode", False), ("returncode", 0.0),
                             ("qualification_seconds", 20.0), ("cleanup_seconds", 3.0),
                             ("parent_pid", 20.0), ("qualification_pid", 22.0)):
            changed_raw, changed_owner = deepcopy(raw), deepcopy(owner)
            changed_raw[field] = changed_owner[field] = value
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                self.ns["validate_owner_terminal"](changed_owner, changed_raw, process, request, pin, directory)
        for value in (False, 0.0, None):
            changed = deepcopy(owner)
            changed["supervisor_returncode"] = value
            with self.subTest(supervisor=value), self.assertRaises(ValueError):
                self.ns["validate_owner_terminal"](changed, raw, process, request, pin, directory)
        for key, value in (("si_status", False), ("si_code", float(os.CLD_EXITED)), ("pid", 22.0)):
            changed = deepcopy(owner)
            changed["events"][0][key] = value
            with self.subTest(kernel=key), self.assertRaises(ValueError):
                self.ns["bind_current_child"](changed, process, binding, request, pin)

    def test_request_rejects_budget_extension_new_domain_and_retyped_literals(self):
        request, *_rest = self.fixture()
        changes = (
            lambda row: row["budgets"].update(stage_seconds=21),
            lambda row: row["budgets"].update(cleanup_seconds=4),
            lambda row: row["budgets"].update(cpu_seconds=11),
            lambda row: row["budgets"].update(address_space_bytes=(257 << 20)),
            lambda row: row["budgets"].update(stack_bytes=(9 << 20)),
            lambda row: row.update(controller_deadline_ns=True),
            lambda row: row["workspace"].update(bytes=True),
            lambda row: row.update(entry="f-0"),
            lambda row: row.update(entry="f0\N{LATIN SMALL LETTER E WITH ACUTE}"),
            lambda row: row.update(ambient_owner_image="unreviewed"),
            lambda row: row["implementation"].pop(next(iter(row["implementation"]))),
        )
        for index, change in enumerate(changes):
            row = deepcopy(request)
            change(row)
            with self.subTest(change=index), self.assertRaises(ValueError):
                self.ns["validate_request"](row)

    def test_current_child_rejects_foreign_invocation_birth_deadline_or_incomplete_events(self):
        request, pin, process, _raw, owner, binding, _directory = self.fixture()
        changes = (
            lambda row: row.update(invocation="f" * 32),
            lambda row: row.update(request_sha256="f" * 64),
            lambda row: row.update(process_request_sha256="f" * 64),
            lambda row: row.update(installed_selection_sha256="f" * 64),
            lambda row: row["child"].update(start_ticks=903),
            lambda row: row["child"].update(ppid=30),
            lambda row: row["supervisor"].update(pid=30),
            lambda row: row.update(deadline_ns=process["deadline_ns"] + 1),
            lambda row: row["actual_environment"].update(HOME="/unreviewed"),
        )
        for index, change in enumerate(changes):
            row = deepcopy(binding)
            change(row)
            with self.subTest(change=index), self.assertRaises(ValueError):
                self.ns["bind_current_child"](owner, process, row, request, pin)
        for field, value in (("events", []), ("direct_and_adopted_children", [])):
            changed = deepcopy(owner)
            changed[field] = value
            with self.subTest(original=field), self.assertRaises(ValueError):
                self.ns["bind_current_child"](changed, process, binding, request, pin)

    def test_output_inventory_retains_every_original_call_and_product(self):
        names = self.ns["closed_output_names"](1, 4)
        self.assertEqual(len(names), 43)
        for index in range(4):
            for suffix in (".input.bin", ".request.json", ".observation.json"):
                self.assertIn("call-%03d%s" % (index, suffix), names)
            for role in ("output", "workspace"):
                self.assertIn("owned-workspace-%03d-%s.bin" % (index, role), names)
        self.assertEqual(len(self.ns["closed_output_names"](64, 130)), 862)
        self.assertNotIn("admission.json", names)
        for modules, count in ((0, 2), (65, 132), (1, 5), (True, 4), (1, 4.0)):
            with self.subTest(modules=modules, calls=count), self.assertRaises(ValueError):
                self.ns["closed_output_names"](modules, count)

    def test_packaged_original_owner_and_parent_reconciliation_keep_original_bodies(self):
        self.assertEqual((ROOT / "hepta/hia_word64_workspace_process_owner.py").read_bytes(),
                         (ROOT / "tools/hia_selfhost_process_owner.py").read_bytes())
        def function(source, name):
            tree = ast.parse(source)
            return next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == name)
        packaged = (ROOT / "hepta/hia_word64_workspace_products.py").read_text(encoding="utf-8")
        original = (ROOT / "experiments/hia_compiler_modules_v5_workspace/compile_workspace.py").read_text(encoding="utf-8")
        self.assertEqual(ast.dump(function(packaged, "reconcile_mutable_files"), include_attributes=False),
                         ast.dump(function(original, "reconcile_mutable_files"), include_attributes=False))
        restored = packaged.replace("from .hia_word64_workspace_protocol import (",
                                    "from .word64_workspace_protocol import (").replace(
                                    "from .hia_word64_workspace_pipeline import expected_packet",
                                    "from .word64_pipeline import expected_packet")
        original = (ROOT / "experiments/hia_word64_consumers/word64_products.py").read_text(encoding="utf-8")
        self.assertEqual(ast.dump(function(restored, "reconcile_compiled_result"), include_attributes=False),
                         ast.dump(function(original, "reconcile_compiled_result"), include_attributes=False))

    def test_mapping_and_guarded_invoke_require_the_fresh_exact_context(self):
        tree = ast.parse((ROOT / "hepta/hia_word64_workspace_owned.py").read_text(encoding="utf-8"))
        owner = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "SourceBuiltOwner")
        methods = {node.name: node for node in owner.body if isinstance(node, ast.FunctionDef)}
        constructor = methods["__init__"]
        calls = sorted((node for node in ast.walk(constructor) if isinstance(node, ast.Call)),
                       key=lambda node: (node.lineno, node.col_offset))
        checks = [node for node in calls if isinstance(node.func, ast.Attribute)
                  and isinstance(node.func.value, ast.Name) and node.func.value.id == "context" and node.func.attr == "check"]
        maps = [node for node in calls if isinstance(node.func, ast.Name) and node.func.id == "NativeHiaJsonImage"]
        self.assertEqual(len(checks), 2)
        self.assertEqual(len(maps), 1)
        self.assertLess(checks[0].lineno, maps[0].lineno)
        self.assertLess(maps[0].lineno, checks[1].lineno)
        self.assertEqual(sum(isinstance(node, ast.Name) and node.id == "_OwnedInvocationContext"
                             for node in ast.walk(constructor)), 1)
        invoke = methods["invoke"]
        self.assertEqual(sum(isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                             and node.func.attr == "check" for node in ast.walk(invoke)), 2)
        self.assertTrue(any(isinstance(node, ast.Try) and node.finalbody for node in ast.walk(invoke)))
        copied = deepcopy(methods["_invoke_guarded_original"])
        copied.name = "invoke"
        original_tree = ast.parse((ROOT / "experiments/hia_compiler_modules_v5_workspace/owned_native.py").read_text())
        original_class = next(node for node in original_tree.body
                              if isinstance(node, ast.ClassDef) and node.name == "OwnedFlatCompiler")
        original = next(node for node in original_class.body if isinstance(node, ast.FunctionDef) and node.name == "invoke")
        self.assertEqual(ast.dump(copied, include_attributes=False), ast.dump(original, include_attributes=False))

    def test_parent_gate_precedes_all_mutable_reads_and_no_retry_or_target_entry_exists(self):
        parent = next(node for node in self.entry_tree.body
                      if isinstance(node, ast.FunctionDef) and node.name == "compile_in_owned_process")
        calls = sorted((node for node in ast.walk(parent) if isinstance(node, ast.Call)),
                       key=lambda node: (node.lineno, node.col_offset))
        def named(name):
            return [node for node in calls if isinstance(node.func, ast.Name) and node.func.id == name]
        launch = [node for node in calls if isinstance(node.func, ast.Attribute) and node.func.attr == "run_owned"]
        self.assertEqual(len(launch), 1)
        gate, binding, reconcile = (named(name)[0] for name in
                                   ("validate_owner_terminal", "bind_current_child", "reconcile_current"))
        self.assertLess(launch[0].lineno, gate.lineno)
        self.assertLess(gate.lineno, binding.lineno)
        self.assertLess(binding.lineno, reconcile.lineno)
        prior_reads = [ast.get_source_segment(self.entry_source, node) for node in calls
                       if isinstance(node.func, ast.Attribute) and node.func.attr == "capture_file"
                       and launch[0].lineno < node.lineno < gate.lineno]
        self.assertEqual(len(prior_reads), 2)
        self.assertIn('"owner.json"', prior_reads[0])
        self.assertIn('"owner.json.request.json"', prior_reads[1])
        self.assertFalse(any(isinstance(node, ast.Call) and isinstance(node.func, ast.Attribute)
                             and node.func.attr == "_entry" for node in ast.walk(self.entry_tree)))
        arguments = {item.arg: ast.literal_eval(item.value) for item in launch[0].keywords
                     if item.arg in ("qualification_seconds", "cleanup_seconds")}
        self.assertEqual(arguments, {"qualification_seconds": 20, "cleanup_seconds": 3})

    def test_child_retains_original_resource_limits_and_package_only_imports(self):
        child = next(node for node in self.entry_tree.body
                     if isinstance(node, ast.FunctionDef) and node.name == "child")
        limits = [node for node in child.body if isinstance(node, ast.Expr)
                  and isinstance(node.value, ast.Call) and isinstance(node.value.func, ast.Attribute)
                  and node.value.func.attr == "setrlimit"]
        self.assertEqual([node.value.args[0].attr for node in limits],
                         ["RLIMIT_CORE", "RLIMIT_CPU", "RLIMIT_AS", "RLIMIT_STACK"])
        expected = ast.parse(
            "resource.setrlimit(resource.RLIMIT_CORE, (0, 0))\n"
            "resource.setrlimit(resource.RLIMIT_CPU, (10, 10))\n"
            "resource.setrlimit(resource.RLIMIT_AS, (256 << 20, 256 << 20))\n"
            "resource.setrlimit(resource.RLIMIT_STACK, (8 << 20, 8 << 20))\n")
        self.assertEqual([ast.dump(node, include_attributes=False) for node in limits],
                         [ast.dump(node, include_attributes=False) for node in expected.body])
        for name in self.ns["IMPLEMENTATION_FILES"]:
            source = (ROOT / name).read_text(encoding="utf-8")
            for node in ast.walk(ast.parse(source)):
                modules = ([node.module] if isinstance(node, ast.ImportFrom)
                           else [alias.name for alias in node.names] if isinstance(node, ast.Import) else [])
                self.assertFalse(any(module and (module == "tools" or module.startswith("tools.")
                                     or module == "experiments" or module.startswith("experiments."))
                                     for module in modules), name)
        bootstrap = self.entry_source.split("from .hia_installed_m3_core_producer", 1)[0]
        self.assertIn('sys.path.insert(0, str(package.parent))', bootstrap)
        self.assertIn('not (package.parent / "pyproject.toml").exists()', bootstrap)
        self.assertIn('sys.flags.isolated and sys.flags.no_site and sys.dont_write_bytecode', bootstrap)

    def test_fresh_context_rejects_nonfresh_process_role_deadline_and_changed_request(self):
        request, _pin, process, _raw, _owner, binding, _directory = self.fixture()
        context_node = next(node for node in self.entry_tree.body
                            if isinstance(node, ast.ClassDef) and node.name == "_OwnedInvocationContext")
        class InertView:
            _selection = object()
        view = InertView()
        folder = Path.cwd()
        request_raw, process_raw = self.ns["wire"](request), self.ns["wire"](process)
        captures = {"request.json": request_raw, "owner.json.request.json": process_raw}
        directory = types.SimpleNamespace(path=folder, check=lambda: None,
            capture_file=lambda path, limit: types.SimpleNamespace(raw=captures[path.name]))
        token = object()
        ns = {**self.ns, "_CONTEXT_TOKEN": token, "InstalledM3FourRoleView": InertView,
              "MAX_REQUEST_BYTES": 1 << 20,
              "threading": types.SimpleNamespace(get_ident=lambda: 7),
              "time": types.SimpleNamespace(monotonic_ns=lambda: 15_000_000_000),
              "os": types.SimpleNamespace(getpid=lambda: 22, getppid=lambda: 21,
                                         environ=dict(self.ns["CLEAN_ENV"])),
              "process_identity": lambda pid: deepcopy(binding["child"] if pid == 22 else binding["supervisor"]),
              "boot_and_namespace": lambda: deepcopy(request["boot"]),
              "check_loaded_package": lambda _selection: None,
              "ROLES": ("graph", "frontend", "object", "linker")}
        # Only this source predicate is exercised; the live /proc/installation
        # admission is intentionally not simulated or claimed by this fixture.
        ns["decode"] = json.loads
        exec(compile(ast.Module(body=[context_node], type_ignores=[]), str(self.entry_path), "exec"), ns)
        constructor = ns["_OwnedInvocationContext"]
        with self.assertRaises(ValueError):
            constructor(object(), view=view, directory=directory, request=request,
                        request_raw=request_raw, process_raw=process_raw, binding=deepcopy(binding))
        def fresh():
            return constructor(token, view=view, directory=directory, request=request,
                request_raw=request_raw, process_raw=process_raw, binding=deepcopy(binding))
        fresh().check(view, folder, "graph")
        for attribute, value in (("active", False), ("pid", 23), ("thread", 8),
                                 ("deadline_ns", 15_000_000_000)):
            context = fresh()
            setattr(context, attribute, value)
            with self.subTest(attribute=attribute), self.assertRaises(ValueError):
                context.check(view, folder, "graph")
        with self.assertRaises(ValueError): fresh().check(InertView(), folder, "graph")
        with self.assertRaises(ValueError): fresh().check(view, folder, "foreign-owner")
        context = fresh()
        context.binding["supervisor"]["start_ticks"] += 1
        with self.assertRaises(ValueError): context.check(view, folder, "graph")
        captures["request.json"] = request_raw + b" "
        with self.assertRaises(ValueError): fresh().check(view, folder, "graph")

    def test_missing_extra_output_and_forged_native_record_refuse_before_product_reads(self):
        request, pin, process, _raw, _owner, binding, _directory = self.fixture()
        function = next(node for node in self.entry_tree.body
                        if isinstance(node, ast.FunctionDef) and node.name == "reconcile_current")
        ns = {**self.ns, "__package__": "hepta"}
        exec(compile(ast.Module(body=[function], type_ignores=[]), str(self.entry_path), "exec"), ns)
        native = {"schema": ns["NATIVE_SCHEMA"], "status": "RETURNED_AWAITING_PARENT_ADMISSION",
            "request_sha256": pin, "process_binding_sha256": ns["digest"](ns["wire"](binding)),
            "source_unchanged": True, "target_executed": False, "ordinary_Worker_or_MCP_admission": False,
            "selection": request["selection"], "observations": [{}, {}, {}, {}],
            "completed_native_calls": 4, "result": {"modules": [{}]}}
        expected = ns["closed_output_names"](1, 4)
        def no_read(*_args, **_kwargs):
            raise AssertionError("negative admission reached a mutable product read")
        for names in (expected - {"graph.result.bin"}, expected | {"unlisted-output.bin"}):
            directory = types.SimpleNamespace(names=lambda: names, capture_file=no_read)
            with self.subTest(inventory=names - expected), self.assertRaises(ValueError):
                ns["reconcile_current"](directory, native, binding, process, 20_000_000_000, request, b"x")
        for key, value in (("status", "PASS"), ("source_unchanged", 1),
                           ("completed_native_calls", True), ("request_sha256", "f" * 64),
                           ("process_binding_sha256", "f" * 64), ("target_executed", True)):
            forged = deepcopy(native)
            forged[key] = value
            directory = types.SimpleNamespace(names=lambda: expected, capture_file=no_read)
            with self.subTest(field=key), self.assertRaises(ValueError):
                ns["reconcile_current"](directory, forged, binding, process, 20_000_000_000, request, b"x")

    def test_wrong_source_image_foreign_role_or_process_is_refused_without_mapping(self):
        import threading
        source = (ROOT / "hepta/hia_installed_word64_owner_view.py").read_text(encoding="utf-8")
        tree = ast.parse(source)
        view = next(node for node in tree.body if isinstance(node, ast.ClassDef) and node.name == "InstalledM3FourRoleView")
        method = next(node for node in view.body if isinstance(node, ast.FunctionDef) and node.name == "_image_for_owner")
        specification = next(node for node in tree.body if isinstance(node, ast.FunctionDef) and node.name == "owner_specs")
        rows = next(ast.literal_eval(node.value) for node in tree.body if isinstance(node, ast.Assign)
                    and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name)
                    and node.targets[0].id == "M3_OWNER_ROWS")
        ns = {**self.ns, "os": os, "threading": threading,
              "M3_OWNER_ROWS": rows, "ROLES": ("graph", "frontend", "object", "linker")}
        exec(compile(ast.Module(body=[specification, method], type_ignores=[]), str(self.entry_path), "exec"), ns)
        specifications = ns["owner_specs"]()
        collect = next(node for node in view.body
                       if isinstance(node, ast.FunctionDef) and node.name == "_collect")
        source_guards = [node for node in ast.walk(collect) if isinstance(node, ast.Expr)
                         and isinstance(node.value, ast.Call)
                         and isinstance(node.value.func, ast.Name)
                         and node.value.func.id == "require"
                         and "installed M3 role image or original/current source bytes differ" in
                             ast.get_source_segment(source, node)]
        self.assertEqual(len(source_guards), 1)
        source_guard = compile(ast.Module(body=source_guards, type_ignores=[]), str(self.entry_path), "exec")
        for role, spec in specifications.items():
            bad_source = types.SimpleNamespace(raw=b"not-the-fixed-current-M3-role-source")
            self.assertNotEqual(self.ns["digest"](bad_source.raw), spec["source_sha256"])
            with self.subTest(source_role=role), self.assertRaises(ValueError):
                # The original source guard refuses before it can access any
                # image, selection or historical native observation.
                exec(source_guard, {**ns, "source": bad_source, "spec": spec, "role": role})
            fixture = types.SimpleNamespace(_owner=(os.getpid(), threading.get_ident()),
                _images={role: b"x" * spec["bytes"]})
            with self.subTest(role=role), self.assertRaises(ValueError):
                ns["_image_for_owner"](fixture, role)
        fixture = types.SimpleNamespace(_owner=(os.getpid(), threading.get_ident()), _images={})
        with self.assertRaises(ValueError): ns["_image_for_owner"](fixture, "foreign-owner")
        fixture._owner = (os.getpid() + 1, threading.get_ident())
        with self.assertRaises(ValueError): ns["_image_for_owner"](fixture, "graph")



class InstalledWord64FreshControllerSourceControls(unittest.TestCase):
    """Source and inert protocol checks; no owner, native image or child is run."""

    def setUp(self):
        import re
        self.sources = {}
        for name in ("owner", "bridge", "selection", "agent"):
            path = ROOT / ("hepta/hia_installed_word64_workspace_" + name + ".py")
            self.sources[name] = path.read_text(encoding="utf-8")
        for name in ("pipeline", "products"):
            self.sources[name] = (ROOT / ("hepta/hia_word64_workspace_" + name + ".py")).read_text(encoding="utf-8")
        self.trees = {name: ast.parse(source) for name, source in self.sources.items()}
        self.ns = {"json": json, "sha256": sha256, "Path": Path, "re": re, "os": os}
        self.functions("owner", ("require", "digest", "wire", "same", "integer", "hash_value", "decode"), self.ns)
        self.ns.update(
            PROFILE="installed-module-m3-word64-workspace-elf-v1",
            SCHEMA="hepta.audit.installed-word64-controller-request.v1",
            BINDING_SCHEMA="hepta.audit.installed-word64-controller-child.v1",
            RESULT_SCHEMA="hepta.audit.installed-word64-controller-result.v1",
            ADMISSION_SCHEMA="hepta.audit.installed-word64-controller-admission.v1",
            MAX_CONTROLLER_FILES=14,
            agent_wire=self.ns["wire"],
        )
        # A deterministic inert wire callback is used only by this fixture.
        # Production must retain its original AgentStore wire import.
        imports = [node for node in self.trees["bridge"].body if isinstance(node, ast.ImportFrom)
                   and node.module == "hia_agent_store"]
        self.assertEqual([(item.name, item.asname) for node in imports for item in node.names],
                         [("wire", "agent_wire")])
        constants = next(node for node in self.trees["bridge"].body
                         if isinstance(node, ast.Assign) and len(node.targets) == 1
                         and isinstance(node.targets[0], ast.Name) and node.targets[0].id == "CONTROLLER_FILES")
        self.ns["CONTROLLER_FILES"] = frozenset(ast.literal_eval(constants.value.args[0]))
        self.functions("bridge", ("_original_worker", "_payload_binding", "validate_request"), self.ns)

        retention_constants = {}
        for source_name, constant_name in (("bridge", "MAX_RETAINED_BYTES"),
                                           ("agent", "MAX_ORIGINAL_CHUNK_BYTES"),
                                           ("agent", "RAW_SCHEMA")):
            value = next(node.value for node in self.trees[source_name].body
                         if isinstance(node, ast.Assign) and len(node.targets) == 1
                         and isinstance(node.targets[0], ast.Name) and node.targets[0].id == constant_name)
            if isinstance(value, ast.BinOp):
                self.assertIsInstance(value.op, ast.LShift)
                retention_constants[constant_name] = ast.literal_eval(value.left) << ast.literal_eval(value.right)
            else:
                retention_constants[constant_name] = ast.literal_eval(value)
        self.ns.update(bridge=types.SimpleNamespace(MAX_RETAINED_BYTES=retention_constants["MAX_RETAINED_BYTES"]),
                       MAX_ORIGINAL_CHUNK_BYTES=retention_constants["MAX_ORIGINAL_CHUNK_BYTES"],
                       RAW_SCHEMA=retention_constants["RAW_SCHEMA"])
        self.functions("agent", ("retained_originals_profile",), self.ns)

    def functions(self, source, names, namespace):
        nodes = [node for node in self.trees[source].body
                 if isinstance(node, ast.FunctionDef) and node.name in names]
        self.assertEqual({node.name for node in nodes}, set(names))
        exec(compile(ast.Module(body=nodes, type_ignores=[]), "<inert-" + source + ">", "exec"), namespace)

    def reference(self, raw, label="fixture"):
        return {"id": label, "sha256": self.ns["digest"](raw), "uri": "inert://" + label}

    def worker(self, tool, arguments):
        value = {"schema": "hia-agent-worker-request-v1", "tool": tool, "arguments": arguments,
                 "profile_sha256": "a" * 64, "catalog_sha256": "b" * 64}
        value["request_sha256"] = self.ns["digest"](self.ns["agent_wire"](value))
        return value

    def stamp_worker(self, value):
        value = deepcopy(value)
        value["request_sha256"] = self.ns["digest"](self.ns["agent_wire"](
            {key: item for key, item in value.items() if key != "request_sha256"}))
        return value

    def test_actual_import_source_and_verify_emit_candidate_bytes_are_bound(self):
        workspace, core = b"original-workspace", b"original-canonical-Core"
        context = self.reference(b"context", "context")
        imported = self.worker("hia_candidate", {"context": context, "change": {
            "kind": "import", "format": "core-workspace-json.v1",
            "source": self.reference(workspace, "workspace")}})
        self.ns["_payload_binding"](imported, workspace)
        with self.assertRaises(ValueError):
            self.ns["_payload_binding"](imported, workspace + b"substitution")
        for tool in ("hia_verify", "hia_emit"):
            value = self.worker(tool, {"context": context, "candidate": self.reference(core, "candidate")})
            self.ns["_payload_binding"](value, workspace, core, completed=True)
            with self.subTest(tool=tool), self.assertRaises(ValueError):
                self.ns["_payload_binding"](value, workspace, core + b"substitution", completed=True)
            with self.subTest(missing=tool), self.assertRaises(ValueError):
                self.ns["_payload_binding"](value, workspace, completed=True)
            for invalid in (None, True, {"sha256": self.ns["digest"](core)},
                            {**self.reference(core), "unreviewed": True}):
                altered = deepcopy(value)
                altered["arguments"]["candidate"] = invalid
                with self.subTest(reference=invalid), self.assertRaises(ValueError):
                    self.ns["_payload_binding"](altered, workspace, core, completed=True)
        with self.assertRaises(ValueError):
            self.ns["_payload_binding"](value, workspace)

    def test_original_worker_wire_is_closed_to_context_operation_and_exact_digest(self):
        context, core = self.reference(b"context"), b"canonical"
        value = self.worker("hia_verify", {"context": context, "candidate": self.reference(core),
            "subject": {"kind": "core"}, "claims": ["core_admission"]})
        raw = (json.dumps(value, indent=3) + "\n").encode()
        self.assertEqual(self.ns["_original_worker"](raw, context, "graph_admit"), value)
        for kind in ("extra", "digest", "context", "claim", "tool", "schema"):
            bad = deepcopy(value)
            if kind == "extra": bad["outer_deadline_ns"] = 180_000_000_000
            elif kind == "digest": bad["request_sha256"] = "f" * 64
            elif kind == "context": bad["arguments"]["context"] = self.reference(b"other-context")
            elif kind == "claim": bad["arguments"]["claims"] = ["lowering_refinement"]
            elif kind == "tool": bad["tool"] = "hia_evaluate"
            else: bad["schema"] = "invented-worker-schema"
            if kind != "digest": bad = self.stamp_worker(bad)
            with self.subTest(kind=kind), self.assertRaises(ValueError):
                self.ns["_original_worker"](self.ns["wire"](bad), context, "graph_admit")
        with self.assertRaises(ValueError):
            self.ns["_original_worker"](raw, context, "full_compile")

    def test_child_returning_and_actual_terminal_have_distinct_closed_inventories(self):
        import stat
        ns = {**self.ns, "stat": stat}
        ns["native"] = types.SimpleNamespace(_Directory=types.SimpleNamespace(
            name=lambda value: self.assertNotIn(value, ("", ".", ".."))))
        self.functions("bridge", ("controller_names",), ns)
        for full in (False, True):
            with self.subTest(full=full), tempfile.TemporaryDirectory() as temporary:
                path = Path(temporary)
                names = set(ns["CONTROLLER_FILES"]) - {"owner.json"}
                request = {"expected_core": {"fixture": True} if full else None}
                if full: names.add("expected-core.json")
                for name in names: (path / name).write_bytes(b"inert")
                (path / "native").mkdir(mode=0o700)
                fd = os.open(path, os.O_RDONLY | os.O_DIRECTORY)
                try:
                    directory = types.SimpleNamespace(fd=fd, check=lambda: None)
                    self.assertEqual(ns["controller_names"](directory, request, phase="child_returning"),
                                     frozenset(names | {"native"}))
                    with self.assertRaises(ValueError):
                        ns["controller_names"](directory, request, phase="worker_after_terminal")
                    (path / "owner.json").write_bytes(b"inert terminal")
                    ns["controller_names"](directory, request, phase="worker_after_terminal")
                    with self.assertRaises(ValueError):
                        ns["controller_names"](directory, request, phase="child_returning")
                    (path / "extra-output").write_bytes(b"inert")
                    with self.assertRaises(ValueError):
                        ns["controller_names"](directory, request, phase="worker_after_terminal")
                finally:
                    os.close(fd)

    def test_context_is_projected_once_without_an_outer_worker_deadline(self):
        created, start = 1_700_000_000_000_000_000, 2_000_000_000
        document = {"installation": {"literal": True}, "budget": {"max_total_wall_ms": 600000}}
        raw = self.ns["wire"](document)
        reference = self.reference(raw, "context")
        context = {**document, "ref": reference}
        calls = []
        row = {"sha256": reference["sha256"], "artifact": self.ns["wire"](reference),
               "created_ns": str(created)}
        database = types.SimpleNamespace(execute=lambda query, arguments:
            types.SimpleNamespace(fetchone=lambda: row))
        service = types.SimpleNamespace(identities={"literal": True},
            _remaining_ms=lambda value: (calls.append(value) or 35000),
            store=types.SimpleNamespace(db=database, get=lambda ref, kind: (raw, {})))
        ticks = iter((start, start + 5_000_000_000))
        ns = {**self.ns, "time": types.SimpleNamespace(
            monotonic_ns=lambda: next(ticks), time_ns=lambda: created + 100_000_000_000)}
        self.functions("bridge", ("project_context",), ns)
        projection, retained = ns["project_context"](service, context)
        self.assertEqual(retained, raw)
        self.assertEqual(calls, [context])
        self.assertEqual(projection["projected_deadline_ns"], start + 35_000_000_000)
        self.assertEqual(projection["context_deadline_epoch_ns"], created + 600_000_000_000)
        self.assertIs(projection["outer_Worker_deadline_available"], False)
        self.assertEqual(projection["deadline_scope"], "original-context-conservative-projection")
        service._remaining_ms = lambda _: True
        ns["time"].monotonic_ns = lambda: start
        with self.assertRaises(ValueError): ns["project_context"](service, context)
        service._remaining_ms = lambda _: 35000
        service.identities = {"literal": 1}
        with self.assertRaises(ValueError): ns["project_context"](service, context)

    def controller_fixture(self):
        folder = Path("/inert/controller")
        context_raw = self.ns["wire"]({"fixture": "original context"})
        reference = self.reference(context_raw, "context")
        projection = {"context_ref": reference, "context_artifact": reference,
            "context_bytes": len(context_raw), "context_sha256": reference["sha256"],
            "context_created_epoch_ns": 1_700_000_000_000_000_000,
            "context_deadline_epoch_ns": 1_700_000_600_000_000_000,
            "projection_started_monotonic_ns": 10_000_000_000,
            "remaining_ms_observed": 180000, "projected_deadline_ns": 190_000_000_000,
            "deadline_scope": "original-context-conservative-projection",
            "outer_Worker_deadline_available": False}
        worker = {"pid": 20, "ppid": 10, "pgid": 20, "sid": 20, "start_ticks": 900}
        child = {"pid": 22, "ppid": 21, "pgid": 21, "sid": 21, "start_ticks": 902}
        supervisor = {"pid": 21, "ppid": 20, "pgid": 21, "sid": 21, "start_ticks": 901}
        implementation = {name: {"path": "/inert/package/" + name, "sha256": "3" * 64}
            for name in ("hepta/hia_installed_word64_workspace_bridge.py",
                         "hepta/hia_word64_workspace_process_owner.py")}
        request = {"schema": self.ns["SCHEMA"], "invocation": "1" * 32, "operation": "graph_admit",
            "wrapper_path": "/inert/wrapper.json", "wrapper_sha256": "2" * 64,
            "selection": {"fixture": "unexecuted"}, "implementation": implementation,
            "workspace": {"name": "workspace.json", "bytes": 1, "sha256": self.ns["digest"](b"W")},
            "expected_core": None, "entry": "entry",
            "worker_request": {"name": "worker-request.original.json", "bytes": 1, "sha256": "4" * 64},
            "context": projection, "worker": worker, "boot": {"fixture": "unexecuted"},
            "interpreter": {"launch": "/inert/python"}, "directory_identity": [1, 2, 0o40700, 1000, 1000],
            "projected_deadline_ns": projection["projected_deadline_ns"], "controller_seconds": 60,
            "cleanup_seconds": 3, "context_deadline_epoch_ns": projection["context_deadline_epoch_ns"]}
        request_sha = self.ns["digest"](self.ns["wire"](request))
        ns = {**self.ns, "native": types.SimpleNamespace(MAX_REQUEST_BYTES=262144,
            CLEAN_ENV={"PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C",
                       "TZ": "UTC", "PYTHONDONTWRITEBYTECODE": "1"}),
            "process_owner": types.SimpleNamespace(SCHEMA="hepta.hia.selfhost-process-owner.v1",
                                                   MAX_EVENTS=16384, MAX_REQUEST_BYTES=262144)}
        self.functions("bridge", ("command", "_process_request", "_terminal"), ns)
        process = {"schema": ns["process_owner"].SCHEMA, "command": ns["command"](request, request_sha, folder),
            "cwd": str(folder), "env": dict(ns["native"].CLEAN_ENV),
            "stdout_path": str(folder / "controller.stdout.raw"), "stderr_path": str(folder / "controller.stderr.raw"),
            "receipt_path": str(folder / "owner.json"), "parent_pid": 20,
            "started_ns": 12_000_000_000, "deadline_ns": 72_000_000_000,
            "qualification_seconds": 60, "cleanup_seconds": 3, "implementation_sha256": "3" * 64}
        process_sha = self.ns["digest"](self.ns["wire"](process))
        binding = {"schema": self.ns["BINDING_SCHEMA"], "operation": request["operation"],
            "outer_request_sha256": request_sha, "process_request_sha256": process_sha,
            "worker_request_sha256": request["worker_request"]["sha256"],
            "context_ref": reference, "context_deadline_epoch_ns": request["context_deadline_epoch_ns"],
            "projected_deadline_ns": request["projected_deadline_ns"],
            "owned_controller_deadline_ns": process["deadline_ns"], "wrapper_sha256": request["wrapper_sha256"],
            "controller": child, "supervisor": supervisor, "worker": worker, "boot": request["boot"]}
        raw_owner = {"schema": ns["process_owner"].SCHEMA, "status": "OWNED_PROCESS_COMPLETED",
            "returncode": 0, "qualification_started": True, "subreaper_enabled": True,
            "timed_out": False, "exit_observed_before_deadline": True, "qualification_seconds": 60,
            "cleanup_seconds": 3, "event_overflow": False, "interrupted_signals": [],
            "request_sha256": process_sha, "implementation_sha256": "3" * 64,
            "parent_pid": 20, "supervisor_pid": 21, "qualification_pid": 22,
            "cleanup": {"complete": True, "observed_echild": True, "leader_reaped": True,
                "deadline_exceeded": False, "errors": [], "remaining_direct_children": [], "elapsed_ns": 1000},
            "direct_and_adopted_children": [child],
            "events": [{"kind": "qualification_exit_observed", "pid": 22, "si_code": os.CLD_EXITED,
                        "si_status": 0, "monotonic_ns": 70_000_000_000},
                       {"kind": "owned_child_reaped", "pid": 22, "start_ticks": 902, "returncode": 0}]}
        files = {"owner.json": self.ns["wire"](raw_owner), "owner.json.request.json": self.ns["wire"](process),
                 "controller-binding.json": self.ns["wire"](binding)}
        owner = {**deepcopy(raw_owner), "supervisor_returncode": 0,
                 "receipt_sha256": self.ns["digest"](files["owner.json"])}
        directory = types.SimpleNamespace(path=folder, capture_file=lambda path, limit:
            types.SimpleNamespace(raw=files[Path(path).name]))
        return ns, request, request_sha, process, binding, raw_owner, owner, files, directory

    def test_original_projection_rejects_renewed_extra_and_noninteger_deadlines(self):
        _, request, _, _, _, _, _, _, _ = self.controller_fixture()
        self.ns["validate_request"](request)
        for field, invalid in (("controller_seconds", True), ("controller_seconds", 60.0),
                               ("controller_seconds", 181), ("controller_seconds", 28),
                               ("cleanup_seconds", 3.0), ("projected_deadline_ns", True)):
            bad = deepcopy(request)
            bad[field] = invalid
            with self.subTest(field=field, invalid=invalid), self.assertRaises(ValueError):
                self.ns["validate_request"](bad)
        for field, invalid in (("remaining_ms_observed", True), ("context_bytes", True),
                               ("context_created_epoch_ns", 1.0),
                               ("outer_Worker_deadline_available", True)):
            bad = deepcopy(request)
            bad["context"][field] = invalid
            with self.subTest(projection=field), self.assertRaises(ValueError):
                self.ns["validate_request"](bad)
        bad = deepcopy(request)
        bad["context"]["projected_deadline_ns"] += 1
        bad["projected_deadline_ns"] += 1
        with self.assertRaises(ValueError): self.ns["validate_request"](bad)
        bad = deepcopy(request)
        bad["outer_Worker_deadline_ns"] = 120_000_000_000
        with self.assertRaises(ValueError): self.ns["validate_request"](bad)

    def test_actual_outer_kernel_terminal_and_cleanup_are_independently_required(self):
        ns, request, pin, process, binding, raw, owner, files, directory = self.controller_fixture()
        observed_binding, observed_request, exit_ns = ns["_terminal"](directory, request, pin, owner)
        self.assertEqual((observed_binding, observed_request, exit_ns), (binding, process, 70_000_000_000))
        cases = [("status", "UNKNOWN"), ("status", "OWNER_UNCONFIRMED_HOLD"),
                 ("returncode", False), ("returncode", 0.0), ("timed_out", True),
                 ("qualification_seconds", 60.0), ("event_overflow", True),
                 ("interrupted_signals", [15]), ("exit_observed_before_deadline", False)]
        for field, value in cases:
            changed = deepcopy(raw)
            changed[field] = value
            files["owner.json"] = self.ns["wire"](changed)
            returned = {**deepcopy(changed), "supervisor_returncode": 0,
                        "receipt_sha256": self.ns["digest"](files["owner.json"])}
            with self.subTest(field=field, value=value), self.assertRaises(ValueError):
                ns["_terminal"](directory, request, pin, returned)
        for field, value in (("complete", False), ("observed_echild", False), ("leader_reaped", False),
                             ("errors", ["unknown"]), ("remaining_direct_children", [22]),
                             ("elapsed_ns", 3_000_000_000)):
            changed = deepcopy(raw)
            changed["cleanup"][field] = value
            files["owner.json"] = self.ns["wire"](changed)
            returned = {**deepcopy(changed), "supervisor_returncode": 0,
                        "receipt_sha256": self.ns["digest"](files["owner.json"])}
            with self.subTest(cleanup=field), self.assertRaises(ValueError):
                ns["_terminal"](directory, request, pin, returned)
        for field, value in (("si_status", False), ("si_status", 1), ("si_code", float(os.CLD_EXITED)),
                             ("pid", 23), ("monotonic_ns", process["deadline_ns"])):
            changed = deepcopy(raw)
            changed["events"][0][field] = value
            files["owner.json"] = self.ns["wire"](changed)
            returned = {**deepcopy(changed), "supervisor_returncode": 0,
                        "receipt_sha256": self.ns["digest"](files["owner.json"])}
            with self.subTest(kernel=field, value=value), self.assertRaises(ValueError):
                ns["_terminal"](directory, request, pin, returned)
        files["owner.json"] = self.ns["wire"](raw)
        for invalid in (False, None, 0.0, 1):
            returned = {**owner, "supervisor_returncode": invalid}
            with self.subTest(supervisor=invalid), self.assertRaises(ValueError):
                ns["_terminal"](directory, request, pin, returned)

    def pipeline_inverse(self):
        source = self.sources["pipeline"]
        first = source.index("def _admit_graph_with_owner_factory(")
        last = source.index("def _compile_with_owner_factory(", first)
        inverse = source[:first] + source[last:]
        new_signature = ("def _compile_with_owner_factory(raw, entry, folder, transport, observations, "
                         "events, owner_factory, *, expected_canonical_core=None):")
        old_signature = ("def _compile_with_owner_factory(raw, entry, folder, transport, observations, "
                         "events, owner_factory):")
        guard = ('    if expected_canonical_core is not None:\n'
                 '        if type(expected_canonical_core) is not bytes or plan.canonical_core != expected_canonical_core:\n'
                 '            raise CompilationRefused("issued_core_binding", "fresh graph Core differs from the issued exact Core")\n')
        self.assertEqual(inverse.count(new_signature), 1)
        self.assertEqual(inverse.count(guard), 1)
        return inverse.replace(new_signature, old_signature).replace(guard, "")

    def test_graph_only_phase_and_full_pipeline_reverse_to_fixed_original_source(self):
        from hashlib import sha1
        inverse = self.pipeline_inverse().encode()
        self.assertEqual(sha1(b"blob " + str(len(inverse)).encode() + b"\0" + inverse).hexdigest(),
                         "fa75f8426cf3092038ed6e2711f2a3ab541aa151")
        source = self.sources["pipeline"]
        graph = next(node for node in self.trees["pipeline"].body
                     if isinstance(node, ast.FunctionDef) and node.name == "_admit_graph_with_owner_factory")
        full = next(node for node in self.trees["pipeline"].body
                    if isinstance(node, ast.FunctionDef) and node.name == "_compile_with_owner_factory")
        graph_text, full_text = ast.get_source_segment(source, graph), ast.get_source_segment(source, full)
        graph_body = graph_text[graph_text.index("    started = "):graph_text.index('    return {"schema"')]
        full_body = full_text[full_text.index("    started = "):full_text.index("    if expected_canonical_core")]
        full_body = full_body.replace(
            '    if set(native) != {"graph", "frontend", "object", "linker"}:\n        raise ValueError("four distinct selected owners required")',
            '    if set(native) != {"graph"}:\n        raise ValueError("the independently selected graph owner is required")')
        self.assertEqual(graph_body, full_body)
        calls = [node for node in ast.walk(graph) if isinstance(node, ast.Call)
                 and isinstance(node.func, ast.Attribute) and node.func.attr == "invoke"]
        self.assertEqual(len(calls), 1)
        self.assertEqual(ast.unparse(calls[0].func.value), "native['graph']")
        self.assertLess(full_text.index("plan.canonical_core != expected_canonical_core"),
                        full_text.index("for ordinal, module in enumerate(plan.modules)"))

    def test_generator_derives_the_exact_graph_prefix_and_preserves_legacy_defaults(self):
        path = ROOT / "experiments/hia_word64_consumers/generate_word64_workspace.py"
        source = path.read_text(encoding="utf-8")
        tree = ast.parse(source)
        helper = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                      and node.name == "_installed_graph_admission_source")
        def exact(value, before, after):
            self.assertEqual(value.count(before), 1)
            return value.replace(before, after)
        namespace = {"exact": exact}
        exec(compile(ast.Module(body=[helper], type_ignores=[]), str(path), "exec"), namespace)
        self.assertEqual(namespace[helper.name](self.pipeline_inverse()), self.sources["pipeline"])
        function = next(node for node in tree.body if isinstance(node, ast.FunctionDef)
                        and node.name == "package_pipeline_source")
        self.assertEqual(ast.unparse(function.body[-1]),
                         "return _installed_graph_admission_source(pipeline).encode()")
        with self.assertRaises(ValueError):
            namespace[helper.name](self.pipeline_inverse().replace("    objects, rows = [], []", "    changed = []"))

    def test_fresh_controller_and_worker_preserve_terminal_then_product_order(self):
        source = self.sources["bridge"]
        functions = {node.name: node for node in self.trees["bridge"].body if isinstance(node, ast.FunctionDef)}
        controller = ast.get_source_segment(source, functions["controller"])
        worker = ast.get_source_segment(source, functions["invoke"])
        self.assertLess(controller.index("native.admit_graph_in_owned_process("),
                        controller.index('_payload_binding(worker, inputs["workspace"]'))
        self.assertLess(controller.index("native.compile_in_owned_process("),
                        controller.index('_payload_binding(worker, inputs["workspace"]'))
        self.assertIn('phase="child_returning"', controller)
        self.assertNotIn('phase="worker_after_terminal"', controller)
        self.assertLess(worker.index("_payload_binding(original_worker, workspace, expected_core)"),
                        worker.index("process_owner.run_owned("))
        self.assertLess(worker.index("_terminal("), worker.index("native.review_completed_operation("))
        self.assertLess(worker.index("native.review_completed_operation("), worker.index("_retain_completed_files("))
        self.assertLess(worker.index("_retain_completed_files("),
                        worker.index('_payload_binding(original_worker, workspace, files["native/complete-core.json"]'))
        self.assertLess(worker.index('_payload_binding(original_worker, workspace, files["native/complete-core.json"]'),
                        worker.index('admission.update(status="OWNED_CONTROLLER_AND_NATIVE_ADMITTED_UNEXECUTED"'))
        retained = ast.get_source_segment(source, functions["_retain_completed_files"])
        self.assertEqual(retained.count('phase="worker_after_terminal"'), 2)
        self.assertNotIn('phase="child_returning"', retained)

    def test_all_previous_selections_and_active_empty_scope_remain_exclusive(self):
        tree = self.trees["selection"]
        selected = next(node for node in tree.body
                        if isinstance(node, ast.ClassDef) and node.name == "InstalledWord64Selection")
        method = next(node for node in selected.body
                      if isinstance(node, ast.FunctionDef) and node.name == "check_selection")
        guard = method.body[-1]
        self.assertIsInstance(guard, ast.Expr)
        names = ("selected_compiler_producer", "selected_hosted_scalar_producer",
                 "selected_typed_workspace_producer", "selected_complete_pipeline_producer",
                 "selected_scalar_call_execution")
        self.assertTrue(set(names) <= {node.func.id for node in ast.walk(guard)
                                      if isinstance(node, ast.Call) and isinstance(node.func, ast.Name)})
        current = object()
        ns = {**self.ns, "self": current, "_ACTIVE": types.SimpleNamespace(get=lambda: current),
              "native_helpers_identity": lambda: {}}
        ns.update({name: (lambda: None) for name in names})
        code = compile(ast.Module(body=[guard], type_ignores=[]), "<exclusive-selection>", "exec")
        exec(code, ns)
        for name in names:
            bad = {**ns, name: lambda: object()}
            with self.subTest(selection=name), self.assertRaises(ValueError): exec(code, bad)
        with self.assertRaises(ValueError):
            exec(code, {**ns, "native_helpers_identity": lambda: {"selected": "foreign"}})
        scope = next(node for node in tree.body
                     if isinstance(node, ast.FunctionDef) and node.name == "installed_word64_scope")
        admission = scope.body[1]
        self.assertIsInstance(admission, ast.Expr)
        code = compile(ast.Module(body=[admission], type_ignores=[]), "<empty-scope-refusal>", "exec")
        ns = {**self.ns, "profile": self.ns["PROFILE"], "_ACTIVE": types.SimpleNamespace(get=lambda: None),
              "native_helpers_scope_active": lambda: False, "os": types.SimpleNamespace(environ={})}
        exec(code, ns)
        with self.assertRaises(ValueError):
            exec(code, {**ns, "native_helpers_scope_active": lambda: True})

    def test_original_request_scope_keeps_identical_bytes_and_resets_on_failure(self):
        from contextvars import ContextVar
        raw = b'{   "original": "wire with preserved whitespace"  }\n'
        namespace = {**self.ns, "contextmanager": contextmanager,
            "_REQUEST": ContextVar("inert-original-wire", default=None),
            "selected_word64_workspace": lambda: object()}
        self.functions("selection", ("worker_request_scope", "original_worker_request"), namespace)
        with self.assertRaises(ValueError): namespace["original_worker_request"]()
        with namespace["worker_request_scope"](raw):
            self.assertIs(namespace["original_worker_request"](), raw)
            with self.assertRaises(ValueError):
                with namespace["worker_request_scope"](raw): self.fail("nested original scope entered")
            self.assertIs(namespace["original_worker_request"](), raw)
        with self.assertRaises(ValueError): namespace["original_worker_request"]()
        with self.assertRaisesRegex(ValueError, "inert failure"):
            with namespace["worker_request_scope"](raw): raise ValueError("inert failure")
        self.assertIsNone(namespace["_REQUEST"].get())

    def test_discovery_has_six_explicit_compile_only_bodies_and_original_limits(self):
        constants = {}
        for node in self.trees["selection"].body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                if node.targets[0].id in ("PROFILE", "TARGET", "ENTRY_PROTOCOL", "SCOPE", "BUDGETS"):
                    if node.targets[0].id == "BUDGETS":
                        self.assertIsInstance(node.value, ast.Dict)
                        constants["BUDGETS"] = {}
                        for key, value in zip(node.value.keys, node.value.values, strict=True):
                            if isinstance(value, ast.BinOp):
                                self.assertIsInstance(value.op, ast.LShift)
                                number = ast.literal_eval(value.left) << ast.literal_eval(value.right)
                            else:
                                number = ast.literal_eval(value)
                            self.assertIs(type(number), int)
                            constants["BUDGETS"][ast.literal_eval(key)] = number
                    else:
                        constants[node.targets[0].id] = ast.literal_eval(node.value)
        service = types.SimpleNamespace(identities={"inert": True}, catalog_sha256="a" * 64)
        namespace = {"__package__": "hepta", **self.ns, **constants, "check_current": lambda service:
            types.SimpleNamespace(description=lambda: {"codegen_backend": "inert-selected-word64",
                "assembly_workspace_frontend": {"fixture": "source-only"}})}
        self.functions("agent", ("profile_bodies", "selection_fields", "discovery_examples"), namespace)
        bodies = namespace["profile_bodies"](service)
        self.assertEqual(set(bodies), {"compiler", "target", "backend", "validation", "lowering", "plan"})
        self.assertEqual(bodies["validation"]["supported_claims"], ["core_admission"])
        self.assertIs(bodies["plan"]["supported"], False)
        self.assertIs(bodies["backend"]["target_execution_enabled"], False)
        self.assertIs(bodies["backend"]["native_Core_helper_called"], False)
        self.assertTrue(all(value is False for value in constants["SCOPE"].values()))
        self.assertEqual(constants["ENTRY_PROTOCOL"]["parameters"], ["readbuf", "mutbuf", "mutbuf"])
        self.assertEqual(constants["BUDGETS"], {
            "native_stage_seconds": 20, "native_cleanup_seconds": 3,
            "native_cpu_seconds": 10, "native_address_space_bytes": 256 << 20,
            "native_stack_bytes": 8 << 20, "native_core_bytes": 0,
            "external_Worker_seconds": 120, "external_transport_seconds": 180})
        example = namespace["discovery_examples"]()
        self.assertIs(example["examples_admitted_or_executed"], False)
        self.assertIs(example["generated_target_execution"], False)
        self.assertIs(example["graph_admission_calls_frontend_object_or_linker"], False)
        self.assertEqual(set(namespace["selection_fields"](service)),
                         {"word64_workspace_profile", "target_triple", "object_format"})

    def test_fresh_graph_evidence_is_separate_and_rebinds_the_original_verify_request(self):
        namespace = {**self.ns, "_require": self.ns["require"]}
        self.functions("agent", ("core_admission_evidence", "check_core_admission_evidence"), namespace)
        core, workspace = b"canonical-core", b"workspace"
        context = {"ref": self.reference(b"context")}
        info = {"fresh_graph_receipt": self.reference(b"new-graph"),
            "record": {"graph_receipt": self.reference(b"candidate-graph"),
                       "workspace": self.reference(workspace), "entry": "entry",
                       "installed_binding": {"current": "fixed"}},
            "binding_artifact": self.reference(b"binding"), "canonical": core,
            "candidate_ref": self.reference(core), "context": context,
            "workspace_raw": workspace, "_service": object()}
        request = self.worker("hia_verify", {"context": context["ref"],
            "candidate": info["candidate_ref"], "subject": {"kind": "core"},
            "claims": ["core_admission"], "base_program": None})
        observed = []
        def read(service, ref, context_ref, raw, entry, operation, *, canonical):
            observed.append((ref, context_ref, raw, entry, operation, canonical))
            return {"original_worker_request": request}
        namespace["_read_observation"] = read
        evidence = {"word64_workspace_admission": namespace["core_admission_evidence"](info)}
        namespace["check_core_admission_evidence"](evidence, info)
        self.assertEqual(observed, [(info["fresh_graph_receipt"], context["ref"],
                                     workspace, "entry", "graph_admit", core)])
        stale = deepcopy(evidence)
        stale["word64_workspace_admission"]["completed_graph_receipt"] = info["record"]["graph_receipt"]
        with self.assertRaises(ValueError): namespace["check_core_admission_evidence"](stale, info)
        for field, value in (("candidate", self.reference(b"other-core")),
                             ("context", self.reference(b"other-context")),
                             ("claims", ["lowering_refinement"]), ("subject", {"kind": "native_artifact"}),
                             ("base_program", self.reference(b"baseline"))):
            original = deepcopy(request["arguments"])
            request["arguments"][field] = value
            with self.subTest(field=field), self.assertRaises(ValueError):
                namespace["check_core_admission_evidence"](evidence, info)
            request["arguments"] = original

    def test_retained_replay_keeps_original_mutable_checks_without_live_custody_claim(self):
        functions = {node.name: node for node in self.trees["products"].body
                     if isinstance(node, ast.FunctionDef)}
        original = functions["reconcile_mutable_files"]
        retained = deepcopy(functions["reconcile_retained_mutable_records"])
        retained.name = original.name
        self.assertIsInstance(retained.body[0], ast.Expr)
        self.assertIsInstance(retained.body[0].value, ast.Constant)
        retained.body.pop(0)
        inventory = next(index for index, node in enumerate(original.body)
                         if isinstance(node, ast.Assign) and isinstance(node.targets[0], ast.Name)
                         and node.targets[0].id == "requests")
        self.assertEqual(ast.unparse(retained.body[inventory].targets[0]), "requests")
        retained.body[inventory] = deepcopy(original.body[inventory])
        self.assertEqual(ast.dump(retained, include_attributes=False), ast.dump(original, include_attributes=False))
        review = next(node for node in self.trees["agent"].body
                      if isinstance(node, ast.FunctionDef) and node.name == "_review_originals")
        names = {node.func.attr if isinstance(node.func, ast.Attribute) else node.func.id
                 for node in ast.walk(review) if isinstance(node, ast.Call)
                 and isinstance(node.func, (ast.Name, ast.Attribute))}
        self.assertFalse(names.intersection({"Popen", "run_owned", "invoke", "glob", "stat", "lstat", "mmap"}))
        source = ast.get_source_segment(self.sources["agent"], review)
        self.assertIn('"read_only_original_replay": True', source)
        self.assertIn('"new_process_observed": False', source)
        self.assertIn('"historical_inode_custody_restored": False', source)
        self.assertIn("bridge._payload_binding(original_worker, workspace, program.canonical_bytes, completed=True)", source)



    def test_actual_selected_capabilities_accepts_the_six_bodies_and_refuses_the_old_gap(self):
        from hepta.hia_language_registry import language_registry, selected_capabilities
        constants = {"PROFILE": self.ns["PROFILE"]}
        for node in self.trees["selection"].body:
            if isinstance(node, ast.Assign) and len(node.targets) == 1 and isinstance(node.targets[0], ast.Name):
                if node.targets[0].id in ("TARGET", "ENTRY_PROTOCOL", "SCOPE"):
                    constants[node.targets[0].id] = ast.literal_eval(node.value)
        service = types.SimpleNamespace(identities={"inert": True}, catalog_sha256="a" * 64)
        namespace = {**self.ns, **constants, "check_current": lambda service:
            types.SimpleNamespace(description=lambda: {"codegen_backend": "inert-selected-word64",
                "assembly_workspace_frontend": {"fixture": "source-only"}})}
        self.functions("agent", ("profile_bodies",), namespace)
        bodies = namespace["profile_bodies"](service)
        # Retain this original control for the earlier Core-only issued payload.
        # The separately selected assembly projection has its own complete controls.
        self.assertEqual(bodies["backend"].pop("candidate_import_formats"),
                         ["core-workspace-json.v1", "hia-asm-workspace.v1"])
        self.assertEqual(bodies["backend"].pop("assembly_workspace_frontend"),
                         {"fixture": "source-only"})
        self.assertEqual(set(bodies), {"compiler", "target", "backend", "validation", "lowering", "plan"})
        profiles = {name: "inert-profile-" + name for name in bodies}
        artifacts = {name: self.reference(self.ns["wire"](body), name) for name, body in bodies.items()}
        # Exercise the real issued-capability consumer and registry. Only its
        # native selectors are inert; no image, owner or generated target runs.
        with patch("hepta.hia_agent_assembly._native_assembly_selection", return_value=None) as assembly, \
             patch("hepta.hia_agent_assembly._native_assembly_renderer_selection", return_value=None) as renderer:
            registry = language_registry()
            capabilities = selected_capabilities(registry=registry, bodies=bodies,
                profiles=profiles, profile_artifacts=artifacts, target_execution_permitted=False)
            assembly.assert_called_once_with()
            renderer.assert_called_once_with()
            self.assertEqual(bodies["plan"]["supported_schemas"], [])
            self.assertEqual(capabilities["backend"]["machine_plan_schemas"], [])
            self.assertIsNone(capabilities["backend"]["machine_plan_target"])
            self.assertEqual(capabilities["frontend"]["source_formats"], ["core-workspace-json.v1"])
            self.assertEqual(capabilities["compiler"]["backend"], bodies["compiler"]["backend"])
            self.assertEqual(capabilities["backend"]["target"], bodies["target"]["triple"])
            self.assertEqual(capabilities["proof"]["validation"]["declaration"]["core_admission"],
                             bodies["validation"]["core_admission"])
            self.assertIs(capabilities["execution"]["selected_profile_permits_target_execution"], False)
            self.assertIs(capabilities["execution"]["execution_authority_granted"], False)
            self.assertIs(capabilities["frontend"]["native_assembly_core_selected"], False)
            self.assertIs(capabilities["frontend"]["native_assembly_renderer_selected"], False)
            previous = deepcopy(bodies)
            del previous["plan"]["supported_schemas"]
            with self.assertRaisesRegex(KeyError, "supported_schemas"):
                selected_capabilities(registry=registry, bodies=previous,
                    profiles=profiles, profile_artifacts=artifacts, target_execution_permitted=False)
            foreign = deepcopy(bodies)
            foreign["backend"]["candidate_import_format"] = "unregistered-word64-format"
            with self.assertRaisesRegex(RuntimeError, "MCP import contract"):
                selected_capabilities(registry=registry, bodies=foreign,
                    profiles=profiles, profile_artifacts=artifacts, target_execution_permitted=False)


class InstalledWord64WorkerRoutingControls(unittest.TestCase):
    """Inert Worker/Service boundaries; no owner process or image entry."""

    def test_explicit_word64_profile_uses_its_scope_and_reference_entry(self):
        from hepta import hia_agent_worker as worker
        from hepta import hia_installed_word64_workspace_selection as selection
        calls = []

        @contextmanager
        def chosen(profile, manifest, pin):
            calls.append(("enter", profile, manifest, pin))
            try:
                yield
            finally:
                calls.append(("leave",))

        with patch.object(selection, "installed_word64_scope", chosen), \
                patch.object(worker, "_reference_run", return_value=0) as reference, \
                patch("hepta.hia_native_helpers.native_helpers_scope",
                      side_effect=AssertionError("old helper route selected")):
            result = worker.main([
                "--selfhost-module-profile", selection.PROFILE,
                "--selfhost-compiler-manifest", "/inert-wrapper.json",
                "--selfhost-compiler-sha256", "1" * 64,
                "--installation-manifest",
            ])
        self.assertEqual(result, 0)
        self.assertEqual(reference.call_count, 1)
        self.assertEqual(calls, [
            ("enter", selection.PROFILE, "/inert-wrapper.json", "1" * 64), ("leave",)])

    def test_word64_partial_or_mixed_operator_configuration_never_enters_service(self):
        import io
        from contextlib import redirect_stderr
        from hepta import hia_agent_worker as worker
        from hepta import hia_installed_word64_workspace_selection as selection
        valid = ["--selfhost-module-profile", selection.PROFILE,
                 "--selfhost-compiler-manifest", "/inert-wrapper.json",
                 "--selfhost-compiler-sha256", "1" * 64, "--installation-manifest"]
        cases = [
            ["--selfhost-module-profile", selection.PROFILE, "--installation-manifest"],
            valid + ["--native-helpers-manifest", "/another-inert-manifest.json"],
            valid + ["--expected-native-helpers-sha256", "2" * 64],
            valid + ["--selfhost-delivery-profile", "unselected-delivery"],
            valid + ["--selfhost-execution-profile", "unselected-execution"],
        ]
        for argv in cases:
            with self.subTest(argv=argv), redirect_stderr(io.StringIO()), \
                    patch.object(selection, "installed_word64_scope",
                                 side_effect=AssertionError("mixed selection entered")) as scope, \
                    patch.object(worker, "_reference_run",
                                 side_effect=AssertionError("request entered")) as reference:
                self.assertEqual(worker.main(argv), 2)
                scope.assert_not_called()
                reference.assert_not_called()

    def _worker_wire_call(self, *, selected=True, fail_call=False, fail_scope=False):
        import io
        from hepta import hia_agent_worker as worker
        from hepta import hia_agent_service as service_module
        from hepta import hia_installed_word64_workspace_selection as selection
        from hepta.hia_agent_store import wire as agent_wire
        identities = {"worker_sha256": "a" * 64, "backend_sha256": "b" * 64,
                      "catalog_sha256": "c" * 64}
        request = {"schema": "hia-agent-worker-request-v1", "tool": "hia_describe",
                   "arguments": {}, "profile_sha256": "d" * 64,
                   "catalog_sha256": identities["catalog_sha256"]}
        request["request_sha256"] = sha256(agent_wire(request)).hexdigest()
        raw = (json.dumps(request, indent=3) + "\n").encode()
        self.assertNotEqual(raw, agent_wire(request))
        events, active = [], [False]

        @contextmanager
        def scoped(original):
            self.assertIs(original, raw_seen[0])
            self.assertEqual(original, raw)
            events.append(("scope_enter", original))
            if fail_scope:
                raise ValueError("inert scope refusal before service construction")
            active[0] = True
            try:
                yield
            finally:
                events.append(("scope_leave",))
                active[0] = False

        owner = self
        class Service:
            def __init__(self, state_root, *, artifact_roots):
                owner.assertEqual(active[0], selected)
                events.append(("construct",))
            def call(self, tool, arguments):
                owner.assertEqual(active[0], selected)
                owner.assertEqual((tool, arguments), ("hia_describe", {}))
                events.append(("call",))
                if fail_call:
                    raise ValueError("inert post-entry failure")
                return {"status": "completed", "result": {}}
            def close(self):
                owner.assertEqual(active[0], selected)
                events.append(("close",))

        raw_seen = [None]
        class Input:
            def read(self, maximum):
                owner.assertEqual(maximum, 8 * 1024 * 1024 + 1)
                raw_seen[0] = raw
                return raw

        output = io.BytesIO()
        args = types.SimpleNamespace(installation_manifest=False, request_json_stdin=True,
            state_root="/inert-state", artifact_root=[],
            expected_worker_sha256=None, expected_backend_sha256=None,
            expected_catalog_sha256=None)
        self.assertIsNone(os.environ.get("HEPTA_HIA_WORKER_REQUEST_MANIFEST"))
        with patch.object(worker, "installation_manifest", return_value=identities), \
                patch.object(selection, "selected_word64_workspace", return_value=object() if selected else None), \
                patch.object(selection, "worker_request_scope", scoped), \
                patch.object(service_module, "HIAAgentService", Service), \
                patch.object(worker.sys, "stdin", types.SimpleNamespace(buffer=Input())), \
                patch.object(worker.sys, "stdout", types.SimpleNamespace(buffer=output)):
            result = worker._reference_run(types.SimpleNamespace(error=lambda m: self.fail(m)), args)
        self.assertFalse(active[0])
        return result, json.loads(output.getvalue()), events, raw

    def test_original_worker_bytes_bind_construct_call_and_close(self):
        result, response, events, raw = self._worker_wire_call()
        self.assertEqual(result, 0)
        self.assertTrue(response["complete"])
        self.assertEqual(response["response"]["status"], "completed")
        self.assertEqual(events, [
            ("scope_enter", raw), ("construct",), ("call",), ("close",), ("scope_leave",)])

    def test_worker_unknown_and_preconstruction_refusal_keep_distinct_lifetimes(self):
        result, response, events, raw = self._worker_wire_call(fail_call=True)
        self.assertEqual(result, 0)
        self.assertEqual(response["response"]["error"]["code"], "E_HIA_REQUEST_UNKNOWN")
        self.assertEqual(response["response"]["error"]["retry_action"], "observe_original")
        self.assertEqual(events, [
            ("scope_enter", raw), ("construct",), ("call",), ("close",), ("scope_leave",)])
        result, response, events, raw = self._worker_wire_call(fail_scope=True)
        self.assertEqual(result, 0)
        self.assertNotEqual(response["response"]["error"]["code"], "E_HIA_REQUEST_UNKNOWN")
        self.assertEqual(events, [("scope_enter", raw)])

    def test_unselected_worker_preserves_the_original_service_lifetime(self):
        result, response, events, _ = self._worker_wire_call(selected=False)
        self.assertEqual(result, 0)
        self.assertTrue(response["complete"])
        self.assertEqual(events, [("construct",), ("call",), ("close",)])

    def test_public_word64_profile_matches_the_explicit_current_result_branch(self):
        from hepta.hia_agent_service import HIAAgentService
        from hepta import hia_installed_word64_workspace_agent as agent
        from hepta import hia_installed_word64_workspace_selection as selection
        from hepta.hia_agent_contract import catalog
        service = object.__new__(HIAAgentService)
        service.word64_workspace = object()
        fields = {"word64_workspace_profile": selection.PROFILE,
                  "target_triple": selection.TARGET, "object_format": "elf"}
        with patch.object(agent, "selection_fields", return_value=fields):
            private = service._selected_proof_fields()
            public = service._selected_proof_result_fields()
        self.assertEqual(private, fields)
        self.assertEqual(public, fields)
        for name in ("hia_verify", "hia_emit"):
            tool = next(t for t in catalog()[0]["tools"] if t["name"] == name)
            schema = tool["outputSchema"]["properties"]["result"]
            self.assertFalse(schema["additionalProperties"])
            self.assertTrue(set(public) <= set(schema["properties"]))
            self.assertEqual(schema["properties"]["word64_workspace_profile"], {"const": selection.PROFILE})
            self.assertEqual(len(schema["allOf"]), 1)
            branch = schema["allOf"][0]
            self.assertEqual(branch["if"], {"required": ["word64_workspace_profile"]})
            self.assertEqual(branch["then"]["required"],
                             ["word64_workspace_profile", "target_triple", "object_format"])
            self.assertEqual(branch["then"]["properties"]["target_triple"], {"const": selection.TARGET})
            self.assertEqual(branch["then"]["properties"]["object_format"], {"const": "elf"})
            self.assertNotIn("word64_workspace_profile", branch["else"]["properties"])
            self.assertNotIn("word64_workspace_profile", tool["inputSchema"]["properties"])

    def test_compile_only_selection_rejects_target_and_direct_emitter_paths(self):
        from hepta.hia_agent_service import HIAAgentService
        from hepta.hia_agent_store import AgentRejected
        service = object.__new__(HIAAgentService)
        service.word64_workspace = object()
        cases = [
            lambda: service._reject_hosted_execution(),
            lambda: service._observe_slot("inert-slot", lambda _: self.fail("slot read entered")),
            lambda: service._compile(None, "executable", None, 1),
            lambda: service._hia_verify({"subject": {"kind": "core"},
                                        "claims": ["lowering_refinement"], "base_program": None}),
            lambda: service._hia_verify({"subject": {"kind": "native_artifact"},
                                        "claims": ["core_admission"], "base_program": None}),
            lambda: service._hia_verify({"subject": {"kind": "core"},
                                        "claims": ["core_admission"], "base_program": {"id": "inert"}}),
        ]
        for operation in cases:
            with self.subTest(operation=operation), self.assertRaises(AgentRejected) as raised:
                operation()
            self.assertEqual(raised.exception.code, "E_HIA_WORD64_WORKSPACE_PROFILE")



class InstalledWord64RetainedChunkControls(unittest.TestCase):
    """Actual artifact-store round trips; no compiler, owner or image is run."""

    def setUp(self):
        from hepta import hia_installed_word64_workspace_agent as agent
        from hepta.hia_agent_store import AgentStore, AgentRejected
        self.agent, self.rejection = agent, AgentRejected
        self.temporary = tempfile.TemporaryDirectory()
        self.addCleanup(self.temporary.cleanup)
        self.store = AgentStore(Path(self.temporary.name) / "state")
        self.addCleanup(self.store.close)
        self.service = types.SimpleNamespace(store=self.store, identities={"inert_installation": True})
        self.context = self.store.json({"inert_context": True}, "inert-context")
        self.operation = "full_compile"

    def retain(self, files):
        reference = self.agent._retain(self.service, files, self.context, self.operation)
        value, _ = self.store.get_json(reference, kind="installed-word64-originals")
        return reference, value

    def load(self, reference):
        return self.agent._load(self.service, reference, self.context, self.operation)

    def publish_inventory(self, value):
        return self.store.json(value, "installed-word64-originals")

    def assert_preflight_rejects(self, value):
        reference = self.publish_inventory(value)
        with patch.object(self.store, "get", wraps=self.store.get) as reads:
            with self.assertRaises(self.rejection):
                self.load(reference)
        self.assertFalse(any(call.kwargs.get("kind") == "installed-word64-original-chunk"
                             for call in reads.call_args_list))

    def test_guarded_linker_workspace_over_public_read_limit_retains_every_byte(self):
        raw = b"0123456789abcdef" * (1 << 20) + b"G" * 64
        files = {"native/005-linker-workspace.bin": raw,
                 "controller.stderr": b"", "worker-request.original.json": b'{"inert":true}\n'}
        reference, value = self.retain(files)
        self.assertEqual(value["schema"], "hepta.hia.agent.installed-word64-originals.v2")
        self.assertEqual(value["chunk_byte_limit"], "1048576")
        self.assertEqual(self.agent.bridge.MAX_RETAINED_BYTES, 64 << 20)
        row = value["files"]["native/005-linker-workspace.bin"]
        self.assertEqual(len(row["chunks"]), 17)
        self.assertEqual(row["byte_length"], str(len(raw)))
        self.assertEqual(row["sha256"], sha256(raw).hexdigest())
        self.assertFalse(value["historical_inode_custody_restored"])
        retained_bytes = 0
        for name, record in value["files"].items():
            for chunk in record["chunks"]:
                payload, metadata = self.store.get(chunk["artifact"], kind="installed-word64-original-chunk")
                self.assertLessEqual(len(payload), 1 << 20)
                self.assertLessEqual(len(payload), 8 << 20)
                self.assertEqual(metadata["filename"], name)
                self.assertEqual(metadata["context"], self.context)
                retained_bytes += len(payload)
        self.assertEqual(retained_bytes, sum(map(len, files.values())))
        restored, original_inventory = self.load(reference)
        self.assertEqual(restored, files)
        self.assertEqual(original_inventory, value)

    def test_empty_and_exact_chunk_boundaries_have_one_canonical_inventory(self):
        lengths = (0, 1, (1 << 20) - 1, 1 << 20, (1 << 20) + 1)
        files = {str(size) + ".bin": b"x" * size for size in lengths}
        reference, value = self.retain(files)
        for size in lengths:
            chunks = value["files"][str(size) + ".bin"]["chunks"]
            self.assertEqual(len(chunks), max(1, (size + (1 << 20) - 1) // (1 << 20)))
            self.assertEqual(chunks[0]["offset"], "0")
            self.assertEqual(sum(int(chunk["byte_length"]) for chunk in chunks), size)
        self.assertEqual(value["files"]["0.bin"]["chunks"][0]["byte_length"], "0")
        self.assertEqual(self.load(reference)[0], files)

    def test_noncanonical_chunk_order_extents_and_numbers_refuse_before_raw_reads(self):
        _, value = self.retain({"native/output.bin": b"a" * ((1 << 20) + 1)})
        mutations = (
            ("missing", lambda row: row["chunks"].pop()),
            ("extra", lambda row: row["chunks"].append(deepcopy(row["chunks"][-1]))),
            ("reordered", lambda row: row["chunks"].reverse()),
            ("gap", lambda row: row["chunks"][1].update(offset=str((1 << 20) + 1))),
            ("overlap", lambda row: row["chunks"][1].update(offset="0")),
            ("boolean_offset", lambda row: row["chunks"][0].update(offset=False)),
            ("numeric_size", lambda row: row["chunks"][0].update(byte_length=1 << 20)),
            ("oversized_chunk", lambda row: row["chunks"][0].update(byte_length=str((1 << 20) + 1))),
            ("leading_zero", lambda row: row.update(byte_length="01048577")),
            ("boolean_length", lambda row: row.update(byte_length=True)),
            ("float_length", lambda row: row.update(byte_length=1048577.0)),
            ("negative_length", lambda row: row.update(byte_length="-1")),
            ("unicode_length", lambda row: row.update(byte_length="１")),
            ("unbounded_length", lambda row: row.update(byte_length="9" * 10000)),
            ("old_direct_artifact", lambda row: row.update(artifact=row["chunks"][0]["artifact"])),
            ("missing_chunk_hash", lambda row: row["chunks"][0].pop("sha256")),
            ("invalid_hash", lambda row: row.update(sha256="F" * 64)),
            ("reference_hash", lambda row: row["chunks"][0]["artifact"].update(sha256="f" * 64)),
            ("extra_reference_field", lambda row: row["chunks"][0]["artifact"].update(offset="0")),
        )
        for name, change in mutations:
            with self.subTest(name=name):
                bad = deepcopy(value)
                change(bad["files"]["native/output.bin"])
                self.assert_preflight_rejects(bad)

    def test_inventory_scope_version_and_chunk_limit_refuse_before_raw_reads(self):
        _, value = self.retain({"native/output.bin": b"original"})
        for field, changed in (
            ("schema", "hepta.hia.agent.installed-word64-originals.v1"),
            ("chunk_byte_limit", 1 << 20), ("chunk_byte_limit", str(8 << 20)),
            ("installation", {"other": True}), ("context", {"other": True}),
            ("operation", "graph_admit"), ("historical_inode_custody_restored", True),
        ):
            with self.subTest(field=field, changed=changed):
                bad = deepcopy(value)
                bad[field] = changed
                self.assert_preflight_rejects(bad)
        for name in ("../output.bin", "native/../output.bin", "native/", ""):
            with self.subTest(name=name):
                bad = deepcopy(value)
                bad["files"] = {name: bad["files"]["native/output.bin"]}
                self.assert_preflight_rejects(bad)

    def test_chunk_metadata_cannot_be_transferred_between_files_offsets_or_operations(self):
        _, value = self.retain({"native/output.bin": b"original"})
        original = value["files"]["native/output.bin"]["chunks"][0]
        raw, metadata = self.store.get(original["artifact"], kind="installed-word64-original-chunk")
        for field, replacement in (
            ("filename", "native/other.bin"), ("context", {"other": True}),
            ("operation", "graph_admit"), ("installation", {"other": True}),
            ("offset", "1"), ("byte_length", "1"), ("file_byte_length", "1"),
            ("file_sha256", "f" * 64),
        ):
            with self.subTest(field=field):
                bad = deepcopy(value)
                foreign = dict(metadata, **{field: replacement})
                reference = self.store.put(raw, "installed-word64-original-chunk", foreign)
                bad["files"]["native/output.bin"]["chunks"][0]["artifact"] = reference
                with self.assertRaisesRegex(self.rejection, "server custody metadata differ"):
                    self.load(self.publish_inventory(bad))
        wrong_kind = self.store.put(raw, "input", metadata)
        bad = deepcopy(value)
        bad["files"]["native/output.bin"]["chunks"][0]["artifact"] = wrong_kind
        with self.assertRaises(self.rejection) as caught:
            self.load(self.publish_inventory(bad))
        self.assertEqual(caught.exception.code, "E_HIA_ARTIFACT_AUTHORITY")

    def test_individually_valid_chunks_still_require_the_whole_original_digest(self):
        _, value = self.retain({"native/output.bin": b"a" * ((1 << 20) + 1)})
        row = value["files"]["native/output.bin"]
        row["sha256"] = "f" * 64
        for chunk in row["chunks"]:
            raw, metadata = self.store.get(chunk["artifact"], kind="installed-word64-original-chunk")
            metadata["file_sha256"] = row["sha256"]
            chunk["artifact"] = self.store.put(raw, "installed-word64-original-chunk", metadata)
        with self.assertRaisesRegex(self.rejection, "reconstructed original length or digest differs"):
            self.load(self.publish_inventory(value))

    def test_changed_retained_chunk_bytes_are_refused_by_actual_artifact_store(self):
        reference, value = self.retain({"native/output.bin": b"original"})
        chunk = value["files"]["native/output.bin"]["chunks"][0]
        path = self.store.artifacts / chunk["artifact"]["sha256"]
        path.chmod(0o600)
        path.write_bytes(b"modified")
        with self.assertRaises(self.rejection) as caught:
            self.load(reference)
        self.assertEqual(caught.exception.code, "E_HIA_ARTIFACT_CORRUPT")

    def test_all_source_files_are_admitted_before_any_chunk_is_written(self):
        for files in (
            {"a.bin": b"valid", "b.bin": bytearray(b"invalid")},
            {"a.bin": b"valid", 1: b"invalid"},
            {"a.bin": b"valid", "native/../bad.bin": b"invalid"},
        ):
            with self.subTest(files=tuple(files)):
                with patch.object(self.store, "put", wraps=self.store.put) as writes:
                    with self.assertRaises(self.rejection):
                        self.agent._retain(self.service, files, self.context, self.operation)
                    writes.assert_not_called()
        shared = b"x" * ((32 << 20) + 1)
        with patch.object(self.store, "put", wraps=self.store.put) as writes:
            with self.assertRaisesRegex(self.rejection, "retention exceeds its fixed bound"):
                self.agent._retain(self.service, {"a.bin": shared, "b.bin": shared},
                                   self.context, self.operation)
            writes.assert_not_called()

    def test_full_declared_aggregate_is_checked_before_any_original_allocation_or_read(self):
        _, base = self.retain({"native/a.bin": b"x" * (1 << 20)})
        seed = base["files"]["native/a.bin"]["chunks"][0]
        row = {"byte_length": str(40 << 20), "sha256": base["files"]["native/a.bin"]["sha256"],
               "chunks": [{**deepcopy(seed), "offset": str(index * (1 << 20))}
                          for index in range(40)]}
        value = deepcopy(base)
        value["files"] = {"native/a.bin": deepcopy(row), "native/b.bin": deepcopy(row)}
        self.assert_preflight_rejects(value)

    def test_discovery_supplies_complete_borrowed_word64_source_and_actual_capture_limits(self):
        example = self.agent.discovery_examples()
        limits = example["retained_originals"]
        self.assertEqual(limits["aggregate_byte_limit"], str(self.agent.bridge.MAX_RETAINED_BYTES))
        self.assertEqual(limits["chunk_byte_limit"], str(self.agent.MAX_ORIGINAL_CHUNK_BYTES))
        self.assertEqual(limits["schema"], self.agent.RAW_SCHEMA)
        self.assertTrue(limits["guarded_backing_capacity_included"])
        self.assertTrue(limits["duplicate_logical_files_counted"])
        self.assertTrue(limits["complete_actual_inventory_required"])
        self.assertTrue(limits["module_wire_lengths_affect_capture_capacity"])
        workspace = example["workspace"]
        self.assertEqual(example["change_format"], "core-workspace-json.v1")
        self.assertEqual(workspace["schema"], example["workspace_schema"])
        self.assertEqual(workspace["entry"], "app")
        self.assertEqual([module["core"]["module"] for module in workspace["modules"]], ["app", "word"])
        app, word = workspace["modules"]
        entry = app["core"]["functions"][0]
        self.assertEqual(entry["name"], example["workload"]["entry"])
        self.assertEqual([parameter["type"] for parameter in entry["params"]],
                         self.agent.ENTRY_PROTOCOL["parameters"])
        self.assertEqual(entry["returns"], self.agent.ENTRY_PROTOCOL["returns"])
        self.assertEqual(entry["effects"], self.agent.ENTRY_PROTOCOL["effects"])
        self.assertEqual(app["imports"], [{"alias": "copy_word", "module": "word", "symbol": "copy_word"}])
        self.assertEqual(word["exports"], ["copy_word"])
        operations = word["core"]["functions"][0]["blocks"][0]["ops"]
        self.assertEqual([operation["op"] for operation in operations],
                         ["const", "buffer.load.u64.le", "buffer.store.u64.le",
                          "buffer.store.u64.be", "const"])
        self.assertFalse(example["examples_admitted_or_executed"])
        self.assertFalse(example["generated_target_execution"])
        service = types.SimpleNamespace(identities={}, catalog_sha256="a" * 64)
        with patch.object(self.agent, "check_current", return_value=types.SimpleNamespace(
                description=lambda: {"codegen_backend": "inert",
                                     "assembly_workspace_frontend": {"fixture": "source-only"}})):
            backend = self.agent.profile_bodies(service)["backend"]
        self.assertEqual(backend["retained_originals"], limits)
        self.assertEqual(backend["workspace_modules"], 64)
        self.assertEqual(backend["workspace_modules_bound_kind"], "graph-syntax-upper-bound")
        # The next caller receives fresh source data, not mutations made by this caller.
        workspace["modules"].clear()
        self.assertEqual(len(self.agent.discovery_examples()["workspace"]["modules"]), 2)
