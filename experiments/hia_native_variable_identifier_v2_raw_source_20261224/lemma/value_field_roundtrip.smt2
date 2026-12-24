; benchmark generated from python API
(set-info :status unknown)
(declare-fun value () (_ BitVec 64))
(declare-fun count () (_ BitVec 64))
(declare-fun progress () (_ BitVec 64))
(assert
 (let ((?x20 (bvor (bvor progress (bvshl value (_ bv16 64))) (bvshl count (_ bv47 64)))))
(let (($x14 (and (bvule progress (_ bv65535 64)) (bvule value (_ bv2147483647 64)) (bvule count (_ bv4096 64)))))
(and $x14 (and (distinct (bvand (bvlshr ?x20 (_ bv16 64)) (_ bv2147483647 64)) value) true)))))
(check-sat)
