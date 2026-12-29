; benchmark generated from python API
(set-info :status unknown)
(declare-fun r2 () (_ BitVec 64))
(declare-fun r4 () (_ BitVec 64))
(assert
 (let ((?x27 ((_ extract 7 0) r2)))
(let (($x25 (= ?x27 (_ bv0 8))))
(let (($x116 (not $x25)))
(let (($x48 (bvule r4 (_ bv18446744073709551607 64))))
(let (($x86 (not (= r4 (_ bv0 64)))))
(let (($x115 (= ((_ extract 3 0) r4) (_ bv8 4))))
(and $x115 $x86 $x48 $x116))))))))
(check-sat)
