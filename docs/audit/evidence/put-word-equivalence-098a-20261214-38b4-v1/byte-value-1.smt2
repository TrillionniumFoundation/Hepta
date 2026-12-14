; benchmark generated from python API
(set-info :status unknown)
(declare-fun value () (_ BitVec 64))
(assert
 (let ((?x22 ((_ extract 15 8) value)))
(and (distinct ((_ extract 7 0) (bvlshr value (_ bv8 64))) ?x22) true)))
(check-sat)
