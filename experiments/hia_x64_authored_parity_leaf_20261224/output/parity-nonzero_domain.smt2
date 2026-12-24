; benchmark generated from python API
(set-info :status unknown)
(declare-fun r2 () (_ BitVec 64))
(declare-fun r4 () (_ BitVec 64))
(assert
 (let (($x28 (= ((_ extract 0 0) r2) (_ bv0 1))))
(let (($x118 (not $x28)))
(let (($x50 (bvule r4 (_ bv18446744073709551607 64))))
(let (($x81 (not (= r4 (_ bv0 64)))))
(let (($x101 (= ((_ extract 3 0) r4) (_ bv8 4))))
(and $x101 $x81 $x50 $x118)))))))
(check-sat)
