; benchmark generated from python API
(set-info :status unknown)
(declare-fun flags () (_ BitVec 64))
(declare-fun rows () (_ BitVec 64))
(declare-fun count () (_ BitVec 64))
(declare-fun name_length () (_ BitVec 64))
(declare-fun pos () (_ BitVec 64))
(assert
 (let ((?x29 (bvor (bvor (bvor pos (bvshl name_length (_ bv16 64))) (bvshl count (_ bv24 64))) (bvshl rows (_ bv39 64)))))
(let ((?x32 (bvor ?x29 (bvshl flags (_ bv45 64)))))
(let (($x97 (or (and (distinct (bvand (bvlshr ?x32 (_ bv0 64)) (_ bv65535 64)) pos) true) (and (distinct (bvand (bvlshr ?x32 (_ bv16 64)) (_ bv255 64)) name_length) true) (and (distinct (bvand (bvlshr ?x32 (_ bv24 64)) (_ bv32767 64)) count) true) (and (distinct (bvand (bvlshr ?x32 (_ bv39 64)) (_ bv63 64)) rows) true) (and (distinct (bvlshr ?x32 (_ bv45 64)) flags) true))))
(let (($x20 (and (bvule pos (_ bv65535 64)) (bvule name_length (_ bv128 64)) (bvule count (_ bv8192 64)) (bvule rows (_ bv3 64)) (bvule flags (_ bv7 64)))))
(and $x20 $x97))))))
(check-sat)
