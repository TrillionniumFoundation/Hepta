"""Finite source controls for the explicit module/selfhost Agent route.

The graph and compiler observations in this module are deliberately mocked.
They exercise selection, request journals, exact retained bytes and refusal
boundaries; they are not native, parser, backend or MCP transport qualification.
The separate native fixture must use a fresh cold report for the same sources.
"""
from contextlib import ExitStack
from copy import deepcopy
from hashlib import sha256
import io
import json
from pathlib import Path
import tempfile
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from hepta import hia_module_selfhost_producer as producer_module
from hepta import hia_module_selfhost_agent as agent
from hepta import hia_agent_worker as worker
from hepta import hia_program_selfhost as selfhost
from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected, wire
from hepta.hia_compiler_producer import SelfhostProducer
from hepta.hia_core_module_graph_image import NativeCoreModuleGraph
from hepta.hia_program import verify_program
from tools.hia_agent_native_qualification import Session, ToolClient

ROOT = Path(__file__).resolve().parents[1]


def linked_core(version=8, increment=7):
    params = [{"name": "x", "type": "u64"}]
    return verify_program({
        "schema": "hepta.hia.program.v" + str(version), "module": "source_control",
        "exports": ["public"], "functions": [
            {"name": "provider", "params": params, "returns": ["u64"], "effects": [],
             "entry": "entry", "blocks": [{"id": "entry", "params": params,
                "ops": [
                    {"op": "const", "args": [], "out": [{"name": "increment", "type": "u64"}],
                     "attrs": {"value": increment}},
                    {"op": "int.add.wrap", "args": ["x", "increment"],
                     "out": [{"name": "answer", "type": "u64"}], "attrs": {}}],
                "term": {"op": "ret", "values": ["answer"]}}]},
            {"name": "public", "params": params, "returns": ["u64"], "effects": [],
             "entry": "entry", "blocks": [{"id": "entry", "params": params,
                "ops": [{"op": "call", "args": ["x"],
                         "out": [{"name": "answer", "type": "u64"}],
                         "attrs": {"function": "provider"}}],
                "term": {"op": "ret", "values": ["answer"]}}]},
        ]})


class _CompilerObservation:
    """Use the real retained-receipt checker with explicitly fake source data."""
    require_core = staticmethod(producer_module.require_module_selfhost_core)
    check_receipt = SelfhostProducer.check_receipt

    def __init__(self, path, pin):
        self.manifest = Path(path)
        snapshot = selfhost._read(self.manifest, selfhost.MAX_MANIFEST_BYTES)
        if sha256(snapshot.raw).hexdigest() != pin:
            raise selfhost.SelfhostBuildRejected("E_HIA_SELFHOST_PIN", "fake compiler pin differs")
        self.snapshot = snapshot
        self.selection = SimpleNamespace(
            sha256=pin, snapshots=((snapshot, selfhost.MAX_MANIFEST_BYTES),),
            check=self.check)

    def check(self):
        if selfhost._read(self.manifest, selfhost.MAX_MANIFEST_BYTES) != self.snapshot:
            raise selfhost.SelfhostBuildRejected("E_HIA_SELFHOST_PIN", "fake compiler changed")

    def description(self):
        self.check()
        return {"schema": "hepta.hia.agent.compiler-producer.v1", "kind": "selfhost",
                "profile": selfhost.PROFILE, "target": selfhost.TARGET,
                "compiler_manifest_sha256": self.selection.sha256,
                "compiler_executable_sha256": "a" * 64,
                "compiler_source_sha256": {"source-only-fixture": "b" * 64},
                "compiler_cold_report_sha256": None,
                "compiler_provenance": {"source_control_only": True},
                "whole_worker_self_hosted": False}


