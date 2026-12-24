; benchmark generated from python API
(set-info :status unknown)
(declare-fun offset () (_ BitVec 64))
(declare-fun kind () (_ BitVec 64))
(declare-fun role () (_ BitVec 64))
(assert
 (let ((?x39 (bvor (bvor role (bvshl kind (_ bv8 64))) (bvshl offset (_ bv16 64)))))
(let (($x87 (or (and (distinct (bvand ?x39 (_ bv255 64)) role) true) (and (distinct (bvand (bvlshr ?x39 (_ bv8 64)) (_ bv255 64)) kind) true) (and (distinct (bvlshr ?x39 (_ bv16 64)) offset) true))))
(let (($x31 (or (= kind (_ bv1 64)) (= kind (_ bv2 64)))))
(let (($x34 (and (bvuge role (_ bv1 64)) (bvule role (_ bv20 64)) $x31 (bvule offset (_ bv4095 64)))))
(and $x34 $x87))))))
(check-sat)
