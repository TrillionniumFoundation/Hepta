; benchmark generated from python API
(set-info :status unknown)
(declare-fun r4 () (_ BitVec 64))
(assert
 (let (($x56 (bvule r4 (_ bv18446744073709551607 64))))
(let (($x101 (not (= r4 (_ bv0 64)))))
(let (($x97 (= ((_ extract 3 0) r4) (_ bv8 4))))
(and $x97 $x101 $x56)))))
(check-sat)
