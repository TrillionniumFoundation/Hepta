; benchmark generated from python API
(set-info :status unknown)
(declare-fun index () (_ BitVec 64))
(declare-fun role () (_ BitVec 64))
(assert
 (let (($x116 (and (bvule index (_ bv7 64)) (bvuge role (_ bv32 64)) (bvule role (_ bv45 64)))))
(and $x116 (= (bvadd role (bvmul (_ bv16 64) index)) (_ bv100 64)))))
(check-sat)
