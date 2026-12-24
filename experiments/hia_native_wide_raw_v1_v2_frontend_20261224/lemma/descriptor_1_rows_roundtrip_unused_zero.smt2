; benchmark generated from python API
(set-info :status unknown)
(declare-fun r1_0 () (_ BitVec 64))
(declare-fun ret1 () (_ BitVec 64))
(assert
 (let (($x184 (and (distinct (bvlshr (_ bv0 64) (_ bv0 64)) (_ bv0 64)) true)))
(let ((?x171 (bvor (bvor (_ bv1 64) (bvshl ret1 (_ bv4 64))) (bvshl r1_0 (_ bv8 64)))))
(let (($x185 (or (and (distinct (bvand ?x171 (_ bv15 64)) (_ bv1 64)) true) (and (distinct (bvand (bvlshr ?x171 (_ bv4 64)) (_ bv15 64)) ret1) true) (and (distinct (bvand (bvlshr ?x171 (_ bv8 64)) (_ bv2047 64)) r1_0) true) (and (distinct (bvlshr ?x171 (_ bv19 64)) (_ bv0 64)) true) $x184)))
(let (($x164 (and (bvuge (bvand r1_0 (_ bv7 64)) (_ bv1 64)) (bvule (bvand r1_0 (_ bv7 64)) (_ bv6 64)) (bvult (bvand (bvlshr r1_0 (_ bv3 64)) (_ bv15 64)) (_ bv2 64)) (bvult (bvand (bvlshr r1_0 (_ bv7 64)) (_ bv15 64)) (_ bv2 64)) (bvule r1_0 (_ bv2047 64)))))
(and (and (bvule ret1 (_ bv2 64)) $x164) $x185))))))
(check-sat)
