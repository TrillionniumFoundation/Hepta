; benchmark generated from python API
(set-info :status unknown)
(declare-fun flags () (_ BitVec 64))
(declare-fun offset () (_ BitVec 64))
(declare-fun len () (_ BitVec 64))
(declare-fun pos () (_ BitVec 64))
(assert
 (let ((?x88 (bvor (bvor (bvor pos (bvshl len (_ bv16 64))) (bvshl offset (_ bv24 64))) (bvshl flags (_ bv40 64)))))
(let (($x202 (or (and (distinct (bvand (bvlshr ?x88 (_ bv0 64)) (_ bv65535 64)) pos) true) (and (distinct (bvand (bvlshr ?x88 (_ bv16 64)) (_ bv255 64)) len) true) (and (distinct (bvand (bvlshr ?x88 (_ bv24 64)) (_ bv65535 64)) offset) true) (and (distinct (bvlshr ?x88 (_ bv40 64)) flags) true))))
(let (($x79 (and (bvule pos (_ bv65535 64)) (bvule len (_ bv128 64)) (bvule offset (_ bv16384 64)) (bvule flags (_ bv7 64)))))
(and $x79 $x202)))))
(check-sat)
