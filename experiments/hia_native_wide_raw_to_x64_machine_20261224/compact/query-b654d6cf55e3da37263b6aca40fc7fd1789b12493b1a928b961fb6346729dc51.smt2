; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(assert
 (let ((?x38 (bvmul a b)))
(let ((?x30 (bvsub ?x38 b)))
(and (distinct ?x30 ?x30) true))))
(check-sat)
