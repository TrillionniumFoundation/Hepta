; benchmark generated from python API
(set-info :status unknown)
(declare-fun r4 () (_ BitVec 64))
(assert
 (let (($x41 (bvule r4 (_ bv18446744073709551607 64))))
(let (($x89 (or (not (= ((_ extract 63 5) r4) (_ bv0 59))) (bvule (_ bv16 5) ((_ extract 4 0) r4)))))
(let (($x78 (= ((_ extract 3 0) r4) (_ bv8 4))))
(and $x78 $x89 $x41)))))
(check-sat)
