; benchmark generated from python API
(set-info :status unknown)
(declare-fun a () (_ BitVec 64))
(declare-fun b () (_ BitVec 64))
(assert
 (and (distinct (bvand a b) (bvand b a)) true))
(check-sat)
