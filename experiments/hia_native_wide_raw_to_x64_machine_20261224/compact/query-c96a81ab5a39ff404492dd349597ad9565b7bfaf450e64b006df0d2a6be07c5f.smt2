; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(assert
 (let ((?x110 (bvmul a b)))
(let ((?x112 (bvand ?x110 ?x110)))
(and (distinct ?x112 ?x112) true))))
(check-sat)
