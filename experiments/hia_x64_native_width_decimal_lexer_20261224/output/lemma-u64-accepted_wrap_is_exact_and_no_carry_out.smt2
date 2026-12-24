; benchmark generated from python API
(set-info :status unknown)
(declare-fun digit64 () (_ BitVec 64))
(declare-fun acc64 () (_ BitVec 64))
(assert
 (let ((?x43 (bvadd (bvmul ((_ zero_extend 4) acc64) (_ bv10 68)) ((_ zero_extend 4) digit64))))
(let (($x59 (or (and (distinct (_ bv0 4) ((_ extract 67 64) ?x43)) true) (and (distinct ((_ zero_extend 4) (bvadd (bvmul acc64 (_ bv10 64)) digit64)) ?x43) true))))
(let (($x38 (or (bvult acc64 (_ bv1844674407370955161 64)) (and (= (_ bv1844674407370955161 64) acc64) (bvule digit64 (_ bv5 64))))))
(let (($x31 (and (bvule acc64 (_ bv18446744073709551615 64)) (bvule digit64 (_ bv9 64)))))
(and $x31 $x38 $x59))))))
(check-sat)
