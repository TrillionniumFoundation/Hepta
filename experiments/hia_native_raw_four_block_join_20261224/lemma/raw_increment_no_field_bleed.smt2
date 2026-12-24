; benchmark generated from python API
(set-info :status unknown)
(declare-fun flags () (_ BitVec 64))
(declare-fun offset () (_ BitVec 64))
(declare-fun len () (_ BitVec 64))
(declare-fun pos () (_ BitVec 64))
(assert
 (let ((?x88 (bvor (bvor (bvor pos (bvshl len (_ bv16 64))) (bvshl offset (_ bv24 64))) (bvshl flags (_ bv40 64)))))
(let ((?x206 (bvadd ?x88 (_ bv16777216 64))))
(let (($x213 (or (and (distinct (bvand (bvlshr ?x206 (_ bv24 64)) (_ bv65535 64)) (bvadd offset (_ bv1 64))) true) (and (distinct (bvlshr ?x206 (_ bv40 64)) flags) true))))
(let (($x79 (and (bvule pos (_ bv65535 64)) (bvule len (_ bv128 64)) (bvule offset (_ bv16384 64)) (bvule flags (_ bv7 64)))))
(and $x79 (bvult offset (_ bv16384 64)) $x213))))))
(check-sat)
