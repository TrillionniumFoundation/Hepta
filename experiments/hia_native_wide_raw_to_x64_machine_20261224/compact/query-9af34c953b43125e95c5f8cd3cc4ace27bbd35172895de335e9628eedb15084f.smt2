; benchmark generated from python API
(set-info :status unknown)
(declare-fun a () (_ BitVec 64))
(assert
 (and (distinct (_ bv0 64) (bvxor a a)) true))
(check-sat)
