; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(declare-fun n () (_ BitVec 64))
(assert
 (let (($x45 (and (bvule (_ bv0 64) n) (= n (bvsub n (_ bv0 64))) (= a (ite (and (distinct (_ bv0 64) (bvand (_ bv0 64) (_ bv1 64))) true) b a)) (= b (ite (and (distinct (_ bv0 64) (bvand (_ bv0 64) (_ bv1 64))) true) a b)))))
(not $x45)))
(check-sat)
