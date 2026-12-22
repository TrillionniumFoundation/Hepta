"""Actual v2 tool cycle; requires the same solver/native tools as the native gate."""
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import verify_program
from tests.test_hia_agent_native_tools import AgentToolCase
from tools.hia_agent_native_qualification import add_assembly_v2, add_program, scripted_loop


class AssemblyV2CycleTests(AgentToolCase):
    def test_twelve_tool_cycle_keeps_v2_intake_through_adoption_and_slot_status(self):
        for optimized, count in ((False, 128), (True, 0)):
            expected = add_program(optimized=optimized, redundant_additions=count)
            expected["schema"] = "hepta.hia.program.v8"
            actual = assemble_program(add_assembly_v2(optimized=optimized, redundant_additions=count))
            self.assertEqual(actual.canonical_bytes, verify_program(expected).canonical_bytes)
        result = scripted_loop(self.session, target_slot="assembly-v2-cycle", source_format="hia-asm.v2")
        self.assertEqual(result["evaluation"]["outcome"], "improved")
        self.assertEqual(result["slot_status"]["current"], result["rollback"]["current"])
        self.assertEqual(result["slot_status"]["active_artifact"], result["baseline_build"]["native_artifact"])
        self.assertEqual({r["tool"] for r in self.client.records}, set(self.client.tools))
        imports = [r for r in self.client.records if r["tool"] == "hia_candidate"]
        self.assertEqual(len(imports), 2)
        self.assertTrue(all(r["arguments"]["change"]["format"] == "hia-asm.v2" for r in imports))


if __name__ == "__main__":
    unittest.main()
