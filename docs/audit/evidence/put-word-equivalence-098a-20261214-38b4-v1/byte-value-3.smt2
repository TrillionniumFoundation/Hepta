; benchmark generated from python API
(set-info :status unknown)
(declare-fun value () (_ BitVec 64))
(assert
 (let ((?x40 ((_ extract 31 24) value)))
(and (distinct ((_ extract 7 0) (bvlshr (bvlshr (bvlshr value (_ bv8 64)) (_ bv8 64)) (_ bv8 64))) ?x40) true)))
(check-sat)
