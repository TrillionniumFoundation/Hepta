; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(assert
 (let ((?x22 (bvxor a b)))
(let ((?x518 (bvand ?x22 ?x22)))
(let ((?x111 (bvadd a b)))
(let ((?x38 (bvand ?x111 ?x111)))
(let ((?x45 (bvadd ?x38 ?x38)))
(and (distinct ?x45 (bvadd ?x518 ?x518)) true)))))))
(check-sat)
