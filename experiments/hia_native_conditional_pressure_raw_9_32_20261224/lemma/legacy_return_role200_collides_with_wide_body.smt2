; benchmark generated from python API
(set-info :status unknown)
(declare-fun index () (_ BitVec 64))
(declare-fun role () (_ BitVec 64))
(assert
 (let (($x119 (and (bvule index (_ bv31 64)) (bvuge role (_ bv32 64)) (bvule role (_ bv45 64)))))
(and $x119 (= (bvadd role (bvmul (_ bv16 64) index)) (_ bv200 64)))))
(check-sat)
