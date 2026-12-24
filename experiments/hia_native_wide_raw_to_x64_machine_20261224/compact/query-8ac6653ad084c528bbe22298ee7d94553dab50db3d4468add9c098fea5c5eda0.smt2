; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(assert
 (let ((?x123 (bvadd a (bvxor (bvand (bvmul (bvxor a b) b) (bvxor a b)) b))))
(and (distinct ?x123 ?x123) true)))
(check-sat)
