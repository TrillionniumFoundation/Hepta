; benchmark generated from python API
(set-info :status unknown)
(declare-fun a () (_ BitVec 64))
(declare-fun b () (_ BitVec 64))
(assert
 (let ((?x40 (bvxor b a)))
(let ((?x32 (bvxor a b)))
(and (distinct ?x32 ?x40) true))))
(check-sat)
