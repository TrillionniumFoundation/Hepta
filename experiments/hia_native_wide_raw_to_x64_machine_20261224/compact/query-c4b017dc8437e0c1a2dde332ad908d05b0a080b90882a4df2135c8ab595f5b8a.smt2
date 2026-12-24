; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(assert
 (let ((?x22 (bvxor a b)))
(let ((?x121 (bvadd a b)))
(and (distinct ?x121 ?x22) true))))
(check-sat)
