"""Run from the checkout with python3 -I -B -S experiments/hia_target_query/test_query.py."""
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

if __package__ in ("", None):
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))

from experiments.hia_target_query import query as q, targets
from experiments.hia_plan_review.test_hia_plan_review import LEAF, bound
from tests.test_hia_plan_text import FLOW, BORROW, LOANS, changed
from tools import hia_plan_text as m, build_hia_portable_scalar as b
from hepta import hia_core_api as api

WEIGHTED = (targets.ROOT / "experiments/hia_context_evidence/agent-contract/weighted.hepta").read_text()
INC = LEAF.decode()


def reply(**req):
    return q.handle(q.wire(req))


def result(**req):
    answer = reply(**req)
    if not answer["ok"]:
        raise AssertionError(answer["diagnostic"])
    return answer["result"]


def request(source, plan, starts):
    sidecar = plan.decode()
    line, = [i for i,s in enumerate(sidecar.splitlines(),1) if s.startswith(starts)]
    report = result(action="screen", source=source, sidecar=sidecar)
    selector = result(action="catalog")["catalog"]["targets"][b.LINUX_X86]["v5_review"]["selector"]
    return dict(action="review", line=line, expect=report["expect"], selector=selector,
                source=source, sidecar=sidecar)


class TestQueries(unittest.TestCase):
    def refused(self, expected, req):
        row = reply(**req)
        self.assertFalse(row["ok"], expected)
        self.assertEqual(row["diagnostic"]["code"], expected)
        self.assertEqual(row["candidates"], [])
        self.assertIsNone(row["selected"])
        self.assertFalse(row["executed"] or row["deployment_authorized"])
        return row["diagnostic"]

    def recheck(self, req, report):
        for trial in report["candidates"]:
            rows = req["sidecar"].splitlines()
            i = req["line"]-1
            self.assertEqual(trial["before"], rows[i])
            self.assertEqual(trial["line"], req["line"])
            rows[i] = trial["after"]
            plan = ("\n".join(rows)+"\n").encode()
            obj, receipt = m.build(req["source"].encode(), plan)
            self.assertEqual(q.digest(plan), trial["sidecar_sha256"])
            self.assertEqual(q.digest(obj), trial["object_sha256"])
            self.assertEqual(receipt["mapping"]["machine_plan_sha256"], trial["machine_plan_sha256"])
            self.assertEqual(receipt["mapping"]["core_sha256"], req["expect"]["core_sha256"])
            self.assertTrue(trial["feasible"] and trial["budgets_checked"])

    def test_route_contract(self):
        d = result(action="catalog")
        self.assertEqual(d["contract_sha256"], q.digest(q.wire(d["catalog"])))
        rows = d["catalog"]["targets"]
        self.assertEqual(set(rows), set(b.BACKENDS)|{b.IOS,b.IOS_SIM,b.WINDOWS})
        profiles = api.build_profiles()
        for t, route in rows.items():
            self.assertIsNone(route["cpu_features"])
            self.assertEqual(route["v5_review"] is not None, t==b.LINUX_X86)
            self.assertEqual(route["registered_backend"], b.BACKENDS.get(t))
            if t in b.BACKENDS:
                p = profiles[b.BACKENDS[t]]
                self.assertEqual(route["object_constraints"]["opcodes"], p["opcodes"])
        self.assertFalse(rows[b.LINUX_ARM]["api_layout_plan"]["register_assignment"])
        self.assertEqual([rows[t]["mach_o"]["platform"] for t in (b.MAC,b.IOS,b.IOS_SIM)], [1,2,7])
        self.assertEqual(rows[b.WINDOWS]["object_constraints"]["max_operations"], 3)
        with patch.dict(targets.PINS, {"tools/hia_plan_text.py":"0"*40}):
            self.refused("E_EVIDENCE", dict(action="catalog"))

    def test_real_scalar_gates_and_location(self):
        rows = result(action="screen", source=WEIGHTED)["routes"]
        for t in (b.IOS,b.IOS_SIM,b.MAC,b.ANDROID,b.WINDOWS):
            self.assertTrue(rows[t]["scalar_domain_check"]["accepted"])
            self.assertFalse(rows[t]["object_checked"])
        narrow = result(action="screen", source=WEIGHTED.replace("u64","u32"))["routes"]
        self.assertTrue(narrow[b.ANDROID]["scalar_domain_check"]["accepted"])
        self.assertFalse(narrow[b.WINDOWS]["scalar_domain_check"]["accepted"])
        bad = WEIGHTED.replace("int.mul.wrap","bit.xor")
        issue = result(action="screen", source=bad)["routes"][b.MAC]
        self.assertFalse(issue["scalar_domain_check"]["accepted"])
        conflict, = issue["declaration_conflicts"]
        self.assertEqual(conflict["origin"]["line"], 4)
        self.assertEqual(conflict["opcode"], "bit.xor")
        self.assertIsNone(rows[b.LINUX_ARM]["scalar_domain_check"])

    def test_wrong_selector_and_binding(self):
        req = request(INC, m.template(LEAF), "place x ")
        sel = req["selector"]
        for key, value, code in [("target","unknown","E_TARGET"), ("abi","win64","E_ABI"),
                                 ("isa","AArch64","E_ISA"), ("features",["avx2"],"E_CPU_FEATURES_UNKNOWN")]:
            self.refused(code, dict(req, selector={**sel,key:value}))
        for t in (b.MAC,b.IOS,b.IOS_SIM,b.ANDROID,b.LINUX_ARM,b.WINDOWS):
            self.refused("E_NO_V5_REVIEW", dict(req, selector=dict(sel,target=t)))
        for k in req["expect"]:
            error = self.refused("E_STALE", dict(req, expect={**req["expect"],k:"0"*64}))
            self.assertEqual(error["field"], k)

    def test_repair_only_final_operand_with_full_budget(self):
        initial = m.template(LEAF)
        selected = initial.replace(b"place x stack", b"place x r8")
        budget = m.build(LEAF, selected)[1]["frames"]["inc"]["planned_frame_bytes"]
        bad = bound(initial, "frame", budget).replace(b"place x stack", b"place x rax")
        with self.assertRaises(m.Rejected):
            m.parse(LEAF, bad)
        req = request(INC, bad, "place x ")
        report = result(**req)
        self.assertTrue(report["syntax_recovery"])
        self.assertEqual(report["baseline"]["error"]["code"], "choice")
        self.assertEqual(report["trials"], len(m.LOCATIONS))
        self.assertEqual([r["choice"] for r in report["candidates"]], ["r8","r9"])
        stack, = [r for r in report["rejected"] if r["choice"]=="stack"]
        self.assertTrue(stack["admissible"])
        self.assertEqual(stack["error"]["code"], "frame")
        self.assertEqual(stack["error"]["line"], 8)
        self.assertEqual(report["context"]["definition"]["kind"], "expanded_value_definition")
        self.assertEqual(report["context"]["singleton_lifetime"]["first"], 0)
        self.recheck(req, report)

    def test_bad_instruction_and_exact_body_limit(self):
        short = m.template(LEAF).replace(b"movabs", b"mov32_if_exact")
        n = m.build(LEAF, short)[1]["mapping"]["machine_text_bytes"]
        for size, allowed in ((n,["mov32_if_exact"]),(n-1,[])):
            plan = bound(short, "text", size).replace(b"mov32_if_exact", b"mov32")
            req = request(INC, plan, "move_immediate ")
            report = result(**req)
            self.assertEqual([r["choice"] for r in report["candidates"]], allowed)
            self.assertTrue(all(r["error"]["code"]=="text" for r in report["rejected"]))
            self.assertEqual(report["context"]["scope"], "global")
            self.recheck(req, report)

    def test_source_context_and_interference(self):
        bad = changed().replace(b"flag r12", b"flag rbx")
        req = request(FLOW, bad, "place flag ")
        report = result(**req)
        self.assertFalse(report["syntax_recovery"])
        self.assertEqual(report["baseline"]["error"]["stage"], "validate_plan")
        cause, = report["context"]["excluded_leaf_opcodes"]
        self.assertEqual(cause["opcode"], "call")
        self.assertIn("call helper", FLOW.splitlines()[cause["origin"]["line"]-1])
        self.assertEqual([r["choice"] for r in report["candidates"]], ["stack","r12","r13","r14","r15"])
        self.recheck(req, report)

    def test_borrowed_and_non_scalar(self):
        req = request(BORROW, m.template(BORROW, borrowed=(("length",1024),)), "alu_immediate ")
        row = result(**req)
        self.assertTrue(row["caller_owns_allocation_validity"])
        self.recheck(req, row)
        none = result(**request(LOANS, m.template(LOANS), "place reader "))
        self.assertEqual(none["disposition"], "no_feasible_change")
        self.assertIsNone(none["context"]["singleton_lifetime"])

    def test_refuse_other_edits_and_multi_fault(self):
        base = m.template(LEAF).replace(b"place x stack", b"place x rax")
        req = request(INC, base, "place x ")
        self.refused("E_NOT_A_CHOICE", dict(req,line=7))
        self.refused("E_LINE", dict(req,line=True))
        for bad in (base.replace(b"place y stack", b"place y rax"),
                    base.replace(b"sysv-amd64", b"win64"), base+b"execute\n"):
            self.refused("E_SIDECAR", request(INC, bad, "place x "))
        self.refused("E_ASSEMBLY", dict(action="screen",source="broken\n"))

    def test_wire(self):
        for payload in (b'{"action":"catalog","action":"screen"}', b'\xff',
                        b'{"action":"catalog","path":"/"}', b" "*(q.MAX_REQUEST+1)):
            self.assertFalse(q.handle(payload)["ok"])
        self.refused("E_FIELDS", dict(action="screen", source=INC, execute=True))
        self.refused("E_INPUT_SIZE", dict(action="screen", source="a"*(q.MAX_SOURCE+1)))


if __name__ == "__main__":
    unittest.main()