class _ModuleSourceFixture:
    def setUp(self):
        temporary = tempfile.TemporaryDirectory(prefix="hia-module-agent-source-")
        self.addCleanup(temporary.cleanup)
        self.root = Path(temporary.name)
        self.stack = ExitStack()
        self.addCleanup(self.stack.close)
        self.source_hash = "e" * 64
        self.stack.enter_context(patch.object(producer_module, "_package_source_snapshot",
                                              side_effect=lambda: self.source_hash))
        self.graph_path = self.root / "graph.json"
        self.graph_image = self.root / "graph.bin"
        self.graph_image.write_bytes(b"source-only graph image; never executed")
        self.compiler_path = self.root / "compiler.json"
        self.compiler_path.write_bytes(b'{"source_control_only":true}\n')
        self.compiler_pin = sha256(self.compiler_path.read_bytes()).hexdigest()
        self.graph_value = {
            "schema": producer_module.SCHEMA,
            "source_sha256": sha256(producer_module.SOURCE.read_bytes()).hexdigest(),
            "image_path": self.graph_image.name,
            "image_sha256": sha256(self.graph_image.read_bytes()).hexdigest(),
            "compiler_sha256": "f" * 64,
        }
        self.graph_path.write_bytes(wire(self.graph_value) + b"\n")
        self.graph_pin = sha256(self.graph_path.read_bytes()).hexdigest()
        self.graph = object.__new__(NativeCoreModuleGraph)
        self.graph.admitted_manifest_sha256 = self.graph_pin
        self.graph.admitted_source_sha256 = self.graph_value["source_sha256"]
        self.graph.image_sha256 = self.graph_value["image_sha256"]
        self.loader = self.stack.enter_context(patch.object(
            producer_module, "installed_module_graph", return_value=self.graph))
        self.compiler_factory = self.stack.enter_context(patch.object(
            producer_module, "_ModuleCompiler", side_effect=_CompilerObservation))

    def select(self, **updates):
        options = {
            "profile": producer_module.PROFILE,
            "graph_manifest": str(self.graph_path), "graph_manifest_sha256": self.graph_pin,
            "compiler_manifest": str(self.compiler_path),
            "compiler_manifest_sha256": self.compiler_pin,
        }
        options.update(updates)
        return producer_module.module_selfhost_producer_scope(**options)

    def open_scope(self):
        return self.stack.enter_context(self.select())

    def observation(self, checked=None):
        checked = linked_core() if checked is None else checked
        interfaces = {
            "schema": "source-control-interface-observation",
            "interface_sha256": "1" * 64, "workspace_input_sha256": "2" * 64,
            "claims": {"contracts_checked": True, "target_executed": False},
            "graph": {"native_image_sha256": self.graph_value["image_sha256"],
                      "native_graph_input_sha256": "3" * 64,
                      "native_graph_result_sha256": "4" * 64},
        }
        report = {**deepcopy(interfaces), "structural_origin": {"source_control_only": True}}
        return checked, interfaces, report, b"explicit-source-control-projection"

    def admission(self, checked=None):
        checked, interfaces, report, projection = self.observation(checked)
        link = self.stack.enter_context(patch.object(
            producer_module, "_link_module_workspace_with_projection",
            return_value=(checked, report, projection)))
        receipt = self.stack.enter_context(patch.object(
            producer_module, "check_module_workspace_receipt", return_value=projection))
        return checked, interfaces, report, projection, link, receipt


