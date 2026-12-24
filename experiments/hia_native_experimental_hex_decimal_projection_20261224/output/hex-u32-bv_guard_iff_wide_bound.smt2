; benchmark generated from python API
(set-info :status unknown)
(declare-fun digit64 () (_ BitVec 64))
(declare-fun acc64 () (_ BitVec 64))
(assert
 (let ((?x39 (bvadd (bvmul ((_ zero_extend 4) acc64) (_ bv16 68)) ((_ zero_extend 4) digit64))))
(let (($x41 (bvule ?x39 (_ bv4294967295 68))))
(let (($x34 (or (bvult acc64 (_ bv268435455 64)) (and (= (_ bv268435455 64) acc64) (bvule digit64 (_ bv15 64))))))
(let (($x28 (bvule digit64 (_ bv15 64))))
(let (($x29 (and (bvule acc64 (_ bv4294967295 64)) $x28)))
(and $x29 (xor $x34 $x41))))))))
(check-sat)
