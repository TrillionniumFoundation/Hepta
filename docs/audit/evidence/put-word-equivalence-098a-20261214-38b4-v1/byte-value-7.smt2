; benchmark generated from python API
(set-info :status unknown)
(declare-fun value () (_ BitVec 64))
(assert
 (let ((?x91 ((_ extract 63 56) value)))
(let ((?x61 (bvlshr (bvlshr (bvlshr (bvlshr (bvlshr value (_ bv8 64)) (_ bv8 64)) (_ bv8 64)) (_ bv8 64)) (_ bv8 64))))
(let ((?x85 (bvlshr (bvlshr ?x61 (_ bv8 64)) (_ bv8 64))))
(and (distinct ((_ extract 7 0) ?x85) ?x91) true)))))
(check-sat)
