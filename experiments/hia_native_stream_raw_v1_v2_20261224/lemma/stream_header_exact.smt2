; benchmark generated from python API
(set-info :status unknown)
(declare-fun return_1based () (_ BitVec 64))
(declare-fun num_ops () (_ BitVec 64))
(assert
 (let ((?x138 (bvsub return_1based (_ bv1 64))))
(let (($x248 (or (= (bvor num_ops (bvshl ?x138 (_ bv6 64))) (_ bv0 64)) (and (distinct (bvand (bvor num_ops (bvshl ?x138 (_ bv6 64))) (_ bv63 64)) num_ops) true) (and (distinct (bvlshr (bvor num_ops (bvshl ?x138 (_ bv6 64))) (_ bv6 64)) ?x138) true))))
(let (($x137 (and (bvuge num_ops (_ bv1 64)) (bvule num_ops (_ bv32 64)) (bvuge return_1based (_ bv1 64)) (bvule return_1based (bvadd num_ops (_ bv2 64))))))
(and $x137 $x248)))))
(check-sat)
