; benchmark generated from python API
(set-info :status unknown)
(declare-fun value () (_ BitVec 64))
(assert
 (let ((?x27 ((_ extract 55 48) value)))
(let ((?x61 (bvlshr (bvlshr (bvlshr (bvlshr (bvlshr value (_ bv8 64)) (_ bv8 64)) (_ bv8 64)) (_ bv8 64)) (_ bv8 64))))
(let ((?x74 (bvlshr ?x61 (_ bv8 64))))
(and (distinct ((_ extract 7 0) ?x74) ?x27) true)))))
(check-sat)