class ModuleSelfhostProducerSourceTests(_ModuleSourceFixture, unittest.TestCase):
    def test_partial_operator_selection_never_loads_either_image(self):
        fields = ("profile", "graph_manifest", "graph_manifest_sha256",
                  "compiler_manifest", "compiler_manifest_sha256")
        for field in fields:
            with self.subTest(field=field), self.assertRaises(selfhost.SelfhostBuildRejected):
                with self.select(**{field: None}):
                    pass
        self.loader.assert_not_called()
        self.compiler_factory.assert_not_called()
        self.assertIsNone(producer_module.selected_module_selfhost_producer())

    def test_unknown_profile_and_bad_manifest_pin_refuse_before_loader(self):
        for update in ({"profile": "module-auto"},
                       {"graph_manifest_sha256": "A" * 64},
                       {"compiler_manifest_sha256": "b" * 63},
                       {"graph_manifest": "graph.json"},
                       {"compiler_manifest": "compiler.json"},
                       {"graph_manifest_sha256": "0" * 64}):
            with self.subTest(update=update), self.assertRaises(selfhost.SelfhostBuildRejected):
                with self.select(**update):
                    pass
        self.loader.assert_not_called()
        self.compiler_factory.assert_not_called()

    def test_closed_graph_manifest_refuses_unknown_fields_and_image_traversal(self):
        for mutation in ({"authority": True}, {"image_path": "../graph.bin"}):
            value = {**self.graph_value, **mutation}
            raw = wire(value) + b"\n"
            self.graph_path.write_bytes(raw)
            with self.subTest(mutation=mutation), self.assertRaises(selfhost.SelfhostBuildRejected):
                with self.select(graph_manifest_sha256=sha256(raw).hexdigest()):
                    pass
        self.loader.assert_not_called()

    def test_graph_pin_cannot_authorize_replaced_image(self):
        self.graph_image.write_bytes(b"replacement")
        with self.assertRaises(selfhost.SelfhostBuildRejected):
            with self.select():
                pass
        self.loader.assert_not_called()

    def test_loaded_graph_identity_must_equal_all_captured_files(self):
        self.graph.admitted_manifest_sha256 = "0" * 64
        with self.assertRaises(selfhost.SelfhostBuildRejected):
            with self.select():
                pass
        self.compiler_factory.assert_not_called()

    def test_scope_restores_selection_on_exception_and_rejects_nesting(self):
        with self.assertRaisesRegex(RuntimeError, "primary"):
            with self.select() as selected:
                self.assertIs(producer_module.selected_module_selfhost_producer(), selected)
                with self.assertRaises(selfhost.SelfhostBuildRejected):
                    with self.select():
                        pass
                raise RuntimeError("primary")
        self.assertIsNone(producer_module.selected_module_selfhost_producer())

    def test_selection_rechecks_full_file_bytes_and_installed_source_each_request(self):
        for changed in ("graph", "compiler", "installed-source"):
            with self.subTest(changed=changed):
                selected = self.open_scope()
                try:
                    if changed == "graph":
                        self.graph_image.write_bytes(b"changed full graph bytes")
                    elif changed == "compiler":
                        self.compiler_path.write_bytes(b"changed full compiler bytes")
                    else:
                        self.source_hash = "d" * 64
                    with self.assertRaises(selfhost.SelfhostBuildRejected):
                        selected.check_selection()
                finally:
                    # Closing an altered selection must reject and still reset
                    # the ContextVar. A new fixture owns the next independent case.
                    with self.assertRaises(selfhost.SelfhostBuildRejected):
                        self.stack.close()
                    self.assertIsNone(producer_module.selected_module_selfhost_producer())
                if changed != "installed-source":
                    self.setUp()

    def test_mutable_state_cannot_contain_either_pinned_manifest_or_image(self):
        selected = self.open_scope()
        selected.check_namespace(self.root / "state")
        with self.assertRaises(selfhost.SelfhostBuildRejected):
            selected.check_namespace(self.root)

    def test_complete_v8_and_v9_admission_preserves_private_call_and_receipt(self):
        selected = self.open_scope()
        for version in (8, 9):
            checked, interfaces, report, projection = self.observation(linked_core(version))
            before = deepcopy(report)
            with patch.object(producer_module, "_link_module_workspace_with_projection",
                              return_value=(checked, report, projection)) as link, \
                 patch.object(producer_module, "check_module_workspace_receipt",
                              return_value=projection) as receipt:
                admitted = selected.admit_workspace(b"original-module", entry="public",
                                                     timeout_seconds=30)
            self.assertEqual(admitted["program"].canonical_bytes, checked.canonical_bytes)
            self.assertEqual(admitted["interfaces"], interfaces)
            self.assertEqual(admitted["origin"], report["structural_origin"])
            self.assertEqual(report, before)
            self.assertEqual([row["name"] for row in admitted["program"].as_dict()["functions"]],
                             ["provider", "public"])
            self.assertEqual(admitted["program"].as_dict()["functions"][1]["blocks"][0]["ops"][0]
                             ["attrs"], {"function": "provider"})
            link.assert_called_once_with(b"original-module", native=self.graph,
                target=selfhost.TARGET, include_provenance=True)
            receipt.assert_called_once_with(b"original-module", checked.canonical_bytes,
                {"native_image_sha256": self.graph.image_sha256}, interfaces,
                target=selfhost.TARGET)

    def test_missing_public_export_and_legacy_schema_refuse_before_compiler(self):
        selected = self.open_scope()
        _, _, _, _, link, _ = self.admission()
        for name in ("provider", "absent"):
            with self.subTest(name=name), self.assertRaises(selfhost.SelfhostBuildRejected):
                selected.admit_workspace(b"original-module", entry=name, timeout_seconds=30)
        from tools.hia_agent_native_qualification import add_program
        with self.assertRaises(selfhost.SelfhostBuildRejected):
            producer_module.require_module_selfhost_core(add_program())

    def test_budget_domain_is_finite_and_does_not_expand_original_timeout(self):
        selected = self.open_scope()
        with patch.object(producer_module, "_link_module_workspace_with_projection") as link:
            for value in (0, -1, 301, True, "30", float("inf"), float("nan")):
                with self.subTest(value=value), self.assertRaises(selfhost.SelfhostBuildRejected):
                    selected.admit_workspace(b"module", entry="public", timeout_seconds=value)
        link.assert_not_called()

    def test_emit_rechecks_all_canonical_bytes_interfaces_and_operator_selection(self):
        selected = self.open_scope()
        checked, interfaces, _, _, link, _ = self.admission()
        expected = selected.binding()
        for field in ("canonical", "interfaces", "binding", "interface-bool-type", "binding-bool-type"):
            core = linked_core(increment=8).canonical_bytes if field == "canonical" else checked.canonical_bytes
            claims = {**interfaces, "interface_sha256": "9" * 64} if field == "interfaces" else interfaces
            binding = {**expected, "graph_image_sha256": "9" * 64} if field == "binding" else expected
            if field == "interface-bool-type":
                claims = deepcopy(interfaces)
                claims["claims"]["contracts_checked"] = 1
                claims["claims"]["target_executed"] = 0
            if field == "binding-bool-type":
                binding = deepcopy(expected)
                binding["compiler"]["whole_worker_self_hosted"] = 0
            with self.subTest(field=field), \
                 patch.object(producer_module, "_build_linked_module_selfhost") as compiler, \
                 self.assertRaises(selfhost.SelfhostBuildRejected):
                selected.build_workspace(b"same-original-module", self.root / "refused.o",
                    entry="public", expected_canonical_core=core, expected_interfaces=claims,
                    expected_binding=binding, timeout_seconds=30)
            compiler.assert_not_called()
        self.assertEqual(link.call_count, 5)
        self.assertFalse((self.root / "refused.o").exists())

    def test_emit_passes_entire_checked_core_and_one_deadline_to_original_builder(self):
        selected = self.open_scope()
        checked, interfaces, _, _, link, _ = self.admission()
        expected = selected.binding()
        with patch.object(producer_module.time, "monotonic", return_value=100.0), \
             patch.object(producer_module, "_build_linked_module_selfhost",
                          return_value={"source_control_only": True}) as compiler:
            result = selected.build_workspace(b"same-original-module", self.root / "object",
                entry="public", expected_canonical_core=checked.canonical_bytes,
                expected_interfaces=interfaces, expected_binding=expected, timeout_seconds=30)
        self.assertEqual(result, {"source_control_only": True})
        self.assertEqual(compiler.call_args.args[0].canonical_bytes, checked.canonical_bytes)
        self.assertEqual(compiler.call_args.args[1], interfaces)
        self.assertEqual(compiler.call_args.kwargs, {
            "target": selfhost.TARGET, "manifest": self.compiler_path,
            "manifest_sha256": self.compiler_pin, "deadline": 130.0})
        link.assert_called_once()

    def test_graph_contract_refusal_cannot_fall_back_to_any_compiler(self):
        selected = self.open_scope()
        from hepta.hia_module_interface import ModuleInterfaceRejected
        refused = ModuleInterfaceRejected("E_HIA_MODULE_CONTRACT", "effects or returned loan differs")
        with patch.object(producer_module, "_link_module_workspace_with_projection",
                          side_effect=refused), \
             patch.object(producer_module, "_build_linked_module_selfhost") as compiler, \
             self.assertRaises(ModuleInterfaceRejected) as observed:
            selected.build_workspace(b"module", self.root / "refused.o", entry="public",
                expected_canonical_core=b"not-used", expected_interfaces={}, expected_binding={},
                timeout_seconds=30)
        self.assertIs(observed.exception, refused)
        compiler.assert_not_called()


