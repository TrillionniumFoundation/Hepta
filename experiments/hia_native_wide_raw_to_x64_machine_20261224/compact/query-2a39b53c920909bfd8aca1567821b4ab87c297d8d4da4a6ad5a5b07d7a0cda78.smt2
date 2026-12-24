; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () (_ BitVec 64))
(assert
 (and (distinct (_ bv0 64) (bvand b b)) true))
(check-sat)
