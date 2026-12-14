; benchmark generated from python API
(set-info :status unknown)
(declare-fun value () (_ BitVec 64))
(assert
 (let ((?x69 ((_ extract 39 32) value)))
(let ((?x34 (bvlshr (bvlshr (bvlshr (bvlshr value (_ bv8 64)) (_ bv8 64)) (_ bv8 64)) (_ bv8 64))))
(and (distinct ((_ extract 7 0) ?x34) ?x69) true))))
(check-sat)