class ModuleSelfhostWorkerSourceTests(unittest.TestCase):
    def run_worker(self, arguments):
        with patch("sys.argv", ["hia_agent_worker", *arguments]), \
             patch("sys.stderr", new_callable=io.StringIO) as stderr:
            result = worker.main()
        return result, stderr.getvalue()

    def flags(self):
        return ["--module-selfhost-profile", producer_module.PROFILE,
                "--module-selfhost-graph-manifest", "/operator/graph.json",
                "--module-selfhost-graph-manifest-sha256", "a" * 64,
                "--selfhost-compiler-manifest", "/operator/compiler.json",
                "--selfhost-compiler-sha256", "b" * 64]

    def test_each_partial_selection_refuses_before_source_or_state_effects(self):
        flags = self.flags()
        with patch.object(producer_module, "module_selfhost_producer_scope") as scope, \
             patch.object(worker, "_reference_run") as run:
            for index in range(0, len(flags), 2):
                result, message = self.run_worker(flags[:index] + flags[index + 2:])
                self.assertEqual(result, 2)
                self.assertIn("all five explicit", message)
        scope.assert_not_called()
        run.assert_not_called()

    def test_all_five_fields_are_forwarded_only_to_the_selected_original_worker(self):
        with patch.object(producer_module, "module_selfhost_producer_scope") as scope, \
             patch.object(worker, "_reference_run", return_value=17) as run, \
             patch.object(worker, "_run", side_effect=AssertionError("implicit helper routing")):
            result, _ = self.run_worker(self.flags())
        self.assertEqual(result, 17)
        scope.assert_called_once_with(producer_module.PROFILE,
            graph_manifest="/operator/graph.json", graph_manifest_sha256="a" * 64,
            compiler_manifest="/operator/compiler.json", compiler_manifest_sha256="b" * 64)
        run.assert_called_once()

    def test_other_producer_delivery_and_helper_selections_refuse_before_dispatch(self):
        for flag, value in (
                ("--native-helpers-manifest", "/operator/helper.json"),
                ("--selfhost-delivery-profile", "selfhost-scalar-shared-v1"),
                ("--macos-clang", "/usr/bin/clang"),
                ("--hosted-scalar-object-lowering-manifest", "/operator/lowering.json")):
            with self.subTest(flag=flag), \
                 patch.object(producer_module, "module_selfhost_producer_scope") as scope, \
                 patch.object(worker, "_reference_run") as run:
                result, message = self.run_worker(self.flags() + [flag, value])
                self.assertEqual(result, 2)
                self.assertIn("exclusive", message)
                scope.assert_not_called()
                run.assert_not_called()


