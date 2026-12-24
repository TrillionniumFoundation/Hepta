; benchmark generated from python API
(set-info :status unknown)
(declare-fun name_length () (_ BitVec 64))
(declare-fun mode () (_ BitVec 64))
(declare-fun progress () (_ BitVec 64))
(declare-fun match () (_ BitVec 64))
(declare-fun scope () (_ BitVec 64))
(assert
 (let (($x101 (bvule name_length (_ bv128 64))))
(let (($x99 (bvule match progress)))
(let (($x98 (bvule progress scope)))
(let (($x103 (and (bvule scope (_ bv132 64)) $x98 $x99 (bvuge name_length (_ bv1 64)) $x101 (bvule mode (_ bv1 64)))))
(and $x103 (bvugt name_length (_ bv128 64))))))))
(check-sat)
