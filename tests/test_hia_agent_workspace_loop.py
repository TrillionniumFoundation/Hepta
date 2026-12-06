"""Exact admitted native Core enters the original scripted 11-tool loop.

These are domain integration controls. The installed release and real MCP
restart campaign must separately bind the same native executable and roles.
"""
from contextlib import ExitStack
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_service import HIAAgentService
from tests import test_hia_core_workspace_pipeline as pipeline
from tests.test_hia_agent_workspace_import import workspace
from tools.hia_agent_native_qualification import Session, ToolClient, exhaustive_u8_workload, scripted_loop


class AgentWorkspaceLoopInputTests(unittest.TestCase):
    def test_partial_explicit_selection_refuses_before_any_tool_call(self):
        names = ("baseline_program", "candidate_program", "workload")
        for bits in range(1, 7):
            selected = {name: {} for index, name in enumerate(names) if bits & (1 << index)}
            with self.subTest(selection=tuple(selected)), self.assertRaisesRegex(ValueError, "selected together"):
                scripted_loop(object(), **selected)


class AgentWorkspaceLoopTests(unittest.TestCase):
    call = staticmethod(pipeline.CoreWorkspacePipelineNativeTests.call)
    native_limits = staticmethod(pipeline.CoreWorkspacePipelineNativeTests.native_limits)
    run_cli = pipeline.CoreWorkspacePipelineNativeTests.run_cli

    @classmethod
    def setUpClass(cls):
        pipeline.CoreWorkspacePipelineNativeTests.setUpClass.__func__(cls)

    @classmethod
    def tearDownClass(cls):
        pipeline.CoreWorkspacePipelineNativeTests.tearDownClass.__func__(cls)

    def native_programs(self, version):
        sources = []
        for optimized in (False, True):
            project = workspace(optimized=optimized)
            for module in project["modules"]:
                module["core"]["schema"] = "hepta.hia.program.v" + str(version)
            sources.append(json.dumps(project, separators=(",", ":")).encode())
        programs = []
        with ExitStack() as stack:
            for name in ("json.loads", "hepta.hia_core_workspace_json_native.link_workspace",
                "hepta.hia_core_module_graph_native.link_workspace",
                "hepta.hia_core_module_graph_native.encode_workspace",
                "hepta.hia_agent_assembly.render_assembly", "hepta.hia_program.verify_program"):
                stack.enter_context(patch(name, side_effect=AssertionError("host workspace path entered")))
            for source in sources:
                result = self.run_cli(source, "--core-json")
                self.assertEqual((result.returncode, result.stderr), (0, b""))
                programs.append(result.stdout.decode("utf-8"))
        return programs

    def test_native_stdout_is_the_only_program_input_and_original_requests_reopen(self):
        # v7 is in the intersection of native workspace admission and the
        # existing compositional verifier. This does not relabel the shipping
        # v8/v9 SHA projects or widen their separate proof profiles.
        programs = self.native_programs(7)
        with tempfile.TemporaryDirectory(dir=self.folder) as directory:
            state = Path(directory) / "state"
            service = HIAAgentService(state)
            try:
                client = ToolClient(service.call)
                session = Session(client, prefix="native-workspace-original-loop")
                scenario = scripted_loop(session, target_slot="native-workspace-original-loop",
                    baseline_program=programs[0], candidate_program=programs[1],
                    workload=exhaustive_u8_workload(17))
                imported = [row["arguments"]["source"]["text"] for row in client.records
                    if row["tool"] == "hia_artifact" and row["arguments"]["source"].get("text") in programs]
                self.assertEqual(imported, programs)
                self.assertEqual({row["tool"] for row in client.records}, set(client.tools))
                self.assertEqual(scenario["evaluation"]["outcome"], "improved")
                self.assertEqual(scenario["rollback"]["active_artifact"], scenario["baseline_build"]["native_artifact"])
                tables = ("requests", "contexts", "slots", "versions", "execution_budgets")
                before = {name: [tuple(row) for row in service.store.db.execute("SELECT * FROM " + name)] for name in tables}
            finally:
                service.close()
            restarted = HIAAgentService(state)
            try:
                with ExitStack() as stack:
                    for name in ("artifact", "context", "candidate", "verify", "emit", "evaluate", "adopt", "rollback"):
                        stack.enter_context(patch.object(restarted, "_hia_" + name,
                            side_effect=AssertionError("completed native workspace request was rerun")))
                    for record in client.records:
                        self.assertEqual(restarted.call(record["tool"], record["arguments"]), record["response"])
                after = {name: [tuple(row) for row in restarted.store.db.execute("SELECT * FROM " + name)] for name in tables}
                self.assertEqual(after, before)
                lease = restarted.acquire_slot("native-workspace-original-loop")
                result = restarted.invoke_lease(lease, "transform", [250])
                self.assertEqual(result["values"], [11])
                self.assertTrue(result["termination_confirmed"])
                restarted.release_slot(lease)
            finally:
                restarted.close()

    def test_native_v8_multifunction_admission_cannot_satisfy_unknown_behavior(self):
        programs = self.native_programs(8)
        with tempfile.TemporaryDirectory(dir=self.folder) as directory:
            service = HIAAgentService(Path(directory) / "state")
            try:
                client = ToolClient(service.call)
                session = Session(client, prefix="native-workspace-v8-unknown")
                session.freeze(exhaustive_u8_workload(17))
                baseline = session.import_program(programs[0])
                candidate = session.import_program(programs[1])
                check = session.verify(candidate, base=baseline,
                    claims=["core_admission", "behavior_equivalence"])
                self.assertEqual([row["status"] for row in check["checks"]], ["proved", "unknown"])
                self.assertFalse({"hia_emit", "hia_evaluate", "hia_adopt"} & {row["tool"] for row in client.records})
            finally:
                service.close()


if __name__ == "__main__":
    unittest.main()
