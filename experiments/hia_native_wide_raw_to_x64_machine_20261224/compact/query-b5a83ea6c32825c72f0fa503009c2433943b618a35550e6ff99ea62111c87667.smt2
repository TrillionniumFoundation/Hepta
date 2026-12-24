; benchmark generated from python API
(set-info :status unknown)
(declare-fun a () (_ BitVec 64))
(declare-fun b () (_ BitVec 64))
(assert
 (let ((?x112 (bvmul (bvsub a b) a)))
(and (distinct ?x112 ?x112) true)))
(check-sat)
