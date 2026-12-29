; benchmark generated from python API
(set-info :status unknown)
(declare-fun r7 () (_ BitVec 64))
(declare-fun r6 () (_ BitVec 64))
(declare-fun r4 () (_ BitVec 64))
(assert
 (let (($x35 (and (= ((_ extract 31 8) r6) (_ bv0 24)) (bvule ((_ extract 7 0) r6) ((_ extract 7 0) r7)))))
(let (($x84 (not $x35)))
(let (($x57 (bvule r4 (_ bv18446744073709551607 64))))
(let (($x102 (not (= r4 (_ bv0 64)))))
(let (($x98 (= ((_ extract 3 0) r4) (_ bv8 4))))
(and $x98 $x102 $x57 $x84)))))))
(check-sat)
