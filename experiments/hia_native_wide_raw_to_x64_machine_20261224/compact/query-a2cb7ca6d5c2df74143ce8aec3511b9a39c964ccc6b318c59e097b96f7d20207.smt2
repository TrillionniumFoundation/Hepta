; benchmark generated from python API
(set-info :status unknown)
(declare-fun a () (_ BitVec 64))
(assert
 (let ((?x109 (bvadd a a)))
(and (distinct ?x109 ?x109) true)))
(check-sat)
