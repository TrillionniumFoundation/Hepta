; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(declare-fun n () (_ BitVec 64))
(assert
 (let ((?x61 (bvadd (bvmul (ite (and (distinct (_ bv0 64) (bvand n (_ bv2 64))) true) b a) (_ bv1000 64)) (ite (and (distinct (_ bv0 64) (bvand n (_ bv2 64))) true) a b))))
(let ((?x54 (bvadd (bvmul (ite (and (distinct (_ bv0 64) (bvand n (_ bv1 64))) true) b a) (_ bv1000 64)) (ite (and (distinct (_ bv0 64) (bvand n (_ bv1 64))) true) a b))))
(and (= (_ bv1 64) a) (= (_ bv2 64) b) (= (_ bv1 64) n) (and (distinct ?x54 ?x61) true)))))
(check-sat)
