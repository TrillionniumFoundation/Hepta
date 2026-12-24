; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () (_ BitVec 64))
(assert
 (let ((?x38 (bvand b b)))
(and (distinct ?x38 ?x38) true)))
(check-sat)
