; benchmark generated from python API
(set-info :status unknown)
(declare-fun role () (_ BitVec 64))
(declare-fun offset () (_ BitVec 64))
(declare-fun kind () (_ BitVec 64))
(assert
 (let ((?x39 (bvor (bvor role (bvshl kind (_ bv8 64))) (bvshl offset (_ bv16 64)))))
(let (($x31 (or (= kind (_ bv1 64)) (= kind (_ bv2 64)))))
(let (($x34 (and (bvuge role (_ bv1 64)) (bvule role (_ bv20 64)) $x31 (bvule offset (_ bv4095 64)))))
(and $x34 (bvsgt role (_ bv15 64)) (and (distinct (bvand ?x39 (_ bv15 64)) role) true))))))
(check-sat)
