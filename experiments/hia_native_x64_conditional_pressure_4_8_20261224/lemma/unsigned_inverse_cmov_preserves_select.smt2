; benchmark generated from python API
(set-info :status unknown)
(declare-fun yes () (_ BitVec 64))
(declare-fun no () (_ BitVec 64))
(declare-fun b () (_ BitVec 64))
(declare-fun a () (_ BitVec 64))
(assert
 (let (($x9 (bvult a b)))
(let ((?x11 (ite $x9 yes no)))
(and (distinct ?x11 (ite (not $x9) no yes)) true))))
(check-sat)
