; benchmark generated from python API
(set-info :status unknown)
(declare-fun value () (_ BitVec 64))
(assert
 (let ((?x82 ((_ extract 47 40) value)))
(let ((?x61 (bvlshr (bvlshr (bvlshr (bvlshr (bvlshr value (_ bv8 64)) (_ bv8 64)) (_ bv8 64)) (_ bv8 64)) (_ bv8 64))))
(and (distinct ((_ extract 7 0) ?x61) ?x82) true))))
(check-sat)
