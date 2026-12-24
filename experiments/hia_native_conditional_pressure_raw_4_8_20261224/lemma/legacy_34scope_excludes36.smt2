; benchmark generated from python API
(set-info :status unknown)
(declare-fun scope () (_ BitVec 64))
(declare-fun mode () (_ BitVec 64))
(declare-fun name_length () (_ BitVec 64))
(declare-fun progress () (_ BitVec 64))
(declare-fun match () (_ BitVec 64))
(assert
 (let (($x290 (= scope (_ bv36 64))))
(let (($x95 (bvule match progress)))
(let (($x94 (bvule progress scope)))
(let (($x99 (and (bvule scope (_ bv36 64)) $x94 $x95 (bvuge name_length (_ bv1 64)) (bvule name_length (_ bv128 64)) (bvule mode (_ bv1 64)))))
(and $x99 $x290 (bvugt scope (_ bv34 64))))))))
(check-sat)
