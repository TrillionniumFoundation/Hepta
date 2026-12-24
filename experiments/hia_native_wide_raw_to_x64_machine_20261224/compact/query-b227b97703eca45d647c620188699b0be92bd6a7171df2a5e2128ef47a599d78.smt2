; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(assert
 (let ((?x42 (bvxor a b)))
(let ((?x16 (bvsub a ?x42)))
(let ((?x119 (bvsub a (bvxor b a))))
(and (distinct ?x119 ?x16) true)))))
(check-sat)
