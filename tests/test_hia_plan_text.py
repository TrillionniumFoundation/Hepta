"""Confirm text admission, exact replay and fail-closed resource constraints."""
from hashlib import sha256
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from tests.test_hia_machine_source_map import FLOW, LOANS, SOURCE
from tools import hia_plan_text as m


BORROW = """hia-asm.v2 hepta.hia.program.v9 borrower
fn length(v:readbuf) -> (u32) effects(read) entry(start)
block start(*)
  n:usize = buffer.len(v)
  size:u32 = int.cast(n) {"mode":"wrap"}
  ret(size)
end
"""


def changed():
    head, functions = m.template(FLOW).split(b"function ", 1)
    helper, choose = functions.split(b"function ")
    first, right = choose.split(b"block right")
    entry, left = first.split(b"block left")
    choose = entry + b"block right" + right.removesuffix(b"end\n") + b"block left" + left + b"end\n"
    head = (head.replace(b"r10 r11", b"r11 r10").replace(b"align 1", b"align 16")
            .replace(b"movabs", b"mov32_if_exact").replace(b"imm32", b"imm8_if_exact")
            .replace(b"select branch", b"select cmov_scalar"))
    helper = helper.replace(b"x stack", b"x r8").replace(b"copy stack", b"copy r9")
    choose = (choose.replace(b"x stack", b"x rbx").replace(b"flag stack", b"flag r12")
              .replace(b"other stack", b"other rbx").replace(b"two stack", b"two r12"))
    return head + b"function " + choose + b"function " + helper


