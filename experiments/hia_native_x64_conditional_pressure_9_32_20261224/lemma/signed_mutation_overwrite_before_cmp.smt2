; benchmark generated from python API
(set-info :status unknown)
(declare-fun no () (_ BitVec 64))
(declare-fun yes () (_ BitVec 64))
(declare-fun b () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(assert
 (let (($x10 (bvslt a b)))
(let ((?x19 (ite $x10 yes no)))
(and (distinct ?x19 (ite (bvslt no b) yes no)) true))))
(check-sat)
