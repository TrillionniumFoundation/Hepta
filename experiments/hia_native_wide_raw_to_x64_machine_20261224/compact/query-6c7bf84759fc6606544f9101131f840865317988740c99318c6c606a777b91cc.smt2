; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(assert
 (let ((?x518 (bvmul a b)))
(let ((?x30442 (bvxor ?x518 b)))
(and (distinct ?x30442 (bvsub ?x518 b)) true))))
(check-sat)
