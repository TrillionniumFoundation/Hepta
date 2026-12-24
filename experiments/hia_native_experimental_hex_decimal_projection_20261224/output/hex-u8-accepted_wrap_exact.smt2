; benchmark generated from python API
(set-info :status unknown)
(declare-fun digit64 () (_ BitVec 64))
(declare-fun acc64 () (_ BitVec 64))
(assert
 (let ((?x37 (bvadd (bvmul ((_ zero_extend 4) acc64) (_ bv16 68)) ((_ zero_extend 4) digit64))))
(let (($x82 (or (and (distinct (_ bv0 4) ((_ extract 67 64) ?x37)) true) (and (distinct ((_ zero_extend 4) (bvadd (bvmul acc64 (_ bv16 64)) digit64)) ?x37) true))))
(let (($x32 (or (bvult acc64 (_ bv15 64)) (and (= (_ bv15 64) acc64) (bvule digit64 (_ bv15 64))))))
(let (($x27 (bvule digit64 (_ bv15 64))))
(let (($x28 (and (bvule acc64 (_ bv255 64)) $x27)))
(and $x28 $x32 $x82)))))))
(check-sat)
