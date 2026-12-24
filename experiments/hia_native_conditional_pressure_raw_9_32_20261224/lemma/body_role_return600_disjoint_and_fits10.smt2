; benchmark generated from python API
(set-info :status unknown)
(declare-fun index () (_ BitVec 64))
(declare-fun role () (_ BitVec 64))
(assert
 (let (($x164 (or (bvuge (bvadd role (bvmul (_ bv16 64) index)) (_ bv600 64)) (bvuge (bvadd role (bvmul (_ bv16 64) index)) (_ bv1024 64)))))
(let (($x119 (and (bvule index (_ bv31 64)) (bvuge role (_ bv32 64)) (bvule role (_ bv45 64)))))
(and $x119 $x164))))
(check-sat)
