; benchmark generated from python API
(set-info :status unknown)
(declare-fun a () (_ BitVec 64))
(declare-fun b () (_ BitVec 64))
(assert
 (let ((?x22 (bvsub a b)))
(let ((?x38 (bvsub ?x22 (bvadd ?x22 a))))
(and (distinct ?x38 ?x38) true))))
(check-sat)
