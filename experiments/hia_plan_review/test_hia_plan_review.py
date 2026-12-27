"""Only assemble and inspect. These tests never load or execute the ELF outputs."""
from hashlib import sha256
import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[2]
if __package__ in (None, ""):
    sys.path.insert(0, str(ROOT))

from experiments.hia_plan_review import hia_plan_review as review
from tests.test_hia_machine_source_map import FLOW, LOANS, SOURCE
from tests.test_hia_plan_text import BORROW, changed
from tools import hia_plan_text as m

LEAF = b"""hia-asm.v2 hepta.hia.program.v9 frame_probe
exports(inc)
fn inc(x:u64) -> (u64) effects() entry(start)
block start(*)
  k:u64 = const 1
  y:u64 = int.add.wrap(x,k)
  ret(y)
end
"""


def bound(plan, field, size):
    prefix = b"limit " + field.encode() + b" "
    return plan.replace(prefix + str(m.MAX_BUDGET).encode(), prefix + str(size).encode())


def edited(data, proposal):
    rows = data.splitlines(keepends=True)
    index = proposal["line"] - 1
    assert rows[index] == (proposal["before"]+"\n").encode()
    rows[index] = (proposal["after"]+"\n").encode()
    return b"".join(rows)


class ReviewTests(unittest.TestCase):
    def recheck(self, source, data, report):
        self.assertEqual(report["input_sidecar_sha256"], sha256(data).hexdigest())
        self.assertEqual(report["core_sha256"], m.assemble_program(source).sha256)
        self.assertIsNone(report["selected"])
        self.assertFalse(report["executed"] or report["linked"] or report["writes_input"])
        control = report["baseline"]
        proposals = [control, *report["candidates"], *report["rejected"]]
        self.assertEqual(report["trials"], len(proposals))
        self.assertCountEqual(report["domain"], [row["choice"] for row in proposals])
        self.assertLessEqual(len(proposals), review.MAX_TRIALS)
        for row in proposals:
            other = edited(data, row)
            self.assertEqual(other == data, row is control)
            self.assertEqual(row["sidecar_sha256"], sha256(other).hexdigest())
            if not row["feasible"]:
                self.assertNotIn(row, report["candidates"])
                self.assertNotIn("object_sha256", row)
                with self.assertRaises(ValueError):
                    m.build(source, other)
                continue
            self.assertTrue(row["admissible"])
            raw, proof = m.build(source, other)
            self.assertEqual(row["object_sha256"], sha256(raw).hexdigest())
            self.assertEqual(proof["sidecar_sha256"], row["sidecar_sha256"])
            self.assertEqual(proof["mapping"]["machine_plan_sha256"], row["machine_plan_sha256"])
            self.assertEqual(proof["mapping"]["machine_text_bytes"], row["text_bytes"])
            self.assertLessEqual(row["text_bytes"], report["limits"]["text"])
            self.assertLessEqual(row["max_local_frame_bytes"], report["limits"]["frame"])
            if row is not control:
                self.assertIn(row, report["candidates"])
                if control["feasible"]:
                    self.assertEqual(row["delta"], {k: row[k]-control[k] for k in review.METRICS})
                    self.assertEqual(row["same_object"], row["object_sha256"] == control["object_sha256"])
                else:
                    self.assertIsNone(row["delta"])

    def test_one_instruction_field_at_a_time_and_canonical_identity(self):
        data = changed()
        for field in m.CHOICES:
            report = review.review(FLOW, data, instruction=field)
            self.assertEqual(len(report["candidates"]), 1)
            self.recheck(FLOW, data, report)
        alias = m.canonicalize_assembly(SOURCE)["source"]
        left, right = [review.review(src, m.template(src), instruction="scalar_select")
                       for src in (SOURCE, alias)]
        self.assertEqual(left["core_sha256"], right["core_sha256"])
        self.assertNotEqual(left["input_sidecar_sha256"], right["input_sidecar_sha256"])
        self.assertEqual(left["candidates"][0]["object_sha256"], right["candidates"][0]["object_sha256"])

    def test_conflicting_assignment_can_be_repaired_without_changing_other_functions(self):
        bad = changed().replace(b"flag r12", b"flag rbx")
        report = review.review(FLOW, bad, function="choose", value="flag")
        self.assertEqual(report["baseline"]["error"]["stage"], "validate_plan")
        self.assertEqual([x["choice"] for x in report["candidates"]], ["stack","r12","r13","r14","r15"])
        self.recheck(FLOW, bad, report)
        other = review.review(FLOW, bad, function="helper", value="x")
        self.assertEqual(other["candidates"], [])
        self.assertFalse(other["baseline"]["feasible"])

    def test_placement_admitted_but_too_large_for_local_frame(self):
        initial = m.template(LEAF)
        selected = initial.replace(b"place x stack", b"place x r8")
        frame = m.build(LEAF, selected)[1]["frames"]["inc"]["planned_frame_bytes"]
        data = bound(selected, "frame", frame)
        shallow = m.placements(LEAF, data, "inc", "x")
        self.assertIn("stack", shallow["admissible"])
        report = review.review(LEAF, data, function="inc", value="x")
        self.assertTrue(report["baseline"]["feasible"])
        self.assertEqual(report["baseline"]["frame_headroom"], 0)
        self.assertEqual([x["choice"] for x in report["candidates"]], ["r9"])
        stack = next(row for row in report["rejected"] if row["choice"] == "stack")
        self.assertTrue(stack["admissible"])
        self.assertEqual(stack["error"]["code"], "frame")
        self.assertEqual(stack["error"]["line"], 8)
        self.assertGreater(stack["error"]["excess"], 0)
        self.recheck(LEAF, data, report)
        repaired = review.review(LEAF, bound(initial, "frame", frame), function="inc", value="x")
        self.assertFalse(repaired["baseline"]["feasible"])
        self.assertEqual([x["choice"] for x in repaired["candidates"]], ["r8","r9"])

    def test_admitted_instruction_over_text_and_boundary(self):
        initial = m.template(LEAF)
        short = initial.replace(b"movabs", b"mov32_if_exact")
        size = m.build(LEAF, short)[1]["mapping"]["machine_text_bytes"]
        data = bound(short, "text", size)
        report = review.review(LEAF, data, instruction="move_immediate")
        self.assertEqual(report["baseline"]["text_headroom"], 0)
        self.assertEqual(report["candidates"], [])
        refusal, = report["rejected"]
        self.assertTrue(refusal["admissible"])
        self.assertEqual(refusal["error"]["line"], 7)
        self.assertEqual(refusal["error"]["code"], "text")
        self.recheck(LEAF, data, report)
        over = review.review(LEAF, bound(short,"text",size-1), instruction="move_immediate")
        self.assertFalse(over["baseline"]["feasible"])
        self.assertEqual(over["candidates"], [])

    def test_loan_and_borrowed_entry_preserved(self):
        data = m.template(LOANS)
        result = review.review(LOANS, data, function="calculate", value="reader")
        self.assertEqual(result["candidates"], [])
        self.assertTrue(result["baseline"]["feasible"])
        data = m.template(BORROW, borrowed=(("length",1024),))
        result = review.review(BORROW, data, instruction="alu_immediate")
        self.assertEqual(result["borrowed_exports"], (("length",1024),))
        self.assertTrue(result["caller_owns_allocation_validity"])
        self.recheck(BORROW, data, result)
        with self.assertRaises(ValueError):
            review.review(BORROW, m.template(BORROW), instruction="alu_immediate")

    def test_stale_input_closed_domain_and_limits(self):
        data = m.template(LEAF)
        for kw in ({}, {"instruction":"align"}, {"function":"inc","value":"unknown"},
                   {"function":"inc","value":"x","instruction":"move_immediate"},
                   {"instruction":"move_immediate","expected_sidecar_sha256":"0"*64},
                   {"instruction":"move_immediate","expected_core_sha256":"0"*64}):
            with self.subTest(kw=kw), self.assertRaises(m.Rejected):
                review.review(LEAF, data, **kw)
        for raw, sidecar in ((b"# note\n"+LEAF, data), (LEAF,data+b"execute\n"),
                             (LEAF,bytearray(data)), (LEAF,b"a"*(m.LIMIT+1)),
                             (LEAF,data.replace(b"2147483647",b"0")),
                             (LEAF,data.replace(b"x86_64",b"aarch64"))):
            with self.assertRaises(ValueError):
                review.review(raw, sidecar, instruction="scalar_select")
        with patch.dict(os.environ, {"HEPTA_HIA_MACHINE_PLAN_MANIFEST":"untrusted"}):
            with self.assertRaises(m.Rejected):
                review.review(LEAF, data, instruction="scalar_select")

    def test_second_object_or_mapping_drift_aborts_the_whole_report(self):
        data = m.template(LEAF)
        original = m.build
        for field in ("object", "core_sha256","machine_plan_sha256","machine_text_sha256","implementation_sha256"):
            def corrupt(source, sidecar):
                raw, receipt = original(source, sidecar)
                if sidecar != data:
                    if field == "object":
                        raw = raw[:-1] + bytes([raw[-1]^1])
                    else:
                        receipt["mapping"][field] = "0"*64
                return raw, receipt
            with self.subTest(field=field), patch.object(m, "build", side_effect=corrupt):
                with self.assertRaises(m.Rejected) as error:
                    review.review(LEAF, data, instruction="move_immediate")
                self.assertEqual(error.exception.details["code"], "identity")

    def test_cli_no_file_or_object_output(self):
        def cli(*args):
            return subprocess.run([sys.executable,"-I","-B","-S",review.__file__,*args],
                                  capture_output=True, timeout=60)
        with TemporaryDirectory() as tmp:
            src, plan = Path(tmp)/"input.hepta", Path(tmp)/"input.hiamachine"
            src.write_bytes(LEAF)
            data = m.template(LEAF)
            plan.write_bytes(data)
            answer = cli("place",src,plan,"inc","x","--expect-sidecar",sha256(data).hexdigest())
            self.assertEqual(answer.returncode,0,answer.stderr)
            self.assertEqual(json.loads(answer.stdout)["schema"],review.SCHEMA)
            refused = cli("instruction",src,plan,"move_immediate","--expect-core","f"*64)
            self.assertEqual((refused.returncode, refused.stdout),(2,b""))
            self.assertEqual(json.loads(refused.stderr)["error"]["code"],"stale_core")
            self.assertEqual({item.name for item in Path(tmp).iterdir()},{src.name,plan.name})
            self.assertEqual((src.read_bytes(),plan.read_bytes()),(LEAF,data))


if __name__ == "__main__":
    unittest.main()
