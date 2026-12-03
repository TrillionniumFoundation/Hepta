"""Strict caller-domain and physical custody controls, never cold qualification.

The Core caller controls execute the unchanged complete admission gate using
explicit synthetic cold records and an isolated contract/observer fixture.
Compilation stops at an explicit sentinel. The source-builder controls execute
real Git/physical custody and packer/publication paths, with cold admission,
compilation and native seed rebuilding explicitly substituted as fixture setup.
"""
from contextlib import ExitStack, nullcontext
from copy import deepcopy
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from tools import build_hia_core_admission_cli as core
from tools import build_hia_core_patch_result_cli as patch_result
from tools import build_hia_source_build as source_builder
from tools import build_hia_json_preflight as admission
from tools.hia_selfhost_contract import CONTRACT_PATH, PROFILE
from tools.hia_release_contract import source_domain, validate_release_contract
from tools.hia_native_worker_source_authority import SOURCE_SUFFIXES
from tests import test_hia_native_cold_component as native_controls
from tests import test_hia_release_native_inputs as release_controls
from tests.test_hia_release_install import packer_admission_witness

ROOT = Path(__file__).resolve().parents[1]


class CompileBoundaryReached(Exception):
    """A test sentinel, never a successful build or qualification."""


class CoreReleaseColdDomainTests(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-core-cold-domains-")
        self.addCleanup(temporary.cleanup)
        self.base = Path(temporary.name)
        control = native_controls.NativeColdAdmissionTests(
            "test_exact_native_contract_accepts_control_record")
        control.setUp()
        self.compiler_bytes, self.observer = control.compiler, control.observer
        self.contract = validate_release_contract(ROOT)
        self.sources = {**self.contract["source_identity"]["files"],
                        CONTRACT_PATH: sha256((ROOT / CONTRACT_PATH).read_bytes()).hexdigest()}
        self.report = deepcopy(control.report)
        self.report["source_manifest"] = self.sources
        self.compiler, self.cold = self.base / "compiler.control", self.base / "cold.control.json"
        self.compiler.write_bytes(self.compiler_bytes)
        self.counter = 0
        self.variants = [(core, name) for name in
                         ("verify", "normalize", "inspect", "suite", "totality",
                          "proof-wire", "proof-subject")] + [(patch_result, "patch-result")]

    def hosted(self):
        return {"schema": "hepta.hia.selfhost-cold-replay.v1",
                "profile": PROFILE, "status": "COLD_SELFHOST_REPLAY_PASS",
                "returncode": 0,
                "checks": {name: True for name in patch_result.REQUIRED_CHECKS},
                "source_manifest": self.sources,
                "generation_sha256": [sha256(self.compiler_bytes).hexdigest()] * 3}

    def invoke(self, module, variant, report, *, domain="native", accepted=False):
        self.counter += 1
        output = self.base / ("output-" + str(self.counter))
        self.cold.write_text(json.dumps(report))
        contract = deepcopy(self.contract)
        if domain == "hosted":
            contract["source_identity"]["roles"] = {
                "seed_entry": "tools/qualify_hia_selfhost.py:build_seed"}
        self.assertEqual(source_domain(contract), domain)
        target = "build_kernel" if module is core else "compile_stage"
        options = ({} if variant == "verify" else {variant.replace("-", "_"): True}
                   ) if module is core else {}
        with ExitStack() as context:
            context.enter_context(patch("tools.hia_release_contract.validate_release_contract",
                                        return_value=contract))
            context.enter_context(patch("tools.generate_hia_native_observer.reference_image",
                                        return_value=self.observer))
            compile_call = context.enter_context(patch.object(
                module, target, side_effect=CompileBoundaryReached))
            if accepted:
                with self.assertRaises(CompileBoundaryReached):
                    module.build(output, self.compiler, self.cold, **options)
                compile_call.assert_called_once()
                self.assertTrue(output.is_dir())
            else:
                with self.assertRaises(ValueError):
                    module.build(output, self.compiler, self.cold, **options)
                compile_call.assert_not_called()
                self.assertFalse(output.exists())

    def test_native_v2_and_hosted_v1_reach_compilation_only_in_their_own_source_domain(self):
        for module, variant in self.variants:
            for domain, report in (("native", self.report), ("hosted", self.hosted())):
                with self.subTest(variant=variant, domain=domain):
                    self.invoke(module, variant, report, domain=domain, accepted=True)

    def test_each_native_entry_requires_complete_original_gate_before_output(self):
        def missing_phase(value):
            value["phases"].pop()
        def false_check(value):
            value["checks"][next(iter(value["checks"]))] = False
        def wrong_source(value):
            value["source_manifest"] = {**value["source_manifest"],
                                         "unadmitted.hepta": "0" * 64}
        mutations = (
            lambda v: v.update(qualification_wall_limit_seconds=181),
            lambda v: v.update(cleanup_wall_limit_seconds=4),
            lambda v: v.update(nested_wall_elapsed_ns=180_000_000_001),
            lambda v: v.update(returncode=True),
            lambda v: v.update(status="COLD_SELFHOST_REPLAY_PASS"),
            lambda v: v["generation_sha256"].__setitem__(1, "1" * 64),
            missing_phase, false_check, wrong_source,
        )
        for number, mutation in enumerate(mutations):
            report = deepcopy(self.report)
            mutation(report)
            for module, variant in self.variants:
                with self.subTest(variant=variant, mutation=number):
                    self.invoke(module, variant, report)

    def test_native_and_hosted_reports_cannot_cross_the_declared_source_domain(self):
        for module, variant in self.variants:
            with self.subTest(variant=variant, source="native"):
                self.invoke(module, variant, self.hosted(), domain="native")
            with self.subTest(variant=variant, source="hosted"):
                self.invoke(module, variant, self.report, domain="hosted")

    def test_all_original_hosted_checks_still_refuse_before_output(self):
        for name in sorted(patch_result.REQUIRED_CHECKS):
            report = self.hosted()
            report["checks"][name] = False
            for module, variant in self.variants:
                with self.subTest(variant=variant, check=name):
                    self.invoke(module, variant, report, domain="hosted")
        for field, value in (("returncode", False), ("generation_sha256", ["1" * 64] * 3),
                             ("source_manifest", {}), ("status", "NATIVE_COLD_SELFHOST_REPLAY_PASS")):
            report = self.hosted()
            report[field] = value
            for module, variant in self.variants:
                with self.subTest(variant=variant, field=field):
                    self.invoke(module, variant, report, domain="hosted")


class SourceBuilderColdCustodyTests(unittest.TestCase):
    def setUp(self):
        self.control = release_controls.ReleaseNativeInputTests(
            "test_three_native_release_variants_bind_all_original_domains")
        self.control.setUp()
        self.addCleanup(self.control.doCleanups)
        for name in source_builder.SOURCES:
            raw = (ROOT / name).read_bytes()
            path = self.control.root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            path.write_bytes(raw)
            self.control.captured[name] = raw
        self.control.git("add", "--all")
        self.control.commit()
        self.control.head = self.control.git("rev-parse", "HEAD").strip()
        self.control.index["source_head"] = self.control.head
        self.control.sources = {
            name: sha256(raw).hexdigest() for name, raw in self.control.captured.items()
            if Path(name).suffix in SOURCE_SUFFIXES}
        self.control.write_cold()
        self.counter = 0
        self.mutation = None
        self.packer_status = 0

    def build(self, *, legacy=False, sources=None):
        control = self.control
        self.counter += 1
        self.output = control.base / ("source-output-" + str(self.counter))
        selected = control.sources if sources is None else sources
        cold = control.cold
        if legacy:
            cold = control.base / "legacy-source.control.json"
            cold.write_text(json.dumps({"schema": "hepta.hia.selfhost-cold-replay.v1",
                                        "source_manifest": selected,
                                        "scope": "fixture only, not qualification"}))
        witness, self.payload = packer_admission_witness(self.packer_status)
        def compile_setup(directory, label, compiler, source):
            path = directory / (label + ".image.bin")
            raw = witness if label == "packer" else b"unexecuted policy fixture"
            path.write_bytes(raw)
            compiler_raw = compiler.read_bytes()
            receipt = {"scope": "NONEXECUTING_BUILD_SETUP_FIXTURE",
                       "status": "returned", "abi_status": 0, "core_u32": len(raw),
                       "artifact_sha256": sha256(compiler_raw).hexdigest(),
                       "image_sha256": sha256(compiler_raw).hexdigest(),
                       "input_sha256": sha256(source).hexdigest(),
                       "source_sha256": sha256(source).hexdigest(),
                       "input_bytes": len(source), "source_unchanged": True,
                       "forbidden_compiler_modules_loaded": [],
                       "produced_bytes": len(raw), "produced_sha256": sha256(raw).hexdigest()}
            if self.mutation is not None:
                mutation, self.mutation = self.mutation, None
                mutation()
            return path, receipt
        with ExitStack() as context:
            context.enter_context(patch.object(source_builder, "ROOT", control.root))
            context.enter_context(patch.object(source_builder, "admit_cold_build", return_value=selected))
            context.enter_context(patch.object(admission, "admit_cold_build", return_value=selected))
            context.enter_context(patch.object(source_builder, "current_sources", return_value=selected))
            context.enter_context(patch("tools.qualify_hia_selfhost.release_compiler_calls",
                                        return_value=nullcontext()))
            context.enter_context(patch.object(source_builder, "compile_stage", side_effect=compile_setup))
            context.enter_context(patch.object(source_builder, "_run_captured",
                return_value=subprocess.CompletedProcess(["unexecuted compile fixture"], 0,
                                                         control.compiler_bytes, b"")))
            context.enter_context(patch.object(source_builder, "_rebuild_source_seed",
                return_value=(self.payload, b"unexecuted sourcekit fixture", [])))
            path = source_builder.build(self.output, control.compiler, cold)
        return path, json.loads((self.output / "build.json").read_bytes())

    def assert_unpublished(self):
        for name in ("hia-source-build", "sourcekit.bin", "build.json"):
            self.assertFalse((self.output / name).exists(), name)

    def test_native_source_builder_publishes_with_separate_exact_host_custody(self):
        path, report = self.build()
        self.assertEqual(path.read_bytes(), self.payload)
        self.assertEqual(report["source_manifest"], self.control.sources)
        custody = report["component_input_custody"]
        self.assertEqual(custody["source_head"], self.control.head)
        self.assertIn("tools/build_hia_source_build.py", custody["host_authoring_inputs"])
        self.assertIn("examples/hia_bootstrap/selfhost.hepta", custody["native_inputs"])
        self.assertFalse(custody["host_authoring_is_native_qualified"])
        self.assertFalse(custody["whole_native_delivery_qualified"])
        self.assertTrue(report["publication"]["no_replace"])

    def test_missing_native_source_and_foreign_campaign_fail_before_output(self):
        native = "examples/hia_bootstrap/selfhost.hepta"
        original = self.control.sources.pop(native)
        self.control.write_cold()
        with self.assertRaisesRegex(ValueError, "absent from cold authority"):
            self.build()
        self.assertFalse(self.output.exists())
        self.control.sources[native] = original
        self.control.index["source_head"] = "0" * 40
        self.control.write_cold()
        with self.assertRaisesRegex(ValueError, "commit differs"):
            self.build()
        self.assertFalse(self.output.exists())

    def test_changed_authoring_and_commit_drift_after_capture_do_not_publish(self):
        name = "tools/generate_hia_source_build.py"
        path = self.control.root / name
        self.mutation = lambda: path.write_bytes(self.control.captured[name] + b"\n# changed\n")
        with self.assertRaisesRegex(ValueError, "inputs changed"):
            self.build()
        self.assert_unpublished()
        path.write_bytes(self.control.captured[name])
        self.mutation = self.control.commit
        with self.assertRaisesRegex(ValueError, "custody changed"):
            self.build()
        self.assert_unpublished()

    def test_original_generation_mutation_after_capture_does_not_publish(self):
        self.mutation = lambda: (self.control.base / "B1.flat").write_bytes(b"changed generation")
        with self.assertRaisesRegex(ValueError, "inputs changed"):
            self.build()
        self.assert_unpublished()

    def test_nonzero_native_packer_return_still_prevents_publication(self):
        self.packer_status = 1
        with self.assertRaises(ValueError):
            self.build()
        self.assert_unpublished()

    def test_hosted_source_builder_retains_full_original_source_map(self):
        complete = {name: sha256(raw).hexdigest() for name, raw in self.control.captured.items()}
        path, report = self.build(legacy=True, sources=complete)
        self.assertEqual(path.read_bytes(), self.payload)
        self.assertNotIn("component_input_custody", report)
        with self.assertRaisesRegex(
                ValueError, "legacy component inputs are not bound by the complete cold source"):
            self.build(legacy=True)
        self.assertFalse(self.output.exists())


if __name__ == "__main__":
    unittest.main()
