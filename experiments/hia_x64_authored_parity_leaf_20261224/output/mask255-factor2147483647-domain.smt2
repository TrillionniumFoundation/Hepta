; benchmark generated from python API
(set-info :status unknown)
(declare-fun r4 () (_ BitVec 64))
(assert
 (let (($x48 (bvule r4 (_ bv18446744073709551607 64))))
(let (($x92 (not (= r4 (_ bv0 64)))))
(let (($x88 (= ((_ extract 3 0) r4) (_ bv8 4))))
(and $x88 $x92 $x48)))))
(check-sat)
