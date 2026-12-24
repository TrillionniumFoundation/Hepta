; benchmark generated from python API
(set-info :status unknown)
(declare-fun outer_op () (_ BitVec 64))
(declare-fun helper_op () (_ BitVec 64))
(declare-fun layout () (_ BitVec 64))
(assert
 (let (($x126 (and (distinct (bvand (bvlshr (bvor helper_op (bvshl outer_op (_ bv3 64))) (_ bv3 64)) (_ bv3 64)) outer_op) true)))
(let (($x15 (and (bvuge helper_op (_ bv1 64)) (bvule helper_op (_ bv6 64)) (bvuge outer_op (_ bv1 64)) (bvule outer_op (_ bv6 64)) (bvule layout (_ bv1 64)))))
(and $x15 (bvuge outer_op (_ bv4 64)) $x126))))
(check-sat)