class PlanTextTests(unittest.TestCase):
    def test_text_plan_is_bound_to_selfhost_sources(self):
        from tools.hia_selfhost_contract import validate_contract
        from tools.hia_release import BOOTSTRAP_FILES

        name = "tools/hia_plan_text.py"
        source = Path(__file__).resolve().parents[1] / name
        self.assertIn(name, BOOTSTRAP_FILES)
        files = validate_contract()["source_identity"]["files"]
        self.assertEqual(files[name], sha256(source.read_bytes()).hexdigest())

    def test_control_flow_and_calls(self):
        raw, receipt = m.build(FLOW, changed())
        plan = receipt["machine_plan"]
        self.assertEqual(plan["function_order"], ["choose", "helper"])
        self.assertEqual(plan["block_order"]["choose"], ["entry", "right", "left"])
        self.assertEqual(plan["value_registers"]["helper"], {"x": "r8", "copy": "r9"})
        self.assertEqual(plan["value_registers"]["choose"]["two"], "r12")
        self.assertEqual(plan["scratch_registers"], {"r10": "r11", "r11": "r10"})
        self.assertEqual(plan["function_alignment"], 16)
        self.assertEqual(plan["instruction_selection"]["scalar_select"], "cmov_scalar")
        self.assertNotEqual(raw, m.build(FLOW, m.template(FLOW))[0])
        self.assertEqual(raw, m.emit_program_machine(m.assemble_program(FLOW), machine_plan=plan).object_bytes)
        self.assertTrue(receipt["canonical_object_bytes_equal"])
        self.assertFalse(receipt["executed"] or receipt["deployment_authorized"])

    def test_v2_v1_and_provenance(self):
        for src in (SOURCE, FLOW, LOANS):
            with self.subTest(source=m.canonicalize_assembly(src)["source_sha256"]):
                canonical = m.canonicalize_assembly(src)["source"]
                obj, a = m.build(src, m.template(src))
                other, b = m.build(canonical, m.template(canonical))
                self.assertEqual(a["machine_plan"], b["machine_plan"])
                self.assertEqual(obj, other)
                self.assertNotEqual(a["sidecar_sha256"], b["sidecar_sha256"])
                self.assertFalse(a["mapping"]["all_machine_bytes_mapped"])
                self.assertEqual(a["mapping"]["object_sha256"], sha256(obj).hexdigest())
                for row in a["mapping"]["nodes"]:
                    for location in row["locations"]:
                        fragment = obj[location["object_file_offset_start"]:location["object_file_offset_end"]]
                        self.assertEqual(sha256(fragment).hexdigest(), location["bytes_sha256"])

    def test_reject_noncanonical_or_incomplete_text(self):
        data = m.template(FLOW)
        for bad in (data + b"\n", data[:-1], data.replace(b"\n", b"\r\n"), b"\xff" + data,
                    data.replace(b"align 1", b"align  1"), data.replace(b"align 1", b"align 8"),
                    data.replace(b"x86_64", b"aarch64"), data.replace(b"sysv-amd64", b"win64"),
                    data.replace(b"effects -", b"effects trap"), data.replace(b"place x stack\n", b""),
                    data.replace(b"function helper", b"function choose"),
                    data.replace(b"block left", b"block right"), data.replace(b"r10 r11", b"r10 r10"),
                    data.replace(b"imm32", b"raw"), data.replace(b"movabs", b"mov"),
                    data.replace(b"stack", b"rax"), data + b"execute\n",
                    data.replace(b"2147483647", b"0"), data.replace(b"2147483647", b"2147483648"),
                    data.replace(b"2147483647", b"001"), data.replace(b"2147483647", b"9"*5200),
                    b"a" * (m.LIMIT+1), b"\n" * 262145):
            with self.subTest(plan=sha256(bad).hexdigest()), self.assertRaises(m.Rejected):
                m.parse(FLOW, bad)

    def test_binding_to_both_sources_and_core(self):
        data = m.template(FLOW)
        with self.assertRaises(m.Rejected):
            m.build("# note\n" + FLOW, data)
        for pos in (2, 3, 4):
            rows = data.splitlines()
            rows[pos] = rows[pos].split()[0] + b" " + b"0" * 64
            with self.assertRaises(m.Rejected):
                m.build(FLOW, b"\n".join(rows) + b"\n")

    def test_choices_are_exact_single_edits(self):
        bad = changed().replace(b"flag r12", b"flag rbx")
        with self.assertRaises(m.MachinePlanRejected):
            m.build(FLOW, bad)
        answer = m.placements(FLOW, bad, "choose", "flag")
        self.assertEqual(answer["admissible"], ["stack", "r12", "r13", "r14", "r15"])
        self.assertEqual(set(answer["excluded"]), {"r8", "r9", "rbx"})
        self.assertFalse(answer["object_checked"] or answer["budgets_checked"])
        for place in answer["admissible"]:
            m.build(FLOW, bad.replace(b"flag rbx", b"flag " + place.encode()))
        self.assertEqual(m.placements(FLOW, bad, "helper", "x")["admissible"], [])
        self.assertEqual(m.placements(LOANS, m.template(LOANS), "calculate", "reader")["admissible"], ["stack"])
        with self.assertRaises(m.Rejected):
            m.placements(FLOW, bad, "choose", "missing")

    def test_budget_boundaries(self):
        data = changed()
        raw, receipt = m.build(FLOW, data)
        for key, size in (("frame", max(r["planned_frame_bytes"] for r in receipt["frames"].values())),
                          ("text", receipt["mapping"]["machine_text_bytes"])):
            def bound(n):
                prefix = ("limit " + key + " ").encode()
                return data.replace(prefix + str(m.MAX_BUDGET).encode(), prefix + str(n).encode())
            self.assertEqual(m.build(FLOW, bound(size))[0], raw)
            with self.assertRaises(m.Rejected) as err:
                m.build(FLOW, bound(size-1))
            self.assertEqual(err.exception.details["minimum"], size)

    def test_borrowed_opt_in_and_no_abi_fallback(self):
        with self.assertRaises(ValueError):
            m.build(BORROW, m.template(BORROW))
        data = m.template(BORROW, borrowed=(("length", 1024),))
        raw, receipt = m.build(BORROW, data)
        self.assertTrue(receipt["caller_owns_allocation_validity"])
        self.assertEqual(receipt["borrowed_exports"], (("length", 1024),))
        self.assertNotEqual(raw, m.build(BORROW, data.replace(b"1024", b"512"))[0])
        for arg in (b"1025 0", b"0", b"1048577", b"0001"):
            with self.assertRaises(ValueError):
                m.build(BORROW, data.replace(b"length 1024", b"length " + arg))
        for src, fn in ((FLOW, "choose"), (BORROW, "missing")):
            with self.assertRaises(ValueError):
                m.template(src, borrowed=((fn, 12),))

    def test_object_comparison_is_required(self):
        replay = m.emit_program_machine(m.assemble_program(FLOW))
        with patch.object(m, "emit_program_machine", return_value=replay), self.assertRaises(m.Rejected):
            m.build(FLOW, changed())

    def test_stdio(self):
        def invoke(*args, code=0):
            proc = subprocess.run([sys.executable, "-I", "-B", m.__file__, *args], capture_output=True)
            self.assertEqual(proc.returncode, code, proc.stderr)
            return proc
        self.assertEqual(json.loads(invoke("profile").stdout)["plan"], m.MACHINE_V5)
        with TemporaryDirectory() as tmp:
            source, plan = Path(tmp)/"input.hepta", Path(tmp)/"input.hiamachine"
            source.write_text(BORROW)
            plan.write_bytes(invoke("template", source, "--borrowed", "length", "1024").stdout)
            meta = json.loads(invoke("check", source, plan).stdout)
            raw = invoke("object", source, plan).stdout
            self.assertEqual(meta["mapping"]["object_sha256"], sha256(raw).hexdigest())
            self.assertEqual(json.loads(invoke("choices", source, plan, "length", "v").stdout)["admissible"], ["stack"])
            plan.write_bytes(plan.read_bytes() + b"extra\n")
            refused = invoke("object", source, plan, code=2)
            self.assertEqual(refused.stdout, b"")
            self.assertEqual(json.loads(refused.stderr)["error"]["code"], "syntax")
