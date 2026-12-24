; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(assert
 (let ((?x22 (bvxor a b)))
(let ((?x33 (bvadd b ?x22)))
(let ((?x7664 (bvadd a b)))
(let ((?x74702 (bvadd b ?x7664)))
(and (distinct ?x74702 ?x33) true))))))
(check-sat)
