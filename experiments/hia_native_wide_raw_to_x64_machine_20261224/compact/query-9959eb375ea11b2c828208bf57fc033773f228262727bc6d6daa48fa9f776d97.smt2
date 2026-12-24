; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(assert
 (let ((?x11 (bvxor a b)))
(and (distinct ?x11 ?x11) true)))
(check-sat)
