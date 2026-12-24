; benchmark generated from python API
(set-info :status unknown)
(declare-fun r2_1 () (_ BitVec 64))
(declare-fun r2_0 () (_ BitVec 64))
(declare-fun ret2 () (_ BitVec 64))
(assert
 (let ((?x235 (bvor (bvor (bvor (_ bv2 64) (bvshl ret2 (_ bv2 64))) (bvshl r2_0 (_ bv5 64))) (bvshl r2_1 (_ bv21 64)))))
(let (($x251 (or (and (distinct (bvand (bvlshr ?x235 (_ bv0 64)) (_ bv3 64)) (_ bv2 64)) true) (and (distinct (bvand (bvlshr ?x235 (_ bv2 64)) (_ bv7 64)) ret2) true) (and (distinct (bvlshr ?x235 (_ bv37 64)) (_ bv0 64)) true) (and (distinct (bvand (bvlshr ?x235 (_ bv5 64)) (_ bv65535 64)) r2_0) true) (and (distinct (bvand (bvlshr ?x235 (_ bv21 64)) (_ bv65535 64)) r2_1) true))))
(and (and (bvule ret2 (_ bv5 64)) (bvule r2_0 (_ bv65535 64)) (bvule r2_1 (_ bv65535 64))) $x251))))
(check-sat)
