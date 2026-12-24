; benchmark generated from python API
(set-info :status unknown)
(declare-fun r3 () (_ BitVec 64))
(declare-fun r2 () (_ BitVec 64))
(declare-fun r1 () (_ BitVec 64))
(declare-fun r0 () (_ BitVec 64))
(assert
 (let ((?x148 (bvor (bvor (bvor r0 (bvshl r1 (_ bv16 64))) (bvshl r2 (_ bv32 64))) (bvshl r3 (_ bv48 64)))))
(let (($x193 (or (and (distinct (bvand (bvlshr ?x148 (_ bv0 64)) (_ bv65535 64)) r0) true) (and (distinct (bvand (bvlshr ?x148 (_ bv16 64)) (_ bv65535 64)) r1) true) (and (distinct (bvand (bvlshr ?x148 (_ bv32 64)) (_ bv65535 64)) r2) true) (and (distinct (bvand (bvlshr ?x148 (_ bv48 64)) (_ bv65535 64)) r3) true))))
(let (($x139 (and (bvule r0 (_ bv65535 64)) (bvule r1 (_ bv65535 64)) (bvule r2 (_ bv65535 64)) (bvule r3 (_ bv65535 64)))))
(and $x139 $x193)))))
(check-sat)