class ModuleSelfhostAgentSourceTests(_ModuleSourceFixture, unittest.TestCase):
    def fake_compile(self, checked, output, **options):
        self.assertEqual(options["expected_core_sha256"], checked.sha256)
        self.assertEqual(options["target"], selfhost.TARGET)
        self.assertEqual(options["kind"], "object")
        self.assertEqual(Path(options["manifest"]), self.compiler_path)
        self.assertEqual(options["manifest_sha256"], self.compiler_pin)
        selected = self.selected.compiler.description()
        core = checked.as_dict()
        core["exports"] = core.get("exports", sorted(checked.scalar_entrypoints))
        compiler_wire = wire(core)
        data = b"\x7fELF-source-control-only-" + checked.canonical_bytes
        Path(output).write_bytes(data)
        receipt = {
            "schema": "hepta.hia.program.selfhost-native.v1", "ok": True,
            "status": "native_emitted_not_executed", "profile": selfhost.PROFILE,
            "target": selfhost.TARGET, "kind": "object", "output": str(output),
            "input_sha256": checked.input_sha256, "core_sha256": checked.sha256,
            "compiler_wire_sha256": sha256(compiler_wire).hexdigest(),
            "artifact_sha256": sha256(data).hexdigest(), "object_sha256": sha256(data).hexdigest(),
            "artifact_bytes": len(data), "exports": core["exports"],
            **{key: selected[key] for key in ("compiler_manifest_sha256",
                "compiler_executable_sha256", "compiler_source_sha256",
                "compiler_cold_report_sha256", "compiler_provenance")},
            "capture": {"returncode": 0, "execution": "sealed-memfd-exec",
                "leader_reaped": True, "stdout_complete": True, "stderr_complete": True,
                "stderr_bytes": 0, "stdin_sha256": sha256(compiler_wire).hexdigest(),
                "stdin_written_bytes": len(compiler_wire),
                "stdout_sha256": sha256(data).hexdigest(), "stdout_bytes": len(data)},
            "claims": {"native_representation_and_codegen": True, "python_emitter_used": False,
                "external_linker_used": False, "fallback_used": False, "compiler_executed": True,
                "generated_program_executed": False, "hosted_cli_and_publication": True,
                "operator_pin_is_correctness_proof": False, "whole_native_delivery_qualified": False,
                "production_activated": False},
        }
        return receipt

    def service_fixture(self, version=8):
        self.selected = self.open_scope()
        checked, interfaces, report, projection, link, receipt = self.admission(linked_core(version))
        self.stack.enter_context(patch.object(agent, "check_module_workspace_receipt",
                                             return_value=projection))
        compiler = self.stack.enter_context(patch.object(
            selfhost, "_build_program_selfhost_until", side_effect=self.fake_compile))
        service = HIAAgentService(self.root / "state")
        self.addCleanup(service.close)
        session = Session(ToolClient(service.call), prefix=self._testMethodName)
        session.freeze({"schema": "hepta.hia.agent.compile-only-workload.v1",
                        "entry": "public"},
                       objective={"schema": "hepta.hia.agent.objective.v1",
                           "metric": "artifact_bytes", "required_claims": ["core_admission"],
                           "allow_unchanged": True, "min_improvement_ratio": 0.0},
                       budget={"max_native_wall_ms": 30000})
        return service, session, checked, link, compiler

    def test_discovery_retains_object_only_scope_and_no_machine_proof_or_execution(self):
        service, session, _, _, compiler = self.service_fixture()
        backend = session.read_json(session.manifest["profile_manifests"]["backend"])
        self.assertEqual(backend["profile"], producer_module.PROFILE)
        self.assertEqual(backend["core_schemas"],
                         ["hepta.hia.program.v8", "hepta.hia.program.v9"])
        self.assertEqual(backend["output_kinds"], ["object"])
        self.assertFalse(backend["machine_map_available"])
        for name in ("target_execution_enabled", "evaluate_supported", "adopt_supported",
                     "rollback_supported", "slot_invocation_supported"):
            self.assertIs(backend[name], False)
        compiler.assert_not_called()

    def test_import_verify_emit_and_durable_replay_bind_full_core_without_reexecution(self):
        service, session, checked, link, compiler = self.service_fixture(version=9)
        original = {"source_control_only": "native graph is mocked in this finite source test"}
        candidate = session.import_program(original, format=producer_module.MCP_FORMAT)
        self.assertEqual(session.read(candidate), checked.canonical_bytes)
        verified = session.verify(candidate)
        self.assertEqual(link.call_count, 2)
        args = session.arguments(candidate=candidate, backend_profile=session.backend,
            output_kind="object", codegen={"kind": "canonical",
                "lowering_profile": session.profiles["lowering"]},
            verification_receipts=[verified["verification_receipt"]])
        first = session.client.call("hia_emit", args)
        self.assertEqual(first["result"]["codegen_backend"], "hia-selfhost-module")
        self.assertFalse(first["result"]["native_execution_observed"])
        self.assertEqual(link.call_count, 3)
        self.assertEqual(compiler.call_count, 1)
        data = session.read(first["result"]["native_artifact"])
        self.assertEqual(data, b"\x7fELF-source-control-only-" + checked.canonical_bytes)
        self.assertEqual(session.client.call("hia_emit", args), first)
        self.assertEqual(link.call_count, 3)
        self.assertEqual(compiler.call_count, 1)
        service.close()
        restarted = HIAAgentService(self.root / "state")
        self.addCleanup(restarted.close)
        self.assertEqual(ToolClient(restarted.call).call("hia_emit", args), first)
        self.assertEqual(link.call_count, 3)
        self.assertEqual(compiler.call_count, 1)


    def test_stale_selection_is_refused_before_module_positions(self):
        from hepta import hia_module_source_map as module_maps
        service, session, _, link, compiler = self.service_fixture()
        source = service.store.put(wire({"source_control_only": True}), "input")
        request = {"context": session.context, "change": {
            "kind": "import", "format": producer_module.MCP_FORMAT, "source": source}}
        for code in ("E_HIA_IMPLEMENTATION_STALE", "E_HIA_MODULE_SELFHOST_PROFILE"):
            failure = AgentRejected(code, "source-control current-selection refusal")
            with self.subTest(code=code), patch.object(
                    agent, "check_current", side_effect=failure), patch.object(
                    module_maps, "typed_module_positions",
                    side_effect=AssertionError("positions before current selection")) as positions:
                with self.assertRaises(AgentRejected) as caught:
                    agent.create_candidate(service, request)
                self.assertIs(caught.exception, failure)
                positions.assert_not_called()
        link.assert_not_called()
        compiler.assert_not_called()

    def test_original_core_refusal_retains_module_input_and_error(self):
        from hepta import hia_agent_contract as contract
        from hepta import hia_module_source_map as module_maps
        from hepta.hia_program import HIAProgramRejected
        from tests.test_hia_rejection_diagnostics import actual_core_refusal, core_refusal_documents
        service, session, _, link, compiler = self.service_fixture(version=9)
        raw = (json.dumps({"source_transport_fixture": "module π"},
                          ensure_ascii=False, indent=2).replace("\n", "\r\n") + "\r\n").encode()
        source = service.store.put(raw, "input")
        request = {"context": session.context, "change": {
            "kind": "import", "format": producer_module.MCP_FORMAT, "source": source}}
        original_positions = module_maps.typed_module_positions
        for unavailable in (False, True):
            for name, invalid in core_refusal_documents():
                failure = actual_core_refusal(invalid)
                calls = []

                def positions(actual):
                    self.assertEqual(actual, raw)
                    calls.append("positions")
                    if unavailable:
                        raise ValueError("original position arena unavailable")
                    return original_positions(actual)

                def refused(*args, **options):
                    calls.append("admission")
                    raise failure

                link.side_effect = refused
                with self.subTest(case=name, unavailable=unavailable), patch.object(
                        module_maps, "typed_module_positions", side_effect=positions) as mapping:
                    with self.assertRaises(HIAProgramRejected) as caught:
                        agent.create_candidate(service, request)
                    self.assertIs(caught.exception, failure)
                    self.assertEqual(calls, ["positions", "admission"])
                    mapping.assert_called_once_with(raw)
                    response = service._error("module-refusal-" + name, failure)
                    contract.validate(response, service.tools["hia_candidate"]["outputSchema"])
                    self.assertEqual(response["status"], "rejected")
                    self.assertEqual(response["error"]["code"], failure.code)
                    self.assertEqual(response["error"]["message"], str(failure))
                    details, _ = service.store.get_json(response["error"]["details_artifact"])
                    self.assertEqual(details["source_artifact"], source)
                    self.assertEqual(details["source_format"], producer_module.MCP_FORMAT)
                    self.assertEqual(details["diagnostic"]["core_location"], failure.location)
                    self.assertEqual(details["diagnostic"]["core_related_values"],
                                     list(failure.related_values))
                    self.assertEqual(details["diagnostic"]["source_sha256"],
                                     sha256(raw).hexdigest())
                    if unavailable:
                        self.assertEqual(failure.source_mapping["status"], "unavailable")
                        self.assertEqual(failure.source_mapping["reason"],
                                         "original position arena unavailable")
        self.assertEqual(link.call_count, 6)
        compiler.assert_not_called()

    def test_noncore_module_refusals_keep_the_original_error_boundary(self):
        from hepta import hia_module_source_map as module_maps
        from hepta.hia_core_module_graph_image import CoreModuleRejected
        service, session, _, link, compiler = self.service_fixture()
        raw = wire({"source_transport_fixture": "module"})
        source = service.store.put(raw, "input")
        request = {"context": session.context, "change": {
            "kind": "import", "format": producer_module.MCP_FORMAT, "source": source}}
        for failure in (CoreModuleRejected("source graph refusal"),
                        ValueError("source selection refusal")):
            link.side_effect = failure
            with self.subTest(error=type(failure).__name__), patch.object(
                    module_maps, "typed_module_positions",
                    side_effect=ValueError("original position arena unavailable")):
                with self.assertRaises(type(failure)) as caught:
                    agent.create_candidate(service, request)
                self.assertIs(caught.exception, failure)
                self.assertFalse(hasattr(failure, "pending_core_diagnostic"))
        self.assertEqual(link.call_count, 2)
        compiler.assert_not_called()

    def test_interface_refusal_details_survive_real_service_journal_replay(self):
        from hepta import hia_module_source_map as maps
        from hepta.hia_module_interface import _adapt_typed, TARGET, ModuleInterfaceRejected
        from tests.test_hia_module_source_map import wrapper, assert_interface_span
        from tests.test_hia_returned_loan_interfaces import choose_loan
        service, session, _, link, compiler = self.service_fixture(version=9)
        document = wrapper(choose_loan(9))
        document['modules'][0]['interface']['exports'][0]['return_loans'] = [False]
        raw = ('\r\n' + json.dumps(document, ensure_ascii=False, indent=2).replace('\n', '\r\n')
               + '\r\n').encode('utf-8')
        with self.assertRaises(ModuleInterfaceRejected) as ordinary:
            _adapt_typed(raw, TARGET)
        link.side_effect = lambda actual, **options: _adapt_typed(actual, TARGET)
        source = service.store.put(raw, 'input')
        original_positions = maps.typed_module_positions
        for unavailable in (False, True):
            request = session.arguments(change={'kind': 'import', 'format': producer_module.MCP_FORMAT,
                                                'source': source})
            with self.subTest(unavailable=unavailable), patch.object(
                    maps, 'typed_module_positions',
                    side_effect=ValueError('original arena unavailable') if unavailable
                                else original_positions) as positions:
                response = session.client.call('hia_candidate', request, expected_status='rejected')
                repeated = session.client.call('hia_candidate', request, expected_status='rejected')
            self.assertEqual(response, repeated)
            self.assertEqual(positions.call_count, 1)
            self.assertEqual(response['error']['code'], ordinary.exception.code)
            self.assertEqual(response['error']['message'], str(ordinary.exception))
            details = session.read_json(response['error']['details_artifact'])
            self.assertEqual(details['schema'], 'hepta.hia.module-interface-diagnostic.v1')
            self.assertEqual(details['source_artifact'], source)
            self.assertFalse(details['accepted'])
            self.assertFalse(details['native_artifact_created'])
            if unavailable:
                self.assertIsNone(details['diagnostic']['span'])
                self.assertEqual(details['diagnostic']['source_mapping']['status'], 'unavailable')
                self.assertEqual(details['diagnostic']['source_mapping']['reason'],
                                 'original arena unavailable')
            else:
                assert_interface_span(self, details['diagnostic'], raw, document,
                    '/modules/0/interface/exports/0/return_loans/0', ordinary.exception.code)
        self.assertEqual(link.call_count, 2)
        compiler.assert_not_called()

    def test_large_invalid_signature_keeps_its_refusal_and_bounded_explicit_paths(self):
        from hepta.hia_module_interface import _adapt_typed, TARGET, ModuleInterfaceRejected
        from tests.test_hia_module_source_map import simple
        service, session, _, link, compiler = self.service_fixture(version=9)
        document = simple()
        document['modules'][0]['interface']['exports'][0]['params'] = ['not-a-core-type'] * 4096
        raw = json.dumps(document, ensure_ascii=False, separators=(',', ':')).encode('utf-8')
        with self.assertRaises(ModuleInterfaceRejected) as ordinary:
            _adapt_typed(raw, TARGET)
        link.side_effect = lambda actual, **options: _adapt_typed(actual, TARGET)
        source = service.store.put(raw, 'input')
        response = session.client.call('hia_candidate', session.arguments(change={
            'kind': 'import', 'format': producer_module.MCP_FORMAT, 'source': source}),
            expected_status='rejected')
        self.assertEqual(response['error']['code'], ordinary.exception.code)
        self.assertEqual(response['error']['message'], str(ordinary.exception))
        details = session.read_json(response['error']['details_artifact'])
        location = details['diagnostic']['interface_location']
        self.assertEqual(len(location['paths']), 32)
        self.assertFalse(location['paths_complete'])
        self.assertTrue(location['related_paths_complete'])
        self.assertEqual(location['paths'][0], '/modules/0/interface/exports/0/params/0')
        self.assertEqual(details['source_sha256'], sha256(raw).hexdigest())
        self.assertFalse(details['accepted'])
        self.assertEqual(link.call_count, 1)
        compiler.assert_not_called()

    def test_success_reuses_the_original_position_observation(self):
        from hepta import hia_module_source_map as module_maps
        service, session, checked, link, compiler = self.service_fixture()
        original_positions = module_maps.typed_module_positions
        calls = []

        def positions(raw):
            calls.append("positions")
            return original_positions(raw)

        def admitted(*args, **options):
            calls.append("admission")
            return link.return_value

        link.side_effect = admitted
        with patch.object(module_maps, "typed_module_positions", side_effect=positions) as mapping:
            candidate = session.import_program({"source_control_only": True},
                                               format=producer_module.MCP_FORMAT)
        self.assertEqual(session.read(candidate), checked.canonical_bytes)
        self.assertEqual(calls, ["positions", "admission"])
        self.assertEqual(mapping.call_count, 1)
        self.assertEqual(link.call_count, 1)
        compiler.assert_not_called()

    def test_retained_selection_boolean_type_drift_is_refused_before_fresh_graph(self):
        service, session, _, link, compiler = self.service_fixture()
        candidate = session.import_program({"source_control_only": True},
                                           format=producer_module.MCP_FORMAT)
        raw, metadata = service.store.get(candidate, kind="core")
        record, _ = service.store.get_json(metadata["module_selfhost_binding"],
                                          kind="module-selfhost-binding")
        record["selected_binding"]["compiler"]["whole_worker_self_hosted"] = 0
        alternate = service.store.json(record, "module-selfhost-binding")
        changed = service.store.put(raw, "core", {
            **metadata, "module_selfhost_binding": alternate})
        with self.assertRaises(AgentRejected) as failure:
            agent.candidate_inputs(service, changed, session.context, fresh_admission=True)
        self.assertEqual(failure.exception.code, "E_HIA_RECEIPT_BINDING")
        self.assertEqual(link.call_count, 1)
        compiler.assert_not_called()

    def test_native_subject_claims_and_shared_delivery_refuse_before_compiler(self):
        service, session, _, _, compiler = self.service_fixture()
        candidate = session.import_program({"source_control_only": True},
                                           format=producer_module.MCP_FORMAT)
        native_subject = {"kind": "native_artifact", "backend_profile": session.backend,
                          "native_artifact": candidate, "build_receipt": candidate}
        for claims, subject, base in (
                (["encoding_check"], native_subject, None),
                (["lowering_refinement"], native_subject, None),
                (["behavior_equivalence"], {"kind": "core"}, candidate)):
            # These are valid original catalog requests. The selected producer
            # must refuse them before reading a native artifact or compiler.
            response = session.client.call("hia_verify", session.arguments(
                candidate=candidate, base_program=base,
                validation_profile=session.profiles["validation"],
                subject=subject, claims=claims), expected_status="rejected")
            self.assertEqual(response["error"]["code"], "E_HIA_MODULE_SELFHOST_PROFILE")
        verified = session.verify(candidate)
        response = session.client.call("hia_emit", session.arguments(
            candidate=candidate, backend_profile=session.backend, output_kind="shared",
            codegen={"kind": "canonical", "lowering_profile": session.profiles["lowering"]},
            verification_receipts=[verified["verification_receipt"]]), expected_status="rejected")
        self.assertEqual(response["error"]["code"], "E_HIA_MODULE_SELFHOST_PROFILE")
        compiler.assert_not_called()


