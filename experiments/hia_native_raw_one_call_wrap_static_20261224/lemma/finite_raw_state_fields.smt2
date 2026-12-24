; benchmark generated from python API
(set-info :status unknown)
(declare-fun physical_count () (_ BitVec 64))
(declare-fun descriptor () (_ BitVec 64))
(declare-fun idx () (_ BitVec 64))
(declare-fun phase () (_ BitVec 64))
(assert
 (let ((?x56 (bvor (bvor (bvor phase (bvshl idx (_ bv3 64))) (bvshl descriptor (_ bv12 64))) (bvshl physical_count (_ bv18 64)))))
(let (($x73 (or (and (distinct (bvand (bvlshr ?x56 (_ bv0 64)) (_ bv7 64)) phase) true) (and (distinct (bvand (bvlshr ?x56 (_ bv3 64)) (_ bv511 64)) idx) true) (and (distinct (bvand (bvlshr ?x56 (_ bv12 64)) (_ bv63 64)) descriptor) true) (and (distinct (bvand (bvlshr ?x56 (_ bv18 64)) (_ bv2047 64)) physical_count) true) (and (distinct (bvlshr ?x56 (_ bv29 64)) (_ bv0 64)) true))))
(let (($x48 (and (bvule phase (_ bv5 64)) (bvule idx (_ bv511 64)) (bvule descriptor (_ bv63 64)) (bvule physical_count (_ bv1024 64)))))
(and $x48 $x73)))))
(check-sat)
