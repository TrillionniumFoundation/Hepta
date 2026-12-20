"""Prepared full166 sequence integration regressions, not observed results.

Uses the original v11 assembler and VM with explicit fixed resource budgets.
There is no skip/fallback for missing language support. Host word references
are not native observations or original trained/golden qualification.
"""
from __future__ import annotations

from pathlib import Path
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program_runtime import HIAProgramTrap, _Machine, _Owner, _View
from tools.hia_hcsn_sequence_reference import (
    INPUT_MAGIC, OUTPUT_MAGIC, OUTPUT_FIXED, SCRATCH_FIXED, TRACE_BYTES,
    MAX_STEPS, PARAMETER_OFFSET, ROW_OFFSET, checkpoint, frame, sizes,
    native_extent_eligible, words, reference_sequence, integration_fixture,
)
from tools.hia_hcsn_finite_nonlinear_reference import (
    SIGN, CUTOFF_BELOW, CUTOFF_ABOVE, MAX_FINITE,
)
from tests.test_hia_hcsn_law_step import word

ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "examples/hia_f64/hcsn_full166_sequence_v1.hepta"
VM_STEPS = 1_000_000
VM_HEAP = 16_384
VM_DEPTH = 8


def observe_vm(checked, raw, output_bytes, scratch_bytes, allocation_fail_at=None):
    machine = _Machine(checked,VM_STEPS,VM_HEAP,allocation_fail_at,VM_DEPTH)
    roots = [
        _Owner(-1,bytearray(raw)),
        _Owner(-2,bytearray(b"\xa5"*output_bytes)),
        _Owner(-3,bytearray(b"\xcc"*scratch_bytes)),
    ]
    views = [_View(roots[0],False),_View(roots[1],True),_View(roots[2],True)]
    try:
        result = machine.invoke(checked.as_dict()["functions"][0],views)
        status = ("returned",result[0])
    except HIAProgramTrap as error:
        status = ("trapped",error.code)
    # A budget exception is deliberately not relabeled as a language trap.
    return status,tuple(bytes(root.data) for root in roots),machine.resources()


def invoke_sequence(checked, model, rows, retain=False, **options):
    raw = frame(model,rows,retain)
    _,output_bytes,scratch_bytes = sizes(len(rows),retain)
    return observe_vm(checked,raw,
        options.pop("output_bytes",output_bytes),
        options.pop("scratch_bytes",scratch_bytes),**options)


