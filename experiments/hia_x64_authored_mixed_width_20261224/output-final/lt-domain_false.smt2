; benchmark generated from python API
(set-info :status unknown)
(declare-fun r7 () (_ BitVec 64))
(declare-fun r6 () (_ BitVec 64))
(declare-fun r4 () (_ BitVec 64))
(assert
 (let ((?x21 ((_ extract 7 0) r7)))
(let (($x36 (bvule ((_ extract 7 0) r6) ?x21)))
(let (($x34 (= ((_ extract 31 8) r6) (_ bv0 24))))
(let (($x56 (bvule r4 (_ bv18446744073709551607 64))))
(let (($x101 (not (= r4 (_ bv0 64)))))
(let (($x97 (= ((_ extract 3 0) r4) (_ bv8 4))))
(and $x97 $x101 $x56 $x34 $x36))))))))
(check-sat)
