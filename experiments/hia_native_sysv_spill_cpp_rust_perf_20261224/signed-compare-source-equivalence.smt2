; benchmark generated from python API
(set-info :status unknown)
(declare-fun right () (_ BitVec 64))
(declare-fun left () (_ BitVec 64))
(assert
 (xor (bvult (bvxor left (_ bv9223372036854775808 64)) (bvxor right (_ bv9223372036854775808 64))) (bvslt left right)))
(check-sat)
