; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(assert
 (let ((?x14 (bvor (bvand (bvxor a b) (bvxor a b)) b)))
(and (distinct ?x14 ?x14) true)))
(check-sat)
