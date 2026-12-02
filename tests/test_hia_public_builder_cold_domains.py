"""Current public builder domains; test records never grant cold qualification.

The unchanged complete admission gate runs on explicitly synthetic reports.
Only compilation is replaced by a sentinel. All original legacy prefilters,
current-source readback, and public wrapper paths remain active.
"""
from contextlib import ExitStack, nullcontext
from copy import deepcopy
import importlib
import json
from unittest.mock import patch

from tests import test_hia_core_release_cold_domains as controls
from tools.hia_release_contract import source_domain


class PublicBuilderColdDomainTests(controls.CoreReleaseColdDomainTests):
    BUILDERS = (
        ("agent_snapshot_json", "build_kernel"),
        ("core_workspace_cli", "build_kernel"),
        ("core_workspace_facts", "build_kernel"),
        ("core_workspace_json_cli", "build_kernel"),
        ("core_patch_cli", "compile_stage"),
        ("core_admission", "common_compile"),
        ("function_shape", "common_compile"),
        ("instruction_policy", "common_compile"),
        ("program_shape", "common_compile"),
    )

    def setUp(self):
        super().setUp()
        self.variants = [(importlib.import_module("tools.build_hia_" + name), target)
                         for name, target in self.BUILDERS]

    def invoke(self, module, variant, report, *, domain="native", accepted=False,
               omitted_source=None):
        self.counter += 1
        output = self.base / ("public-output-" + str(self.counter))
        contract = deepcopy(self.contract)
        report = deepcopy(report)
        if domain == "hosted":
            contract["source_identity"]["roles"] = {
                "seed_entry": "tools/qualify_hia_selfhost.py:build_seed"}
        if omitted_source is not None:
            contract["source_identity"]["files"].pop(omitted_source)
            report["source_manifest"].pop(omitted_source)
        self.assertEqual(source_domain(contract), domain)
        self.cold.write_text(json.dumps(report))
        with ExitStack() as context:
            context.enter_context(patch("tools.hia_release_contract.validate_release_contract",
                                        return_value=contract))
            context.enter_context(patch("tools.generate_hia_native_observer.reference_image",
                                        return_value=self.observer))
            if variant == "common_compile":
                context.enter_context(patch("tools.qualify_hia_selfhost.release_compiler_calls",
                                            return_value=nullcontext()))
                compile_call = context.enter_context(patch(
                    "tools.qualify_hia_selfhost.compile_stage",
                    side_effect=controls.CompileBoundaryReached))
            else:
                compile_call = context.enter_context(patch.object(
                    module, variant, side_effect=controls.CompileBoundaryReached))
            if accepted:
                with self.assertRaises(controls.CompileBoundaryReached):
                    module.build(output, self.compiler, self.cold)
                compile_call.assert_called_once()
                self.assertTrue(output.is_dir())
                self.assertEqual(list(output.iterdir()), [])
                args = compile_call.call_args.args
                if variant in ("compile_stage", "common_compile"):
                    self.assertEqual(args[2], self.compiler)
                else:
                    self.assertEqual(args[1:], (self.compiler, self.cold))
            else:
                with self.assertRaises(ValueError):
                    module.build(output, self.compiler, self.cold)
                compile_call.assert_not_called()
                self.assertFalse(output.exists())

    def test_all_public_entries_reject_boolean_float_nonzero_and_missing_returncode(self):
        for module, variant in self.variants:
            for domain, original in (("native", self.report), ("hosted", self.hosted())):
                for value in (False, True, 0.0, 1, -1, None):
                    with self.subTest(builder=module.__name__, domain=domain, returncode=value):
                        report = deepcopy(original)
                        if value is None:
                            report.pop("returncode")
                        else:
                            report["returncode"] = value
                        self.invoke(module, variant, report, domain=domain)

    def test_each_required_component_remains_in_both_admitted_source_domains(self):
        for module, variant in self.variants:
            if hasattr(module, "PACKER_SOURCE"):
                packer = module.PACKER_SOURCE
                paths = (packer, packer.with_name(packer.stem.removesuffix("_packer") + ".hepta"))
            elif hasattr(module, "SOURCE"):
                paths = tuple(getattr(module, name) for name in ("SOURCE", "ADMISSION", "PACKER")
                              if hasattr(module, name))
            else:
                stem = module.__name__.removeprefix("tools.build_hia_")
                paths = (module.ROOT / "examples/hia_bootstrap" / (stem + ".hepta"),)
            for path in paths:
                relative = path.relative_to(module.ROOT).as_posix()
                for domain, report in (("native", self.report), ("hosted", self.hosted())):
                    with self.subTest(builder=module.__name__, domain=domain, missing=relative):
                        self.invoke(module, variant, report, domain=domain,
                                    omitted_source=relative)
