; benchmark generated from python API
(set-info :status unknown)
(declare-fun no () (_ BitVec 64))
(declare-fun yes () (_ BitVec 64))
(declare-fun b () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(assert
 (let (($x10 (bvslt a b)))
(let ((?x19 (ite $x10 yes no)))
(let (($x9 (bvult a b)))
(let ((?x11 (ite $x9 yes no)))
(and (distinct ?x11 ?x19) true))))))
(check-sat)
