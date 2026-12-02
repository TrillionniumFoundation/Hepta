"""Public native builders use the complete source-domain cold admission gate.

Records here are explicitly synthetic boundary controls. They establish refusal
ordering and domain selection, never a completed cold run or built release.
"""
from contextlib import nullcontext
from copy import deepcopy
from hashlib import sha256
import importlib
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch


class _ReachedComponent(RuntimeError):
    pass


class WorkspaceColdAdmissionTests(unittest.TestCase):
    BUILDERS = (
        ("tools.build_hia_core_workspace_pipeline", "build_candidate"),
        ("tools.build_hia_core_workspace_facts", "build_kernel"),
        ("tools.build_hia_core_workspace_cli", "build_kernel"),
        ("tools.build_hia_core_workspace_json_cli", "build_kernel"),
        ("tools.build_hia_agent_snapshot_json", "build_kernel"),
        ("tools.build_hia_core_admission_cli", "build_kernel"),
        ("tools.build_hia_core_patch_cli", "compile_stage"),
        ("tools.build_hia_core_patch_result_cli", "compile_stage"),
        ("tools.build_hia_core_admission", "common_compile"),
        ("tools.build_hia_instruction_policy", "common_compile"),
        ("tools.build_hia_program_shape", "common_compile"),
        ("tools.build_hia_function_shape", "common_compile"),
    )

    def fixture(self, builder, options=None):
        from tests.test_hia_native_cold_component import NativeColdAdmissionTests
        control = NativeColdAdmissionTests()
        control.setUp()
        if hasattr(builder, "MODES"):
            action = next((key.replace("_", "-") for key, value in (options or {}).items() if value), "verify")
            _, packer_name, components = builder.MODES[action]
            paths = (builder.SOURCE, builder.PACKER.with_name(packer_name),
                     *(builder.SOURCE.with_name(name) for name in components))
        elif hasattr(builder, "SOURCES"):
            paths = tuple(builder.ROOT / name for name in builder.SOURCES)
        elif hasattr(builder, "SOURCE"):
            paths = ((builder.SOURCE, builder.ADMISSION, builder.PACKER)
                     if hasattr(builder, "ADMISSION") else (builder.SOURCE, builder.PACKER))
        elif hasattr(builder, "PACKER_SOURCE"):
            paths = (builder.PACKER_SOURCE,
                     builder.PACKER_SOURCE.with_name(builder.PACKER_SOURCE.stem.removesuffix("_packer") + ".hepta"))
        else:
            source_name = builder.__name__.removeprefix("tools.build_hia_")
            paths = (builder.ROOT / "examples/hia_bootstrap" / (source_name + ".hepta"),)
        control.sources = {path.relative_to(builder.ROOT).as_posix():
                           sha256(path.read_bytes()).hexdigest() for path in paths}
        control.report["source_manifest"] = control.sources
        return control, paths

    def run_gate(self, name, component, report_change=None, *, domain="native", legacy=False,
                 source_change=None, admitted=False, options=None):
        from tools import build_hia_json_preflight as common
        from tools.hia_release_contract import NATIVE_AUTHORITY, HOSTED_SEED
        builder = importlib.import_module(name)
        options = options or {}
        control, paths = self.fixture(builder, options)
        if source_change is not None:
            source_change(control.sources, paths)
        report = control.hosted_report() if legacy else deepcopy(control.report)
        if report_change is not None:
            report_change(report)
        roles = ({"authoring_authority": NATIVE_AUTHORITY} if domain == "native"
                 else {"seed_entry": HOSTED_SEED})
        contract = {**control.contract, "source_identity": {"roles": roles}}
        with tempfile.TemporaryDirectory(prefix="hia-workspace-cold-domain-") as directory:
            folder = Path(directory)
            compiler, cold, output = folder / "B3", folder / "cold.json", folder / "built"
            compiler.write_bytes(control.compiler)
            cold.write_text(json.dumps(report))
            stop = (patch("tools.qualify_hia_selfhost.compile_stage", side_effect=_ReachedComponent)
                    if component == "common_compile"
                    else patch.object(builder, component, side_effect=_ReachedComponent))
            with (patch("tools.hia_release_contract.validate_release_contract", return_value=contract),
                  patch.object(common, "current_sources", return_value=control.sources),
                  patch.object(builder, "current_sources", return_value=control.sources, create=True),
                  patch("tools.generate_hia_native_observer.reference_image", return_value=control.observer),
                  patch("tools.qualify_hia_selfhost.release_compiler_calls", return_value=nullcontext()),
                  stop as construct):
                if admitted:
                    with self.assertRaises(_ReachedComponent):
                        builder.build(output, compiler, cold, **options)
                    construct.assert_called_once()
                    if component in ("compile_stage", "common_compile"):
                        self.assertEqual(construct.call_args.args[2], compiler)
                        self.assertIn(construct.call_args.args[3], [path.read_bytes() for path in paths])
                    else:
                        self.assertEqual(construct.call_args.args[1:], (compiler, cold))
                    self.assertTrue(output.is_dir())
                else:
                    with self.assertRaises(ValueError):
                        builder.build(output, compiler, cold, **options)
                    construct.assert_not_called()
                    self.assertFalse(output.exists())

    def test_current_native_v2_reaches_component_construction(self):
        for name, component in self.BUILDERS:
            with self.subTest(builder=name):
                self.run_gate(name, component, admitted=True)

    def test_all_core_cli_modes_retain_each_selected_source_binding(self):
        name = "tools.build_hia_core_admission_cli"
        builder = importlib.import_module(name)
        for mode in builder.MODES:
            options = {} if mode == "verify" else {mode.replace("-", "_"): True}
            with self.subTest(mode=mode):
                self.run_gate(name, "build_kernel", options=options, admitted=True)
                _, paths = self.fixture(builder, options)
                for path in paths:
                    relative = path.relative_to(builder.ROOT).as_posix()
                    def missing(sources, _paths, key=relative):
                        sources.pop(key)
                    self.run_gate(name, "build_kernel", options=options, source_change=missing)

    def test_historical_v1_retains_its_own_source_domain(self):
        for name, component in self.BUILDERS:
            with self.subTest(builder=name):
                self.run_gate(name, component, domain="hosted", legacy=True, admitted=True)
                self.run_gate(name, component, domain="native", legacy=True)
                self.run_gate(name, component, domain="hosted")

    def test_native_phase_generation_and_budget_refusals_precede_output(self):
        def false_check(report):
            report["checks"][next(iter(report["checks"]))] = False

        changes = (
            lambda report: report["phases"].pop(),
            lambda report: report["phases"][0].update(sealed=False),
            lambda report: report.update(generation_sha256=["1" * 64] * 3),
            lambda report: report.update(qualification_wall_limit_seconds=181),
            lambda report: report.update(nested_wall_elapsed_ns=180_000_000_001),
            lambda report: report.update(cleanup_wall_elapsed_ns=3_000_000_001),
            lambda report: report.update(returncode=False),
            false_check,
        )
        for name, component in self.BUILDERS:
            for index, change in enumerate(changes):
                with self.subTest(builder=name, mutation=index):
                    self.run_gate(name, component, change)

    def test_every_component_source_must_match_the_admitted_report(self):
        for name, component in self.BUILDERS:
            builder = importlib.import_module(name)
            _, paths = self.fixture(builder)
            for path in paths:
                relative = path.relative_to(builder.ROOT).as_posix()
                for mode in ("missing", "different"):
                    def corrupt(sources, _paths, key=relative, mode=mode):
                        if mode == "missing":
                            sources.pop(key)
                        else:
                            sources[key] = "7" * 64
                    with self.subTest(builder=name, source=relative, mutation=mode):
                        self.run_gate(name, component, source_change=corrupt)


if __name__ == "__main__":
    unittest.main()
