; benchmark generated from python API
(set-info :status unknown)
(declare-fun flags () (_ BitVec 64))
(declare-fun row_count () (_ BitVec 64))
(declare-fun physical_count () (_ BitVec 64))
(declare-fun name_len () (_ BitVec 64))
(declare-fun pos () (_ BitVec 64))
(assert
 (let ((?x26 (bvor (bvor pos (bvshl name_len (_ bv16 64))) (bvshl physical_count (_ bv24 64)))))
(let ((?x32 (bvor (bvor ?x26 (bvshl row_count (_ bv40 64))) (bvshl flags (_ bv46 64)))))
(let (($x139 (or (and (distinct (bvand (bvlshr ?x32 (_ bv0 64)) (_ bv65535 64)) pos) true) (and (distinct (bvand (bvlshr ?x32 (_ bv16 64)) (_ bv255 64)) name_len) true) (and (distinct (bvand (bvlshr ?x32 (_ bv24 64)) (_ bv65535 64)) physical_count) true) (and (distinct (bvand (bvlshr ?x32 (_ bv40 64)) (_ bv63 64)) row_count) true) (and (distinct (bvlshr ?x32 (_ bv46 64)) flags) true))))
(let (($x20 (and (bvule pos (_ bv65535 64)) (bvule name_len (_ bv128 64)) (bvule physical_count (_ bv60000 64)) (bvule row_count (_ bv32 64)) (bvule flags (_ bv7 64)))))
(and $x20 $x139))))))
(check-sat)
