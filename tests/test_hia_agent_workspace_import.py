"""Native workspace output enters the existing public Core import and slot path.

This is an in-process public-tool regression, not a real MCP transport or a
common installed-release qualification. The existing native workspace fixture
supplies the compiler and linker; no alternate service or catalog is created.
"""
from contextlib import ExitStack
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_service import HIAAgentService
from tests import test_hia_core_workspace_json_native as workspace_tests
from tools.hia_agent_native_qualification import (
    Session, ToolClient, add_program, exhaustive_u8_workload, json_bytes,
)


def workspace(*, optimized=False, increment=17):
    """Three genuine modules; both imports must survive every admitted rewrite."""
    modules = []
    for name, target in (("application", "adapter"), ("adapter", "arithmetic")):
        core = add_program(optimized=True, increment=increment, module=name)
        core["functions"][0]["blocks"][0]["ops"] = [{
            "op": "call", "args": ["x"], "out": [{"name": "answer", "type": "u8"}],
            "attrs": {"function": "next"}}]
        modules.append({"core": core, "exports": ["transform"], "imports": [
            {"alias": "next", "module": target, "symbol": "transform"}]})
    modules.append({"core": add_program(optimized=optimized, increment=increment,
        module="arithmetic", redundant_additions=0 if optimized else 128),
        "exports": ["transform"], "imports": []})
    return {"schema": "hepta.hia.core-workspace.v1", "entry": "application", "modules": modules}


class AgentWorkspaceImportTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Retain the existing independent VM-before-native witness and its
        # original cold-report or B0/B1/B2 build path and resource limits.
        workspace_tests.CoreWorkspaceJsonNativeTests.setUpClass.__func__(cls)

    @classmethod
    def tearDownClass(cls):
        workspace_tests.CoreWorkspaceJsonNativeTests.tearDownClass.__func__(cls)

    def linked(self, **options):
        with (patch("hepta.hia_core_module_graph_native.encode_workspace",
                    side_effect=AssertionError("host workspace encoder entered")),
              patch("hepta.hia_core_module_graph_native.link_workspace",
                    side_effect=AssertionError("host workspace materializer entered"))):
            raw = self.native.run(json_bytes(workspace(**options)))
        document = json.loads(raw)
        self.assertEqual(document["exports"], ["transform"])
        self.assertEqual([fn["name"] for fn in document["functions"]], ["transform", "f1", "f2"])
        self.assertEqual([op["attrs"]["function"] for fn in document["functions"]
                          for block in fn["blocks"] for op in block["ops"] if op["op"] == "call"],
                         ["f1", "f2"])
        # Import the exact native-produced text, not a host reconstruction.
        return raw.decode("utf-8")

    def test_native_workspace_public_tools_adopt_rollback_leases_and_store_reopen(self):
        baseline_text, candidate_text = self.linked(), self.linked(optimized=True)
        with tempfile.TemporaryDirectory(dir=self.folder) as directory:
            state = Path(directory) / "state"
            service = HIAAgentService(state)
            try:
                client = ToolClient(service.call)
                session = Session(client, prefix="native-workspace-public-import")
                workload = exhaustive_u8_workload(increment=17)
                session.freeze(workload, budget={"max_candidates": 8})
                baseline = session.import_program(baseline_text)
                objective = {"schema": "hepta.hia.agent.objective.v1", "metric": "artifact_bytes",
                    "required_claims": ["core_admission", "behavior_equivalence", "encoding_check"],
                    "allow_unchanged": True, "min_improvement_ratio": 0.0}
                session.freeze(workload, baseline=baseline, objective=objective,
                               budget={"max_candidates": 8})
                candidate = session.import_program(candidate_text)
                sources = [record["arguments"]["source"]["text"] for record in client.records
                           if record["tool"] == "hia_artifact"
                           and record["arguments"]["source"].get("text") in (baseline_text, candidate_text)]
                self.assertEqual(sources, [baseline_text, candidate_text])
                view = client.result("hia_inspect", session.arguments(mutable=False,
                    program=baseline, view="summary"))
                session.read_json(view["view_artifact"])
                original_check = session.verify(baseline)
                candidate_check = session.verify(candidate, base=baseline,
                    claims=["core_admission", "behavior_equivalence"])
                self.assertTrue(all(item["status"] == "proved" for item in candidate_check["checks"]),
                                candidate_check)
                original = session.emit(baseline, receipts=[original_check["verification_receipt"]])
                revised = session.emit(candidate, receipts=[candidate_check["verification_receipt"]])
                encoding = session.encoding(candidate, revised)
                self.assertTrue(all(item["status"] == "proved" for item in encoding["checks"]), encoding)
                receipts = [candidate_check["verification_receipt"], encoding["verification_receipt"]]
                evaluation = session.evaluate(original, revised, receipts=receipts)
                self.assertTrue(evaluation["planned_workload_complete"])
                self.assertEqual(evaluation["outcome"], "improved")
                adopted = client.result("hia_adopt", session.arguments(target_slot="workspace-import",
                    expected_current={"generation": "0", "epoch": "0"},
                    candidate_artifact=revised["native_artifact"],
                    evaluation_receipt=evaluation["evaluation_receipt"], verification_receipts=receipts))
                lease = service.acquire_slot("workspace-import")
                rolled_back = client.result("hia_rollback", session.arguments(target_slot="workspace-import",
                    expected_current=adopted["current"], retained_generation=adopted["previous"]["generation"],
                    reason="retain the original multi-module program"))
                self.assertEqual(rolled_back["active_artifact"], original["native_artifact"])
                self.assertEqual({record["tool"] for record in client.records}, set(client.tools))
                tables = ("requests", "contexts", "slots", "versions", "execution_budgets")
                before = {table: [tuple(row) for row in service.store.db.execute("SELECT * FROM " + table)]
                          for table in tables}
            finally:
                service.close()

            restarted = HIAAgentService(state)
            try:
                # The existing request journal must win before every replaced
                # operation, including native build/evaluation and publication.
                with ExitStack() as stack:
                    for name in ("artifact", "context", "candidate", "verify", "emit", "evaluate", "adopt", "rollback"):
                        stack.enter_context(patch.object(restarted, "_hia_" + name,
                            side_effect=AssertionError("completed workspace request reexecuted: " + name)))
                    for record in client.records:
                        self.assertEqual(restarted.call(record["tool"], record["arguments"]), record["response"])
                after = {table: [tuple(row) for row in restarted.store.db.execute("SELECT * FROM " + table)]
                         for table in tables}
                self.assertEqual(after, before)
                restored_lease = restarted.acquire_slot("workspace-import")
                for retained, expected in ((lease, revised["native_artifact"]),
                                           (restored_lease, original["native_artifact"])):
                    result = restarted.invoke_lease(retained, "transform", [250])
                    self.assertEqual(result["status"], "returned")
                    self.assertEqual(result["values"], [11])
                    self.assertEqual(result["artifact"], expected)
                    self.assertEqual(result["generation"], retained["generation"])
                    self.assertTrue(result["termination_confirmed"])
                    restarted.release_slot(retained)
            finally:
                restarted.close()

    def test_workspace_envelope_and_changed_call_graph_do_not_gain_unproved_admission(self):
        with tempfile.TemporaryDirectory(dir=self.folder) as directory:
            service = HIAAgentService(Path(directory) / "state")
            try:
                session = Session(ToolClient(service.call), prefix="workspace-proof-boundary")
                session.freeze(exhaustive_u8_workload(increment=17), budget={"max_candidates": 8})
                envelope = session.artifact(workspace())
                session.client.call("hia_candidate", session.arguments(change={
                    "kind": "import", "format": "core-json", "source": envelope}), expected_status="rejected")
                baseline = session.import_program(self.linked())
                # Equal observations do not prove an arbitrary call-graph
                # rewrite: the existing compositional profile retains calls.
                collapsed = json.loads(self.linked(optimized=True))
                collapsed["functions"][0]["blocks"][0]["ops"] = (
                    add_program(optimized=True, increment=17)["functions"][0]["blocks"][0]["ops"])
                candidate = session.import_program(collapsed)
                checked = session.verify(candidate, base=baseline, claims=["behavior_equivalence"])
                self.assertEqual([row["status"] for row in checked["checks"]], ["unknown"])
                wrong = session.import_program(self.linked(optimized=True, increment=18))
                checked = session.verify(wrong, base=baseline, claims=["behavior_equivalence"])
                self.assertEqual([row["status"] for row in checked["checks"]], ["refuted"])
            finally:
                service.close()


if __name__ == "__main__":
    unittest.main()
