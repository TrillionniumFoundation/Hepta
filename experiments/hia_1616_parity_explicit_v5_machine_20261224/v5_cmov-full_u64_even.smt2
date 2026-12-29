; benchmark generated from python API
(set-info :status unknown)
(declare-fun r7 () (_ BitVec 64))
(declare-fun r6 () (_ BitVec 64))
(declare-fun r2 () (_ BitVec 64))
(assert
 (let ((?x116 (bvadd (bvmul (_ bv1000 64) r6) r7)))
(let (($x78 (= ((_ extract 0 0) r2) (_ bv0 1))))
(let ((?x111 (bvadd (bvmul (_ bv1000 64) (ite $x78 r7 r6)) (ite $x78 r6 r7))))
(and $x78 (not (= ?x111 (ite $x78 (bvadd (bvmul (_ bv1000 64) r7) r6) ?x116))))))))
(check-sat)
