"""Checked scalar allocations, original Core and actual A64 object boundaries."""
from copy import deepcopy
from dataclasses import replace
from hashlib import sha256
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from hepta.hia_machine_aarch64_direct import A64Code, A64EncodingRejected
from hepta.hia_machine_plan_aarch64 import (
    AArch64MachinePlanRejected, REGISTER_SCHEMA, SCHEMA, TARGET, VALUE_REGISTERS,
    canonical, register_assignment_witness, validate_plan, validate_lowering_contract)
from hepta.hia_program import verify_program
from hepta import hia_program_aarch64_direct as backend
from tools.hia_aarch64_register_plan_fixtures import (
    boundary_program, boundary_plan, corpus_plan, scalar_identity_program, scalar_identity_plan)

ROOT = Path(__file__).resolve().parents[1]


class AArch64RegisterPlanTests(unittest.TestCase):
    def setUp(self):
        self.document = boundary_program()
        self.checked = verify_program(self.document)
        self.plan = boundary_plan(self.checked.as_dict(), self.checked.sha256)

    def emit(self, plan=None):
        return backend.emit_program_aarch64_direct(self.checked, machine_plan=self.plan if plan is None else plan)

    def assert_before_encoding_refusal(self, plan):
        with patch.object(A64Code, "_word", side_effect=AssertionError("rejected allocation encoded a word")):
            with self.assertRaises(AArch64MachinePlanRejected): self.emit(plan)

    def test_target_version_core_and_closed_fields_refuse_before_encoding(self):
        mutations = [lambda p: p.update(schema="hepta.hia.agent.machine-plan.v5"),
                     lambda p: p.update(schema="hepta.hia.agent.aarch64-machine-plan.v3"),
                     lambda p: p.update(target="aarch64-linux-android"),
                     lambda p: p.update(target="arm64-apple-macos11"),
                     lambda p: p.update(core_sha256="0" * 64),
                     lambda p: p.update(registers={}), lambda p: p.pop("value_registers"),
                     lambda p: p.update(function_alignment=True)]
        for mutate in mutations:
            plan = deepcopy(self.plan); mutate(plan)
            with self.subTest(plan=plan): self.assert_before_encoding_refusal(plan)

    def test_reserved_scratch_stack_link_and_unselected_registers_refuse(self):
        for register in [*("x" + str(i) for i in range(19)), *("x" + str(i) for i in range(24, 32)),
                         "sp", "w19", "x019", "X19", True, 19, None, ["x19"]]:
            plan = deepcopy(self.plan); plan["value_registers"]["all_five"]["p0"] = register
            with self.subTest(register=register): self.assert_before_encoding_refusal(plan)

    def test_unknown_values_functions_and_non_scalar_values_refuse(self):
        for change in (lambda p: p["value_registers"].update(foreign={}),
                       lambda p: p["value_registers"]["all_five"].update(foreign="x19"),
                       lambda p: p["value_registers"].update(all_five=[])):
            plan = deepcopy(self.plan); change(plan); self.assert_before_encoding_refusal(plan)
        doc = json.loads((ROOT / "examples/hia_safe_core/read_byte.core.hepta").read_bytes())
        checked = verify_program(doc); plan = corpus_plan(checked.as_dict(), checked.sha256)
        values = [(fn["name"], item["name"]) for fn in checked.as_dict()["functions"]
                  for block in fn["blocks"] for item in block["params"]
                  if item["type"] in {"readbuf", "mutbuf", "buffer", "chain", "unit"}]
        self.assertTrue(values)
        for fn, value in values:
            changed = deepcopy(plan); changed["value_registers"][fn][value] = "x19"
            with self.subTest(function=fn, value=value), self.assertRaises(AArch64MachinePlanRejected):
                validate_plan(checked, changed)

    def test_inclusive_operands_results_and_dead_writes_cannot_alias(self):
        cases = [{"p0": "x19", "p1": "x19"}, {"p0": "x19", "s0": "x19"},
                 {"p4": "x23", "s0": "x23"}]
        for mapping in cases:
            plan = deepcopy(self.plan); plan["value_registers"]["all_five"] = mapping
            with self.subTest(mapping=mapping): self.assert_before_encoding_refusal(plan)
        # This result is defined strictly after p0's final use.
        plan = deepcopy(self.plan); plan["value_registers"]["all_five"] = {"p0": "x19", "s3": "x19"}
        self.emit(plan)
        from tools.qualify_hia_program import constant
        document = deepcopy(self.document)
        document["functions"][0]["blocks"][0]["ops"].insert(0, constant("unused", "u64", 123))
        checked = verify_program(document); plan = boundary_plan(checked.as_dict(), checked.sha256)
        plan["value_registers"]["all_five"]["unused"] = "x19"
        with self.assertRaises(AArch64MachinePlanRejected): validate_plan(checked, plan)

    def test_mutable_supplied_map_is_detached_before_lowering(self):
        expected = deepcopy(self.plan)
        original = backend._Emitter.render
        def mutate_then_render(emitter):
            self.plan["value_registers"]["all_five"]["p0"] = "x18"
            return original(emitter)
        with patch.object(backend._Emitter, "render", mutate_then_render): image = self.emit()
        self.assertEqual(json.loads(image.machine_plan_bytes), expected)
        self.assertEqual(image, self.emit(expected))

    def test_evidence_is_bound_to_original_core_plan_and_encoded_bytes(self):
        image = self.emit(); evidence = json.loads(image.machine_register_allocation_bytes)
        self.assertEqual(image.core_sha256, self.checked.sha256)
        self.assertEqual(self.checked.canonical_bytes, verify_program(self.document).canonical_bytes)
        for key, expected in (("core_sha256", self.checked.sha256),
                              ("machine_plan_sha256", sha256(canonical(self.plan)).hexdigest()),
                              ("object_sha256", sha256(image.object_bytes).hexdigest()),
                              ("text_sha256", sha256(image.text_bytes).hexdigest())):
            self.assertEqual(evidence[key], expected)
        self.assertTrue(evidence["allocation_checked"])
        self.assertFalse(evidence["backend_refinement_proved"])
        self.assertFalse(evidence["native_execution_qualified"])
        self.assertEqual(evidence["functions"]["all_five"]["callee_saved_registers"], list(VALUE_REGISTERS))

    def test_all_scalar_types_and_each_saved_register_emit_original_core(self):
        document = scalar_identity_program(); checked = verify_program(document)
        plan = scalar_identity_plan(checked.as_dict(), checked.sha256)
        image = backend.emit_program_aarch64_direct(checked, machine_plan=plan)
        witness = json.loads(image.machine_register_allocation_bytes)
        self.assertEqual(len(image.exports), 55)
        self.assertEqual(set(image.exports), {fn["name"] for fn in document["functions"]})
        for name, function in witness["functions"].items():
            self.assertEqual(function["callee_saved_registers"], [name.rsplit("_", 1)[1]])

    def test_default_and_empty_v2_preserve_original_v1_code_bytes(self):
        frozen = json.loads((ROOT / "tests/fixtures/hia_aarch64_plan_baseline.json").read_bytes())
        self.assertEqual(len(frozen["rows"]), 12)
        for row in frozen["rows"]:
            checked = verify_program(row["document"])
            default = backend.emit_program_aarch64_direct(checked)
            self.assertEqual(default.object_bytes, bytes.fromhex(row["object_hex"]))
            self.assertEqual(default.text_bytes, bytes.fromhex(row["text_hex"]))
            plan = corpus_plan(checked.as_dict(), checked.sha256); plan["value_registers"] = {}
            old = {key: value for key, value in plan.items() if key != "value_registers"}; old["schema"] = SCHEMA
            original = backend.emit_program_aarch64_direct(checked, machine_plan=old)
            candidate = backend.emit_program_aarch64_direct(checked, machine_plan=plan)
            self.assertEqual(candidate.object_bytes, original.object_bytes)
            self.assertEqual(candidate.text_bytes, original.text_bytes)
            self.assertEqual(candidate.machine_layout_bytes, canonical({**json.loads(original.machine_layout_bytes),
                "machine_plan_sha256": candidate.machine_plan_sha256}))

    def test_encoder_permissions_are_explicit_canonical_and_reserved_by_default(self):
        for registers in (["x19"], ("x18",), ("x19", "x19"), ("x20", "x19"), ("x24",)):
            with self.subTest(registers=registers), self.assertRaises(A64EncodingRejected):
                A64Code(value_registers=registers)
        with self.assertRaises(A64EncodingRejected): A64Code().mov_rr("x19", "x9")
        for reg in VALUE_REGISTERS:
            code = A64Code(value_registers=(reg,)); code.mov_rr(reg, "x9"); code.mov_rr("x9", reg)
            self.assertEqual(len(code.data), 8)
        with self.assertRaises(A64EncodingRejected): A64Code(value_registers=("x19",)).mov_rr("x20", "x9")

    def test_real_frame_and_edge_mutations_refuse_before_first_encoded_word(self):
        original = backend._Function.register_contract
        mutations = [
            ("all_five", lambda c: c["save_slots"].pop("x19")),
            ("all_five", lambda c: c["save_slots"].update(x24=-8)),
            ("all_five", lambda c: c["save_slots"].update(x19=c["save_slots"]["x20"])),
            ("all_five", lambda c: c["save_slots"].update(x19=-8)),
            ("all_five", lambda c: c["save_slots"].update(x19=-7)),
            ("all_five", lambda c: c.update(frame_bytes=17)),
            ("all_five", lambda c: c["stack_regions"].pop(1)),
            ("all_five", lambda c: c["stack_regions"].reverse()),
            ("all_five", lambda c: c["assignments"].update(p0="x20")),
            ("permuting_loop", lambda c: c["edges"].pop()),
            ("permuting_loop", lambda c: c["edges"][0]["sources"].reverse()),
            ("permuting_loop", lambda c: c["edges"][0]["targets"].reverse()),
            ("permuting_loop", lambda c: c["edges"][0]["sources"][0].__setitem__(1, 1)),
            ("permuting_loop", lambda c: c["edges"][0].update(arm="else")),
            ("permuting_loop", lambda c: c.update(edge_words=0)),
        ]
        for name, mutation in mutations:
            def changed(function):
                contract = original(function)
                if function.fn["name"] == name: mutation(contract)
                return contract
            with self.subTest(name=name, mutation=mutations.index((name, mutation))), \
                    patch.object(backend._Function, "register_contract", changed):
                self.assert_before_encoding_refusal(self.plan)

    def test_encoder_clobber_or_callee_permission_drift_refuses_before_encoding(self):
        original = A64Code.__init__
        for field, value in (("lowering_clobbers", ("x0",)),
                             ("lowering_clobbers", tuple("x" + str(i) for i in range(20))),
                             ("value_registers", ()),
                             ("value_registers", tuple(reversed(VALUE_REGISTERS)))):
            def changed(code, **kwargs):
                original(code, **kwargs); setattr(code, field, value)
            with self.subTest(field=field, value=value), patch.object(A64Code, "__init__", changed):
                self.assert_before_encoding_refusal(self.plan)

    def test_reemission_refuses_forged_evidence_before_publication(self):
        image = self.emit()
        changes = [replace(image, machine_register_allocation_bytes=None),
                   replace(image, machine_register_allocation_bytes=b"{}"),
                   replace(image, machine_register_allocation_bytes=bytearray(image.machine_register_allocation_bytes)),
                   replace(image, text_bytes=image.text_bytes[:-4] + b"\0" * 4)]
        with tempfile.TemporaryDirectory() as directory:
            for index, changed in enumerate(changes):
                destination = Path(directory) / (str(index) + ".o")
                with self.subTest(index=index), self.assertRaises(ValueError):
                    backend.compile_program_aarch64_direct(changed, program=self.checked, output=destination)
                self.assertFalse(destination.exists())

    def test_sdk_and_hosted_cli_publish_same_original_core_and_checked_plan(self):
        import contextlib
        import io
        from hepta.hia_core_api import build_core
        from hepta.cli import hia_main
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory).resolve(); source = root / "core.json"; plan = root / "plan.json"
            source.write_bytes(self.checked.canonical_bytes); plan.write_bytes(canonical(self.plan))
            out, err = io.StringIO(), io.StringIO()
            with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err), \
                    patch("subprocess.Popen", side_effect=AssertionError("object emission started a compiler")):
                result = hia_main(["build", str(source), "--backend", "aarch64-direct", "--target", TARGET,
                                   "--machine-plan", str(plan), "--output", str(root / "cli.o")])
                sdk = build_core(self.checked, root / "sdk.o", backend="aarch64-direct", target=TARGET,
                                 machine_plan=self.plan)
            self.assertEqual((result, err.getvalue()), (0, ""))
            cli = json.loads(out.getvalue())
            self.assertEqual((root / "cli.o").read_bytes(), (root / "sdk.o").read_bytes())
            for field in ("core_sha256", "machine_plan", "machine_plan_sha256", "machine_layout",
                          "machine_register_allocation", "claims"):
                self.assertEqual(cli[field], sdk[field])
            self.assertFalse(cli["claims"]["native_execution_qualified"])

    def test_selected_native_owner_is_not_reinterpreted_as_a_register_plan(self):
        from hepta.hia_core_api import build_core
        for name in ("HEPTA_HIA_CLI_MANIFEST", "HEPTA_HIA_CORE_ADMISSION_MANIFEST", "HEPTA_HIA_JSON_WIRE_MANIFEST"):
            with tempfile.TemporaryDirectory() as directory, patch.dict(os.environ, {name: "explicit-selection"}), \
                    patch("hepta.hia_program.verify_program", side_effect=AssertionError("selected owner fell back")):
                destination = Path(directory) / "never.o"
                with self.assertRaises(ValueError):
                    build_core(None, destination, backend="aarch64-direct", target=TARGET, machine_plan=self.plan)
                self.assertFalse(destination.exists())

