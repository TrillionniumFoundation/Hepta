; benchmark generated from python API
(set-info :status unknown)
(declare-fun offset () (_ BitVec 64))
(declare-fun kind () (_ BitVec 64))
(declare-fun role () (_ BitVec 64))
(assert
 (let ((?x39 (bvor (bvor role (bvshl kind (_ bv8 64))) (bvshl offset (_ bv16 64)))))
(let (($x31 (or (= kind (_ bv1 64)) (= kind (_ bv2 64)))))
(let (($x34 (and (bvuge role (_ bv1 64)) (bvule role (_ bv20 64)) $x31 (bvule offset (_ bv4095 64)))))
(and $x34 (or (= ?x39 (_ bv0 64)) (= ?x39 (_ bv18446744073709551615 64)) (and (distinct (bvlshr ?x39 (_ bv29 64)) (_ bv0 64)) true)))))))
(check-sat)
