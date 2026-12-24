; benchmark generated from python API
(set-info :status unknown)
(declare-fun offset () (_ BitVec 64))
(declare-fun path_mask () (_ BitVec 64))
(assert
 (let (($x155 (or (= (bvor path_mask (bvshl offset (_ bv43 64))) (_ bv0 64)) (= (bvor path_mask (bvshl offset (_ bv43 64))) (_ bv18446744073709551615 64)))))
(let (($x13 (and (bvuge path_mask (_ bv1 64)) (bvule path_mask (_ bv8796093022207 64)) (bvule offset (_ bv1024 64)))))
(and $x13 $x155))))
(check-sat)