class RegisterPlanRoutingControls(unittest.TestCase):
    def test_discovery_exposes_exact_sdk_cli_scope_without_proof_or_mcp_emit(self):
        from hepta.cli import agent_capabilities
        from hepta.hia_core_api import build_profiles
        from hepta.hia_language_registry import language_registry, render_language_reference
        from hepta.hia_machine_plan_aarch64 import register_allocation_profile
        with patch("subprocess.Popen", side_effect=AssertionError("discovery launched a process")):
            declaration = register_allocation_profile()
            profiles = build_profiles()
            registry = language_registry()
            self.assertEqual(profiles["aarch64-direct"]["machine_plan"]["register_allocation"], declaration)
            self.assertEqual(agent_capabilities()["language_registry"], registry)
            self.assertEqual(registry["machine_plans"]["backend_profiles"]["aarch64-direct"]["declaration"],
                             profiles["aarch64-direct"]["machine_plan"])
            self.assertEqual(declaration["target"], TARGET)
            self.assertEqual(declaration["schema"], REGISTER_SCHEMA)
            self.assertEqual(declaration["value_registers"], ["x19", "x20", "x21", "x22", "x23"])
            for name in ("automatic_allocation", "automatic_spilling", "native_cli_supported",
                         "selected_native_owner_supported", "mcp_emit_supported",
                         "native_execution_qualified", "backend_refinement_proved"):
                self.assertIs(declaration[name], False, name)
            self.assertIn("not a backend proof", declaration["evidence_scope"])
            reference = render_language_reference()
            self.assertIn(REGISTER_SCHEMA, reference)
            self.assertIn("x19-x23", reference)
            self.assertIn("MCP hia_emit", reference)
            declaration["value_registers"].append("x18")
            self.assertEqual(register_allocation_profile()["value_registers"], list(VALUE_REGISTERS))

    def test_platform_selector_refuses_foreign_mode_or_combined_domains_before_output(self):
        from tools import hia_platform_evidence as evidence
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            for index, mode in enumerate(evidence.MODES):
                output = root / str(index)
                argv = ["--mode", mode, "--expected-commit", "1" * 40, "--output", str(output),
                        "--register-plan"]
                if mode == "linux-aarch64-native":
                    argv.append("--word-memory")
                else:
                    argv.extend(["--fixtures", str(root / "fixtures")])
                with self.subTest(mode=mode), patch.object(evidence, "source_snapshot",
                        side_effect=AssertionError("refused selection read source")), \
                        patch.object(evidence, "run_bounded", side_effect=AssertionError("refused selection ran")):
                    with self.assertRaisesRegex(ValueError, "register-plan qualification"):
                        evidence.main(argv)
                    self.assertFalse(output.exists())

    def test_register_native_gate_preserves_host_admission_and_no_emulator_fallback(self):
        import sys
        from tools.qualify_hia_aarch64_register_plan import RegisterGate
        from tools.qualify_hia_aarch64_main import Gate
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            with patch("platform.system", return_value="Linux"), \
                    patch("platform.machine", return_value="x86_64"), \
                    patch.object(Gate, "tool", side_effect=AssertionError("wrong host looked up a tool")):
                with self.assertRaisesRegex(ValueError, "actual Linux AArch64"):
                    RegisterGate(root / "refused", "clang", "lld", "forbidden-qemu", execution="native")
            self.assertFalse((root / "refused").exists())
            looked_up = []
            def tool(name):
                looked_up.append(name)
                self.assertNotIn("qemu", name)
                return sys.executable
            with patch("platform.system", return_value="Linux"), \
                    patch("platform.machine", return_value="aarch64"), patch.object(Gate, "tool", side_effect=tool):
                gate = RegisterGate(root / "accepted", "clang", "lld", "forbidden-qemu", execution="native")
                self.assertEqual(looked_up, ["clang", "lld"])
                self.assertEqual(gate.target_command(root / "actual.elf"), [str(root / "actual.elf")])
                self.assertIsNone(gate.qemu)
                self.assertFalse(gate.report["passed"])
                self.assertFalse(gate.report["native_runner_execution"])
                self.assertFalse(gate.report["backend_refinement_proved"])

    def test_source_ci_and_native_artifacts_bind_both_original_and_v2_domains(self):
        import yaml
        command = ("python -B tools/run_hia_unittest_gate.py tests.test_hia_aarch64_main "
                   "tests.test_hia_aarch64_word_memory tests.test_hia_aarch64_register_plan")
        for name in ("hia-core.yml", "hia-native-platforms.yml"):
            workflow = yaml.safe_load((ROOT / ".github/workflows" / name).read_text())
            self.assertEqual(sum(step.get("run") == command for job in workflow["jobs"].values()
                                 for step in job.get("steps", [])), 1, name)
        workflow = yaml.safe_load((ROOT / ".github/workflows/hia-native-platforms.yml").read_text())
        job = workflow["jobs"]["linux-arm64-native"]
        self.assertEqual((job["runs-on"], job["timeout-minutes"]), ("ubuntu-24.04-arm", 15))
        qualifiers = [step["run"] for step in job["steps"]
                      if "tools/hia_platform_evidence.py" in step.get("run", "")]
        self.assertEqual(len(qualifiers), 2)
        for flag, folder, command in zip(("--word-memory", "--register-plan"),
                ("hia-platform-evidence", "hia-register-platform-evidence"), qualifiers):
            self.assertIn(flag, command)
            self.assertIn('--mode linux-aarch64-native', command)
            self.assertIn('--expected-commit "$HIA_PLATFORM_SOURCE_SHA"', command)
            self.assertIn('--output "$RUNNER_TEMP/' + folder + '"', command)
            self.assertNotIn("qemu", command)
        artifacts = [step for step in job["steps"] if "upload-artifact@" in step.get("uses", "")]
        self.assertEqual(len(artifacts), 2)
        for profile, folder, step in zip(("hia-linux-aarch64-native", "hia-linux-aarch64-register-plan-v2"),
                ("hia-platform-evidence", "hia-register-platform-evidence"), artifacts):
            self.assertEqual(step["if"], "always()")
            self.assertEqual(step["with"]["name"], profile + "-${{ github.sha }}-${{ github.run_attempt }}")
            self.assertEqual(step["with"]["path"], "${{ runner.temp }}/" + folder)
            self.assertEqual(step["with"]["if-no-files-found"], "error")

    def _platform_metadata_control(self, changes=None, change_source=False):
        """Exercise the real wrapper/source reader with inert child-result metadata."""
        import contextlib
        import io
        import subprocess
        from types import SimpleNamespace
        from tools import hia_platform_evidence as evidence
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory); source = root / "source"; source.mkdir()
            (source / "source.py").write_text("original source\n")
            (source / "source.py").chmod(0o644)
            for argv in (["git", "init", "-q", str(source)], ["git", "-C", str(source), "add", "source.py"],
                         ["git", "-C", str(source), "-c", "user.name=Metadata Control",
                          "-c", "user.email=control@example.invalid", "commit", "-q", "-m", "source"]):
                subprocess.run(argv, check=True, capture_output=True, timeout=10)
            commit = subprocess.check_output(["git", "-C", str(source), "rev-parse", "HEAD"],
                                             text=True, timeout=10).strip()
            output = root / "evidence"
            result = {"passed": True, "native_runner_execution": True, "emulated_execution": False,
                      "schema": "hepta.hia.aarch64-register-plan-finite.v1", "machine_register_plan": REGISTER_SCHEMA,
                      "original_corpus_preserved": True, "backend_refinement_proved": False,
                      "encoding_cases": [{} for _ in range(39)], "scenarios": [{} for _ in range(12)],
                      "case_count": 3715, "abi_probe_results": [{"original_core_calls": 232}]}
            result.update(changes or {})
            observed = []
            def controlled_child(argv, **kwargs):
                observed.append((argv, kwargs["timeout"]))
                if "--execution" in argv:
                    self.assertEqual(Path(argv[2]).name, "qualify_hia_aarch64_register_plan.py")
                    self.assertEqual(argv[argv.index("--execution") + 1], "native")
                    self.assertFalse(any("qemu" in item for item in argv))
                    qualification = output / "qualification"; qualification.mkdir()
                    (qualification / "REPORT.json").write_text(json.dumps(result))
                    if change_source:
                        (source / "source.py").write_text("changed after qualifier\n")
                return SimpleNamespace(returncode=0, stdout="", stderr="", raw_stdout=b"", raw_stderr=b"")
            with patch.object(evidence, "ROOT", source), patch("platform.system", return_value="Linux"), \
                    patch("platform.machine", return_value="aarch64"), \
                    patch.object(evidence, "run_bounded", side_effect=controlled_child), \
                    contextlib.redirect_stdout(io.StringIO()):
                argv = ["--mode", "linux-aarch64-native", "--expected-commit", commit,
                        "--output", str(output), "--register-plan"]
                if changes or change_source:
                    with self.assertRaises(ValueError):
                        evidence.main(argv)
                else:
                    self.assertEqual(evidence.main(argv), 0)
            report = json.loads((output / "TERMINAL.json").read_bytes())
            self.assertEqual(report["status"], "FAIL" if changes or change_source else "PASS")
            self.assertEqual([timeout for _, timeout in observed], [10, 10, 600])
            self.assertTrue(report["register_plan_requested"])
            self.assertFalse(report["word_memory_requested"])
            self.assertFalse(report["formal_refinement_proved"])
            if not changes and not change_source:
                self.assertEqual(report["source_before"], report["source_after"])
                self.assertEqual(report["source_before"]["commit"], commit)
                self.assertEqual(report["source_before"]["tracked_files"], 1)

    def test_native_wrapper_requires_complete_v2_original_domain_and_exact_source(self):
        self._platform_metadata_control()
        for change in ({"passed": False}, {"native_runner_execution": False}, {"emulated_execution": True},
                       {"schema": "hepta.hia.aarch64-main-finite-native.v1"}, {"machine_register_plan": SCHEMA},
                       {"original_corpus_preserved": False}, {"backend_refinement_proved": True},
                       {"encoding_cases": []}, {"scenarios": []}, {"case_count": 3714},
                       {"abi_probe_results": []}):
            with self.subTest(change=change):
                self._platform_metadata_control(change)
        self._platform_metadata_control(change_source=True)


if __name__ == "__main__":
    unittest.main()
