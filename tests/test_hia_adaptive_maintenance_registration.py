"""Finite admission tests for the preparation scaffold, not model task results."""
import copy
import json
import unittest
from tools import prepare_hia_adaptive_maintenance as runner


def public_fixture():
    return {"schema": "hepta.hia.adaptive-maintenance.public-tasks.v1", "tasks": [
        {"task_id": f"fixture_{i}", "repository": "example/project",
         "parent_commit": "1" * 40, "parent_tree": "2" * 40,
         "maintenance_request": {"url": "https://example.invalid/fixture",
                                 "text": "Public test fixture only; no maintenance benchmark.",
                                 "provenance_sha256": "3" * 64},
         "public_requirements": ["A schema fixture, not an oracle label."],
         "public_sources": [{"path": "src/main.hepta", "sha256": "4" * 64, "bytes": 8}]}
        for i in range(12)]}


def provider_fixture():
    return {"schema": "hepta.hia.provider-readiness-result.v1", "status": "ready",
            "process": {"status": "exited", "returncode": 0, "cleanup_confirmed": True,
                        "leader_reaped": True, "streams_complete": True},
            "usage": {"input_tokens": 10, "cached_input_tokens": 2,
                      "cache_write_input_tokens": 0, "output_tokens": 3,
                      "reasoning_output_tokens": 1},
            "registration": {"sha256": "5" * 64},
            "tool_items": [], "parse_errors": []}


def identity_fixture():
    return {name: "6" * (40 if name.endswith("_commit") else 64)
            for name in runner.IDENTITY_FIELDS}


class AdaptiveRegistrationTests(unittest.TestCase):
    def setUp(self):
        self.protocol = json.loads(runner.PROTOCOL.read_text())
        self.tasks = public_fixture()
        self.provider = provider_fixture()
        self.identity = identity_fixture()

    def registration(self, **updates):
        fields = dict(protocol=self.protocol, public_tasks=self.tasks,
                      provider=self.provider, identity=self.identity,
                      hidden_commitment="f" * 64)
        fields.update(updates)
        return runner.registration(**fields)

    def test_complete_denominator_and_balanced_position(self):
        value = self.registration()
        self.assertEqual(len(value["cells"]), 96)
        self.assertEqual(len({c["cell_id"] for c in value["cells"]}), 96)
        self.assertTrue(all(c["status"] == "planned" and c["result"] is None
                            for c in value["cells"]))
        for arm in runner.ARMS:
            self.assertEqual(sum(c["arm"] == arm for c in value["cells"]), 24)
            for position in range(4):
                self.assertEqual(sum(c["arm"] == arm for c in value["cells"][position::4]), 6)
        self.assertFalse(value["execution_enabled"])
        self.assertEqual(value["p1_acceptance"], "HOLD")

    def test_hidden_labels_cannot_enter_public_manifest(self):
        for key in ("hidden_label", "hidden_tests", "reference_patch", "expected_decision"):
            altered = copy.deepcopy(self.tasks)
            altered["tasks"][0][key] = "forbidden"
            with self.assertRaises(ValueError):
                self.registration(public_tasks=altered)

    def test_commitment_and_judge_state_are_not_model_input(self):
        value = self.registration()
        request = runner.initial_public_request(value, "fixture_0")
        raw = runner.canonical(request)
        self.assertNotIn(b"f" * 64, raw)
        self.assertNotIn(b"provider_readiness", raw)
        self.assertNotIn(b"ordinary_adaptive", raw)
        self.assertEqual(request["public_history"], [])
        self.assertEqual(set(request), {"schema", "task", "delivery", "budget",
                                        "public_history", "instruction"})

    def test_mutation_after_freeze_is_rejected(self):
        value = self.registration()
        value["public_tasks"]["tasks"][0]["public_requirements"].append("changed")
        with self.assertRaises(ValueError):
            runner.initial_public_request(value, "fixture_0")

    def test_provider_unknown_or_failed_usage_is_not_zero(self):
        for update in ({"usage": None}, {"status": "failed"}, {"tool_items": ["command_execution"]}):
            bad = copy.deepcopy(self.provider)
            bad.update(update)
            with self.assertRaises(ValueError):
                self.registration(provider=bad)
        for key in self.provider["usage"]:
            bad = copy.deepcopy(self.provider)
            del bad["usage"][key]
            with self.assertRaises(ValueError):
                self.registration(provider=bad)
        bad = copy.deepcopy(self.provider)
        bad["usage"]["input_tokens"] = True
        with self.assertRaises(ValueError):
            self.registration(provider=bad)

    def test_uncertain_process_cleanup_refuses_registration(self):
        for key in ("cleanup_confirmed", "leader_reaped", "streams_complete"):
            bad = copy.deepcopy(self.provider)
            bad["process"][key] = False
            with self.assertRaises(ValueError):
                self.registration(provider=bad)

    def test_path_escape_and_duplicate_task_are_rejected(self):
        for path in (".", "../oracle.json", "/tmp/oracle.json", ".git/config",
                     ".codex/auth.json", "src/../../oracle", "src//main", "src\\main"):
            bad = copy.deepcopy(self.tasks)
            bad["tasks"][0]["public_sources"][0]["path"] = path
            with self.assertRaises(ValueError, msg=path):
                self.registration(public_tasks=bad)
        bad = copy.deepcopy(self.tasks)
        bad["tasks"][1]["task_id"] = bad["tasks"][0]["task_id"]
        with self.assertRaises(ValueError):
            self.registration(public_tasks=bad)

    def test_protocol_cannot_silently_shrink_to_winner_cells(self):
        for key, value in (("planned_cells", 95), ("planned_tasks", 1), ("repeats", 1)):
            bad = copy.deepcopy(self.protocol)
            bad[key] = value
            with self.assertRaises(ValueError):
                self.registration(protocol=bad)
        bad = copy.deepcopy(self.protocol)
        bad["budgets"]["max_model_requests"] = 1
        with self.assertRaises(ValueError):
            self.registration(protocol=bad)

    def test_duplicate_or_nonfinite_json_rejected(self):
        for value in ('{"status":"ready","status":"failed"}', '{"cost": NaN}', '{"cost": Infinity}'):
            with self.assertRaises(ValueError):
                runner.strict_json(value)


if __name__ == "__main__":
    unittest.main()
