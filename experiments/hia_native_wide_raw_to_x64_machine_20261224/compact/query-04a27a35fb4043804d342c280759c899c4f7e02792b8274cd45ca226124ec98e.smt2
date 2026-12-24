; benchmark generated from python API
(set-info :status unknown)
(declare-fun b () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(assert
 (let ((?x170 (bvxor b (bvsub a b))))
(and (distinct ?x170 ?x170) true)))
(check-sat)
