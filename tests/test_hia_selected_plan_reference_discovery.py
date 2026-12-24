"""Actual hosted reference describe/read, opt-in source-only resource."""
import json
from hashlib import sha256
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from hepta.hia_agent_service import HIAAgentService
from hepta.hia_agent_store import AgentRejected
from hepta.hia_selected_machine_plan_profiles import SCHEMA
from tests.test_hia_agent_tool_discovery import DiscoveredClient

ROOT = Path(__file__).resolve().parents[1]
KEY = "selected_machine_plan_source_profiles"

class SelectedPlanReferenceDiscoveryTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(prefix="hia-source-plan-discovery-")
        self.addCleanup(self.tmp.cleanup)
        self.root = Path(self.tmp.name)

    def test_exact_opt_in_paged_reference_discovery_no_new_tools_or_producer(self):
        with patch("subprocess.Popen", side_effect=AssertionError("discovery launched child")):
            previous = HIAAgentService(self.root / "normal")
            self.addCleanup(previous.close)
            service = HIAAgentService(self.root / "explicit", source_plan_discovery=SCHEMA)
            self.addCleanup(service.close)
            old = DiscoveredClient(previous.call, page_bytes=8192)
            new = DiscoveredClient(service.call, page_bytes=8192)
            self.assertEqual(old.catalog_bytes, new.catalog_bytes)
            self.assertEqual(old.catalog_sha256,new.catalog_sha256)
            self.assertEqual(old.profiles,new.profiles)
            self.assertNotIn(KEY,old.manifest["resources"])
            self.assertIn(KEY,new.manifest["resources"])
            ref=new.manifest["resources"][KEY]
            plans=new.call("hia_describe",{"section":"plans"})["result"]
            before=old.call("hia_describe",{"section":"plans"})["result"]
            self.assertNotIn(ref,before["resources"])
            self.assertEqual([r["sha256"] for r in plans["resources"][:-1]],
                             [r["sha256"] for r in before["resources"]])
            for old_ref,new_ref in zip(before["resources"],plans["resources"][:-1],strict=True):
                self.assertEqual(old.read(old_ref),new.read(new_ref))
            self.assertEqual(plans["resources"][-1],ref)
            raw=new.read(ref)
            self.assertEqual(raw,(ROOT/"docs/HIA_SELECTED_MACHINE_PLAN_SOURCE_PROFILES.json").read_bytes())
            self.assertEqual(sha256(raw).hexdigest(),ref["sha256"])
            value=json.loads(raw)
            self.assertTrue(value["catalog"]["source_tree_only"])
            self.assertEqual(len(value["catalog"]["profiles"]),5)
            self.assertTrue(all(not p["installed_mcp_route"] and not p["execution_authorized"]
                                for p in value["catalog"]["profiles"]))
            self.assertEqual(set(old.tools),set(new.tools))
            self.assertNotIn(ref,new.call("hia_describe",{"section":"backend"})["result"]["resources"])

    def test_wrong_or_ambient_selection_does_not_create_new_admission(self):
        for value in (True,1,"",SCHEMA+"-wrong"):
            path=self.root / ("bad-"+str(value))
            with self.assertRaises(AgentRejected):
                HIAAgentService(path,source_plan_discovery=value)
            self.assertFalse(path.exists())
        with patch.dict("os.environ",{"HIA_SOURCE_PLAN_DISCOVERY":SCHEMA}):
            service=HIAAgentService(self.root/"ambient")
            self.addCleanup(service.close)
            self.assertNotIn(KEY,service.resources)

    def test_changed_generated_descriptor_is_refused(self):
        from hepta.hia_agent_service import _agent_resource_path
        changed=self.root/"changed.json"
        changed.write_bytes((ROOT/"docs/HIA_SELECTED_MACHINE_PLAN_SOURCE_PROFILES.json").read_bytes()+b" ")
        def selected(path):
            return changed if path=="docs/HIA_SELECTED_MACHINE_PLAN_SOURCE_PROFILES.json" else _agent_resource_path(path)
        with patch("hepta.hia_agent_service._agent_resource_path",side_effect=selected):
            with self.assertRaisesRegex(AgentRejected,"descriptor changed"):
                HIAAgentService(self.root/"changed-state",source_plan_discovery=SCHEMA)

if __name__=="__main__":
    unittest.main()