class ModuleSelfhostDiscoverySourceTests(unittest.TestCase):
    def test_module_package_registry_share_the_operator_declaration_without_selection(self):
        from hepta.hia_module_interface import module_selfhost_continuation_profile
        from hepta.hia_module_package import module_package_profile
        from hepta.hia_language_registry import language_registry, render_language_reference
        expected = producer_module.module_selfhost_mcp_profile()
        direct = module_selfhost_continuation_profile()
        package = module_package_profile()["selfhost_continuation"]
        registry = language_registry()
        self.assertEqual(wire(package), wire(direct))
        self.assertEqual(wire(registry["module_interfaces"]["selfhost_continuation"]), wire(direct))
        self.assertEqual(wire(registry["module_packages"]["selfhost_continuation"]), wire(direct))
        self.assertEqual(wire(direct["MCP_operator_route"]), wire(expected))
        self.assertIs(direct["MCP_available"], False)
        self.assertIs(expected["MCP_available"], False)
        self.assertIs(expected["Rust_MCP_transport_qualified"], False)
        self.assertIn(producer_module.PROFILE, render_language_reference())
        self.assertIsNone(producer_module.selected_module_selfhost_producer())

    def test_operator_declaration_uses_existing_input_and_never_supplies_executable_authority(self):
        declaration = producer_module.module_selfhost_mcp_profile()
        self.assertEqual(declaration["candidate_import_format"], producer_module.MCP_FORMAT)
        self.assertEqual(declaration["core_schemas"], sorted(selfhost.CORE_SCHEMAS))
        self.assertEqual(declaration["target"], selfhost.TARGET)
        self.assertEqual(declaration["output_kinds"], ["object"])
        self.assertEqual(declaration["supported_claims"], ["core_admission"])
        self.assertEqual(len(declaration["operator_flags"]), 5)
        for name in ("target_execution_enabled", "slot_invocation_supported",
                     "machine_map_available", "machine_refinement_proved",
                     "compiler_pin_is_correctness_proof", "whole_native_delivery_qualified"):
            self.assertIs(declaration[name], False)
        self.assertTrue(declaration["complete_canonical_core_required"])
        self.assertTrue(declaration["fresh_graph_and_interface_admission_before_compile"])


if __name__ == "__main__":
    unittest.main()
