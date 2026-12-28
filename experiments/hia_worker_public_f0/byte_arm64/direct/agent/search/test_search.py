# Copyright 2026 TrillionniumFoundation. SPDX-License-Identifier: Apache-2.0
"""Inert policy tests and checks of captured external-client reports."""
import argparse
from copy import deepcopy
import json
from pathlib import Path
import sys
import unittest
from unittest.mock import Mock, patch

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import demo_agent
import search as s

REPORT = HERE/"search.json"
REPLAYS = []
HEADER = """hia-asm.v2 hepta.hia.program.v9 byte_map
fn transform(x:u8) -> (u8) effects() entry(start)
block start(*)
"""


def inspect_report(report):
    """Check arithmetic, source bindings and selected metrics before comparing stable fields."""
    s.need(report["client_sha256"] == s.digest((HERE/"demo_agent.py").read_bytes()))
    s.need(report["policy_sha256"] == s.digest((HERE/"search.py").read_bytes()))
    s.need(report["service_sha256"] == s.PIN == s.digest(s.SERVER.read_bytes()))
    total = report["cost"]
    s.need(total["mcp_requests"] == 15 and total["mcp_notifications"] == 1)
    s.need(total["compilers"] == s.COMPILERS)
    s.need(total["wall_ns"] >= total["elapsed_including_agent_ns"] > 0)
    s.need(total["child_system_us"] > 0 and total["child_user_us"] > 0)
    s.need(total["discovery_ns"] > 0 and total["source_generation_and_oracle_ns"] > 0)
    s.need(len(report["episodes"]) == 4)
    all_ns = 0
    for episode in report["episodes"]:
        add, mask = episode["add"], episode["mask"]
        budget = episode["budget"]
        base = episode["baseline"]
        source = demo_agent.program(HEADER, add, mask, "baseline")
        s.validate_subject(base, s.source_hash(source))
        baseline, bad = demo_agent.oracle(add, mask)
        s.need(base["outputs_sha256"] == s.digest(baseline))
        proposals = episode["proposals"]
        s.need(len(proposals) == budget["max_proposals"])
        best, selected = base, 0
        for i, choice in enumerate(proposals, 1):
            s.need(choice["comparison_ns"] > 0 and choice["number"] == i)
            row = choice["candidate"]
            text = demo_agent.program(HEADER, add, mask, choice["variant"])
            s.validate_subject(row, s.source_hash(text))
            output = bad if choice["variant"] == "without_fallback" else baseline
            s.need(row["outputs_sha256"] == s.digest(output))
            differences = [j for j in range(256) if output[j] != baseline[j]]
            s.need(choice["differing_inputs"] == len(differences))
            if differences:
                j = differences[0]
                s.need(choice["first_counterexample"] == dict(input=j, baseline=baseline[j], candidate=output[j]))
                decision = "counterexample"
            elif row["elf_bytes"] > budget["max_elf_bytes"]:
                decision = "resource_limit"
            elif row[budget["objective"]] < best[budget["objective"]]:
                best, selected, decision = row, i, "better"
            else:
                decision = "no_improvement"
            s.need(choice["decision"] == decision)
            s.need(choice["candidate_minus_baseline"] == {k:row[k]-base[k] for k in s.METRICS})
        final = episode["result"]
        s.need(final["proposal_index"] == selected and final["recommended_source_sha256"] == best["source_sha256"])
        s.need(final["scope"] == s.SCOPE)
        cost = final["cost"]
        s.need(cost["comparisons"] == len(proposals) and cost["verified_subjects"] == 1+2*len(proposals))
        s.need(cost["core_inputs"] == 256*cost["verified_subjects"])
        s.need(cost["comparison_ns"] == sum(row["comparison_ns"] for row in proposals))
        s.need(cost["baseline_ns"] > 0 and cost["comparison_ns"]+cost["baseline_ns"] <= cost["elapsed_including_agent_ns"])
        all_ns += cost["elapsed_including_agent_ns"]
    s.need(all_ns + total["discovery_ns"] <= total["elapsed_including_agent_ns"])
    s.need(report["episodes"][-1]["over_budget_proposal"]["compared"] is False)


