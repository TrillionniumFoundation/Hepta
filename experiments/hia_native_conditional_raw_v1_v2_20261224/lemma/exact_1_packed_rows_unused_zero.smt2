; benchmark generated from python API
(set-info :status unknown)
(declare-fun r1_0 () (_ BitVec 64))
(declare-fun ret1 () (_ BitVec 64))
(assert
 (let ((?x208 (bvor (bvor (_ bv1 64) (bvshl ret1 (_ bv2 64))) (bvshl r1_0 (_ bv5 64)))))
(let (($x221 (or (and (distinct (bvand (bvlshr ?x208 (_ bv0 64)) (_ bv3 64)) (_ bv1 64)) true) (and (distinct (bvand (bvlshr ?x208 (_ bv2 64)) (_ bv7 64)) ret1) true) (and (distinct (bvlshr ?x208 (_ bv21 64)) (_ bv0 64)) true) (and (distinct (bvand (bvlshr ?x208 (_ bv5 64)) (_ bv65535 64)) r1_0) true))))
(and (and (bvule ret1 (_ bv4 64)) (bvule r1_0 (_ bv65535 64))) $x221))))
(check-sat)
