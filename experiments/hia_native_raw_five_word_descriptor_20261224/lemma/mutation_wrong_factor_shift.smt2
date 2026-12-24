; benchmark generated from python API
(set-info :status unknown)
(declare-fun value () (_ BitVec 64))
(declare-fun offset () (_ BitVec 64))
(assert
 (let ((?x221 (bvlshr (bvor (bvor (_ bv2 64) (bvshl offset (_ bv2 64))) (bvshl value (_ bv15 64))) (_ bv16 64))))
(let (($x17 (and (bvule offset (_ bv4095 64)) (bvule value (_ bv2147483647 64)))))
(and $x17 (and (distinct value (_ bv0 64)) true) (and (distinct (bvand ?x221 (_ bv2147483647 64)) value) true)))))
(check-sat)
