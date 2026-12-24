; benchmark generated from python API
(set-info :status unknown)
(declare-fun a () (_ BitVec 64))
(declare-fun b () (_ BitVec 64))
(assert
 (let ((?x114 (bvxor b a)))
(and (distinct ?x114 ?x114) true)))
(check-sat)
