; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(assert
 (let ((?x11 (bvmul a b)))
(let ((?x111 (bvmul (bvxor ?x11 b) ?x11)))
(let ((?x14 (bvxor b ?x11)))
(let ((?x16 (bvmul ?x14 ?x11)))
(and (distinct ?x16 ?x111) true))))))
(check-sat)
