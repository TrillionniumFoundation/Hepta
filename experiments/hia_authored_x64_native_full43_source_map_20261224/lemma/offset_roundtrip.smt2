; benchmark generated from python API
(set-info :status unknown)
(declare-fun offset () (_ BitVec 64))
(declare-fun path_mask () (_ BitVec 64))
(assert
 (let (($x145 (and (distinct (bvlshr (bvor path_mask (bvshl offset (_ bv43 64))) (_ bv43 64)) offset) true)))
(let (($x13 (and (bvuge path_mask (_ bv1 64)) (bvule path_mask (_ bv8796093022207 64)) (bvule offset (_ bv1024 64)))))
(and $x13 $x145))))
(check-sat)
