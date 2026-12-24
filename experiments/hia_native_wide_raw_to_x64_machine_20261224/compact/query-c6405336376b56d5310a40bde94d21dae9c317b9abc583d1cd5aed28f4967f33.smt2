; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(assert
 (let ((?x20 (bvor a b)))
(let ((?x43 (bvor ?x20 ?x20)))
(and (distinct ?x43 ?x43) true))))
(check-sat)
