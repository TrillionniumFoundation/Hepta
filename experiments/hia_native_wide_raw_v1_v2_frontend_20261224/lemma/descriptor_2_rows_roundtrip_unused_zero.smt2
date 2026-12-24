; benchmark generated from python API
(set-info :status unknown)
(declare-fun r2_1 () (_ BitVec 64))
(declare-fun r2_0 () (_ BitVec 64))
(declare-fun ret2 () (_ BitVec 64))
(assert
 (let (($x184 (and (distinct (bvlshr (_ bv0 64) (_ bv0 64)) (_ bv0 64)) true)))
(let ((?x219 (bvor (bvor (bvor (_ bv2 64) (bvshl ret2 (_ bv4 64))) (bvshl r2_0 (_ bv8 64))) (bvshl r2_1 (_ bv19 64)))))
(let (($x234 (or (and (distinct (bvand ?x219 (_ bv15 64)) (_ bv2 64)) true) (and (distinct (bvand (bvlshr ?x219 (_ bv4 64)) (_ bv15 64)) ret2) true) (and (distinct (bvand (bvlshr ?x219 (_ bv8 64)) (_ bv2047 64)) r2_0) true) (and (distinct (bvand (bvlshr ?x219 (_ bv19 64)) (_ bv2047 64)) r2_1) true) (and (distinct (bvlshr ?x219 (_ bv30 64)) (_ bv0 64)) true) $x184)))
(let (($x212 (and (bvuge (bvand r2_1 (_ bv7 64)) (_ bv1 64)) (bvule (bvand r2_1 (_ bv7 64)) (_ bv6 64)) (bvult (bvand (bvlshr r2_1 (_ bv3 64)) (_ bv15 64)) (_ bv3 64)) (bvult (bvand (bvlshr r2_1 (_ bv7 64)) (_ bv15 64)) (_ bv3 64)) (bvule r2_1 (_ bv2047 64)))))
(let (($x201 (and (bvuge (bvand r2_0 (_ bv7 64)) (_ bv1 64)) (bvule (bvand r2_0 (_ bv7 64)) (_ bv6 64)) (bvult (bvand (bvlshr r2_0 (_ bv3 64)) (_ bv15 64)) (_ bv2 64)) (bvult (bvand (bvlshr r2_0 (_ bv7 64)) (_ bv15 64)) (_ bv2 64)) (bvule r2_0 (_ bv2047 64)))))
(and (and (bvule ret2 (_ bv3 64)) $x201 $x212) $x234)))))))
(check-sat)