class HcsnFull166SequenceTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.checked = assemble_program(SOURCE.read_bytes())
        cls.model,cls.rows = integration_fixture(3)

    def accepted(self, rows, retain=False, model=None):
        model = self.model if model is None else model
        raw = frame(model,rows,retain)
        status,(after,output,scratch),resources = invoke_sequence(
            self.checked,model,rows,retain)
        self.assertEqual(status,("returned",0))
        self.assertEqual(after,raw)
        self.assertEqual(output,reference_sequence(raw)["output"])
        self.assertEqual(resources["live_owners"],0)
        self.assertEqual(resources["live_bytes"],0)
        self.assertEqual(resources["live_local_loans"],0)
        return output,scratch,resources

    def refused(self, raw, status, output_bytes=OUTPUT_FIXED,
                scratch_bytes=SCRATCH_FIXED):
        actual,(after,output,_),resources = observe_vm(
            self.checked,raw,output_bytes,scratch_bytes)
        self.assertEqual(actual,("returned",status))
        self.assertEqual(after,raw)
        self.assertEqual(output,b"\xa5"*output_bytes)
        self.assertEqual(resources["live_owners"],0)
        self.assertEqual(resources["live_local_loans"],0)
        return resources

    def test_one_step_omit_matches_complete_word_reference(self):
        output,_,_ = self.accepted(self.rows[:1])
        self.assertEqual(output[:8],OUTPUT_MAGIC)
        self.assertEqual(len(output),3456)

    def test_three_step_retained_trace_matches_complete_word_reference(self):
        output,_,_ = self.accepted(self.rows,True)
        self.assertEqual(words(output[8:32]),[1,3,1])
        self.assertEqual(len(output),3456+3*3584)
        last = output[3456+2*3584:3456+3*3584]
        self.assertEqual(last[:3200],output[32:3232])

    def test_trace_choice_does_not_change_final_science_words(self):
        omit,_,_ = self.accepted(self.rows[:2],False)
        retain,_,_ = self.accepted(self.rows[:2],True)
        self.assertEqual(omit[32:],retain[32:OUTPUT_FIXED])

    def test_success_releases_every_private_frame(self):
        _,_,resources = self.accepted(self.rows[:2])
        self.assertEqual(resources["owners_created"],12+15*2)
        self.assertEqual(resources["owners_dropped"],12+15*2)
        self.assertEqual(resources["allocations"],11+15*2)
        self.assertEqual(resources["frees"],11+15*2)
        self.assertEqual(resources["peak_bytes"],10144)
        self.assertEqual(resources["loans_started"],resources["loans_ended"])

    def test_original_input_words_and_negative_zero_are_preserved(self):
        original = bytearray(self.model)
        original[198+68*8:198+69*8] = SIGN.to_bytes(8,"little")
        row = list(self.rows[0])
        row[0] = SIGN
        self.accepted([row],model=bytes(original))

    def test_original_checkpoint_field_refusals_precede_allocations(self):
        for offset,status in ((0,3),(11,4),(15,5),(19,6),(23,6),
                              (27,7),(29,8),(40,9),(129,8),(137,8)):
            bad = bytearray(self.model)
            bad[offset] ^= 1
            with self.subTest(offset=offset):
                resources = self.refused(frame(bytes(bad),self.rows[:1]),status)
                self.assertEqual(resources["owners_created"],0)

    def test_all_eleven_constant_words_keep_exact_bit_identity(self):
        for index in range(11):
            bad = bytearray(self.model)
            bad[40+8*index] ^= 1
            with self.subTest(index=index):
                self.refused(frame(bytes(bad),self.rows[:1]),9)

    def test_nonfinite_parameter_groups_are_rejected_before_allocation(self):
        for index in (0,28,68,165):
            for value in (0x7ff0000000000000,0xfff0000000000000,
                          0x7ff8000000000001):
                bad = bytearray(self.model)
                bad[198+8*index:206+8*index] = value.to_bytes(8,"little")
                with self.subTest(index=index,value=hex(value)):
                    resources = self.refused(frame(bytes(bad),self.rows[:1]),10)
                    self.assertEqual(resources["owners_created"],0)

    def test_softplus_zero_does_not_weaken_nonpositive_gain_guard(self):
        for value in (word(-1000.0),SIGN|MAX_FINITE):
            bad = bytearray(self.model)
            bad[198+28*8:198+29*8] = value.to_bytes(8,"little")
            with self.subTest(value=hex(value)):
                resources = self.refused(frame(bytes(bad),self.rows[:1]),11)
                self.assertEqual(resources["owners_created"],0)

    def test_adjacent_underflow_words_keep_declared_gain_zero_class(self):
        below = bytearray(self.model)
        below[198+28*8:198+29*8] = (SIGN|CUTOFF_BELOW).to_bytes(8,"little")
        self.accepted(self.rows[:1],model=bytes(below))
        above = bytearray(self.model)
        above[198+28*8:198+29*8] = (SIGN|CUTOFF_ABOVE).to_bytes(8,"little")
        self.refused(frame(bytes(above),self.rows[:1]),11)

    def test_nonfinite_input_first_and_later_rows_never_publish(self):
        for row_index in (0,1):
            for value in (0x7ff0000000000000,0xfff0000000000000,
                          0x7ff8000000000001):
                rows = [list(row) for row in self.rows[:2]]
                rows[row_index][4] = value
                with self.subTest(row=row_index,value=hex(value)):
                    resources = self.refused(frame(self.model,rows),12)
                    self.assertEqual(resources["owners_created"],6+15*row_index)

    def test_outer_header_and_original_sequence_domain_are_closed(self):
        original = frame(self.model,self.rows[:1])
        for offset,value in ((0,0),(8,2),(16,0),(16,MAX_STEPS+1),(24,2)):
            raw = bytearray(original)
            raw[offset:offset+8] = value.to_bytes(8,"little")
            with self.subTest(offset=offset,value=value):
                self.refused(bytes(raw),2)

    def test_exact_extents_are_checked_before_publication(self):
        raw = frame(self.model,self.rows[:1])
        cases = ((raw[:-1],OUTPUT_FIXED,SCRATCH_FIXED),
                 (raw+b"\0",OUTPUT_FIXED,SCRATCH_FIXED),
                 (raw,OUTPUT_FIXED-1,SCRATCH_FIXED),
                 (raw,OUTPUT_FIXED+1,SCRATCH_FIXED),
                 (raw,OUTPUT_FIXED,SCRATCH_FIXED-1),
                 (raw,OUTPUT_FIXED,SCRATCH_FIXED+1))
        for incoming,out,work in cases:
            with self.subTest(input=len(incoming),output=out,scratch=work):
                self.refused(incoming,1,out,work)

    def test_checked_arithmetic_abort_never_publishes_output(self):
        model = bytearray(self.model)
        model[198:206] = MAX_FINITE.to_bytes(8,"little")
        rows = [list(self.rows[0])]
        rows[0][0] = MAX_FINITE
        raw = frame(bytes(model),rows)
        status,(after,output,_),_ = observe_vm(
            self.checked,raw,OUTPUT_FIXED,SCRATCH_FIXED)
        self.assertEqual(status[0],"trapped")
        self.assertEqual(after,raw)
        self.assertEqual(output,b"\xa5"*OUTPUT_FIXED)

    def test_allocation_abort_is_not_reported_as_successful_cleanup(self):
        raw = frame(self.model,self.rows[:1])
        for failure in (1,2,3):
            with self.subTest(allocation=failure):
                status,(after,output,_),resources = observe_vm(
                    self.checked,raw,OUTPUT_FIXED,SCRATCH_FIXED,failure)
                self.assertEqual(status,("trapped","allocation"))
                self.assertEqual(after,raw)
                self.assertEqual(output,b"\xa5"*OUTPUT_FIXED)
                self.assertEqual(resources["allocation_attempts"],failure)
                self.assertEqual(resources["owners_created"],failure-1)

    def test_original_native_extent_cap_is_not_raised_for_long_trace(self):
        self.assertTrue(native_extent_eligible(16384,False))
        self.assertTrue(native_extent_eligible(288,True))
        self.assertFalse(native_extent_eligible(289,True))
        self.assertEqual(sizes(288,True)[2],1<<20)
        self.assertEqual(sizes(16384,False),(656918,3456,16384))

    def test_original_core_checks_complete_combined_program(self):
        document = self.checked.as_dict()
        self.assertEqual(document["schema"],"hepta.hia.program.v11")
        self.assertEqual(document["module"],"selfhost_elf")
        self.assertEqual(document["functions"][0]["name"],"f0")
        self.assertEqual(len(document["functions"]),50)
        blocks = sum(len(f["blocks"]) for f in document["functions"])
        operations = sum(len(b["ops"]) for f in document["functions"]
                         for b in f["blocks"])
        self.assertEqual((blocks,operations),(371,4706))
        self.assertLessEqual(len(document["functions"]),128)
        self.assertLessEqual(blocks,1536)
        self.assertLessEqual(operations,8192)


if __name__ == "__main__":
    unittest.main()
