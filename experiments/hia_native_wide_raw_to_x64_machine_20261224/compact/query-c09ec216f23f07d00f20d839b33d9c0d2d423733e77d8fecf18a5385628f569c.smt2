; benchmark generated from python API
(set-info :status unknown)
(declare-fun a () (_ BitVec 64))
(declare-fun b () (_ BitVec 64))
(assert
 (let ((?x41 (bvor (bvsub a b) a)))
(and (distinct ?x41 ?x41) true)))
(check-sat)
