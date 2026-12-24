; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(assert
 (let ((?x42 (bvmul a b)))
(let ((?x23 (bvsub (bvmul b (bvor (bvmul b a) a)) ?x42)))
(and (distinct ?x23 ?x23) true))))
(check-sat)