def stable(doc):
    copy = deepcopy(doc)
    for key in ("wall_ns", "elapsed_including_agent_ns", "source_generation_and_oracle_ns", "discovery_ns",
                "child_system_us", "child_user_us"):
        del copy["cost"][key]
    for episode in copy["episodes"]:
        for trial in episode["proposals"]:
            del trial["comparison_ns"]
        for key in ("comparison_ns", "baseline_ns", "elapsed_including_agent_ns"):
            del episode["result"]["cost"][key]
    return s.encode(copy)


class PolicyTests(unittest.TestCase):
    def setUp(self):
        self.captured = json.loads(REPORT.read_bytes())
        self.example = self.captured["episodes"][0]
        self.begin = dict(op="begin", objective="elf_bytes", max_proposals=1,
                          baseline=demo_agent.program(HEADER, 19, 173, "baseline"))
        self.proposal = dict(op="propose", candidate=demo_agent.program(HEADER, 19, 173, "shared"),
                             expected_baseline_sha256=self.example["baseline"]["source_sha256"])

    def client(self):
        # Offline policy unit test using recorded metrics. It cannot start a process.
        rpc = Mock()
        row = self.example["proposals"][1]
        comparison = dict(status="equivalent", baseline=self.example["baseline"], candidate=row["candidate"],
                          inputs_compared=256, differing_inputs=0, first_counterexample=None,
                          identical=dict(source=False, core=False, wire=False, elf=False, outputs=True),
                          candidate_minus_baseline=row["candidate_minus_baseline"])
        rpc.call.side_effect = [dict(status="verified", subject=self.example["baseline"]), comparison]
        return rpc, comparison

    def test_reports(self):
        inspect_report(self.captured)
        for path in REPLAYS:
            live = json.loads(path.read_bytes())
            inspect_report(live)
            self.assertEqual(stable(live), stable(self.captured))

    def test_access_and_bounds(self):
        rpc = Mock()
        for fields in (dict(max_proposals=True), dict(max_proposals=9), dict(objective="speed"),
                       dict(execute=True), dict(baseline="X"*4097), dict(max_stack_bytes=-1)):
            with self.assertRaises(ValueError):
                s.Search(rpc, dict(self.begin, **fields))
        rpc.call.assert_not_called()
        for raw in (b'{"op":"begin","op":"close"}\n', b'{"x":NaN}\n', b'{}', b'[]\n'):
            with self.assertRaises(ValueError):
                s.decode(raw)

    def test_stale_pin_and_budget_before_mcp(self):
        rpc, _ = self.client()
        session = s.Search(rpc, dict(self.begin, max_proposals=0))
        with self.assertRaises(ValueError):
            session.propose(dict(self.proposal, expected_baseline_sha256="0"*64))
        self.assertEqual(session.propose(self.proposal)["event"], "budget_exhausted")
        self.assertEqual(session.finish()["proposal_index"], 0)
        self.assertEqual(rpc.call.call_count, 1)

    def test_no_auto_selection_after_deadline(self):
        rpc, _ = self.client()
        with patch.object(s, "monotonic_ns", return_value=0) as clock:
            session = s.Search(rpc, dict(self.begin, decision_window_ms=1))
            self.assertEqual(session.propose(self.proposal)["decision"], "better")
            clock.return_value = 1000000
            final = session.finish()
            self.assertTrue(final["decision_window_expired"])
            self.assertEqual(final["decision"], "keep_baseline")

    def test_changed_response_is_not_a_recommendation(self):
        for field, change in (("inputs_compared", 255), ("differing_inputs", 1), ("candidate_minus_baseline", {}),
                              ("status", "different"), ("baseline", {}), ("first_counterexample", {})):
            rpc, reply = self.client()
            reply[field] = change
            session = s.Search(rpc, self.begin)
            with self.assertRaises(ValueError):
                session.propose(self.proposal)
            self.assertEqual(session.index, 0)

    def test_resource_limit_and_no_gain(self):
        for updates, decision in ((dict(max_stack_bytes=128), "resource_limit"),
                                  (dict(objective="stack_bound_bytes"), "no_improvement")):
            rpc, _ = self.client()
            session = s.Search(rpc, dict(self.begin, **updates))
            self.assertEqual(session.propose(self.proposal)["decision"], decision)
            self.assertEqual(session.finish()["proposal_index"], 0)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(add_help=False)
    parser.add_argument("--replay", type=Path, action="append", default=[])
    cli, remaining = parser.parse_known_args()
    REPLAYS = cli.replay
    unittest.main(argv=[sys.argv[0], *remaining])
