; benchmark generated from python API
(set-info :status unknown)
(declare-fun path_mask () (_ BitVec 64))
(declare-fun offset () (_ BitVec 64))
(assert
 (let (($x338 (and (distinct (bvand (bvor path_mask (bvshl offset (_ bv43 64))) (_ bv4398046511103 64)) path_mask) true)))
(let (($x13 (and (bvuge path_mask (_ bv1 64)) (bvule path_mask (_ bv8796093022207 64)) (bvule offset (_ bv1024 64)))))
(and $x13 $x338))))
(check-sat)
