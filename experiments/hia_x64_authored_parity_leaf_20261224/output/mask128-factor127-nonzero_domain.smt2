; benchmark generated from python API
(set-info :status unknown)
(declare-fun r2 () (_ BitVec 64))
(declare-fun r4 () (_ BitVec 64))
(assert
 (let (($x36 (= ((_ extract 7 7) r2) (_ bv0 1))))
(let (($x123 (not $x36)))
(let (($x50 (bvule r4 (_ bv18446744073709551607 64))))
(let (($x109 (not (= r4 (_ bv0 64)))))
(let (($x93 (= ((_ extract 3 0) r4) (_ bv8 4))))
(and $x93 $x109 $x50 $x123)))))))
(check-sat)
