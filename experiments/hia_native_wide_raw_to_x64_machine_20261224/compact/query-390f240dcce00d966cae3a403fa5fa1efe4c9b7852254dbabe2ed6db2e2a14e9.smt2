; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () (_ BitVec 64))
(assert
 (let ((?x22 (bvadd b b)))
(and (distinct ?x22 ?x22) true)))
(check-sat)
