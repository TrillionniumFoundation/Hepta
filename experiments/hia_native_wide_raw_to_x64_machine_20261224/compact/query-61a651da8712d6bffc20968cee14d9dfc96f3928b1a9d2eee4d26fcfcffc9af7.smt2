; benchmark generated from python API
(set-info :status unknown)
(declare-fun a () (_ BitVec 64))
(declare-fun b () (_ BitVec 64))
(assert
 (let ((?x11 (bvand (bvxor (bvmul a b) b) (bvsub (bvmul a b) a))))
(and (distinct ?x11 ?x11) true)))
(check-sat)
