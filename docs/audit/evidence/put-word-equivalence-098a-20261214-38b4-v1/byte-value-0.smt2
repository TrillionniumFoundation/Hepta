; benchmark generated from python API
(set-info :status unknown)
(declare-fun value () (_ BitVec 64))
(assert
 (let ((?x111 ((_ extract 7 0) value)))
(and (distinct ?x111 ?x111) true)))
(check-sat)
