; benchmark generated from python API
(set-info :status unknown)
(declare-fun value () (_ BitVec 64))
(assert
 (let ((?x35 ((_ extract 23 16) value)))
(and (distinct ((_ extract 7 0) (bvlshr (bvlshr value (_ bv8 64)) (_ bv8 64))) ?x35) true)))
(check-sat)
