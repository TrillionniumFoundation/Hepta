; benchmark generated from python API
(set-info :status unknown)
(declare-fun rhs_1based () (_ BitVec 64))
(declare-fun lhs_1based () (_ BitVec 64))
(declare-fun opcode () (_ BitVec 64))
(declare-fun index () (_ BitVec 64))
(assert
 (let ((?x126 (bvsub rhs_1based (_ bv1 64))))
(let ((?x129 (bvor (bvor opcode (bvshl (bvsub lhs_1based (_ bv1 64)) (_ bv3 64))) (bvshl ?x126 (_ bv9 64)))))
(let ((?x238 (bvlshr ?x129 (_ bv9 64))))
(let (($x49 (bvule opcode (_ bv6 64))))
(let (($x121 (and (bvule index (_ bv31 64)) (bvuge opcode (_ bv1 64)) $x49 (bvuge lhs_1based (_ bv1 64)) (bvule lhs_1based (bvadd index (_ bv2 64))) (bvuge rhs_1based (_ bv1 64)) (bvule rhs_1based (bvadd index (_ bv2 64))))))
(and $x121 (bvugt rhs_1based (_ bv16 64)) (and (distinct (bvand ?x238 (_ bv15 64)) ?x126) true))))))))
(check-sat)
