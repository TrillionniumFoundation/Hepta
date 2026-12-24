; benchmark generated from python API
(set-info :status unknown)
(declare-fun value () (_ BitVec 64))
(declare-fun offset () (_ BitVec 64))
(assert
 (let ((?x9 (bvor (_ bv2 64) (bvshl offset (_ bv2 64)))))
(let ((?x12 (bvor ?x9 (bvshl value (_ bv16 64)))))
(let (($x17 (and (bvule offset (_ bv4095 64)) (bvule value (_ bv2147483647 64)))))
(and $x17 (and (distinct (bvand (bvlshr ?x12 (_ bv16 64)) (_ bv2147483647 64)) value) true))))))
(check-sat)
