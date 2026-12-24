; benchmark generated from python API
(set-info :status unknown)
(declare-fun a () (_ BitVec 64))
(declare-fun b () (_ BitVec 64))
(assert
 (let ((?x42 (bvadd a a)))
(let ((?x111 (bvxor ?x42 (bvor (bvadd (bvmul a b) b) (bvor ?x42 a)))))
(let ((?x41 (bvxor ?x42 (bvor (bvadd (bvmul a b) b) (bvor a ?x42)))))
(and (distinct ?x41 ?x111) true)))))
(check-sat)
