; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(assert
 (let ((?x19 (bvxor a b)))
(let ((?x13 (bvand ?x19 ?x19)))
(let ((?x12 (bvadd ?x13 ?x13)))
(and (distinct ?x12 ?x12) true)))))
(check-sat)
