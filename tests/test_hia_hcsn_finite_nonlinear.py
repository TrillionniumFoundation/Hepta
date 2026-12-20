"""Prepared finite nonlinear tests through the original v11 borrowed VM fixture.

No fallback, skip, relaxed primitive, or substitute host output is provided.
These component tests do not replace original whole-model/native gates.
"""
from __future__ import annotations

from fractions import Fraction
import json
from pathlib import Path
import unittest

from hepta.hia_agent_assembly import assemble_program
from hepta.hia_program import HIAProgramRejected
from tools.hia_hcsn_finite_nonlinear_reference import (
    SIGN, MASK, ONE, TWO, TINY, FORTY, CUTOFF_BELOW, CUTOFF_ABOVE,
    MAX_FINITE, ABSOLUTE_BOUNDS, frame, check_observed, ideal_zero_class,
    signed_magnitude_cases, log_cases, log_refusals, nonfinite_words,
    verify_literal_certificate,
)
from tests.test_hia_hcsn_law_step import invoke

ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/"examples/hia_f64/hcsn_finite_nonlinear_v1.hepta"
CERTIFICATE=ROOT/"docs/hcsn_finite_nonlinear_v1_literals.json"


def run_scalar(operation,word,**options):
    raw=frame(operation,word)
    return raw,invoke(raw,source=options.pop("source",SOURCE.read_bytes()),
                      output_bytes=options.pop("output_bytes",8),
                      scratch_bytes=options.pop("scratch_bytes",8),**options)


class HcsnFiniteNonlinearTests(unittest.TestCase):
    def accepted(self,operation,word):
        raw,(status,(after,output,scratch))=run_scalar(operation,word)
        self.assertEqual(status,("returned",0))
        self.assertEqual(after,raw)
        self.assertEqual(len(output),8)
        self.assertEqual(scratch,output)
        result=int.from_bytes(output,"little")
        proof=check_observed(operation,word,result)
        self.assertFalse(proof["Rust_libm_bit_equivalence_claim"])
        self.assertFalse(proof["full166_forward_claim"])
        return result,proof

    def test_exact_literal_certificate_and_original_bounds(self):
        certificate=json.loads(CERTIFICATE.read_text(encoding="utf-8"))
        result=verify_literal_certificate(certificate)
        self.assertTrue(result["all_exact_rational_checks"])
        self.assertEqual(result["coefficient_count"],20)
        self.assertEqual(ABSOLUTE_BOUNDS[2],Fraction(1,1<<46))
        self.assertEqual(ABSOLUTE_BOUNDS[3],Fraction(1,1<<44))

    def test_exp_all_predeclared_representation_boundaries(self):
        for word in signed_magnitude_cases():
            with self.subTest(word=hex(word)):
                self.accepted(1,word)

    def test_log_tiny_subnormal_and_polynomial_boundaries(self):
        for word in log_cases():
            with self.subTest(word=hex(word)):
                result,_=self.accepted(2,word)
                if word&MASK<=TINY:
                    self.assertEqual(result,word)

    def test_softplus_full_finite_boundary_grid(self):
        for word in signed_magnitude_cases():
            with self.subTest(word=hex(word)):
                self.accepted(3,word)

    def test_sigmoid_full_finite_boundary_grid(self):
        for word in signed_magnitude_cases():
            with self.subTest(word=hex(word)):
                self.accepted(4,word)

    def test_cutoff_ideal_zero_class_and_retained_strict_gain_predicate(self):
        for magnitude,zero in ((CUTOFF_BELOW,False),(CUTOFF_ABOVE,True),
                               (0x408f400000000000,True),(MAX_FINITE,True)):
            for operation in (1,3,4):
                with self.subTest(operation=operation,magnitude=hex(magnitude)):
                    word=SIGN|magnitude
                    value,proof=self.accepted(operation,word)
                    self.assertEqual(value&MASK==0,zero)
                    self.assertEqual(ideal_zero_class(operation,word),zero)
                    if operation==3:
                        self.assertEqual(proof["strict_positive_gain_predicate_on_this_scalar"],not zero)

    def test_positive40_shortcuts_and_signed_zero(self):
        for word in (FORTY,FORTY+1,MAX_FINITE):
            soft,_=self.accepted(3,word)
            sig,_=self.accepted(4,word)
            self.assertEqual(soft,word)
            self.assertEqual(sig,ONE)
        for word in (0,SIGN):
            exp,_=self.accepted(1,word)
            log,_=self.accepted(2,word)
            sig,_=self.accepted(4,word)
            self.assertEqual(exp,ONE)
            self.assertEqual(log,word)
            self.assertEqual(sig,0x3fe0000000000000)

    def test_log_invalid_finite_domain_refuses_before_publish(self):
        for word in log_refusals():
            raw,(status,(after,output,scratch))=run_scalar(2,word)
            self.assertEqual(status,("returned",3))
            self.assertEqual(after,raw)
            self.assertEqual(output,b"\xa5"*8)
            self.assertEqual(scratch,b"\xcc"*8)

    def test_all_nonfinite_modes_trap_before_publish(self):
        for operation in (1,2,3,4):
            for word in nonfinite_words():
                with self.subTest(operation=operation,word=hex(word)):
                    raw,(status,(after,output,scratch))=run_scalar(operation,word)
                    self.assertEqual(status[0],"trapped")
                    self.assertEqual(after,raw)
                    self.assertEqual(output,b"\xa5"*8)
                    self.assertEqual(scratch,b"\xcc"*8)

    def test_exact_input_output_scratch_extents(self):
        original=frame(1,0)
        cases=((original[:-1],8,8),(original+b"\0",8,8),
               (original,7,8),(original,9,8),
               (original,8,7),(original,8,9))
        for raw,output_bytes,scratch_bytes in cases:
            status,(after,output,scratch)=invoke(raw,output_bytes=output_bytes,
                scratch_bytes=scratch_bytes,source=SOURCE.read_bytes())
            self.assertEqual(status,("returned",1))
            self.assertEqual(after,raw)
            self.assertEqual(output,b"\xa5"*output_bytes)
            self.assertEqual(scratch,b"\xcc"*scratch_bytes)

    def test_closed_header_version_and_operation(self):
        original=frame(1,0)
        for offset,value in ((0,0),(8,0),(8,5),(16,2),(24,1)):
            raw=bytearray(original)
            raw[offset:offset+8]=value.to_bytes(8,"little")
            status,(after,output,scratch)=invoke(bytes(raw),output_bytes=8,
                scratch_bytes=8,source=SOURCE.read_bytes())
            self.assertEqual(status,("returned",2))
            self.assertEqual(after,bytes(raw))
            self.assertEqual(output,b"\xa5"*8)
            self.assertEqual(scratch,b"\xcc"*8)

    def test_no_relabel_to_v10_or_missing_v11_fallback(self):
        source=SOURCE.read_bytes()
        changed=source.replace(b"hepta.hia.program.v11",b"hepta.hia.program.v10",1)
        self.assertNotEqual(changed,source)
        with self.assertRaises(HIAProgramRejected):
            assemble_program(changed)


if __name__=="__main__":
    unittest.main()
