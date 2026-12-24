; benchmark generated from python API
(set-info :status unknown)
(declare-fun flags () (_ BitVec 64))
(declare-fun operation_count () (_ BitVec 64))
(declare-fun physical_count () (_ BitVec 64))
(declare-fun name_length () (_ BitVec 64))
(declare-fun pos () (_ BitVec 64))
(assert
 (let ((?x26 (bvor (bvor pos (bvshl name_length (_ bv16 64))) (bvshl physical_count (_ bv24 64)))))
(let ((?x32 (bvor (bvor ?x26 (bvshl operation_count (_ bv39 64))) (bvshl flags (_ bv45 64)))))
(let (($x157 (or (and (distinct (bvand ?x32 (_ bv65535 64)) pos) true) (and (distinct (bvand (bvlshr ?x32 (_ bv16 64)) (_ bv255 64)) name_length) true) (and (distinct (bvand (bvlshr ?x32 (_ bv24 64)) (_ bv32767 64)) physical_count) true) (and (distinct (bvand (bvlshr ?x32 (_ bv39 64)) (_ bv63 64)) operation_count) true) (and (distinct (bvlshr ?x32 (_ bv45 64)) flags) true))))
(let (($x20 (and (bvule pos (_ bv65535 64)) (bvule name_length (_ bv128 64)) (bvule physical_count (_ bv16384 64)) (bvule operation_count (_ bv32 64)) (bvule flags (_ bv7 64)))))
(and $x20 $x157))))))
(check-sat)
