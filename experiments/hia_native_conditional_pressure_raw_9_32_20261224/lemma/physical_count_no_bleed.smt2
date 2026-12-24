; benchmark generated from python API
(set-info :status unknown)
(declare-fun physical_count () (_ BitVec 64))
(declare-fun flags () (_ BitVec 64))
(declare-fun row_count () (_ BitVec 64))
(declare-fun name_len () (_ BitVec 64))
(declare-fun pos () (_ BitVec 64))
(assert
 (let ((?x26 (bvor (bvor pos (bvshl name_len (_ bv16 64))) (bvshl physical_count (_ bv24 64)))))
(let ((?x32 (bvor (bvor ?x26 (bvshl row_count (_ bv40 64))) (bvshl flags (_ bv46 64)))))
(let (($x158 (and (distinct (bvand (bvlshr (bvadd ?x32 (_ bv16777216 64)) (_ bv24 64)) (_ bv65535 64)) (bvadd physical_count (_ bv1 64))) true)))
(let (($x20 (and (bvule pos (_ bv65535 64)) (bvule name_len (_ bv128 64)) (bvule physical_count (_ bv60000 64)) (bvule row_count (_ bv32 64)) (bvule flags (_ bv7 64)))))
(and $x20 (bvult physical_count (_ bv60000 64)) $x158))))))
(check-sat)
