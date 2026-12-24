; benchmark generated from python API
(set-info :status unknown)
(declare-fun digit64 () (_ BitVec 64))
(declare-fun acc64 () (_ BitVec 64))
(assert
 (let ((?x43 (bvadd (bvmul ((_ zero_extend 4) acc64) (_ bv10 68)) ((_ zero_extend 4) digit64))))
(let (($x45 (bvule ?x43 (_ bv255 68))))
(let (($x38 (or (bvult acc64 (_ bv25 64)) (and (= (_ bv25 64) acc64) (bvule digit64 (_ bv5 64))))))
(let (($x31 (and (bvule acc64 (_ bv255 64)) (bvule digit64 (_ bv9 64)))))
(and $x31 (xor $x38 $x45)))))))
(check-sat)
