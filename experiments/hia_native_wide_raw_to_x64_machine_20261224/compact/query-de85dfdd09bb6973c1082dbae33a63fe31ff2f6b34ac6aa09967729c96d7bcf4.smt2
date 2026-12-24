; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(assert
 (let ((?x30 (bvxor (bvxor a b) b)))
(and (distinct ?x30 ?x30) true)))
(check-sat)
