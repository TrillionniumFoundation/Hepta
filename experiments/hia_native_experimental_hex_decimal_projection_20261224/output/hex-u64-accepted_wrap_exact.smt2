; benchmark generated from python API
(set-info :status unknown)
(declare-fun digit64 () (_ BitVec 64))
(declare-fun acc64 () (_ BitVec 64))
(assert
 (let ((?x39 (bvadd (bvmul ((_ zero_extend 4) acc64) (_ bv16 68)) ((_ zero_extend 4) digit64))))
(let (($x79 (or (and (distinct (_ bv0 4) ((_ extract 67 64) ?x39)) true) (and (distinct ((_ zero_extend 4) (bvadd (bvmul acc64 (_ bv16 64)) digit64)) ?x39) true))))
(let (($x34 (or (bvult acc64 (_ bv1152921504606846975 64)) (and (= (_ bv1152921504606846975 64) acc64) (bvule digit64 (_ bv15 64))))))
(let (($x28 (bvule digit64 (_ bv15 64))))
(let (($x29 (and (bvule acc64 (_ bv18446744073709551615 64)) $x28)))
(and $x29 $x34 $x79)))))))
(check-sat)
