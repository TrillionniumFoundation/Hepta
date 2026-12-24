; benchmark generated from python API
(set-info :status unknown)
(declare-fun r7 () (_ BitVec 64))
(declare-fun r6 () (_ BitVec 64))
(declare-fun r2 () (_ BitVec 64))
(assert
 (= (_ bv1 64) r7))
(assert
 (= (_ bv2 64) r6))
(assert
 (= (_ bv1 64) r2))
(assert
 (let ((?x45 (ite (and (distinct (_ bv0 64) (bvand r2 (_ bv1 64))) true) (bvadd (bvmul r6 (_ bv1000 64)) r7) (bvadd (bvmul r7 (_ bv1000 64)) r6))))
(let ((?x26 ((_ extract 63 8) (_ bv0 64))))
(let ((?x30 (concat ?x26 (ite (= (_ bv0 64) (bvand r2 (_ bv1 64))) (_ bv0 8) (_ bv1 8)))))
(let (($x32 (= (_ bv0 64) (bvand ?x30 ?x30))))
(let ((?x34 (ite $x32 r6 r7)))
(let ((?x36 (bvmul (ite $x32 r7 r6) (_ bv999 64))))
(let ((?x37 (bvadd ?x36 ?x34)))
(and (distinct ?x37 ?x45) true)))))))))
(check-sat)
